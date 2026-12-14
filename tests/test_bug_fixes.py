"""回归测试 — 修复 BUG 1 并补全缺失覆盖率（v2.0.2）。

覆盖范围：
- BUG 1: http_get urllib fallback 变量遮蔽（请求库不可用时的多轮重试）
- BUG 1b: http_post 同样问题
- fetch_holdings._parse_holdings_table 解析（之前未测试）
- fetch_holdings._aggregate_holdings 聚合逻辑
- monthly_updater.record_update_status（运行期状态与源码隔离）
- monthly_updater.smart_update 入口
- manager_search 匹配算法（之前未测试）
- distill_manager 规则引擎（之前未测试）
- export_table 数据收集
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest


def _today() -> str:
    """当前日期，避免 cache TTL 测试因硬编码日期失效（BUG-1 修复）。"""
    return datetime.now().strftime("%Y-%m-%d")

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = SKILL_DIR / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))


# ============================================================
# FIXTURE: 隔离目录的上下文管理器（带自动恢复）
# ============================================================

class _DirIsolation:
    """安全的目录隔离 — 退出时即使有异常也会恢复所有 _common 模块路径常量"""
    def __init__(self):
        self.original = {}
        self.tmp = None

    def __enter__(self):
        import _common
        self.original = {
            "DATA_DIR": _common.DATA_DIR,
            "MANAGERS_DIR": _common.MANAGERS_DIR,
            "PROGRESS_DIR": _common.PROGRESS_DIR,
            "EXPORTS_DIR": _common.EXPORTS_DIR,
            "ROSTER_PATH": _common.ROSTER_PATH,
        }
        self.tmp = tempfile.mkdtemp()
        data_dir = os.path.join(self.tmp, "data")
        mgr_dir = os.path.join(data_dir, "managers")
        prog_dir = os.path.join(data_dir, "progress")
        exp_dir = os.path.join(data_dir, "exports")
        os.makedirs(mgr_dir); os.makedirs(prog_dir); os.makedirs(exp_dir)

        _common.DATA_DIR = data_dir
        _common.MANAGERS_DIR = mgr_dir
        _common.PROGRESS_DIR = prog_dir
        _common.EXPORTS_DIR = exp_dir
        _common.ROSTER_PATH = os.path.join(data_dir, "roster.json")
        return self.tmp

    def __exit__(self, *args):
        try:
            import _common
            for k, v in self.original.items():
                setattr(_common, k, v)
        finally:
            if self.tmp:
                import shutil
                shutil.rmtree(self.tmp, ignore_errors=True)


# ============================================================
# BUG 1 回归测试: http_get urllib fallback 不再被变量遮蔽
# ============================================================

def test_http_get_urllib_fallback_retries_all_attempts():
    """当 requests 不可用，urlopen 必须被调用 N=retries 次（不是 1 次）"""
    import _common
    import urllib.request

    attempt_count = 0

    def fail_urlopen(*a, **kw):
        nonlocal attempt_count
        attempt_count += 1
        raise Exception(f"attempt {attempt_count} failed")

    with patch.object(_common, "_get_requests", return_value=None), \
         patch.object(_common, "_random_delay"), \
         patch.object(_common.time, "sleep"):
        with patch.object(urllib.request, "urlopen", side_effect=fail_urlopen):
            result = _common.http_get("http://x.invalid/foo", retries=3, timeout=5)
            assert result is None
            assert attempt_count == 3, (
                f"BUG 1 回归：urllib fallback 应当 3 次重试，"
                f"实际只调用 {attempt_count} 次（变量被遮蔽）"
            )


def test_http_get_urllib_fallback_eventual_success():
    """第 N-1 次成功时也应返回（验证 retry 链完整）"""
    import _common
    import urllib.request

    call_count = 0

    def succeed_on_third(*a, **kw):
        nonlocal call_count
        call_count += 1
        if call_count < 3:
            raise Exception("network down")
        # 第三次返回 mock response
        class FakeResp:
            def __init__(self):
                self._body = b"<html>ok</html>"
            def read(self):
                return self._body
            def __enter__(self): return self
            def __exit__(self, *a): pass
        return FakeResp()

    with patch.object(_common, "_get_requests", return_value=None), \
         patch.object(_common, "_random_delay"), \
         patch.object(_common.time, "sleep"):
        with patch.object(urllib.request, "urlopen", side_effect=succeed_on_third):
            result = _common.http_get("http://x.invalid/foo", retries=3, timeout=5)
            assert result == "<html>ok</html>", f"Got {result!r}"
            assert call_count == 3


def test_http_post_urllib_fallback_retries_all_attempts():
    """http_post 同样的修复点 — POST urllib fallback 不能被遮蔽"""
    import _common
    import urllib.request

    attempt_count = 0

    def fail_urlopen(*a, **kw):
        nonlocal attempt_count
        attempt_count += 1
        raise Exception("post fail")

    with patch.object(_common, "_get_requests", return_value=None), \
         patch.object(_common, "_random_delay"), \
         patch.object(_common.time, "sleep"):
        with patch.object(urllib.request, "urlopen", side_effect=fail_urlopen):
            result = _common.http_post("http://x.invalid/post", json_body={"x": 1}, retries=3)
            assert result is None
            assert attempt_count == 3, (
                f"POST urllib fallback 应当 3 次重试，"
                f"实际 {attempt_count} 次（变量被遮蔽）"
            )


# ============================================================
# fetch_holdings — 解析与聚合逻辑
# ============================================================

def test_parse_holdings_table_basic_stock():
    """_parse_holdings_table 解析标准股票持仓行（5 列：排名/代码/名称/占比/持股数/市值）"""
    import fetch_holdings

    html = """
    <table>
    <tr><th>序号</th><th>股票代码</th><th>股票名称</th><th>占净值比例</th><th>持股数(万股)</th><th>持仓市值(万元)</th></tr>
    <tr><td>1</td><td>000001</td><td>平安银行</td><td>5.32%</td><td>100.00</td><td>1234.56</td></tr>
    <tr><td>2</td><td>000002</td><td>万科A</td><td>4.21%</td><td>50.00</td><td>890.12</td></tr>
    </table>
    """
    holdings = fetch_holdings._parse_holdings_table(html, "stock")
    assert len(holdings) == 2
    assert holdings[0]["rank"] == 1
    assert holdings[0]["code"] == "000001"
    assert holdings[0]["name"] == "平安银行"
    assert holdings[0]["ratio"] == "5.32%"
    assert holdings[0]["type"] == "stock"


def test_parse_holdings_table_stops_at_new_period():
    """同一页面含多期持仓时，应只取最新报告期"""
    import fetch_holdings
    html = """
    <tr><td>1</td><td>000001</td><td>股票A</td><td>5%</td><td>100</td><td>1000</td></tr>
    <tr><td>2</td><td>000002</td><td>股票B</td><td>4%</td><td>80</td><td>800</td></tr>
    <tr><td>1</td><td>000003</td><td>股票C</td><td>3%</td><td>60</td><td>600</td></tr>
    """
    holdings = fetch_holdings._parse_holdings_table(html, "stock")
    assert len(holdings) == 2
    assert holdings[0]["name"] == "股票A"
    assert holdings[1]["name"] == "股票B"


def test_aggregate_holdings_dedup_and_total():
    """_aggregate_holdings 应按股票去重并累加占比"""
    import fetch_holdings

    results = [
        {"fund_code": "A", "report_date": "2026-06-30", "holdings": [
            {"code": "000001", "name": "平安银行", "ratio": "5.32%", "total_ratio": 5.32},
            {"code": "000002", "name": "万科A", "ratio": "4.21%", "total_ratio": 4.21},
        ]},
        {"fund_code": "B", "report_date": "2026-06-30", "holdings": [
            {"code": "000001", "name": "平安银行", "ratio": "3.10%", "total_ratio": 3.10},
            {"code": "000003", "name": "招商银行", "ratio": "2.50%", "total_ratio": 2.50},
        ]},
    ]
    agg = fetch_holdings._aggregate_holdings(results)

    assert agg["latest_date"] == "2026-06-30"
    assert len(agg["holdings"]) == 3

    # 平安银行被两只基金持有
    pingan = next(h for h in agg["holdings"] if h["name"] == "平安银行")
    assert pingan["appear_count"] == 2
    assert abs(pingan["total_ratio"] - 8.42) < 0.01  # 5.32 + 3.10
    assert pingan["fund_count"] == 2


def test_aggregate_holdings_picks_latest_report_date():
    """多基金中最新报告日期应被正确选取"""
    import fetch_holdings

    results = [
        {"fund_code": "A", "report_date": "2026-03-31", "holdings": []},
        {"fund_code": "B", "report_date": "2026-06-30", "holdings": []},
        {"fund_code": "C", "report_date": "2026-05-15", "holdings": []},
    ]
    agg = fetch_holdings._aggregate_holdings(results)
    assert agg["latest_date"] == "2026-06-30"


def test_aggregate_holdings_handles_invalid_ratio():
    """占比解析失败应降级为 0，不应抛出异常"""
    import fetch_holdings
    results = [
        {"fund_code": "A", "report_date": "2026-06-30", "holdings": [
            {"code": "000001", "name": "股票A", "ratio": "N/A%", "total_ratio": "N/A"},
        ]},
    ]
    agg = fetch_holdings._aggregate_holdings(results)
    assert len(agg["holdings"]) == 1
    assert agg["holdings"][0]["total_ratio"] == 0


# ============================================================
# manager_search — 匹配算法（之前未测试）
# ============================================================

def test_search_managers_exact_match():
    """search_managers 完全匹配姓名应得最高分"""
    from manager_search import build_manager_index, search_managers

    # 用临时索引构造
    fake_index = {
        "meta": {"last_update": _today(), "count": 3, "source": "test"},
        "managers": [
            {"id": "1", "name": "张三", "company": "A基金", "company_id": "c1",
             "fund_codes": ["000001"], "fund_names": ["A基金产品"],
             "tenure_days": 100, "tenure_return": "20%", "rep_fund_code": "000001",
             "rep_fund_name": "A基金产品", "scale": "10亿", "rep_fund_return": "5%"},
            {"id": "2", "name": "李四", "company": "B基金", "company_id": "c2",
             "fund_codes": [], "fund_names": [],
             "tenure_days": 200, "tenure_return": "30%", "rep_fund_code": "",
             "rep_fund_name": "", "scale": "", "rep_fund_return": ""},
            {"id": "3", "name": "王三五", "company": "A基金", "company_id": "c1",
             "fund_codes": [], "fund_names": [],
             "tenure_days": 50, "tenure_return": "10%", "rep_fund_code": "",
             "rep_fund_name": "", "scale": "", "rep_fund_return": ""},
        ],
    }
    with patch("manager_search.read_json", return_value=fake_index):
        results = search_managers("张三", search_type="name")
    assert len(results) == 1
    assert results[0]["name"] == "张三"
    assert results[0]["match_score"] == 100  # 完全匹配


def test_search_managers_partial_match_in_name():
    """姓名包含关键词应得分 90"""
    from manager_search import read_json
    from unittest.mock import patch

    fake_index = {"meta": {"last_update": _today(), "count": 1},
                  "managers": [
                      {"id": "1", "name": "张三丰", "company": "A",
                       "fund_codes": [], "fund_names": [],
                       "tenure_days": 0, "tenure_return": "", "rep_fund_code": "",
                       "rep_fund_name": "", "scale": "", "rep_fund_return": ""},
                  ]}
    from manager_search import search_managers
    with patch("manager_search.read_json", return_value=fake_index):
        results = search_managers("张三", search_type="name")
    assert len(results) == 1
    assert results[0]["match_score"] == 90  # 姓名包含


def test_search_managers_match_by_company():
    """公司名匹配应得分 50"""
    from manager_search import search_managers
    from unittest.mock import patch

    fake_index = {"meta": {"last_update": _today(), "count": 1},
                  "managers": [
                      {"id": "1", "name": "某人", "company": "易方达基金",
                       "fund_codes": [], "fund_names": [],
                       "tenure_days": 0, "tenure_return": "", "rep_fund_code": "",
                       "rep_fund_name": "", "scale": "", "rep_fund_return": ""},
                  ]}
    with patch("manager_search.read_json", return_value=fake_index):
        results = search_managers("易方达", search_type="company")
    assert len(results) == 1
    assert results[0]["match_score"] == 50


def test_search_managers_company_filter():
    """company_filter 应过滤非匹配公司"""
    from manager_search import search_managers
    from unittest.mock import patch

    fake_index = {"meta": {"last_update": _today(), "count": 2},
                  "managers": [
                      {"id": "1", "name": "张A", "company": "易方达基金",
                       "fund_codes": [], "fund_names": [],
                       "tenure_days": 0, "tenure_return": "", "rep_fund_code": "",
                       "rep_fund_name": "", "scale": "", "rep_fund_return": ""},
                      {"id": "2", "name": "李B", "company": "华夏基金",
                       "fund_codes": [], "fund_names": [],
                       "tenure_days": 0, "tenure_return": "", "rep_fund_code": "",
                       "rep_fund_name": "", "scale": "", "rep_fund_return": ""},
                  ]}
    with patch("manager_search.read_json", return_value=fake_index):
        results = search_managers("张", search_type="name", company_filter="易方达")
    assert len(results) == 1
    assert results[0]["company"] == "易方达基金"


def test_search_managers_results_sorted_by_score():
    """搜索结果应按匹配度从高到低排序"""
    from manager_search import search_managers
    from unittest.mock import patch

    fake_index = {"meta": {"last_update": _today(), "count": 3},
                  "managers": [
                      {"id": "1", "name": "张某某", "company": "A",
                       "fund_codes": [], "fund_names": [],
                       "tenure_days": 0, "tenure_return": "", "rep_fund_code": "",
                       "rep_fund_name": "", "scale": "", "rep_fund_return": ""},  # score=85
                      {"id": "2", "name": "张三", "company": "A",
                       "fund_codes": [], "fund_names": [],
                       "tenure_days": 0, "tenure_return": "", "rep_fund_code": "",
                       "rep_fund_name": "", "scale": "", "rep_fund_return": ""},  # score=100
                      {"id": "3", "name": "李四", "company": "A", "fund_codes": [], "fund_names": [],
                       "tenure_days": 0, "tenure_return": "", "rep_fund_code": "",
                       "rep_fund_name": "", "scale": "", "rep_fund_return": ""},  # score=0
                  ]}
    with patch("manager_search.read_json", return_value=fake_index):
        results = search_managers("张三", search_type="name")
    scores = [r["match_score"] for r in results]
    assert scores == sorted(scores, reverse=True), f"Not sorted: {scores}"


# ============================================================
# build_manager_index — 缓存过期降级（v2.0.0 新增回归测试）
# ============================================================

def test_build_manager_index_falls_back_to_stale_cache_on_http_failure():
    """缓存过期但 HTTP 重建失败时，应降级返回过期缓存而非空 list（v2.0.0 修复）。"""
    from manager_search import build_manager_index
    from datetime import timedelta
    from datetime import datetime as _dt

    # 过期 30 天的缓存
    stale_date = (_dt.now() - timedelta(days=30)).strftime("%Y-%m-%d")
    stale_cache = {
        "meta": {"last_update": stale_date, "count": 2},
        "managers": [
            {"id": "100", "name": "张甲", "company": "A基金",
             "fund_codes": [], "fund_names": [],
             "tenure_days": 0, "tenure_return": "", "rep_fund_code": "",
             "rep_fund_name": "", "scale": "", "rep_fund_return": ""},
            {"id": "101", "name": "李乙", "company": "B基金",
             "fund_codes": [], "fund_names": [],
             "tenure_days": 0, "tenure_return": "", "rep_fund_code": "",
             "rep_fund_name": "", "scale": "", "rep_fund_return": ""},
        ],
    }

    with patch("manager_search.read_json", return_value=stale_cache), \
         patch("manager_search.http_get", return_value=""):  # HTTP 失败
        results = build_manager_index()

    # 应降级返回过期缓存的 2 个经理
    assert len(results) == 2
    assert results[0]["id"] == "100"
    assert results[1]["name"] == "李乙"


def test_build_manager_index_returns_empty_when_no_cache_and_no_http():
    """无缓存且 HTTP 失败时返回空 list（明确失败而非抛异常）。"""
    from manager_search import build_manager_index

    with patch("manager_search.read_json", return_value=None), \
         patch("manager_search.http_get", return_value=""):
        results = build_manager_index()

    assert results == []


# ============================================================
# distill_manager 规则引擎
# ============================================================

def test_distill_with_rules_basic():
    """distill_with_rules 应产出 style_tags / industry_preference / bio 等核心字段"""
    import distill_manager

    materials = {
        "name": "测试经理",
        "company": "测试基金",
        "tenure_return": "100%",
        "products": ["测试产品"],
        "strategy_texts": [],
        "top_holdings": [
            {"name": "贵州茅台", "total_ratio": 9.5},
            {"name": "五粮液", "total_ratio": 8.2},
            {"name": "泸州老窖", "total_ratio": 7.1},
        ],
        "performance": {},
        "invest_idea": "",
    }
    result = distill_manager.distill_with_rules(materials)
    assert "style_tags" in result
    assert "industry_preference" in result
    assert "viewpoint_human" in result
    assert "bio" in result
    assert result["bio"].startswith("我是测试经理")
    assert "贵州茅台" in result["industry_preference"] or "消费" in result["industry_preference"]


def test_detect_top_industries_with_strategies():
    """_detect_top_industries 应能从策略文本+持仓综合识别行业"""
    import distill_manager

    holdings = [
        {"name": "腾讯", "total_ratio": 8.5},
        {"name": "阿里", "total_ratio": 7.3},
    ]
    # 策略文本提及"宁德时代"但未持仓，应该给予小幅加分
    strategies = "我们看好宁德时代代表的动力电池产业链"
    top, scores = distill_manager._detect_top_industries(holdings, strategies)
    assert len(top) > 0
    industry_names = [t[0] for t in top]
    assert "科技" in industry_names  # 腾讯阿里属于科技


def test_apply_distill_result_writes_to_manager():
    """apply_distill_result 应正确写回档案并更新名单状态。

    设计要点：
    - 用 pytest fixture 做模块级别隔离，避免与其他测试的状态相互污染
    - 直接调用 _common.save_manager/load_manager 测试写入路径
    - 用 mock.patch 替代 distill_manager 内部的 roster_manager import
    """
    import pytest
    import distill_manager
    from unittest.mock import patch, MagicMock
    import _common

    # 使用独立的临时目录，不通过 _DirIsolation (避免与其他测试互相污染)
    with tempfile.TemporaryDirectory() as tmp:
        data_dir = os.path.join(tmp, "data")
        mgr_dir = os.path.join(data_dir, "managers")
        os.makedirs(mgr_dir)

        # 备份并替换模块级常量
        orig = (_common.DATA_DIR, _common.MANAGERS_DIR, _common.ROSTER_PATH)
        _common.DATA_DIR = data_dir
        _common.MANAGERS_DIR = mgr_dir
        _common.ROSTER_PATH = os.path.join(data_dir, "roster.json")

        # 备份并替换 distill_manager 中捕获的引用
        # (apply_distill_result 不直接读这些，但 load_manager 间接依赖)

        try:
            # 1. 初始化经理档案
            _common.save_manager("test_distill", {"id": "test_distill", "name": "测试经理"})

            # 2. Patch sys.modules 让函数内 `from . import roster_manager` 落入 fake
            fake_roster = MagicMock()
            fake_roster.mark_distilled.return_value = True
            with patch.dict(sys.modules, {"roster_manager": fake_roster}):
                result = distill_manager.apply_distill_result("test_distill", {
                    "bio": "我是测试经理，专注成长投资。",
                    "viewpoint_human": "重仓科技板块",
                    "style_dna": "成长 + 集中",
                    "specialty": "科技",
                    "style_tags": ["成长"],
                    "industry_preference": ["科技"],
                    "style_code": "GROWTH-MED_POS-SECTOR_CONCENTRATED-LOW_TURNOVER-A_SHARE",
                    "engine": "rules",
                })

            assert result["success"] is True, f"apply failed: {result}"

            loaded = _common.load_manager("test_distill")
            assert "bio" in loaded, f"bio 字段未写入: {loaded}"
            assert loaded["bio"] == "我是测试经理，专注成长投资。"
            assert loaded["viewpoint_human"] == "重仓科技板块"
            assert loaded["distill_engine"] == "rules"
            assert "distill_date" in loaded
        finally:
            # 恢复模块级常量（避免污染后续测试）
            (_common.DATA_DIR, _common.MANAGERS_DIR, _common.ROSTER_PATH) = orig


def test_smart_update_empty_roster():
    """空名单时 smart_update 应返回友好提示而非崩溃。"""
    import monthly_updater
    import _common

    with tempfile.TemporaryDirectory() as tmp:
        data_dir = os.path.join(tmp, "data")
        os.makedirs(data_dir)

        orig_roster = _common.ROSTER_PATH
        _common.ROSTER_PATH = os.path.join(data_dir, "roster.json")
        try:
            result = monthly_updater.smart_update()
            assert "message" in result, f"期望友好消息，实际: {result}"
            assert "名单为空" in result["message"]
        finally:
            _common.ROSTER_PATH = orig_roster


def test_update_all_empty_roster_returns_consistent_shape():
    """空名单时 update_all 应返回 success/failed 字段，CLI 不应 KeyError。"""
    import monthly_updater
    import _common

    with tempfile.TemporaryDirectory() as tmp:
        data_dir = os.path.join(tmp, "data")
        os.makedirs(data_dir)
        orig_roster = _common.ROSTER_PATH
        _common.ROSTER_PATH = os.path.join(data_dir, "roster.json")
        try:
            result = monthly_updater.update_all()
            assert result["success"] == 0
            assert result["failed"] == 0
            assert result["total"] == 0
            assert "名单为空" in result["message"]

            rc = monthly_updater.main(["update_all"])
            assert rc == 0
        finally:
            _common.ROSTER_PATH = orig_roster


def test_update_single_manager_failure_keeps_archived_data_freshness():
    import monthly_updater
    import _common

    with _DirIsolation():
        _common.write_json(_common.ROSTER_PATH, {
            "meta": {"count": 1, "max": 100},
            "managers": [{"id": "m1", "name": "测试经理", "last_refresh": "2020-01-01 00:00", "status": "active"}],
        })
        _common.save_manager("m1", {"id": "m1", "name": "测试经理", "top_holdings": [{"code": "600000"}]})
        with patch.object(monthly_updater.manager_search, "search_managers", return_value=[]), \
             patch.object(monthly_updater.fetch_holdings, "update_manager_holdings", return_value={"error": "offline"}), \
             patch.object(monthly_updater.fetch_reports, "update_manager_reports", return_value={}), \
             patch.object(monthly_updater.fetch_performance, "update_manager_performance", return_value={}), \
             patch.object(monthly_updater.distill_manager, "distill_manager") as distill, \
             patch.object(monthly_updater, "_post_update_hooks") as hooks:
            result = monthly_updater.update_single_manager("m1", "rules")

        assert result["success"] is False
        assert result["errors"] == {"holdings": "offline"}
        distill.assert_not_called()
        hooks.assert_not_called()
        entry = _common.read_json(_common.ROSTER_PATH)["managers"][0]
        assert entry["last_refresh"] == "2020-01-01 00:00"
        assert entry["status"] == "stale"
        assert _common.load_manager("m1")["top_holdings"] == [{"code": "600000"}]


def test_smart_update_fetch_failure_does_not_refresh_timestamp():
    import monthly_updater
    import _common

    with _DirIsolation():
        _common.write_json(_common.ROSTER_PATH, {
            "meta": {"count": 1, "max": 100},
            "managers": [{"id": "m1", "name": "测试经理", "last_refresh": "2020-01-01 00:00"}],
        })
        _common.save_manager("m1", {"id": "m1", "name": "测试经理", "scale": "10亿"})
        with patch.object(monthly_updater.fetch_holdings, "update_manager_holdings", return_value={"error": "offline"}), \
             patch.object(monthly_updater.fetch_performance, "update_manager_performance", return_value={}), \
             patch.object(monthly_updater.manager_search, "search_managers", return_value=[]), \
             patch.object(monthly_updater.distill_manager, "distill_manager") as distill:
            result = monthly_updater.smart_update(days_threshold=7)

        assert result["failed"] == 1
        assert result["skipped"] == 0
        assert result["changed"] == 0
        distill.assert_not_called()
        entry = _common.read_json(_common.ROSTER_PATH)["managers"][0]
        assert entry["last_refresh"] == "2020-01-01 00:00"


def test_smart_update_unchanged_data_refreshes_timestamp():
    import monthly_updater
    import _common

    with _DirIsolation():
        _common.write_json(_common.ROSTER_PATH, {
            "meta": {"count": 1, "max": 100},
            "managers": [{"id": "m1", "name": "测试经理", "last_refresh": "2020-01-01 00:00"}],
        })
        _common.save_manager("m1", {"id": "m1", "name": "测试经理", "scale": "10亿"})
        with patch.object(monthly_updater.fetch_holdings, "update_manager_holdings", return_value={}), \
             patch.object(monthly_updater.fetch_performance, "update_manager_performance", return_value={}), \
             patch.object(monthly_updater.manager_search, "search_managers", return_value=[{"id": "m1", "scale": "10亿"}]):
            result = monthly_updater.smart_update(days_threshold=7)

        assert result["skipped"] == 1
        assert result["failed"] == 0
        entry = _common.read_json(_common.ROSTER_PATH)["managers"][0]
        assert entry["last_refresh"] != "2020-01-01 00:00"


def test_fetch_updates_preserve_archive_when_source_returns_no_data():
    import _common
    import fetch_holdings
    import fetch_performance
    import fetch_reports

    with _DirIsolation():
        original = {
            "id": "m1",
            "name": "测试经理",
            "top_holdings": [{"code": "600000"}],
            "holdings_report_date": "2026-09-30",
            "performance": {"summary": {"avg_returns": {"近1年": 5}}},
            "strategy_texts": ["原策略"],
            "latest_reports": [{"title": "原季报"}],
        }
        _common.save_manager("m1", original)
        with patch.object(fetch_holdings, "fetch_manager_holdings", return_value={"top_holdings": [], "report_date": ""}):
            holdings_result = fetch_holdings.update_manager_holdings("m1")
        with patch.object(fetch_performance, "fetch_manager_performance", return_value={"funds": [], "summary": {}}):
            performance_result = fetch_performance.update_manager_performance("m1")
        with patch.object(fetch_reports, "fetch_manager_reports", return_value={"strategies": [], "latest_reports": []}):
            reports_result = fetch_reports.update_manager_reports("m1")

        assert holdings_result["error"]
        assert performance_result["error"]
        assert reports_result["error"]
        assert _common.load_manager("m1") == original


def test_resolve_manager_id_rejects_unrelated_first_result():
    import famous_manager_importer

    completed = MagicMock(returncode=0, stdout=json.dumps({
        "results": [{"id": "999999", "name": "其他经理", "company": "其他公司"}]
    }, ensure_ascii=False))
    with patch.object(famous_manager_importer.subprocess, "run", return_value=completed):
        manager_id, source = famous_manager_importer.resolve_manager_id("张坤", "易方达基金")
    assert manager_id == ""
    assert source == "unresolved"


def test_resolve_manager_id_accepts_exact_name_and_company():
    import famous_manager_importer

    completed = MagicMock(returncode=0, stdout=json.dumps({
        "results": [{"id": "90000001", "name": "张坤", "company": "易方达基金管理有限公司"}]
    }, ensure_ascii=False))
    with patch.object(famous_manager_importer.subprocess, "run", return_value=completed) as run_mock:
        manager_id, source = famous_manager_importer.resolve_manager_id("张坤", "易方达基金")
    assert manager_id == "90000001"
    assert source == "search+company"
    assert "--json" in run_mock.call_args.args[0]


def test_manager_search_cli_json_output(capsys):
    import manager_search

    candidate = {"id": "90000001", "name": "张坤", "company": "易方达基金"}
    with patch.object(manager_search, "find_and_confirm", return_value=candidate):
        code = manager_search.main(["张坤", "name", "--json"])
    assert code == 0
    assert json.loads(capsys.readouterr().out) == {"results": [candidate]}


try:
    subprocess.run([sys.executable, "-c", "pass"], capture_output=True, timeout=15)
    _SUBPROCESS_OK = True
except PermissionError:
    _SUBPROCESS_OK = False

_SKIP_REASON = "环境禁止启动子进程（安全沙箱）；进程内等效测试已覆盖同等逻辑"


def test_manager_search_json_entrypoint():
    """--json 入口进程内验证：stdout 必须是 {"results": [...]}。"""
    import contextlib
    import io
    import manager_search
    with _DirIsolation():
        import _common
        index = json.loads((SKILL_DIR / "data" / "manager_index.json").read_text(encoding="utf-8"))
        index["meta"]["last_update"] = _today()
        _common.write_json(manager_search._index_path(), index)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = manager_search.main(["张坤", "name", "--json"])
    assert code == 0
    payload = json.loads(out.getvalue())
    assert payload["results"][0]["name"] == "张坤"


@pytest.mark.skipif(not _SUBPROCESS_OK, reason=_SKIP_REASON)
def test_manager_search_subprocess_json_entrypoint(tmp_path):
    """子进程 --json 冒烟：验证可执行入口（沙箱内跳过）。"""
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    index = json.loads((SKILL_DIR / "data" / "manager_index.json").read_text(encoding="utf-8"))
    index["meta"]["last_update"] = _today()
    (data_dir / "manager_index.json").write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")
    env = dict(os.environ)
    env["MY_FUND_MANAGER_DATA_DIR"] = str(data_dir)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    result = subprocess.run(
        [sys.executable, "-B", str(SCRIPTS_DIR / "manager_search.py"), "张坤", "name", "--json"],
        capture_output=True, text=True, encoding="utf-8", timeout=30, env=env,
    )
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["results"][0]["name"] == "张坤"


def test_empty_holdings_with_report_date_do_not_overwrite_archive():
    import _common
    import fetch_holdings

    with _DirIsolation():
        original = {"id": "m1", "top_holdings": [{"code": "600000"}], "holdings_report_date": "2026-06-30"}
        _common.save_manager("m1", original)
        with patch.object(fetch_holdings, "fetch_manager_holdings", return_value={"top_holdings": [], "report_date": "2026-09-30"}):
            result = fetch_holdings.update_manager_holdings("m1")
        assert result["error"]
        assert _common.load_manager("m1") == original


def test_empty_report_records_do_not_overwrite_archive():
    import _common
    import fetch_reports

    with _DirIsolation():
        original = {"id": "m1", "strategy_texts": ["原策略"], "latest_reports": [{"title": "原季报"}]}
        _common.save_manager("m1", original)
        empty_strategy = {"strategies": [{"fund_code": "000001", "fund_name": "空记录"}], "latest_reports": []}
        with patch.object(fetch_reports, "fetch_manager_reports", return_value=empty_strategy):
            result = fetch_reports.update_manager_reports("m1")
        assert result["error"]
        assert _common.load_manager("m1") == original


def test_empty_performance_records_do_not_overwrite_archive():
    import _common
    import fetch_performance

    with _DirIsolation():
        original = {"id": "m1", "performance": {"summary": {"avg_returns": {"近1年": 5}}}}
        _common.save_manager("m1", original)
        empty_performance = {"funds": [{"fund_code": "000001", "fund_name": "空记录", "returns": {}}], "summary": {}}
        with patch.object(fetch_performance, "fetch_manager_performance", return_value=empty_performance):
            result = fetch_performance.update_manager_performance("m1")
        assert result["error"]
        assert _common.load_manager("m1") == original


def test_update_single_manager_rolls_back_partial_fetch_writes():
    import monthly_updater
    import _common

    with _DirIsolation():
        _common.write_json(_common.ROSTER_PATH, {
            "meta": {"count": 1, "max": 100},
            "managers": [{"id": "m1", "name": "测试经理", "last_refresh": "2020-01-01 00:00"}],
        })
        original = {"id": "m1", "name": "测试经理", "top_holdings": [{"code": "600000"}]}
        _common.save_manager("m1", original)

        def partial_holdings(manager_id):
            mgr = _common.load_manager(manager_id)
            mgr["top_holdings"] = [{"code": "000001"}]
            _common.save_manager(manager_id, mgr)
            return {}

        with patch.object(monthly_updater.manager_search, "search_managers", return_value=[]), \
             patch.object(monthly_updater.fetch_holdings, "update_manager_holdings", side_effect=partial_holdings), \
             patch.object(monthly_updater.fetch_reports, "update_manager_reports", return_value={"error": "offline"}), \
             patch.object(monthly_updater.fetch_performance, "update_manager_performance", return_value={}), \
             patch.object(monthly_updater.distill_manager, "distill_manager") as distill:
            result = monthly_updater.update_single_manager("m1", "rules")

        assert result["success"] is False
        distill.assert_not_called()
        assert _common.load_manager("m1") == original


def test_smart_update_rolls_back_partial_fetch_and_retries_stale():
    import monthly_updater
    import _common

    with _DirIsolation():
        _common.write_json(_common.ROSTER_PATH, {
            "meta": {"count": 1, "max": 100},
            "managers": [{"id": "m1", "name": "测试经理", "status": "stale", "last_refresh": datetime.now().strftime("%Y-%m-%d %H:%M")}],
        })
        original = {"id": "m1", "name": "测试经理", "top_holdings": [{"code": "600000"}], "scale": "10亿"}
        _common.save_manager("m1", original)

        def partial_holdings(manager_id):
            mgr = _common.load_manager(manager_id)
            mgr["top_holdings"] = [{"code": "000001"}]
            _common.save_manager(manager_id, mgr)
            return {}

        with patch.object(monthly_updater.fetch_holdings, "update_manager_holdings", side_effect=partial_holdings), \
             patch.object(monthly_updater.fetch_performance, "update_manager_performance", return_value={"error": "offline"}), \
             patch.object(monthly_updater.manager_search, "search_managers", return_value=[]):
            result = monthly_updater.smart_update(days_threshold=7)

        assert result["failed"] == 1
        assert result["skipped"] == 0
        assert _common.load_manager("m1") == original


def test_smart_update_full_failure_rolls_back_light_fetch():
    import monthly_updater
    import _common

    with _DirIsolation():
        _common.write_json(_common.ROSTER_PATH, {
            "meta": {"count": 1, "max": 100},
            "managers": [{"id": "m1", "name": "测试经理", "last_refresh": "2020-01-01 00:00"}],
        })
        original = {"id": "m1", "name": "测试经理", "top_holdings": [{"code": "600000"}], "scale": "10亿"}
        _common.save_manager("m1", original)

        def changed_holdings(manager_id):
            mgr = _common.load_manager(manager_id)
            mgr["top_holdings"] = [{"code": "000001"}]
            _common.save_manager(manager_id, mgr)
            return {}

        with patch.object(monthly_updater.fetch_holdings, "update_manager_holdings", side_effect=changed_holdings), \
             patch.object(monthly_updater.fetch_performance, "update_manager_performance", return_value={}), \
             patch.object(monthly_updater.manager_search, "search_managers", return_value=[{"id": "m1", "scale": "10亿"}]), \
             patch.object(monthly_updater.fetch_reports, "update_manager_reports", return_value={"error": "offline"}), \
             patch.object(monthly_updater.distill_manager, "distill_manager") as distill:
            result = monthly_updater.smart_update(days_threshold=7)

        assert result["failed"] == 1
        assert result["changed"] == 0
        distill.assert_not_called()
        assert _common.load_manager("m1") == original


def test_restore_rejects_windows_case_duplicate_members():
    import zipfile
    import data_backup
    import _common

    with _DirIsolation() as tmp:
        backup = os.path.join(tmp, "case-duplicate.zip")
        with zipfile.ZipFile(backup, "w") as zf:
            zf.writestr("data/Foo.txt", "first")
            zf.writestr("data/foo.txt", "second")
        with patch.object(data_backup.os.path, "normcase", side_effect=lambda value: value.lower()):
            result = data_backup.restore_all(backup, overwrite=True)
        assert result["success"] is False
        assert result["rejected_files"] == 1
        assert not Path(_common.DATA_DIR, "Foo.txt").exists()
        assert not Path(_common.DATA_DIR, "foo.txt").exists()


def test_partial_fund_failures_preserve_complete_archives():
    import _common
    import fetch_holdings
    import fetch_performance
    import fetch_reports

    with _DirIsolation():
        original = {
            "id": "m1",
            "products": [{"code": "000001"}, {"code": "000002"}],
            "top_holdings": [{"code": "600000", "name": "原持仓"}],
            "performance": {"summary": {"avg_returns": {"近1年": 5}}, "funds": [{"fund_code": "000001"}]},
            "strategy_texts": ["原策略"],
            "latest_reports": [{"title": "原季报"}],
        }
        _common.save_manager("m1", original)

        def partial_holdings(code, _type):
            if code == "000002":
                raise RuntimeError("offline")
            return {"fund_code": code, "holdings": [{"code": "000001", "name": "平安银行", "ratio": "5%"}], "report_date": "2026-09-30"}

        with patch.object(fetch_holdings, "fetch_fund_holdings", side_effect=partial_holdings):
            holdings_result = fetch_holdings.update_manager_holdings("m1")
        assert holdings_result["error"] and "000002" in holdings_result["failed_fund_codes"]
        assert _common.load_manager("m1") == original

        def partial_performance(code):
            if code == "000002":
                return {"error": "offline"}
            return {"fund_code": code, "fund_name": "基金甲", "returns": {"近1年": 6}, "latest_nav": 1}

        with patch.object(fetch_performance, "fetch_fund_performance", side_effect=partial_performance):
            performance_result = fetch_performance.update_manager_performance("m1")
        assert performance_result["error"] and "000002" in performance_result["failed_fund_codes"]
        assert _common.load_manager("m1") == original

        def partial_strategy(code):
            if code == "000002":
                return {"error": "offline"}
            return {"fund_code": code, "fund_name": "基金甲", "invest_strategy": "新策略"}

        with patch.object(fetch_reports, "fetch_fund_strategy", side_effect=partial_strategy), \
             patch.object(fetch_reports, "fetch_latest_quarterly_report", side_effect=lambda code: {"fund_code": code, "title": "新季报"}):
            reports_result = fetch_reports.update_manager_reports("m1")
        assert reports_result["error"] and "000002" in reports_result["failed_fund_codes"]
        assert _common.load_manager("m1") == original


def test_update_single_manager_success_marks_distilled():
    import monthly_updater
    import _common

    with _DirIsolation():
        _common.write_json(_common.ROSTER_PATH, {
            "meta": {"count": 1, "max": 100},
            "managers": [{"id": "m1", "name": "测试经理", "last_refresh": "2020-01-01 00:00", "status": "stale"}],
        })
        _common.save_manager("m1", {"id": "m1", "name": "测试经理"})
        with patch.object(monthly_updater.manager_search, "search_managers", return_value=[]), \
             patch.object(monthly_updater.fetch_holdings, "update_manager_holdings", return_value={}), \
             patch.object(monthly_updater.fetch_reports, "update_manager_reports", return_value={}), \
             patch.object(monthly_updater.fetch_performance, "update_manager_performance", return_value={}), \
             patch.object(monthly_updater.distill_manager, "distill_manager", return_value={"success": True, "message": "ok"}), \
             patch.object(monthly_updater, "_post_update_hooks"):
            result = monthly_updater.update_single_manager("m1", "rules")
        assert result["success"] is True
        entry = _common.read_json(_common.ROSTER_PATH)["managers"][0]
        assert entry["status"] == "distilled"
        assert entry["last_refresh"] != "2020-01-01 00:00"


def test_smart_update_stale_retry_clears_stale_without_data_change():
    import monthly_updater
    import _common

    with _DirIsolation():
        _common.write_json(_common.ROSTER_PATH, {
            "meta": {"count": 1, "max": 100},
            "managers": [{"id": "m1", "name": "测试经理", "status": "stale", "last_refresh": "2020-01-01 00:00"}],
        })
        _common.save_manager("m1", {"id": "m1", "name": "测试经理", "top_holdings": [{"code": "600000"}], "scale": "10亿"})
        with patch.object(monthly_updater.fetch_holdings, "update_manager_holdings", return_value={}), \
             patch.object(monthly_updater.fetch_performance, "update_manager_performance", return_value={}), \
             patch.object(monthly_updater.manager_search, "search_managers", return_value=[{"id": "m1", "scale": "10亿"}]), \
             patch.object(monthly_updater.fetch_reports, "update_manager_reports", return_value={}), \
             patch.object(monthly_updater.distill_manager, "distill_manager", return_value={"success": True}) as distill:
            result = monthly_updater.smart_update(days_threshold=7)
        assert result["changed"] == 1 and result["failed"] == 0
        distill.assert_called_once()
        entry = _common.read_json(_common.ROSTER_PATH)["managers"][0]
        assert entry["status"] == "distilled"
        assert entry["last_refresh"] != "2020-01-01 00:00"


def test_private_search_type_includes_amac_results():
    import manager_search

    candidate = {"id": "amac_1", "name": "私募甲", "company": "私募甲公司", "match_score": 100}
    with patch.object(manager_search, "search_managers", return_value=[]), \
         patch.object(manager_search, "search_private_managers", return_value=[candidate]) as private_search:
        results = manager_search.search_all_managers("私募甲", search_type="private")
    private_search.assert_called_once_with("私募甲")
    assert results == [candidate]


def test_monthly_updater_cli_exit_status_reflects_update_result():
    import monthly_updater

    with patch.object(monthly_updater, "update_single_manager", return_value={"success": False, "error": "offline"}):
        assert monthly_updater.main(["update_one", "m1", "rules"]) == 1
    with patch.object(monthly_updater, "update_single_manager", return_value={"success": True}):
        assert monthly_updater.main(["update_one", "m1", "rules"]) == 0
    with patch.object(monthly_updater, "smart_update", return_value={"changed": 0, "skipped": 0, "failed": 1}):
        assert monthly_updater.main(["smart_update"]) == 1


def test_restore_rejects_windows_trailing_dot_alias():
    import zipfile
    import data_backup
    import _common

    with _DirIsolation() as tmp:
        backup = os.path.join(tmp, "trailing-dot.zip")
        with zipfile.ZipFile(backup, "w") as zf:
            zf.writestr("data/Foo.txt", "first")
            zf.writestr("data/Foo.txt.", "alias")
        with patch.object(data_backup.os, "name", "nt"):
            result = data_backup.restore_all(backup, overwrite=True)
        assert result["success"] is False
        assert result["rejected_files"] == 1
        assert not Path(_common.DATA_DIR, "Foo.txt").exists()


def test_skill_builder_rejects_non_semver_version(tmp_path):
    import importlib.util
    import pytest

    builder_candidates = [SKILL_DIR.parents[1] / "build_skill_package.py", SKILL_DIR / "build_skill_package.py"]
    builder_path = next((path for path in builder_candidates if path.is_file()), None)
    if builder_path is None:
        pytest.skip("纯技能构建器不进入专家包")
    spec = importlib.util.spec_from_file_location("mfm_skill_builder", builder_path)
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)

    staging = tmp_path / "my-fund-manager"
    staging.mkdir()
    for version in ("../escape", "01.2.3", "1.02.3", "1.2.03"):
        (staging / "SKILL.md").write_text(
            "---\n"
            "name: my-fund-manager\n"
            "display_name: 基金经理\n"
            "display_name_en: Fund Manager\n"
            "description: test\n"
            "description_zh: 测试\n"
            "description_en: test\n"
            f"version: {version}\n"
            "author: test\n"
            "---\n"
            "# test\n",
            encoding="utf-8",
        )
        with pytest.raises(AssertionError, match="语义化版本"):
            builder.validate(str(staging))


# ============================================================
# fetch_performance — 业绩汇总
# ============================================================

def test_extract_js_var_quoted_string():
    """_extract_js_var 应能从 var name = "value"; 形式提取字符串值"""
    import fetch_performance
    text = 'var fS_name = "易方达蓝筹精选"; var fS_code = "005827";'
    val = fetch_performance._extract_js_var(text, "fS_name", as_float=False)
    assert val == "易方达蓝筹精选"


def test_extract_js_var_numeric():
    """_extract_js_var 应能将数字字符串解析为 float"""
    import fetch_performance
    text = 'var syl_1y = "12.34";'
    val = fetch_performance._extract_js_var(text, "syl_1y", as_float=True)
    assert val == 12.34
    assert isinstance(val, float)


def test_extract_js_var_missing():
    """未找到变量应返回 None"""
    import fetch_performance
    text = 'var other_var = "1.23";'
    val = fetch_performance._extract_js_var(text, "missing_var", as_float=True)
    assert val is None


def test_summarize_performance_basic():
    """_summarize_performance 应正确计算平均收益率"""
    import fetch_performance

    funds = [
        {"fund_code": "A", "fund_name": "基金A",
         "returns": {"近1月": 1.0, "近3月": 3.0, "近1年": 10.0, "今年以来": 5.0}},
        {"fund_code": "B", "fund_name": "基金B",
         "returns": {"近1月": 2.0, "近3月": 4.0, "近1年": 20.0, "今年以来": 7.0}},
    ]
    summary = fetch_performance._summarize_performance(funds)
    assert summary["fund_count"] == 2
    assert summary["avg_returns"]["近1月"] == 1.5
    assert summary["avg_returns"]["近3月"] == 3.5
    assert summary["avg_returns"]["近1年"] == 15.0
    # best_fund / worst_fund 字段是嵌套 dict
    assert summary["best_fund"]["code"] == "B"
    assert summary["worst_fund"]["code"] == "A"


def test_summarize_performance_empty():
    """无基金数据应返回空 dict 不崩溃"""
    import fetch_performance
    assert fetch_performance._summarize_performance([]) == {}


def test_summarize_performance_skips_invalid_returns():
    """无效收益率（字符串无法转 float）应被跳过，不污染均值"""
    import fetch_performance
    funds = [
        {"fund_code": "A", "fund_name": "A", "returns": {"近1年": "N/A"}},
        {"fund_code": "B", "fund_name": "B", "returns": {"近1年": 20.0}},
    ]
    summary = fetch_performance._summarize_performance(funds)
    assert summary["avg_returns"]["近1年"] == 20.0  # 只取 B


# ============================================================
# fetch_reports — 章节提取
# ============================================================

def test_extract_section_th_td_pattern():
    """_extract_section 应匹配 th/td 表格形式"""
    import fetch_reports

    html = """
    <table>
    <tr><th>投资目标</th><td>本基金主要投资于具有长期增长潜力的公司。</td></tr>
    <tr><th>投资范围</th><td>沪深300成分股为主。</td></tr>
    </table>
    """
    text = fetch_reports._extract_section(html, "投资目标")
    assert "长期增长" in text

    text2 = fetch_reports._extract_section(html, "投资范围")
    assert "沪深300" in text2


def test_extract_section_label_pattern():
    """_extract_section 应匹配 label 格式"""
    import fetch_reports
    html = '<label class="left">投资理念</label><p>价值投资，长期持有。</p>'
    text = fetch_reports._extract_section(html, "投资理念")
    assert "价值投资" in text


def test_extract_section_missing():
    """不存在的章节应返回空字符串"""
    import fetch_reports
    html = "<html><body>无内容</body></html>"
    assert fetch_reports._extract_section(html, "不存在的章节") == ""


def test_extract_section_handles_empty_result():
    """匹配但太短的内容应返回空字符串"""
    import fetch_reports
    html = '<th>投资目标</th><td>无</td>'  # 只有 1 个字
    text = fetch_reports._extract_section(html, "投资目标")
    assert text == ""


# ============================================================
# export_table — 数据收集与基础导出
# ============================================================

def test_gather_all_data_empty_roster():
    """无名单时 _gather_all_data 应返回空列表"""
    import export_table
    # export_table 动态读取 _common.ROSTER_PATH，patch _common 即可改道
    with _DirIsolation():
        import _common
        _common.write_json(_common.ROSTER_PATH, {"meta": {"count": 0}, "managers": []})
        result = export_table._gather_all_data()
        assert result == [], f"Expected empty list, got {result}"


def test_gather_all_data_with_managers():
    """有经理时应聚合名单元数据 + 档案详情"""
    import export_table
    with _DirIsolation() as tmp:
        import _common
        # 创建一份 roster.json 到临时目录
        temp_roster = os.path.join(tmp, "_test_roster.json")
        _common.write_json(temp_roster, {
            "meta": {"version": 1, "count": 2, "last_update": _today(), "max": 100},
            "managers": [
                {"id": "m1", "name": "甲", "company": "公司A",
                 "manager_type": "公募", "status": "distilled",
                 "add_date": "2026-01-01", "last_refresh": "2026-07-29",
                 "tenure_return": "20%"},
                {"id": "m2", "name": "乙", "company": "公司B",
                 "manager_type": "私募", "status": "active",
                 "add_date": "2026-02-01", "last_refresh": "",
                 "tenure_return": ""},
            ],
        })
        _common.save_manager("m1", {
            "bio": "我是甲，专注消费。",
            "specialty": "消费",
            "style_tags": ["价值", "集中"],
            "industry_preference": ["消费"],
            "top_holdings": [{"code": "000001", "name": "茅台", "total_ratio": 9.5}],
            "holdings_report_date": "2026-06-30",
            "performance": {},
        })
        _common.save_manager("m2", {})

        with patch("_common.ROSTER_PATH", temp_roster):
            result = export_table._gather_all_data()
            assert len(result) == 2
            m1 = next(r for r in result if r["id"] == "m1")
            assert m1["bio"] == "我是甲，专注消费。"
            assert m1["style_tags"] == "价值, 集中"
            assert m1["tenure_return"] == "20%"
            m2 = next(r for r in result if r["id"] == "m2")
            assert m2["bio"] == ""


def test_export_roster_csv_creates_valid_file():
    """export_roster_csv 应能在临时目录生成有效 CSV（中文不丢）"""
    import export_table
    with _DirIsolation() as tmp:
        import _common
        temp_roster = os.path.join(tmp, "_test_roster_export.json")
        _common.write_json(temp_roster, {
            "meta": {"count": 1},
            "managers": [{
                "id": "1", "name": "测试经理", "company": "测试基金",
                "status": "distilled", "add_date": "2026-01-01",
                "last_refresh": "2026-07-29", "tenure_return": "20%",
            }],
        })

        with patch("_common.ROSTER_PATH", temp_roster), \
             patch("_common.EXPORTS_DIR", os.path.join(tmp, "exports")):
            os.makedirs(os.path.join(tmp, "exports"), exist_ok=True)
            out = export_table.export_roster_csv()
            assert os.path.exists(out)
            with open(out, encoding="utf-8-sig") as f:
                content = f.read()
            assert "测试经理" in content, f"Missing 测试经理 in: {content[:200]}"
            assert "测试基金" in content


def test_export_all_honors_custom_output_directory():
    """export_all 必须把 CSV 写到调用方指定的目录，而非默认 EXPORTS_DIR。"""
    import export_table
    with _DirIsolation() as tmp:
        import _common
        temp_roster = os.path.join(tmp, "_test_roster_custom.json")
        _common.write_json(temp_roster, {
            "meta": {"count": 0}, "managers": [],
        })
        custom_dir = os.path.join(tmp, "custom", "nested")
        with patch("_common.ROSTER_PATH", temp_roster), \
             patch("_common.EXPORTS_DIR", os.path.join(tmp, "exports")):
            result = export_table.export_all(format="csv", output_path=custom_dir)
            assert result["format"] == "csv"
            assert len(result["files"]) == 3
            for path in result["files"]:
                assert os.path.dirname(path) == custom_dir
                assert os.path.exists(path)


# ============================================================
# monthly_updater — 增量检测核心 + 版本管理
# ============================================================

def test_record_update_status_writes_runtime_file_without_mutating_skill():
    """运行期更新只写 runtime_status.json，不改动 SKILL.md 或版本链。"""
    import monthly_updater
    import _common

    skill_md = Path(monthly_updater.__file__).resolve().parent.parent / "SKILL.md"
    before = skill_md.read_bytes()
    with tempfile.TemporaryDirectory() as tmp:
        original = {
            "DATA_DIR": _common.DATA_DIR,
            "MANAGERS_DIR": _common.MANAGERS_DIR,
            "PROGRESS_DIR": _common.PROGRESS_DIR,
            "EXPORTS_DIR": _common.EXPORTS_DIR,
            "ROSTER_PATH": _common.ROSTER_PATH,
        }
        data_dir = os.path.join(tmp, "runtime")
        _common.DATA_DIR = data_dir
        _common.MANAGERS_DIR = os.path.join(data_dir, "managers")
        _common.PROGRESS_DIR = os.path.join(data_dir, "progress")
        _common.EXPORTS_DIR = os.path.join(data_dir, "exports")
        _common.ROSTER_PATH = os.path.join(data_dir, "roster.json")
        try:
            status = monthly_updater.record_update_status({"total": 1, "success": 1, "failed": 0})
            assert status["skill_version"] == _common.get_skill_version()
            assert status["last_update"]["success"] == 1
            assert Path(data_dir, "runtime_status.json").is_file()
            assert skill_md.read_bytes() == before
        finally:
            for key, value in original.items():
                setattr(_common, key, value)


def test_record_update_status_creates_runtime_parent_directory():
    """自定义运行目录不存在时，状态记录应自动创建父目录。"""
    import monthly_updater
    import _common

    with tempfile.TemporaryDirectory() as tmp:
        original_data = _common.DATA_DIR
        original_roster = _common.ROSTER_PATH
        data_dir = os.path.join(tmp, "nested", "runtime")
        _common.DATA_DIR = data_dir
        _common.ROSTER_PATH = os.path.join(data_dir, "roster.json")
        try:
            monthly_updater.record_update_status({"total": 0})
            assert Path(data_dir, "runtime_status.json").is_file()
        finally:
            _common.DATA_DIR = original_data
            _common.ROSTER_PATH = original_roster




def test_write_change_log_creates_file():
    """_write_change_log 应在按日文件中追加 runs 数组，并跟随运行数据目录。"""
    import monthly_updater
    import _common

    with tempfile.TemporaryDirectory() as tmp:
        original_data = _common.DATA_DIR
        _common.DATA_DIR = tmp
        try:
            change_log = {"run_time": "2026-07-29 12:00", "engine": "auto", "managers": []}
            monthly_updater._write_change_log(change_log)
            today = __import__('datetime').datetime.now().strftime("%Y-%m-%d")
            path = Path(tmp, "change_log", f"{today}.json")
            assert path.exists()
            data = json.loads(path.read_text(encoding="utf-8"))
            assert len(data["runs"]) == 1
            monthly_updater._write_change_log(change_log)
            data = json.loads(path.read_text(encoding="utf-8"))
            assert len(data["runs"]) == 2
        finally:
            _common.DATA_DIR = original_data


# ============================================================
# data_backup version field — 不再是 _common.__name__
# ============================================================

def test_backup_manifest_has_real_version():
    """备份 manifest 的 skill_version 字段应是真实版本号，不再是 _common.__name__"""
    import zipfile, json
    from data_backup import backup_all

    with _DirIsolation() as tmp:
        backup_path = backup_all(os.path.join(tmp, "backups"))
        with zipfile.ZipFile(backup_path, "r") as zf:
            with zf.open("MANIFEST.json") as f:
                manifest = json.load(f)
        import _common
        assert manifest["skill_version"] == _common.get_skill_version(), (
            f"备份版本应与包版本一致：{manifest['skill_version']}"
        )
        assert re.search(r"\d+\.\d+\.\d+", manifest["skill_version"]), (
            f"version 字段格式异常: {manifest['skill_version']}"
        )


def test_missing_requests_never_installs_packages():
    """requests 缺失时只回退 urllib，不得启动 pip 子进程。"""
    import _common

    original = _common._requests
    _common._requests = None
    try:
        with patch.dict(sys.modules, {"requests": None}), \
             patch("subprocess.check_call") as install:
            assert _common._get_requests() is None
            install.assert_not_called()
    finally:
        _common._requests = original


def test_missing_openpyxl_never_installs_packages():
    """openpyxl 缺失时只回退 CSV，不得启动 pip 子进程。"""
    import export_table

    with patch.dict(sys.modules, {"openpyxl": None}), \
         patch("subprocess.check_call") as install:
        assert export_table._ensure_openpyxl() is None
        install.assert_not_called()


def test_seed_importer_uses_isolated_runtime_paths():
    """种子导入的名单与档案必须写入 MY_FUND_MANAGER_DATA_DIR。"""
    import famous_manager_importer as importer
    import _common

    seed = {
        "managers": [{
            "name": "测试经理", "company": "测试基金", "manager_type": "公募",
            "category": "公募明星", "investment_style": "价值投资",
            "signature_holdings": ["贵州茅台"], "rhetoric": {"phrases": ["长期主义"]},
        }]
    }
    with tempfile.TemporaryDirectory() as tmp:
        original = {
            "DATA_DIR": _common.DATA_DIR,
            "MANAGERS_DIR": _common.MANAGERS_DIR,
            "PROGRESS_DIR": _common.PROGRESS_DIR,
            "EXPORTS_DIR": _common.EXPORTS_DIR,
            "ROSTER_PATH": _common.ROSTER_PATH,
        }
        data_dir = os.path.join(tmp, "runtime")
        _common.DATA_DIR = data_dir
        _common.MANAGERS_DIR = os.path.join(data_dir, "managers")
        _common.PROGRESS_DIR = os.path.join(data_dir, "progress")
        _common.EXPORTS_DIR = os.path.join(data_dir, "exports")
        _common.ROSTER_PATH = os.path.join(data_dir, "roster.json")
        try:
            assert importer.load_roster()["meta"]["max"] == 100
            importer.do_import_one(seed, "测试经理", explicit_id="90000001", quiet=True)
            assert Path(_common.ROSTER_PATH).is_file()
            assert Path(_common.MANAGERS_DIR, "90000001.json").is_file()
            roster = json.loads(Path(_common.ROSTER_PATH).read_text(encoding="utf-8"))
            assert roster["meta"]["count"] == 1
            assert roster["meta"]["max"] == 100
        finally:
            for key, value in original.items():
                setattr(_common, key, value)


def test_restore_rejects_zip_path_traversal():
    """恢复备份时必须拒绝越出运行数据目录的 ZIP 成员。"""
    import zipfile
    from data_backup import restore_all
    import _common

    with tempfile.TemporaryDirectory() as tmp:
        original = _common.DATA_DIR
        data_dir = os.path.join(tmp, "runtime")
        _common.DATA_DIR = data_dir
        backup = os.path.join(tmp, "evil.zip")
        try:
            with zipfile.ZipFile(backup, "w") as zf:
                zf.writestr("data/../../escape.txt", "bad")
            result = restore_all(backup, overwrite=True)
            assert result["success"] is False
            assert result["rejected_files"] == 1
            assert not Path(tmp, "escape.txt").exists()
        finally:
            _common.DATA_DIR = original


def test_restore_validates_all_members_before_writing():
    import zipfile
    from data_backup import restore_all
    import _common

    with _DirIsolation() as tmp:
        backup = os.path.join(tmp, "mixed.zip")
        with zipfile.ZipFile(backup, "w") as zf:
            zf.writestr("data/safe.txt", "safe")
            zf.writestr("data/../escape.txt", "bad")
        result = restore_all(backup, overwrite=True)
        assert result["success"] is False
        assert result["restored_files"] == 0
        assert not Path(_common.DATA_DIR, "safe.txt").exists()


def test_restore_rolls_back_partial_overwrite():
    import zipfile
    import data_backup
    import _common

    with _DirIsolation() as tmp:
        first = Path(_common.DATA_DIR, "first.txt")
        second = Path(_common.DATA_DIR, "second.txt")
        first.write_text("old-first", encoding="utf-8")
        second.write_text("old-second", encoding="utf-8")
        backup = os.path.join(tmp, "valid.zip")
        with zipfile.ZipFile(backup, "w") as zf:
            zf.writestr("data/first.txt", "new-first")
            zf.writestr("data/second.txt", "new-second")

        real_replace = os.replace
        failed_once = False

        def fail_second_commit(src, dst):
            nonlocal failed_once
            if not failed_once and Path(src).name == "second.txt" and Path(dst) == second:
                failed_once = True
                raise OSError("simulated commit failure")
            return real_replace(src, dst)

        with patch.object(data_backup.os, "replace", side_effect=fail_second_commit):
            result = data_backup.restore_all(backup, overwrite=True)

        assert result["success"] is False
        assert first.read_text(encoding="utf-8") == "old-first"
        assert second.read_text(encoding="utf-8") == "old-second"


def test_backup_includes_all_history_directories():
    import zipfile
    from data_backup import backup_all
    import _common

    with _DirIsolation() as tmp:
        history_dirs = ["qa_history", "viewpoints_history", "style_history", "track_records"]
        for dirname in history_dirs:
            path = Path(_common.DATA_DIR, dirname, "m1.jsonl")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("{}\n", encoding="utf-8")
        _common.write_json(os.path.join(_common.DATA_DIR, "runtime_status.json"), {"last_update": {"total": 1}})
        backup = backup_all(os.path.join(tmp, "backups"))
        with zipfile.ZipFile(backup, "r") as zf:
            names = set(zf.namelist())
        for dirname in history_dirs:
            assert f"data/{dirname}/m1.jsonl" in names
        assert "data/runtime_status.json" in names


def test_restore_rejects_invalid_zip(tmp_path):
    from data_backup import restore_all

    backup = tmp_path / "broken.zip"
    backup.write_text("not a zip", encoding="utf-8")
    result = restore_all(str(backup))
    assert result["success"] is False
    assert "无法读取" in result["reason"]


def test_data_backup_restore_missing_file_reports_error(tmp_path):
    """restore 缺失备份文件：进程内验证退出码与提示。"""
    import contextlib
    import io
    import data_backup
    out = io.StringIO()
    with patch.object(sys, "argv", ["data_backup.py", "restore", str(tmp_path / "missing.zip")]), \
         contextlib.redirect_stdout(out):
        code = data_backup.main()
    assert code == 1
    assert "备份文件不存在" in out.getvalue()


@pytest.mark.skipif(not _SUBPROCESS_OK, reason=_SKIP_REASON)
def test_data_backup_restore_subcommand(tmp_path):
    """子进程 restore 冒烟：验证可执行入口与退出码（沙箱内跳过）。"""
    script = SCRIPTS_DIR / "data_backup.py"
    result = subprocess.run(
        [sys.executable, "-B", str(script), "restore", str(tmp_path / "missing.zip")],
        capture_output=True, text=True, encoding="utf-8", timeout=20,
        env=os.environ.copy(),
    )
    assert result.returncode == 1
    assert "备份文件不存在" in result.stdout


# ============================================================
# 6.3.0 回归：历史路径安全、协议健壮性、CLI 契约与字段类型容错
# ============================================================

def test_history_jsonl_paths_reject_traversal():
    import qa_memory, viewpoint_tracker, turnover_tracker, style_drift
    for mod, directory in (
        (qa_memory, qa_memory._qa_dir()),
        (viewpoint_tracker, viewpoint_tracker._viewpoints_dir()),
        (turnover_tracker, turnover_tracker._track_dir()),
        (style_drift, style_drift._history_dir()),
    ):
        root = os.path.abspath(directory)
        for bad in ("../../escape", "a/b", "C:/Windows/Temp/evil", "..\\..\\evil"):
            assert os.path.commonpath([root, os.path.abspath(mod._path(bad))]) == root


def test_mcp_rejects_non_object_params():
    import mcp_server
    for method, params in (("initialize", ["x"]), ("tools/call", "abc")):
        resp = mcp_server.handle_request({"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
        assert resp["error"]["code"] == -32602


def test_mcp_serve_survives_bad_request():
    import io
    import mcp_server
    payload = (b'{"jsonrpc":"2.0","id":1,"method":"initialize","params":["x"]}\n'
               b'{"jsonrpc":"2.0","id":2,"method":"ping"}\n')
    out = io.BytesIO()

    class _IO:
        def __init__(self, buf):
            self.buffer = buf

    with patch.object(sys, "stdin", _IO(io.BytesIO(payload))), \
         patch.object(sys, "stdout", _IO(out)):
        mcp_server.serve()
    frames = [json.loads(line) for line in out.getvalue().decode("utf-8").splitlines()]
    assert len(frames) == 2
    assert frames[0]["error"]["code"] == -32602
    assert frames[1]["id"] == 2


def test_cleanup_cache_quiet_never_bypasses_execute():
    """--quiet 只静默输出；真删除必须显式 --execute。"""
    import inspect
    import cleanup_cache
    src = inspect.getsource(cleanup_cache)
    cli = src.rsplit("# CLI 入口", 1)[-1]
    assert "cleanup_cache(dry_run=not args.execute)" in cli
    assert "dry_run=False" not in cli


def test_manager_index_cache_without_count_is_usable():
    import manager_search
    cached = {"meta": {"last_update": _today()}, "managers": [{"id": "1", "name": "甲"}]}
    with patch.object(manager_search, "read_json", return_value=cached):
        assert manager_search.build_manager_index() == cached["managers"]


def test_import_one_explicit_id_overrides_seed_id():
    import famous_manager_importer as imp
    seed = {"managers": [{"name": "测试", "company": "甲公司", "id": "30040544"}]}
    with _DirIsolation():
        import _common
        imp.do_import_one(seed, "测试", explicit_id="90000001", quiet=True)
        roster = _common.read_json(_common.ROSTER_PATH, default={})
        assert roster["managers"][0]["id"] == "90000001"


def test_import_one_missing_id_value_is_friendly():
    import famous_manager_importer as imp
    with patch.object(sys, "argv", ["famous_manager_importer.py", "import_one", "张坤", "--id"]), \
         patch.object(imp, "load_seed", return_value={"managers": []}):
        assert imp.main() is None  # 打印用法后返回，不抛 IndexError


def test_unresolved_chinese_names_get_unique_pending_ids():
    import famous_manager_importer as imp
    seed = {"managers": [{"name": "张坤", "company": "甲"}, {"name": "葛兰", "company": "乙"}]}
    with _DirIsolation():
        import _common
        with patch.object(imp, "resolve_manager_id", return_value=("", "unresolved")):
            imp.do_import_all(seed)
        roster = _common.read_json(_common.ROSTER_PATH, default={})
        ids = [m["id"] for m in roster["managers"]]
        assert len(set(ids)) == 2 and all(i.startswith("pending_") for i in ids)


def test_summarize_performance_mixed_string_and_float_returns():
    import fetch_performance
    summary = fetch_performance._summarize_performance([
        {"fund_code": "A", "fund_name": "A", "returns": {"近1年": "12.5"}},
        {"fund_code": "B", "fund_name": "B", "returns": {"近1年": 20.0}},
    ])
    assert summary["best_fund"]["code"] == "B"
    assert summary["worst_fund"]["code"] == "A"


def test_export_gather_tolerates_string_tags():
    import export_table
    with _DirIsolation():
        import _common
        roster_path = os.path.join(_common.DATA_DIR, "roster.json")
        _common.write_json(roster_path, {"managers": [{"id": "m1", "name": "测试"}]})
        _common.write_json(os.path.join(_common.MANAGERS_DIR, "m1.json"), {
            "id": "m1", "style_tags": "价值成长", "industry_preference": "消费",
        })
        with patch("_common.ROSTER_PATH", roster_path):
            row = export_table._gather_all_data()[0]
        assert row["style_tags"] == "价值成长"
        assert row["industry_preference"] == "消费"


def test_data_backup_main_reports_restore_rejection():
    import data_backup
    with patch.object(data_backup, "restore_all", return_value={"success": False, "rejected_files": 1}), \
         patch.object(sys, "argv", ["data_backup.py", "restore", "evil.zip"]):
        assert data_backup.main() == 1


def test_monthly_updater_days_argument_is_bounded():
    import monthly_updater
    assert monthly_updater._parse_days(["smart_update"], 7) == 7
    assert monthly_updater._parse_days(["smart_update", "abc"], 7) is None
    assert monthly_updater._parse_days(["smart_update", "-5"], 7) == 0
    with patch.object(sys, "argv", ["monthly_updater.py", "stale", "abc"]):
        assert monthly_updater.main(["stale", "abc"]) == 1


def test_turnover_changes_ignore_snapshot_equal_to_current():
    """生产顺序是先写新持仓再 snapshot；最新快照等于当前持仓时不能当作上一期。"""
    import turnover_tracker as tt
    with _DirIsolation():
        import _common
        path = os.path.join(_common.MANAGERS_DIR, "m1.json")
        old = [{"code": "600519", "total_ratio": 10.0}, {"code": "300750", "total_ratio": 6.0}]
        new = [{"code": "600519", "total_ratio": 10.0}, {"code": "600276", "total_ratio": 6.0}]
        _common.write_json(path, {"id": "m1", "top_holdings": old})
        tt.snapshot("m1")
        _common.write_json(path, {"id": "m1", "top_holdings": new})
        tt.snapshot("m1")
        changes = tt.track_changes("m1")
        assert "600276" in changes["added"]
        assert "300750" in changes["removed"]
        assert tt.compute_turnover_rate("m1") == 6.0


# ============================================================
# 6.3.0 第二批回归：运行期数据目录、子进程编码、字符串守卫与 CLI 缺参
# ============================================================

def test_as_code_list_normalizes_strings():
    import _common
    assert _common.as_code_list("005827") == ["005827"]
    assert _common.as_code_list(" 005827 ") == ["005827"]
    assert _common.as_code_list("") == []
    assert _common.as_code_list(None) == []
    assert _common.as_code_list(["005827", " 110011 ", ""]) == ["005827", "110011"]
    assert _common.as_code_list("易方达蓝筹精选混合") == ["易方达蓝筹精选混合"]


def test_dynamic_paths_follow_common_updates():
    """_common 路径常量更新后（运行期切换数据目录 / 测试隔离），索引缓存与导出路径必须跟着走。"""
    import _common, export_table, manager_search
    original = {k: getattr(_common, k) for k in ("DATA_DIR", "ROSTER_PATH", "EXPORTS_DIR")}
    try:
        new_dir = os.path.join(tempfile.mkdtemp(prefix="dyn-switch-"), "data")
        os.makedirs(new_dir, exist_ok=True)
        _common.DATA_DIR = new_dir
        _common.ROSTER_PATH = os.path.join(new_dir, "roster.json")
        _common.EXPORTS_DIR = os.path.join(new_dir, "exports")
        assert manager_search._index_path().startswith(new_dir)
        assert export_table._roster_path().startswith(new_dir)
        assert export_table._exports_dir().startswith(new_dir)
    finally:
        for key, value in original.items():
            setattr(_common, key, value)


def test_search_treats_string_fund_names_as_whole_value():
    """字符串型 fund_names 不得被逐字拆分出伪产品命中。"""
    import manager_search
    fake_index = {"meta": {"last_update": _today(), "count": 1},
                  "managers": [{"id": "1", "name": "张三丰", "company": "A基金",
                                "fund_codes": [], "fund_names": "易方达蓝筹精选混合",
                                "tenure_days": 0, "tenure_return": "", "rep_fund_code": "",
                                "rep_fund_name": "", "scale": "", "rep_fund_return": ""}]}
    with patch.object(manager_search, "read_json", return_value=fake_index):
        results = manager_search.search_managers("易方达蓝筹精选混合", search_type="product")
    reasons = [r.get("match_reason", "") for r in results]
    assert any("易方达蓝筹精选混合" in r for r in reasons), reasons
    assert not any(r == "管理产品'易'" for r in reasons)


def test_importer_child_env_forces_utf8():
    import famous_manager_importer as imp
    env = imp._child_env()
    assert env.get("PYTHONIOENCODING") == "utf-8"


def test_importer_decode_error_is_swallowed():
    import famous_manager_importer as imp
    with patch.object(imp.subprocess, "run", side_effect=UnicodeDecodeError("utf-8", b"", 0, 1, "bad")):
        assert imp.resolve_manager_id("张坤", "易方达基金") == ("", "unresolved")


def test_distill_cli_missing_args_exit_with_usage():
    import pytest
    import distill_manager
    for argv in (["distill_manager.py", "task"], ["distill_manager.py", "distill"]):
        with patch.object(sys, "argv", argv), pytest.raises(SystemExit) as exc:
            distill_manager.main()
        assert exc.value.code == 1


def test_apply_distill_marks_roster_failure_without_crash():
    """mark_distilled 失败只降级告警，蒸馏结果写盘仍返回成功。"""
    import distill_manager
    with _DirIsolation():
        import _common
        _common.write_json(_common.manager_path("m1"), {"id": "m1", "name": "测试", "bio": "旧"})
        result_payload = {"bio": "我是测试", "viewpoint_human": "我认为"}
        with patch("roster_manager.mark_distilled", side_effect=RuntimeError("boom")):
            outcome = distill_manager.apply_distill_result("m1", result_payload)
        assert outcome.get("success") is True
        mgr = _common.load_manager("m1")
        assert mgr["bio"] == "我是测试"
        assert mgr["distill_engine"] == "llm"


def test_excel_write_failure_falls_back_to_csv():
    import pytest
    openpyxl = pytest.importorskip("openpyxl")
    import export_table
    with _DirIsolation() as tmp:
        import _common
        _common.write_json(_common.ROSTER_PATH, {"meta": {"count": 0}, "managers": []})
        target = os.path.join(tmp, "out.xlsx")
        with patch.object(openpyxl.Workbook, "save", side_effect=OSError("disk full")):
            result = export_table.export_all(format="excel", output_path=target)
        assert result["format"] == "csv"
        assert len(result["files"]) == 3
        for path in result["files"]:
            assert os.path.exists(path)


# ============================================================
# 运行所有
# ============================================================

def main():
    tests = [
        (name, obj)
        for name, obj in globals().items()
        if name.startswith("test_") and callable(obj)
    ]
    passed = 0
    failed = 0
    import traceback
    for name, fn in tests:
        try:
            fn()
            passed += 1
            print(f"  ✓ {name}")
        except Exception as e:
            print(f"  ✗ {name}: {e}")
            traceback.print_exc()
            failed += 1

    print(f"\n{'='*60}\n回归 + 扩展 测试: {passed} 通过, {failed} 失败\n{'='*60}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

# LOGGING_AND_COMMENTS_DECISIONS: 测试不写业务日志；失败堆栈仅由 pytest 输出，避免污染被测模块 stdout。
