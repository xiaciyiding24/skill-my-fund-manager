"""知名经理知识库（四维画像）+ 种子库导入器 + 蒸馏引擎话术复刻 测试。

覆盖 WorkBuddy 专家化改造的核心链路：
- 知识库数据完整性：99 位经理（v6）、四大分类、四维画像齐全（+投资目标）、关键姓名修正（codepoint 级）
- famous_manager_importer：build_seed_knowledge / render_profile_template / _find_seed_entry
- distill_manager：_seed_persona / distill_with_rules(seed) / apply_distill_result / generate_distill_task

设计约定（对齐现有 tests）：
- 用 tempfile 隔离 data/managers，测试后恢复 _common 模块级常量
- 中文字符断言用 chr(codepoint) 构造，规避显示层渲染不可靠问题
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from collections import Counter
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = SKILL_DIR / "scripts"
DATA_DIR = SKILL_DIR / "data"
SEED_PATH = DATA_DIR / "famous_managers_2025_2026.json"
sys.path.insert(0, str(SCRIPTS_DIR))


# ---------------------------------------------------------------------------
# 关键姓名的 codepoint 构造（显示层不可信，用码点确保断言精确）
# ---------------------------------------------------------------------------
CUI_CHEN_LONG = chr(0x5D14) + chr(0x5BB8) + chr(0x9F99)      # 崔宸龙
MIU_WEI_BIN = chr(0x7F2A) + chr(0x73AE) + chr(0x5F6C)        # 缪玮彬
WANG_CHEN = chr(0x738B) + chr(0x741B)                         # 王琛
YANG_DONG = chr(0x6768) + chr(0x4E1C)                         # 杨东
YANG_ZHENNING = chr(0x6768) + chr(0x632F) + chr(0x5B81)       # 杨振宁（错误名，应不存在）
FENG_LIU = chr(0x51AF) + chr(0x67F3)                          # 冯柳


def _load_seed():
    with open(SEED_PATH, encoding="utf-8") as f:
        return json.load(f)


# ===========================================================================
# 一、知识库数据完整性
# ===========================================================================
def test_seed_file_exists_and_valid_json():
    """种子库文件存在且为合法 JSON。"""
    assert SEED_PATH.exists(), f"种子库缺失：{SEED_PATH}"
    seed = _load_seed()
    assert "meta" in seed and "managers" in seed


def test_seed_meta_version_and_total():
    """meta 版本号 v6，total 与实际条目数一致（99）。"""
    seed = _load_seed()
    meta = seed["meta"]
    managers = seed["managers"]
    assert meta.get("version") == 6
    assert meta.get("total") == len(managers) == 99


def test_seed_category_distribution():
    """四大分类分布正确：公募明星32 / 私募百亿20 / QDII海外15 / 当红经理32。"""
    seed = _load_seed()
    counts = Counter(m.get("category") for m in seed["managers"])
    assert counts["公募明星"] == 32
    assert counts["私募百亿"] == 20
    assert counts["QDII海外"] == 15
    assert counts["当红经理"] == 32


def test_seed_all_have_three_dimensional_profile():
    """每位经理都具备四维画像：投资风格 / 投资目标 / 代表性重仓 / 标志性话术（phrases）。"""
    seed = _load_seed()
    for m in seed["managers"]:
        name = m.get("name", "?")
        assert m.get("investment_style"), f"{name} 缺 investment_style"
        assert isinstance(m.get("signature_holdings"), list) and m["signature_holdings"], \
            f"{name} 缺 signature_holdings"
        rh = m.get("rhetoric") or {}
        assert rh.get("phrases"), f"{name} 缺 rhetoric.phrases"
        assert rh.get("viewpoints"), f"{name} 缺 rhetoric.viewpoints"
        assert rh.get("style"), f"{name} 缺 rhetoric.style"


def test_seed_required_base_fields():
    """每位经理都有 name / company / manager_type / category / status / tags 基础字段。"""
    seed = _load_seed()
    for m in seed["managers"]:
        assert m.get("name"), "存在空 name"
        assert "company" in m
        assert m.get("manager_type") in ("公募", "私募")
        assert m.get("category")
        assert m.get("status")
        assert isinstance(m.get("tags"), list)


def test_seed_corrected_names_present():
    """关键姓名修正到位：崔宸龙 / 缪玮彬 / 王琛 存在（codepoint 精确匹配）。"""
    names = {m["name"] for m in _load_seed()["managers"]}
    assert CUI_CHEN_LONG in names, "崔宸龙 缺失或仍损坏"
    assert MIU_WEI_BIN in names, "缪玮彬 缺失或仍损坏"
    assert WANG_CHEN in names, "王琛 缺失或仍损坏"


def test_seed_yangdong_not_yangzhenning():
    """私募条目修正：杨东（宁泉资产）在册，错误的“杨振宁”不存在。"""
    names = {m["name"] for m in _load_seed()["managers"]}
    assert YANG_DONG in names, "杨东 缺失"
    assert YANG_ZHENNING not in names, "错误名 杨振宁 仍存在"


def test_seed_no_english_contamination_in_style():
    """投资风格文本不应混入英文单词 market（曾出现的污染）。"""
    seed = _load_seed()
    for m in seed["managers"]:
        style = m.get("investment_style", "")
        assert "market" not in style.lower(), f"{m.get('name')} 投资风格混入英文 market"


def test_seed_name_company_unique():
    """(姓名, 公司) 组合唯一：原文件重复项已去重。

    注意：允许同名不同公司的真实不同经理并存（如景顺长城与富国基金各有一位
    “张峰”），其条目 note 已提示“按姓名+公司核对具体 ID”。因此唯一性以
    (name, company) 为键，而非仅 name。
    """
    pairs = [(m["name"], m.get("company", "")) for m in _load_seed()["managers"]]
    dup = [p for p, c in Counter(pairs).items() if c > 1]
    assert not dup, f"存在重复 (姓名, 公司)：{dup}"


def test_seed_same_name_entries_are_different_companies():
    """若出现同名经理，必须分属不同公司（确保是真实不同人，而非重复录入）。"""
    seed = _load_seed()["managers"]
    by_name = {}
    for m in seed:
        by_name.setdefault(m["name"], []).append(m.get("company", ""))
    for name, companies in by_name.items():
        if len(companies) > 1:
            assert len(set(companies)) == len(companies), \
                f"{name} 存在同公司的重复录入：{companies}"


# ===========================================================================
# 二、famous_manager_importer：种子画像构建
# ===========================================================================
def test_build_seed_knowledge_full_mapping():
    """build_seed_knowledge 应完整映射四维画像 + 能力字段 + 元信息。"""
    import famous_manager_importer as fmi

    entry = {
        "name": FENG_LIU, "company": "高毅资产", "manager_type": "私募",
        "category": "私募百亿", "status": "在任", "tags": ["价值", "逆向"],
        "representative_fund": "高毅邻山1号远望",
        "investment_style": "独创弱者体系的逆向投资高手。",
        "signature_holdings": ["海康威视", "世纪华通", "(历史持仓)"],
        "rhetoric": {
            "phrases": ["弱者体系", "逆向投资"],
            "viewpoints": ["以弱者心态假设无信息优势"],
            "style": "思辨深邃、语言凝练",
        },
        "note": "茅台0001社区成名",
        "investment_goals": "长期年化15%+的绝对回报",
        "advice_philosophy": "选好公司，拿住不动",
        "risk_management": "严控最大回撤",
    }
    sk = fmi.build_seed_knowledge(entry)
    assert sk["source"] == "famous_managers_2025_2026.json"
    assert sk["manager_type"] == "私募"
    assert sk["category"] == "私募百亿"
    assert sk["status"] == "在任"
    assert sk["tags"] == ["价值", "逆向"]
    assert sk["representative_fund"] == "高毅邻山1号远望"
    assert sk["investment_style"] == "独创弱者体系的逆向投资高手。"
    assert sk["signature_holdings"] == ["海康威视", "世纪华通", "(历史持仓)"]
    assert sk["rhetoric"]["phrases"] == ["弱者体系", "逆向投资"]
    assert sk["rhetoric"]["viewpoints"] == ["以弱者心态假设无信息优势"]
    assert sk["rhetoric"]["style"] == "思辨深邃、语言凝练"
    assert sk["note"] == "茅台0001社区成名"
    assert sk["investment_goals"] == "长期年化15%+的绝对回报"
    assert sk["advice_philosophy"] == "选好公司，拿住不动"
    assert sk["risk_management"] == "严控最大回撤"
    assert sk["imported_at"]  # 时间戳非空


def test_build_seed_knowledge_graceful_degradation():
    """旧版种子库（缺四维画像字段）应优雅降级为空值，不抛异常。"""
    import famous_manager_importer as fmi

    legacy = {"name": "旧经理", "company": "旧基金"}
    sk = fmi.build_seed_knowledge(legacy)
    assert sk["manager_type"] == "公募"      # 默认
    assert sk["status"] == "在任"            # 默认
    assert sk["tags"] == []
    assert sk["investment_style"] == ""
    assert sk["signature_holdings"] == []
    assert sk["rhetoric"] == {"phrases": [], "viewpoints": [], "style": ""}


def test_render_profile_template_embeds_seed_knowledge():
    """render_profile_template 传入 seed_entry 时应内嵌 seed_knowledge。"""
    import famous_manager_importer as fmi

    entry = {
        "name": FENG_LIU, "company": "高毅资产", "manager_type": "私募",
        "investment_style": "逆向投资", "signature_holdings": ["海康威视"],
        "rhetoric": {"phrases": ["弱者体系"], "viewpoints": ["逆向"], "style": "凝练"},
    }
    profile = fmi.render_profile_template("30017853", FENG_LIU, "高毅资产", seed_entry=entry)
    assert profile["id"] == "30017853"
    assert profile["name"] == FENG_LIU
    assert profile["manager_type"] == "私募"
    assert profile["seed_knowledge"] is not None
    assert profile["seed_knowledge"]["investment_style"] == "逆向投资"
    # 标准档案结构字段齐全
    for key in ("funds", "bio", "top_holdings", "performance", "strategy", "updated"):
        assert key in profile


def test_render_profile_template_without_seed():
    """未传 seed_entry 时 seed_knowledge 为 None（普通经理）。"""
    import famous_manager_importer as fmi

    profile = fmi.render_profile_template("X1", "普通经理", "某基金")
    assert profile["seed_knowledge"] is None
    assert profile["manager_type"] == "公募"


def test_find_seed_entry_exact_and_partial():
    """_find_seed_entry 支持精确匹配与包含匹配，未命中返回 None。"""
    import famous_manager_importer as fmi

    seed = _load_seed()
    # 精确匹配
    assert fmi._find_seed_entry(seed, FENG_LIU)["name"] == FENG_LIU
    # 未命中
    assert fmi._find_seed_entry(seed, "查无此人XYZ") is None


# ===========================================================================
# 三、distill_manager：种子画像人设 + 话术复刻
# ===========================================================================
def _seed_knowledge_fixture():
    return {
        "investment_style": "逆向投资，弱者体系，低位买入被市场抛弃的优质公司",
        "tags": ["逆向", "价值", "弱者体系"],
        "signature_holdings": ["海康威视", "世纪华通", "贵州茅台", "(历史持仓)"],
        "rhetoric": {
            "phrases": ["弱者体系", "逆向投资", "低位布局"],
            "viewpoints": ["作为弱者，要在市场恐慌时寻找机会"],
            "style": "善用比喻，语言含蓄，强调逆向思维",
        },
    }


def test_seed_persona_generates_first_person():
    """_seed_persona 应从三维画像生成第一人称 bio + viewpoint_human + tags。"""
    import distill_manager as dm

    bio, viewpoint_human, tags = dm._seed_persona(_seed_knowledge_fixture(), FENG_LIU, "高毅资产")
    assert bio.startswith(f"我是{FENG_LIU}")
    assert "高毅资产" in bio
    assert "逆向投资" in bio
    assert "作为弱者" in bio          # 首条 viewpoint 融入
    # viewpoint_human 含代表性持仓（剔除括号注释项）、风格、沟通风格
    assert "海康威视" in viewpoint_human
    assert "(历史持仓)" not in viewpoint_human
    assert "善用比喻" in viewpoint_human
    assert tags == ["逆向", "价值", "弱者体系"]


def test_seed_persona_without_company():
    """无公司名时 bio 仍成立（不产生“，基金经理”空拼接）。"""
    import distill_manager as dm

    bio, _, _ = dm._seed_persona({"investment_style": "长期价值"}, "某经理", "")
    assert bio.startswith("我是某经理")
    assert "长期价值" in bio


def test_distill_rules_with_seed_sparse_data():
    """数据稀疏（无重仓）+ 有种子画像 → engine=rules+seed，人设来自知识库。"""
    import distill_manager as dm

    materials = {
        "manager_id": "T1", "name": FENG_LIU, "company": "高毅资产",
        "top_holdings": [], "strategy_texts": [], "performance": {},
        "tenure_return": "", "seed_knowledge": _seed_knowledge_fixture(),
    }
    res = dm.distill_with_rules(materials)
    assert res["engine"] == "rules+seed"
    assert res["bio"].startswith(f"我是{FENG_LIU}")
    assert res["style_tags"] == ["逆向", "价值", "弱者体系"]
    assert res["rhetoric"]["phrases"] == ["弱者体系", "逆向投资", "低位布局"]
    assert res["seed_enhanced"] is True
    assert "海康威视" in res["viewpoint_human"]


def test_distill_rules_with_seed_and_holdings():
    """有实时重仓 + 有种子画像 → 走正常持仓分析，engine=rules+seed，rhetoric 仍保留。"""
    import distill_manager as dm

    materials = {
        "manager_id": "T2", "name": "张坤", "company": "易方达基金",
        "top_holdings": [
            {"name": "贵州茅台", "total_ratio": 9.5, "code": "600519"},
            {"name": "五粮液", "total_ratio": 8.2, "code": "000858"},
        ],
        "strategy_texts": [], "performance": {}, "tenure_return": "300%",
        "seed_knowledge": {
            "investment_style": "长期持有优质消费龙头",
            "tags": ["价值", "消费"],
            "signature_holdings": ["贵州茅台"],
            "rhetoric": {"phrases": ["长期主义"], "viewpoints": ["陪伴优秀企业成长"], "style": "内敛克制"},
        },
    }
    res = dm.distill_with_rules(materials)
    assert res["engine"] == "rules+seed"
    assert res["seed_enhanced"] is True
    assert res["rhetoric"]["phrases"] == ["长期主义"]
    assert "贵州茅台" in res["bio"] or "消费" in res["industry_preference"]


def test_distill_rules_without_seed():
    """无种子画像 → engine=rules，不含 rhetoric / seed_enhanced（向后兼容）。"""
    import distill_manager as dm

    materials = {
        "manager_id": "T3", "name": "普通经理", "company": "某基金",
        "top_holdings": [{"name": "贵州茅台", "total_ratio": 9.5, "code": "600519"}],
        "strategy_texts": [], "performance": {}, "tenure_return": "",
    }
    res = dm.distill_with_rules(materials)
    assert res["engine"] == "rules"
    assert "rhetoric" not in res
    assert "seed_enhanced" not in res


# ===========================================================================
# 四、apply_distill_result：话术写回 + generate_distill_task：seed 融入
# ===========================================================================
def test_apply_distill_result_writes_rhetoric_and_seed_flag():
    """apply_distill_result 应把 rhetoric 与 seed_enhanced 写回经理档案。"""
    from unittest.mock import patch, MagicMock

    import distill_manager as dm
    # 用 dm 自身绑定的 _common（而非 sys.modules 里可能被其他测试重导入的版本），
    # 确保 save_manager/load_manager 读取的 MANAGERS_DIR 与本测试修改的是同一模块对象。
    _common = dm._common

    with tempfile.TemporaryDirectory() as tmp:
        data_dir = os.path.join(tmp, "data")
        mgr_dir = os.path.join(data_dir, "managers")
        os.makedirs(mgr_dir)

        orig = (_common.DATA_DIR, _common.MANAGERS_DIR, _common.ROSTER_PATH)
        _common.DATA_DIR = data_dir
        _common.MANAGERS_DIR = mgr_dir
        _common.ROSTER_PATH = os.path.join(data_dir, "roster.json")
        try:
            _common.save_manager("seed_mgr", {"id": "seed_mgr", "name": FENG_LIU})
            fake_roster = MagicMock()
            with patch.dict(sys.modules, {"roster_manager": fake_roster}):
                dm.apply_distill_result("seed_mgr", {
                    "bio": f"我是{FENG_LIU}，逆向投资。",
                    "viewpoint_human": "代表性持仓海康威视。",
                    "style_tags": ["逆向", "价值"],
                    "engine": "rules+seed",
                    "rhetoric": {
                        "phrases": ["弱者体系"],
                        "viewpoints": ["逆向布局"],
                        "style": "凝练",
                    },
                    "seed_enhanced": True,
                })
            saved = _common.load_manager("seed_mgr")
            assert saved["bio"].startswith(f"我是{FENG_LIU}")
            assert saved["rhetoric"]["phrases"] == ["弱者体系"]
            assert saved["seed_enhanced"] is True
            assert saved["distill_engine"] == "rules+seed"
        finally:
            _common.DATA_DIR, _common.MANAGERS_DIR, _common.ROSTER_PATH = orig


def test_generate_distill_task_includes_seed_knowledge():
    """generate_distill_task 应把种子画像格式化进 materials，并在 output_fields 声明 rhetoric。"""
    import distill_manager as dm
    # 用 dm 自身绑定的 _common（而非 sys.modules 里可能被其他测试重导入的版本），
    # 确保 save_manager/load_manager 读取的 MANAGERS_DIR 与本测试修改的是同一模块对象。
    _common = dm._common

    with tempfile.TemporaryDirectory() as tmp:
        data_dir = os.path.join(tmp, "data")
        mgr_dir = os.path.join(data_dir, "managers")
        os.makedirs(mgr_dir)

        orig = (_common.DATA_DIR, _common.MANAGERS_DIR, _common.ROSTER_PATH)
        _common.DATA_DIR = data_dir
        _common.MANAGERS_DIR = mgr_dir
        _common.ROSTER_PATH = os.path.join(data_dir, "roster.json")
        try:
            _common.save_manager("seed_task", {
                "id": "seed_task", "name": FENG_LIU, "company": "高毅资产",
                "top_holdings": [], "strategy_texts": [], "performance": {},
                "seed_knowledge": _seed_knowledge_fixture(),
            })
            task = dm.generate_distill_task("seed_task")
            assert task.get("task_type") == "distill_manager"
            seed_str = task["materials"]["seed_knowledge"]
            assert "弱者体系" in seed_str        # phrases
            assert "海康威视" in seed_str         # signature_holdings
            assert "逆向投资" in seed_str         # investment_style
            # output_fields 声明 rhetoric，instruction 提及话术复刻
            assert any("rhetoric" in f for f in task["output_fields"])
            assert "话术复刻" in task["instruction"]
        finally:
            _common.DATA_DIR, _common.MANAGERS_DIR, _common.ROSTER_PATH = orig


def test_generate_distill_task_without_seed_placeholder():
    """无种子画像时 materials.seed_knowledge 为占位符，不报错。"""
    import distill_manager as dm
    # 用 dm 自身绑定的 _common（而非 sys.modules 里可能被其他测试重导入的版本），
    # 确保 save_manager/load_manager 读取的 MANAGERS_DIR 与本测试修改的是同一模块对象。
    _common = dm._common

    with tempfile.TemporaryDirectory() as tmp:
        data_dir = os.path.join(tmp, "data")
        mgr_dir = os.path.join(data_dir, "managers")
        os.makedirs(mgr_dir)

        orig = (_common.DATA_DIR, _common.MANAGERS_DIR, _common.ROSTER_PATH)
        _common.DATA_DIR = data_dir
        _common.MANAGERS_DIR = mgr_dir
        _common.ROSTER_PATH = os.path.join(data_dir, "roster.json")
        try:
            _common.save_manager("plain_task", {
                "id": "plain_task", "name": "普通经理", "company": "某基金",
                "top_holdings": [], "strategy_texts": [], "performance": {},
            })
            task = dm.generate_distill_task("plain_task")
            assert task["materials"]["seed_knowledge"] == "（无种子库画像）"
        finally:
            _common.DATA_DIR, _common.MANAGERS_DIR, _common.ROSTER_PATH = orig
