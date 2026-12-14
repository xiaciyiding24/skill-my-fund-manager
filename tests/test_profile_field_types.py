# -*- coding: utf-8 -*-
"""思维 DNA 字段类型回归测试。

对话 LLM 蒸馏写回的 ``style_dna`` 是结构化对象，``viewpoint_human`` 可能是列表；
表格导出与经理对比两处消费者过去都按字符串处理，遇到对象直接抛
``KeyError: slice(None, 500, None)`` / ``AttributeError: 'str' object has no attribute 'get'``。
"""
from __future__ import annotations

import csv
import json
import os
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = SKILL_DIR / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import _common  # noqa: E402


def _write_profile(manager_id, payload):
    _common.save_manager(manager_id, payload)


def _write_roster(entries):
    _common.write_json(_common.ROSTER_PATH, {"managers": entries, "meta": {"max_size": 100}})


DICT_PROFILE = {
    "id": "90000001",
    "name": "测试甲",
    "company": "测试基金",
    "bio": "测试简介",
    "specialty": "价值",
    "style_tags": ["价值"],
    "style_code": "VC",
    "industry_preference": ["消费"],
    "viewpoint_human": ["第一段观点", "第二段观点"],
    "style_dna": {
        "decision_framework": "先看商业模式再看估值",
        "capability_boundary": "不做择时",
        "anti_patterns": ["追热点"],
    },
    "top_holdings": [{"code": "600519", "name": "贵州茅台", "total_ratio": 9.9, "appear_count": 2}],
    "holdings_report_date": "2026-06-30",
}


def test_as_text_flattens_dict_dna():
    import export_table
    assert export_table._as_text(None) == ""
    assert export_table._as_text("原文") == "原文"
    flat = export_table._as_text({"a": "1", "b": {"c": "2"}})
    assert "a: 1" in flat and "b: c: 2" in flat
    assert export_table._as_text(["x", "y"]) == "x；y"


def test_export_style_csv_survives_structured_dna():
    import export_table
    _write_roster([{
        "id": "90000001", "name": "测试甲", "company": "测试基金",
        "status": "distilled", "add_date": "2026-10-21", "last_refresh": "2026-10-21",
    }])
    _write_profile("90000001", DICT_PROFILE)

    out = os.path.join(_common.EXPORTS_DIR, "style_structured.csv")
    export_table.export_style_csv(out)

    with open(out, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    assert rows[0][-1] == "思维DNA"
    dna_cell = rows[1][-1]
    assert "decision_framework" in dna_cell and "不做择时" in dna_cell
    assert "第一段观点" in rows[1][-2]


def test_export_holdings_and_roster_survive_structured_dna():
    """export_excel 走 auto 分支时不可用 openpyxl 也要能落到 CSV，不能因 DNA 是对象而崩。"""
    import export_table
    _write_roster([{
        "id": "90000001", "name": "测试甲", "company": "测试基金",
        "status": "distilled", "add_date": "2026-10-21", "last_refresh": "2026-10-21",
    }])
    _write_profile("90000001", DICT_PROFILE)
    rows = export_table._gather_all_data()
    assert isinstance(rows[0]["style_dna"], str)
    assert isinstance(rows[0]["viewpoint_human"], str)
    out = os.path.join(_common.EXPORTS_DIR, "roster_structured.csv")
    assert os.path.isfile(export_table.export_roster_csv(out))
    assert os.path.isfile(export_table.export_holdings_csv(os.path.join(_common.EXPORTS_DIR, "h.csv")))


def test_compare_style_tolerates_text_dna():
    import manager_compare
    text_dna = {"90000001": {"name": "测试甲", "style_dna": "一段纯文本思维 DNA"}}
    res = manager_compare._compare_style(text_dna)
    assert all(v == "N/A" for v in res["concentration"].values())

    dict_dna = {"90000001": {"name": "测试甲", "style_dna": {"turnover": "低"}}}
    res = manager_compare._compare_style(dict_dna)
    assert res["turnover"]["90000001"] == "低"
    assert res["concentration"]["90000001"] == "N/A"


def test_apply_then_export_roundtrip():
    """apply 写回结构化 DNA 后，表格导出链路必须完整可跑（这是当初崩掉的真实场景）。"""
    import distill_manager
    import export_table
    _write_roster([{
        "id": "90000002", "name": "测试乙", "company": "测试基金",
        "status": "distilled", "add_date": "2026-10-21", "last_refresh": "2026-10-21",
    }])
    _write_profile("90000002", {
        "id": "90000002", "name": "测试乙", "company": "测试基金",
        "bio": "旧简介", "style_tags": [], "industry_preference": [],
        "top_holdings": [], "performance": {},
    })
    outcome = distill_manager.apply_distill_result("90000002", {
        "bio": "新简介",
        "style_dna": {"decision_framework": "自由现金流优先", "expression": "克制"},
    })
    assert outcome.get("success", True)

    mgr = json.loads(Path(_common.manager_path("90000002")).read_text(encoding="utf-8"))
    assert mgr["style_dna"]["decision_framework"] == "自由现金流优先"
    rows = {r["name"]: r for r in export_table._gather_all_data()}
    assert "自由现金流优先" in rows["测试乙"]["style_dna"]
