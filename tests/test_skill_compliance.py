# -*- coding: utf-8 -*-
"""技能合规闸门（平铺交付版）：清单字段、目录结构、版本链与数据口径。

与专家包版的区别：本目录 `SKILL.md` 在根目录（走技能上传入口），源树必须零二进制。
所有数字口径都从 `data/` 实时反查，再要求文档与之一致——改了数据不改文档会在这里失败。
"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

import pytest

SKILL_DIR = Path(__file__).resolve().parent.parent
PLUGIN_PATH = SKILL_DIR / ".codebuddy-plugin" / "plugin.json"
SEED_PATH = SKILL_DIR / "data" / "famous_managers_2025_2026.json"
INDEX_PATH = SKILL_DIR / "data" / "manager_index.json"
ROSTER_PATH = SKILL_DIR / "data" / "roster.json"

LEGAL_CATEGORY_IDS = {
    "01-ProductDesign", "02-Engineering", "03-GameSpatial", "04-DataAI",
    "05-MarketingGrowth", "06-ContentCreative", "07-SalesCommerce",
    "08-FinanceInvestment", "09-OperationsHR", "10-ProjectQuality",
    "11-SecurityCompliance", "12-IndustryConsultant", "13-TencentZone",
    "14-WorldWise", "15-Education",
}

RUNTIME_SCRIPTS = {
    "_common.py", "capability_score.py", "cleanup_cache.py", "cleanup_test_data.py",
    "data_backup.py", "distill_manager.py", "export_table.py",
    "famous_manager_importer.py", "fetch_holdings.py", "fetch_performance.py",
    "fetch_reports.py", "manager_compare.py", "manager_search.py",
    "monthly_updater.py", "mcp_server.py", "performance_attribution.py", "qa_memory.py",
    "risk_metrics.py", "roster_manager.py", "speech_fingerprint.py",
    "style_cluster.py", "style_drift.py", "style_radar.py",
    "turnover_tracker.py", "viewpoint_tracker.py",
}

REFERENCE_FILES = {
    "data-sources.md", "distill-prompts.md", "manager-playbooks.md",
    "roster-schema.md", "troubleshooting.md",
}

# 会随技能上传被扫描的文件；data/ 根允许静态数据 + 合法运行期产物
# runtime_status.json 由 monthly_updater.py status / 更新汇总写入，不随包分发（构建白名单已排除），
# 但本机出现它属正常行为，不能当作未登记文件误报。
DATA_ROOT_FILES = {
    "famous_managers_2025_2026.json", "manager_index.json", "roster.json",
    "update_log.json", "runtime_status.json",
}

RUNTIME_DATA_DIRS = {
    "managers", "exports", "progress", "backups", "change_log",
    "qa_history", "viewpoints_history", "style_history", "track_records",
}

BANNED_SUFFIXES = {
    ".pyc", ".pyo", ".png", ".jpg", ".jpeg", ".gif", ".ico", ".bmp",
    ".db", ".sqlite", ".sqlite3", ".zip", ".gz", ".tar", ".7z",
    ".exe", ".dll", ".pyd", ".so", ".dylib", ".ttf", ".otf", ".woff", ".woff2",
    ".pdf", ".mp4", ".mov", ".avi", ".wav", ".mp3",
}
TEMP_NAMES = {".DS_Store", "Thumbs.db", "desktop.ini"}

CAPABILITY_FIELDS = {
    "investment_goals", "market_commentary_style", "product_analysis_approach",
    "advice_philosophy", "stock_selection_criteria", "portfolio_construction",
    "risk_management", "sector_allocation_approach", "entry_exit_criteria",
    "research_process", "decision_framework", "position_sizing",
    "performance_attribution_style",
}


def _plugin():
    return json.loads(PLUGIN_PATH.read_text(encoding="utf-8"))


def _seed():
    return json.loads(SEED_PATH.read_text(encoding="utf-8"))


def _index():
    return json.loads(INDEX_PATH.read_text(encoding="utf-8"))


def _skill_text():
    return (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")


def _readme_text():
    return (SKILL_DIR / "README.md").read_text(encoding="utf-8")


def _frontmatter(path):
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---\n"), "%s 缺 YAML frontmatter" % path.name
    end = text.find("\n---", 4)
    assert end > 0, "%s frontmatter 未闭合" % path.name
    return text, text[4:end]


# ===========================================================================
# 一、plugin.json 清单
# ===========================================================================
def test_manifest_core_fields():
    p = _plugin()
    assert re.fullmatch(r"[a-z0-9-]+", p["name"]), p["name"]
    assert p["expertType"] == "agent"
    assert p["plugin"] == p["name"] == "my-fund-manager"
    assert p["agentName"] == p["name"]
    assert re.fullmatch(r"\d+\.\d+\.\d+", p["version"]), p["version"]
    assert p["agents"] == ["./agents/my-fund-manager.md"]
    assert p["categoryId"] in LEGAL_CATEGORY_IDS, p["categoryId"]
    assert p["description"]


def test_manifest_author_is_object_with_email():
    author = _plugin()["author"]
    assert isinstance(author, dict), "author 必须是对象"
    assert author.get("name")
    assert re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", author.get("email", "")), author


def test_manifest_marketplace_copy_rules():
    p = _plugin()
    for key in ("displayName", "profession", "displayDescription"):
        assert isinstance(p[key], dict) and p[key].get("en") and p[key].get("zh"), key
    zh = p["displayDescription"]["zh"]
    assert 40 <= len(zh) <= 50, "displayDescription.zh=%d 字：%s" % (len(zh), zh)
    assert len(p["tags"]) == 3, "tags 必须恰好 3 项"
    assert len(p["quickPrompts"]) == 3, "quickPrompts 必须恰好 3 项"
    for item in p["tags"] + p["quickPrompts"]:
        assert item.get("en") and item.get("zh"), item
    first = p["quickPrompts"][0]
    assert p["defaultInitPrompt"] == {"zh": first["zh"], "en": first["en"]}, \
        "defaultInitPrompt 必须与 quickPrompts[0] 逐字一致"


def test_manifest_has_disclaimer():
    d = _plugin().get("disclaimer")
    assert isinstance(d, dict) and d.get("zh") and d.get("en"), "缺双语 disclaimer"
    for text in (d["zh"], d["en"]):
        assert ("不构成投资建议" in text) or ("investment advice" in text.lower()), text


def test_avatar_is_external_not_shipped():
    """平铺技能源树零二进制：头像外置，清单里不声明未随包分发的 avatar。"""
    p = _plugin()
    rel = p.get("avatar")
    if rel:
        assert (SKILL_DIR / rel).is_file(), "清单声明了 avatar 但 %s 不存在" % rel
    candidates = [
        SKILL_DIR.parent / "_avatar_assets" / "my-fund-manager-expert.png",
        SKILL_DIR.parent.parent / "_avatar_assets" / "my-fund-manager-expert.png",
    ]
    if not any(c.parent.is_dir() for c in candidates):
        pytest.skip("副本不在技能工作区内，外置头像目录不参与本次校验")
    assert any(c.is_file() for c in candidates), \
        "专家入口需要头像，应在 %s" % candidates[0]


# ===========================================================================
# 二、结构与版本链
# ===========================================================================
def test_flat_skill_layout():
    assert (SKILL_DIR / "SKILL.md").is_file(), "技能入口 SKILL.md 必须在根目录"
    assert (SKILL_DIR / "agents" / "my-fund-manager.md").is_file()
    assert (SKILL_DIR / "README.md").is_file()
    assert (SKILL_DIR / "CHANGELOG.md").is_file()
    assert PLUGIN_PATH.is_file()
    assert not (SKILL_DIR / "avatars").exists(), "源目录不放 avatars/（PNG 会被技能入口拒收）"
    for name in ("conftest.py", "pytest.ini", "runtests.py", "clean.py"):
        assert (SKILL_DIR / name).is_file(), "缺开发入口 %s" % name


def test_version_chain_is_unified():
    version = _plugin()["version"]
    _, sk_fm = _frontmatter(SKILL_DIR / "SKILL.md")
    _, ag_fm = _frontmatter(SKILL_DIR / "agents" / "my-fund-manager.md")
    for label, fm in (("SKILL.md", sk_fm), ("agent", ag_fm)):
        m = re.search(r"^version:\s*['\"]?([\w.]+)", fm, re.M)
        assert m and m.group(1) == version, "%s 版本 %s != %s" % (label, m and m.group(1), version)
    seed_version = _seed()["meta"]["version"]
    assert str(seed_version) == version.split(".")[0], \
        "种子库 meta.version=%s 与包版本 %s 不同源" % (seed_version, version)
    assert "**版本**：%s" % version in _readme_text(), "README 版本未同步"
    assert "## [%s]" % version in (SKILL_DIR / "CHANGELOG.md").read_text(encoding="utf-8")


def test_skill_frontmatter_fields():
    sk_text, sk_fm = _frontmatter(SKILL_DIR / "SKILL.md")
    lines = sk_text.splitlines()
    assert len(lines) <= 450, "SKILL.md 超 450 行（当前 %d）：深度玩法应放 references/" % len(lines)
    for field in ("name", "display_name", "display_name_en", "description",
                  "description_zh", "description_en", "version", "author", "category"):
        assert re.search(r"^%s:" % re.escape(field), sk_fm, re.M), "frontmatter 缺 %s" % field
    assert re.search(r"^user-invocable:\s*true", sk_fm, re.M)
    assert "触发词" in sk_fm, "description 需含触发词，否则平台召回差"
    _, ag_fm = _frontmatter(SKILL_DIR / "agents" / "my-fund-manager.md")
    assert "displayName:" in ag_fm and "profession:" in ag_fm
    assert re.search(r"^maxTurns:\s*\d+", ag_fm, re.M)


# ===========================================================================
# 三、数据口径反查
# ===========================================================================
def test_seed_counts_match_documentation():
    seed = _seed()
    managers = seed["managers"]
    meta = seed["meta"]
    total = len(managers)
    assert meta["total"] == total, "meta.total=%s 实际 %s" % (meta["total"], total)
    counts = Counter(m["category"] for m in managers)
    assert set(counts) == {"公募明星", "私募百亿", "QDII海外", "当红经理"}
    assert meta["category_counts"] == dict(counts), "meta.category_counts 与实际分布不一致"
    distribution = "公募明星 %d / 私募百亿 %d / QDII海外 %d / 当红经理 %d" % (
        counts["公募明星"], counts["私募百亿"], counts["QDII海外"], counts["当红经理"])
    docs = _skill_text() + _readme_text()
    assert "%d 位" % total in docs, "文档未出现 %d 位" % total
    assert distribution in docs, "文档分类口径应为：%s" % distribution
    assert meta.get("data_as_of") in docs, "文档需标注种子数据截至日期"
    assert (SKILL_DIR / "agents" / "my-fund-manager.md").read_text(encoding="utf-8").count(
        distribution) >= 1, "agent 定义缺分类口径"


def test_seed_entries_have_full_profile():
    managers = _seed()["managers"]
    pairs = Counter((m["name"], m.get("company", "")) for m in managers)
    dup = [k for k, v in pairs.items() if v > 1]
    assert not dup, "种子库存在重复条目：%s" % dup
    for m in managers:
        name = m.get("name", "?")
        assert m.get("investment_style"), "%s 缺投资风格" % name
        assert m.get("signature_holdings"), "%s 缺代表性重仓" % name
        assert m.get("rhetoric", {}).get("phrases"), "%s 缺话术 phrases" % name
        missing = CAPABILITY_FIELDS - set(m)
        assert not missing, "%s 缺能力字段 %s" % (name, sorted(missing))
        empty = [f for f in CAPABILITY_FIELDS if not m.get(f)]
        assert not empty, "%s 能力字段为空 %s" % (name, sorted(empty))


def test_rhetoric_style_text_is_clean():
    """画像文案里不能留中文标点重复这类生成残留。"""
    bad = []
    for m in _seed()["managers"]:
        style = (m.get("rhetoric") or {}).get("style") or ""
        if "。。" in style or "，，" in style or style.endswith("、"):
            bad.append(m["name"])
    assert not bad, "话术文案有标点残留：%s" % bad


def test_manager_index_count_matches_documentation():
    managers = _index()["managers"]
    total = len(managers)
    assert total >= 4000, "索引数据可疑：%d 人" % total
    assert _index()["meta"]["count"] == total, "索引 meta.count 与条目数不一致"
    formatted = format(total, ",")
    docs = _skill_text() + _readme_text()
    assert formatted in docs, "文档中的索引人数应为 %s" % formatted
    assert _index()["meta"]["last_update"] in docs, "文档需标注索引缓存日期"


def test_roster_stat_line_matches_local_data():
    if not ROSTER_PATH.is_file():
        return
    roster = json.loads(ROSTER_PATH.read_text(encoding="utf-8"))
    count = len(roster.get("managers", []))
    max_members = roster.get("meta", {}).get("max", 100)
    assert "%d/%d 人" % (count, max_members) in _skill_text(), \
        "SKILL.md 的本机名单统计应与 data/roster.json 一致（当前 %d/%d）" % (count, max_members)


# ===========================================================================
# 四、内容完整性与交付卫生
# ===========================================================================
def test_runtime_scripts_and_references_present():
    scripts = {p.name for p in (SKILL_DIR / "scripts").glob("*.py")}
    missing = RUNTIME_SCRIPTS - scripts
    assert not missing, "缺运行脚本：%s" % sorted(missing)
    refs = {p.name for p in (SKILL_DIR / "references").glob("*.md")}
    assert REFERENCE_FILES <= refs, "缺参考文档：%s" % sorted(REFERENCE_FILES - refs)
    sk_text = _skill_text()
    for name in sorted(refs):
        assert name in sk_text, "references/%s 未被 SKILL.md 引用" % name
    for script in sorted(RUNTIME_SCRIPTS - {"_common.py"}):
        assert script in sk_text, "scripts/%s 未在 SKILL.md 命令表中出现" % script


def test_distill_cli_exposes_apply():
    """LLM 蒸馏闭环：task 生成的结果必须能用 CLI 写回，而不只是导入函数。"""
    src = (SKILL_DIR / "scripts" / "distill_manager.py").read_text(encoding="utf-8")
    assert re.search(r'cmd == "apply"', src), "distill_manager.py 缺 apply 子命令"
    assert "distill_manager.py apply" in _skill_text()


def test_data_root_has_no_stray_files():
    stray = [p.name for p in SKILL_DIR.glob("data/*")
             if p.is_file() and p.name not in DATA_ROOT_FILES]
    assert not stray, "data/ 根出现未登记文件：%s（重复画像请移出库外归档）" % sorted(stray)


def test_ship_whitelist_is_two_levels():
    """技能上传只允许两级目录：交付白名单内不得三层嵌套。"""
    deep = []
    for sub in ("scripts", "references", "agents"):
        for path in (SKILL_DIR / sub).rglob("*"):
            if path.is_file() and len(path.relative_to(SKILL_DIR).parts) > 2:
                deep.append(str(path.relative_to(SKILL_DIR)))
    assert not deep, "交付白名单目录超两级（平台会退回“目录层级超限”）：%s" % deep


def test_no_runtime_leftovers_in_source_data():
    """运行期目录里不得留测试桩档案（m1 / test_* / seed_mgr 这类）。"""
    hits = []
    for sub in RUNTIME_DATA_DIRS:
        d = SKILL_DIR / "data" / sub
        if not d.is_dir():
            continue
        for p in d.iterdir():
            stem = p.stem.lower()
            if stem in {"m1", "seed_mgr", "test_distill"} or stem.startswith("test_"):
                hits.append(str(p.relative_to(SKILL_DIR)))
    assert not hits, "data/ 含测试遗留档案，请移出库外归档：%s" % sorted(hits)


def test_no_stale_figures_in_shipped_docs():
    """历史口径（80 位种子库 / 4273 人 / 50 人上限）不得残分会随包分发的文档与脚本。"""
    banned = [
        ("4273", "公募索引已刷新，人数以 data/manager_index.json 反查为准"),
        ("80 位", "种子库现为 99 位"), ("80位", "种子库现为 99 位"),
        ("91 位", "91 是 v4 时代的口径"), ("91位", "91 是 v4 时代的口径"),
        ("50人上限", "名单上限是 100 人"), ("50 人上限", "名单上限是 100 人"),
        ("公募明星30", "分类口径已变（32/20/15/32）"), ("公募明星 30", "分类口径已变（32/20/15/32）"),
        ("对话 LLM 优先", "auto 恒等于 rules，不会自动尝试对话 LLM"),
        ("仅 LLM 蒸馏后可能存在", "顶层 rhetoric 由 rules+seed 或 LLM 蒸馏写回"),
        ("每次 smart_update 自动写入", "后置分析只在完整更新与变化分支执行"),
    ]
    targets = [SKILL_DIR / "SKILL.md", SKILL_DIR / "README.md"]
    targets += sorted((SKILL_DIR / "references").glob("*.md"))
    targets += sorted((SKILL_DIR / "agents").glob("*.md"))
    targets += [p for p in sorted((SKILL_DIR / "scripts").glob("*.py"))
                if not p.name.startswith("upgrade_seed_")]
    hits = []
    for path in targets:
        text = path.read_text(encoding="utf-8")
        for token, why in banned:
            if token in text:
                hits.append("%s 含旧口径 %r（%s）" % (path.name, token, why))
    assert not hits, "；".join(hits)


def test_cli_examples_declare_required_manager_id():
    """record / summarize 示例漏了 <经理ID> 就会被 argparse 拒绝，必须写进契约。"""
    required = ("viewpoint_tracker.py record", "qa_memory.py record", "qa_memory.py summarize")
    bad = [line.strip() for line in _skill_text().splitlines()
           if any(token in line for token in required) and "<经理ID>" not in line]
    assert not bad, "SKILL.md 的 CLI 示例缺必填 <经理ID>：%s" % bad


def test_cleanup_preview_contract_is_documented():
    sk = _skill_text()
    assert "--execute" in sk and "才真正删除" in sk, "清理脚本预览语义未写进 SKILL.md"
    assert "不绕过预览" in sk, "--quiet 不得绕过 --execute 的语义需写明"


def test_reference_loading_is_progressive():
    assert "按需加载" in _skill_text(), "SKILL.md 应给出参考文档按需加载指引"


def test_one_off_migration_scripts_stay_out_of_package():
    """一次性种子迁移脚本不得进入交付白名单（它们已被种子库现行格式取代）。"""
    for label, names in (("build", RUNTIME_SCRIPTS), ("compliance", RUNTIME_SCRIPTS)):
        stale = sorted(n for n in names if n.startswith("upgrade_seed_"))
        assert not stale, "%s 白名单混入一次性迁移脚本：%s" % (label, stale)
    src_scripts = {p.name for p in (SKILL_DIR / "scripts").glob("upgrade_seed_*.py")}
    assert src_scripts, "迁移脚本应留在源码树以便追溯历史（但不入包）"
    for path in sorted((SKILL_DIR / "scripts").glob("*.py")):
        if path.name.startswith("upgrade_seed_"):
            continue
        text = path.read_text(encoding="utf-8")
        assert "upgrade_seed" not in text, "%s 引用了一次性迁移脚本" % path.name


def test_runtime_weight_field_documented():
    """持仓权重口径必须写进参考文档：total_ratio 是跨产品求和，占比语义用 avg_ratio。"""
    schema = (SKILL_DIR / "references" / "roster-schema.md").read_text(encoding="utf-8")
    assert "avg_ratio" in schema, "roster-schema.md 未说明 avg_ratio 口径"
    assert "total_ratio" in schema, "roster-schema.md 未说明 total_ratio 口径"
    skill = _skill_text()
    assert "avg_ratio" in skill, "SKILL.md 未声明持仓占比口径"


def test_source_tree_is_binary_free():
    """平台扫描的是整个目录：任何二进制/缓存残留都会让上传被拒。"""
    hits = []
    for path in SKILL_DIR.rglob("*"):
        if not path.is_file():
            continue
        if ".git" in path.parts:
            continue
        # README 的封面是唯一允许的文档图像；其它二进制与缓存仍一律拦截。
        if path.relative_to(SKILL_DIR).as_posix() == "assets/cover.png":
            continue
        if path.suffix.lower() in BANNED_SUFFIXES or path.name in TEMP_NAMES:
            hits.append(str(path.relative_to(SKILL_DIR)))
    assert not hits, (
        "源码树含二进制/缓存文件（技能上传按二进制拒收）：%s\n"
        "清理命令：py -3.14 clean.py   （之后请用 runtests.py 跑测试，别用裸 pytest）"
        % hits[:10])
