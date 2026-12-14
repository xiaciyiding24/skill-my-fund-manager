# -*- coding: utf-8 -*-
"""量化分析模块回归：6.3.0 第三批修复的算法正确性与类型容错。

覆盖：
- Brinson 归因自洽（行业+选股+择时 == 总收益）
- KMeans 维度不齐不再崩溃；异维距离不再被当成 0
- 雷达展开维度固定，不再依赖 dict 键序
- NaN / inf 收益不再伪装成满分；数值 0 不再被当成缺数
- 稳定性评分单调；风控评分不再在近1年 ≥5% 处饱和
- 持仓权重口径：avg_ratio（单基金）而非 total_ratio（跨基金求和）
- 观点/指纹链路容忍 list / dict 形态的 viewpoint_human
- 重叠共识按不同经理数判定；问答同分取最近；缺 ts 不崩
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = SKILL_DIR / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))


# ============================================================
# 归因自洽
# ============================================================

def _attribution_profile(returns, holdings=None):
    return {
        "performance": {"summary": {"avg_returns": returns}},
        "top_holdings": holdings or [],
    }


def test_attribution_parts_sum_to_total_return():
    import performance_attribution as pa
    cases = [
        _attribution_profile({"近1年": "0"}),
        _attribution_profile({"近1年": "1"}, [
            {"name": "招商银行", "avg_ratio": 30, "total_ratio": 90},
            {"name": "贵州茅台", "avg_ratio": 1, "total_ratio": 3},
        ]),
        _attribution_profile({"近1年": "8.55"}, [
            {"name": "贵州茅台", "avg_ratio": 25, "total_ratio": 80},
            {"name": "宁德时代", "avg_ratio": 15, "total_ratio": 45},
        ]),
        _attribution_profile({"近1年": "-12.4"}, [
            {"name": "中国平安", "avg_ratio": 12, "total_ratio": 36},
        ]),
    ]
    for profile in cases:
        result = pa.attribute_performance(profile)
        total = result["total_return"]
        parts = result["industry_exposure"] + result["stock_selection"] + result["timing"]
        assert abs(parts - total) < 1e-6, (
            "归因不自洽：三项和 %.4f vs 总收益 %.4f" % (parts, total))


def test_attribution_uses_single_fund_weight():
    """行业暴露必须用 avg_ratio；用 total_ratio 会把贡献放大数倍。"""
    import performance_attribution as pa
    holdings = [{"name": "贵州茅台", "avg_ratio": 10, "total_ratio": 90}]
    profile = _attribution_profile({"近1年": "5"}, holdings)
    result = pa.attribute_performance(profile)
    parts = result["industry_exposure"] + result["stock_selection"] + result["timing"]
    assert abs(parts - result["total_return"]) < 1e-6


# ============================================================
# 聚类
# ============================================================

def test_kmeans_handles_ragged_vectors():
    import style_cluster as sc
    assignments, centers = sc._kmeans(
        [[100.0] * 12, [101.0] * 12, [1.0] * 10, [3.0] * 10], k=2, max_iter=10)
    assert len(assignments) == 4
    assert len(centers) == 2
    assert all(len(c) == 10 for c in centers)


def test_euclidean_returns_infinity_for_dimension_mismatch():
    import style_cluster as sc
    assert sc._euclidean([1.0, 2.0], [1.0, 2.0, 3.0]) == float("inf")


def test_radar_expansion_is_key_order_independent():
    import style_cluster as sc
    a = {"value_growth": {"value": 90, "growth": 10},
         "market_cap": {"large": 50, "mid": 50}}
    b = {"value_growth": {"growth": 10, "value": 90},
         "market_cap": {"mid": 50, "large": 50}}
    assert sc._flatten_radar(a) == sc._flatten_radar(b)
    assert sc._cosine(sc._flatten_radar(a), sc._flatten_radar(b)) > 0.999


def test_style_drift_flatten_matches_cluster():
    import style_cluster as sc
    import style_drift as sd
    radar = {"value_growth": {"growth": 20, "value": 80},
             "market_cap": {"mid": 60, "large": 40}}
    assert sd._flatten_radar(radar) == sc._flatten_radar(radar)


# ============================================================
# 能力评分
# ============================================================

def test_nan_return_does_not_produce_perfect_scores():
    import capability_score as cs
    nan = float("nan")
    profile = {
        "performance": {"summary": {"avg_returns": {"近1年": nan, "近6月": nan, "近3年": nan}}},
        "top_holdings": [],
    }
    scores = cs.compute_scores(profile)
    assert scores["composite"] < 100.0, scores
    assert scores["选股"] == 50.0 and scores["风控"] == 50.0, scores


def test_infinite_return_is_treated_as_missing():
    import capability_score as cs
    assert cs._parse_return(float("inf")) is None
    assert cs._parse_return(float("nan")) is None


def test_zero_return_is_data_not_missing():
    """数值 0 是合法收益；字符串 '0' 与数值 0 必须得到同一分数。"""
    import capability_score as cs
    numeric = cs._score_risk_control({"performance": {"summary": {"avg_returns": {"近1年": 0}}}})
    textual = cs._score_risk_control({"performance": {"summary": {"avg_returns": {"近1年": "0"}}}})
    assert numeric == textual, (numeric, textual)
    assert numeric != 50.0, "数值 0 不应被当作无数据"


def test_stability_score_is_monotonic_in_deviation():
    """波动越小分越高；完全平稳不应低于轻微偏离。"""
    import capability_score as cs

    def stable(one_year):
        return cs._score_stability({"performance": {"summary": {"avg_returns": {
            "近1年": one_year, "近3年": 30.0}}}})

    exact = stable(10.0)
    near = stable(9.5)
    far = stable(13.0)
    assert exact >= near >= far, (exact, near, far)
    assert exact > 50.0, "完全平稳应给高分而不是中性 50"


def test_risk_control_score_does_not_saturate_above_five_percent():
    """近1年 ≥5% 的经理不应全部得到同一个风控分。"""
    import capability_score as cs

    def risk(one_year):
        return cs._score_risk_control({"performance": {"summary": {"avg_returns": {"近1年": one_year}}}})

    assert risk(30.0) != risk(5.0), "高收益经理的风控分不应被压成同一个值"
    assert risk(30.0) != risk(20.0)


# ============================================================
# 风格雷达
# ============================================================

def test_radar_accepts_string_industry_preference():
    import style_radar as sr
    as_str = sr._value_growth_score({"industry_preference": "消费"})
    as_list = sr._value_growth_score({"industry_preference": ["消费"]})
    assert as_str == as_list, (as_str, as_list)
    assert as_str["value"] == 65


def test_radar_concentration_uses_single_fund_weight():
    """total_ratio 跨基金求和会恒定越过阈值；改用 avg_ratio 后才有区分度。"""
    import style_radar as sr
    # avg_ratio 合计 65（单基金口径）→ 落在 >60 档
    mgr = {"top_holdings": [
        {"code": "600519", "avg_ratio": 45, "total_ratio": 135},
        {"code": "000858", "avg_ratio": 20, "total_ratio": 60},
    ]}
    assert sr._concentration_score(mgr)["high"] == 80

    # 同一批持仓若按 total_ratio 求和为 195，任何阈值都会被越过 → 恒定高集中；
    # 正确口径下这两只票（合计 35）应落在 20-40 档。
    mgr_light = {"top_holdings": [
        {"code": "600519", "avg_ratio": 20, "total_ratio": 90},
        {"code": "000858", "avg_ratio": 15, "total_ratio": 60},
    ]}
    assert sr._concentration_score(mgr_light)["high"] == 40


def test_keyword_count_avoids_substring_and_overlap_double_count():
    import style_radar as sr
    assert sr._count("PE", {"PE"}) == 1
    assert sr._count("PERFORMANCE", {"PE"}) == 0
    assert sr._count("低估值", {"低估值", "估值"}) == 1


# ============================================================
# 观点 / 指纹链路
# ============================================================

def test_viewpoint_tracker_accepts_list_viewpoint():
    import viewpoint_tracker as vt
    entry = vt.record_viewpoint("m1", "2026-01-01", ["第一段观点", "第二段观点"], "季报")
    assert entry["viewpoint_human"]
    assert "第一段观点" in entry["viewpoint_human"]
    assert isinstance(entry["stance"], str)


def test_speech_fingerprint_accepts_list_viewpoint():
    import speech_fingerprint as sf
    import _common
    original = _common.MANAGERS_DIR
    try:
        tmp = tempfile.mkdtemp(prefix="fp-list-")
        _common.MANAGERS_DIR = tmp
        _common.write_json(os.path.join(tmp, "m1.json"), {
            "id": "m1",
            "viewpoint_human": ["第一段观点", "第二段观点"],
            "bio": "我是测试经理。",
        })
        result = sf.build_fingerprint("m1")
        assert "error" not in result, result
        assert result["avg_sentence_len"] > 0
    finally:
        _common.MANAGERS_DIR = original


def test_sentence_split_keeps_decimals():
    import speech_fingerprint as sf
    text = "净利润增长12.5%，同时毛利率提升3.2%。"
    assert sf._avg_sentence_len(text) > 15
    assert sf._extract_sample_quotes(text), "小数点不应把句子切碎导致金句丢失"


def test_count_keywords_english_word_boundary():
    import speech_fingerprint as sf
    assert sf._count_keywords("ROE is good. The ROE is high. ROSE is different.", {"ROE"}) == 2
    assert sf._count_keywords("SPECIAL EXPECTED PERFORMANCE", {"PE"}) == 0
    assert sf._count_keywords("我看好ROE指标，我认为ROE高代表质量好", {"我", "ROE"}) == 4


# ============================================================
# 对比 / 问答记忆
# ============================================================

def test_overlap_requires_two_distinct_managers():
    import manager_compare as mc
    data = {
        "m1": {"holdings": [
            {"code": "600519", "name": "贵州茅台", "avg_ratio": 9.0},
            {"code": "600519", "name": "贵州茅台", "avg_ratio": 9.0},
        ]},
        "m2": {"holdings": [{"code": "000001", "name": "平安银行", "avg_ratio": 5.0}]},
    }
    result = mc._compare_holdings(data)
    assert result["overlap_count"] == 0, result
    assert "600519" not in result["overlap_stocks"]


def test_qa_summary_tolerates_missing_timestamp():
    import qa_memory as qm
    import _common
    original = _common.DATA_DIR
    try:
        tmp = tempfile.mkdtemp(prefix="qa-nots-")
        _common.DATA_DIR = tmp
        os.makedirs(os.path.join(tmp, "qa_history"), exist_ok=True)
        with open(os.path.join(tmp, "qa_history", "m1.jsonl"), "w", encoding="utf-8") as f:
            f.write(json.dumps({"question": "q", "answer": "a", "topic": "消费"}, ensure_ascii=False) + "\n")
        summary = qm.summarize("m1")
        assert summary and summary[0]["topic"] == "消费"
        assert summary[0]["first_ts"] == ""
    finally:
        _common.DATA_DIR = original


def test_qa_search_prefers_most_recent_on_tie():
    import qa_memory as qm
    import _common
    original = _common.DATA_DIR
    try:
        tmp = tempfile.mkdtemp(prefix="qa-tie-")
        _common.DATA_DIR = tmp
        os.makedirs(os.path.join(tmp, "qa_history"), exist_ok=True)
        rows = [
            {"question": "白酒怎么看", "answer": "旧答案", "ts": "2026-01-01 10:00"},
            {"question": "白酒怎么看", "answer": "新答案", "ts": "2026-06-01 10:00"},
        ]
        with open(os.path.join(tmp, "qa_history", "m1.jsonl"), "w", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        hits = qm.search_similar("m1", "白酒怎么看", top_k=1)
        assert hits and hits[0]["answer"] == "新答案", hits
    finally:
        _common.DATA_DIR = original
