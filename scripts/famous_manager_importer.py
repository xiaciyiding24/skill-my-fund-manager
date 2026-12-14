#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
知名基金经理种子库导入器 — 按需导入
====================================
从 `data/famous_managers_2025_2026.json` 读取知名基金经理种子库（公募明星/私募百亿/QDII海外/当红经理），
按需导入到 `data/roster.json`（用户跟踪名单），并可将种子库的四维画像（投资风格 / 投资目标 / 代表性重仓 / 标志性话术）
写入经理档案，供蒸馏引擎与话术复刻答疑使用；导入后可自动补全 ID 并抓取实时数据。

设计原则（对齐 skill 零配置哲学）：
- **按需导入**：种子库是"可选知名经理清单"，不自动全量加载；用户可一键导入全部、按类别导入、或单个导入。
- **自动补全 ID**：种子库中 id 为空的条目，导入时通过 `manager_search` 按 姓名+公司 自动补全。
- **可选联网抓取**：`import_and_fetch` 在导入后调用 `monthly_updater.update_one` 抓取重仓/策略/业绩并蒸馏；
  东方财富不可达时仅使用已缓存数据，不报错。
- **不覆盖用户数据**：已在 roster 中的经理默认跳过（除非 --force）。

用法：
    python scripts/famous_manager_importer.py list [分类]        # 查看种子库（可按分类过滤）
    python scripts/famous_manager_importer.py knowledge <姓名>   # 查看某经理的四维画像（风格/目标/重仓/话术）
    python scripts/famous_manager_importer.py import_all         # 一键导入全部知名经理（自动补全ID）
    python scripts/famous_manager_importer.py import_category 公募明星
    python scripts/famous_manager_importer.py import_one <姓名> [--id X] [--fetch] [--force]
    python scripts/famous_manager_importer.py import_and_fetch <姓名>  # 导入+联网抓取实时数据+蒸馏

作者：skill-my-fund-manager
"""

import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime

# ---------------------------------------------------------------------------
# 路径常量
# ---------------------------------------------------------------------------
_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_SCRIPT_DIR)
SEED_PATH = os.path.join(_ROOT, "data", "famous_managers_2025_2026.json")

import _common
from roster_manager import MAX_MANAGERS

SEARCH_SCRIPT = os.path.join(_SCRIPT_DIR, "manager_search.py")
UPDATER_SCRIPT = os.path.join(_SCRIPT_DIR, "monthly_updater.py")

CATEGORIES = ["公募明星", "私募百亿", "QDII海外", "当红经理"]


# ---------------------------------------------------------------------------
# 工具函数
# ---------------------------------------------------------------------------
def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def load_roster():
    path = _common.ROSTER_PATH
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            try:
                roster = json.load(f)
            except json.JSONDecodeError:
                roster = None
        if isinstance(roster, dict):
            roster.setdefault("managers", [])
            roster.setdefault("meta", {})
            return roster
    return {"meta": {"version": 2, "last_update": "", "count": 0, "max": MAX_MANAGERS}, "managers": []}


def save_roster(roster):
    roster.setdefault("meta", {})
    roster["meta"]["count"] = len(roster.get("managers", []))
    roster["meta"]["max"] = _max_count(roster)
    roster["meta"]["last_update"] = _now()
    _common.write_json(_common.ROSTER_PATH, roster)


def _max_count(roster):
    return int(roster.get("meta", {}).get("max") or roster.get("max_count") or MAX_MANAGERS)


def load_seed():
    """读取知名基金经理种子库。"""
    if not os.path.exists(SEED_PATH):
        print(f"[ERR] 种子库不存在：{SEED_PATH}")
        sys.exit(1)
    with open(SEED_PATH, encoding="utf-8") as f:
        return json.load(f)


def _strip_html(text):
    """去除 HTML 标签（manager_search 返回的 FundName 可能含 <font> 高亮）。"""
    if not text:
        return ""
    return re.sub(r"<[^>]+>", "", str(text))


# Sub-H 至 Sub-O 需要从种子库继承的能力字段；旧版种子库缺字段时优雅降级。
CAPABILITY_FIELDS = (
    "investment_goals", "market_commentary_style", "product_analysis_approach",
    "advice_philosophy", "stock_selection_criteria", "portfolio_construction",
    "risk_management", "sector_allocation_approach", "entry_exit_criteria",
    "research_process", "decision_framework", "position_sizing",
    "performance_attribution_style",
)


def build_seed_knowledge(m):
    """把种子库条目转为写入经理档案的 seed_knowledge（四维画像 + 能力字段）。

    四维画像：投资风格 / 投资目标 / 代表性重仓 / 标志性话术。
    兼容旧版种子库（缺字段时优雅降级）。
    """
    rhetoric = m.get("rhetoric") or {}
    knowledge = {
        "source": "famous_managers_2025_2026.json",
        "imported_at": _now(),
        "manager_type": m.get("manager_type", "公募"),
        "category": m.get("category", ""),
        "status": m.get("status", "在任"),
        "tags": m.get("tags", []),
        "representative_fund": m.get("representative_fund", ""),
        "investment_style": m.get("investment_style", ""),
        "signature_holdings": m.get("signature_holdings", []),
        "rhetoric": {
            "phrases": rhetoric.get("phrases", []),
            "viewpoints": rhetoric.get("viewpoints", []),
            "style": rhetoric.get("style", ""),
        },
        "note": m.get("note", ""),
    }
    for field in CAPABILITY_FIELDS:
        if m.get(field):
            knowledge[field] = m[field]
    return knowledge


def render_profile_template(mid, name, company, seed_entry=None):
    """生成经理档案模板（data/managers/<id>.json 的标准结构）。"""
    return {
        "id": mid,
        "name": name,
        "company": company,
        "manager_type": (seed_entry or {}).get("manager_type", "公募"),
        "added_at": _now(),
        "funds": [],
        "bio": {},
        "all_holdings": [],
        "top_holdings": [],
        "investment_style": "",
        "viewpoint_human": {},
        "viewpoint_original": "",
        "performance": {},
        "strategy": [],
        "seed_knowledge": build_seed_knowledge(seed_entry) if seed_entry else None,
        "updated": {"holdings": "", "strategy": "", "performance": "", "viewpoint": ""},
    }


def _child_env():
    """子进程强制 UTF-8 标准流，避免中文 Windows 上 --json 输出解码失败。"""
    env = dict(os.environ)
    env.setdefault("PYTHONIOENCODING", "utf-8")
    return env


def resolve_manager_id(name, company, explicit_id=None, mtype="公募"):
    """确定经理ID：优先用显式ID；否则调用 manager_search 按 姓名+公司 自动补全。

    返回 (manager_id, source)；补全失败时返回 ("", "unresolved")。
    """
    if explicit_id:
        return str(explicit_id), "explicit"

    # 调用 manager_search.py 进行姓名+公司检索
    mode = "name" if mtype == "公募" else "private"
    try:
        result = subprocess.run(
            [sys.executable, SEARCH_SCRIPT, name, mode, "--json"],
            capture_output=True, text=True, timeout=30, encoding="utf-8",
            env=_child_env(),
        )
        if result.returncode == 0 and result.stdout.strip():
            data = json.loads(result.stdout)
            if isinstance(data, dict) and data.get("results"):
                candidates = data["results"]
                # 优先匹配公司名一致的条目
                for c in candidates:
                    c_company = _strip_html(c.get("company", ""))
                    c_name = _strip_html(c.get("name", ""))
                    if company and company[:2] in c_company and c_name == name:
                        return str(c.get("id", "")), "search+company"
                # 退而求其次：姓名完全匹配的第一条
                for c in candidates:
                    if _strip_html(c.get("name", "")) == name:
                        candidate_id = str(c.get("id", ""))
                        if candidate_id:
                            return candidate_id, "search+name"
    except (subprocess.TimeoutExpired, json.JSONDecodeError, UnicodeDecodeError, OSError):
        pass
    return "", "unresolved"


# ---------------------------------------------------------------------------
# 命令：list — 查看种子库
# ---------------------------------------------------------------------------
def do_list(seed, category_filter=None):
    managers = seed.get("managers", [])
    if category_filter:
        managers = [m for m in managers if m.get("category") == category_filter]

    meta = seed.get("meta", {})
    print(f"\n{'='*70}")
    print(f"  知名基金经理种子库 — {meta.get('description', '')}")
    print(f"  版本 v{meta.get('version', '?')}  更新 {meta.get('updated', '?')}  "
          f"共 {len(seed.get('managers', []))} 位（当前显示 {len(managers)} 位）")
    print(f"{'='*70}")

    cur_cat = None
    for m in managers:
        cat = m.get("category", "")
        if cat != cur_cat:
            cur_cat = cat
            print(f"\n  ▶ {cat}")
            print(f"  {'-'*64}")
        id_str = m.get("id") or "(导入时自动补全)"
        status = m.get("status", "")
        status_str = f" [{status}]" if status and status != "在任" else ""
        tags = "/".join(m.get("tags", []))
        style = m.get("investment_style", "")
        style_short = (style[:26] + "…") if len(style) > 26 else style
        print(f"    {m['name']}{status_str} | {m.get('company','')} | {tags} | ID:{id_str}")
        if style_short:
            print(f"        风格：{style_short}")

    print(f"\n  导入命令：python scripts/famous_manager_importer.py import_all")
    print(f"  查看画像：python scripts/famous_manager_importer.py knowledge <姓名>\n")


# ---------------------------------------------------------------------------
# 命令：knowledge — 查看某经理四维画像（风格/目标/重仓/话术）
# ---------------------------------------------------------------------------
def _find_seed_entry(seed, name):
    for m in seed.get("managers", []):
        if m.get("name") == name:
            return m
    # 退而求其次：包含匹配
    hits = [m for m in seed.get("managers", []) if name in m.get("name", "")]
    return hits[0] if len(hits) == 1 else (hits[0] if hits else None)


def do_knowledge(seed, name):
    m = _find_seed_entry(seed, name)
    if not m:
        print(f"[WARN] 种子库中未找到 '{name}'。可先执行 list 查看，或用 manager_search 全市场检索。")
        return

    roster = load_roster()
    in_roster = any(r["name"] == m["name"] for r in roster.get("managers", []))

    print(f"\n{'='*70}")
    print(f"  {m['name']} · {m.get('company','')}  "
          f"（{m.get('manager_type','')} / {m.get('category','')} / {m.get('status','在任')}）")
    print(f"{'='*70}")
    print(f"  🏷  标签：{'/'.join(m.get('tags', []))}")
    if m.get("representative_fund"):
        print(f"  💼 代表产品：{m.get('representative_fund')}")

    print(f"\n  🧬 投资风格")
    print(f"     {m.get('investment_style', '(暂无)')}")

    print(f"\n  📊 代表性重仓（标志性持仓，非实时；实时十大重仓请执行更新后查看）")
    holdings = m.get("signature_holdings", [])
    if holdings:
        for i, h in enumerate(holdings, 1):
            print(f"     {i:>2}. {h}")
    else:
        print("     (暂无)")

    rh = m.get("rhetoric") or {}
    print(f"\n  💬 标志性话术")
    if rh.get("phrases"):
        print(f"     口头禅/概念：{' · '.join(rh['phrases'])}")
    if rh.get("viewpoints"):
        print(f"     代表观点：")
        for v in rh["viewpoints"]:
            print(f"       - {v}")
    if rh.get("style"):
        print(f"     沟通风格：{rh['style']}")

    if m.get("note"):
        print(f"\n  📌 备注：{m.get('note')}")

    print(f"\n  状态：{'✅ 已在跟踪名单' if in_roster else '⬜ 未导入'}")
    if not in_roster:
        print(f"  导入并抓取实时数据：python scripts/famous_manager_importer.py import_and_fetch {m['name']}")
    print()


# ---------------------------------------------------------------------------
# 命令：import — 导入到 roster
# ---------------------------------------------------------------------------
def do_import_category(seed, category, fetch=False, force=False):
    managers = [m for m in seed.get("managers", []) if m.get("category") == category]
    if not managers:
        print(f"[WARN] 分类 '{category}' 无匹配。可选：{CATEGORIES}")
        return
    print(f"\n导入分类【{category}】共 {len(managers)} 位…")
    for m in managers:
        do_import_one(seed, m["name"], fetch=fetch, force=force, quiet=True)


def do_import_all(seed, fetch=False, force=False):
    total = len(seed.get("managers", []))
    print(f"\n一键导入全部知名基金经理（{total} 位）…")
    print("提示：id 为空的条目将调用 manager_search 联网补全，可能耗时。\n")
    for m in seed.get("managers", []):
        do_import_one(seed, m["name"], fetch=fetch, force=force, quiet=True)


def do_import_one(seed, name, explicit_id=None, fetch=False, force=False, quiet=False):
    # 在种子库中查找
    entry = None
    for m in seed.get("managers", []):
        if m["name"] == name:
            entry = m
            break
    if not entry:
        if not quiet:
            print(f"[ERR] 种子库中未找到 '{name}'。用 list 查看可用经理。")
        return

    roster = load_roster()
    existing = {r["name"] for r in roster.get("managers", [])}
    if name in existing and not force:
        if not quiet:
            print(f"[SKIP] {name} 已在名单中（--force 可覆盖）")
        return

    max_count = _max_count(roster)
    if len(roster["managers"]) >= max_count and name not in existing:
        print(f"[ERR] 名单已满（{max_count}人），请先移除部分经理。")
        return

    mtype = entry.get("manager_type", "公募")
    company = entry.get("company", "")
    # 用户显式 --id 优先于种子库预填 ID，保证手动覆盖真的生效。
    seed_id = explicit_id or entry.get("id")

    # 自动补全 ID
    mid, source = resolve_manager_id(name, company, explicit_id=seed_id, mtype=mtype)
    if not mid:
        # 中文名不能剥成空串后共用同一个 ID；用稳定短哈希保证离线导入也能一人一档。
        slug = re.sub(r"[^0-9A-Za-z]", "", name)[:12] or "mgr"
        digest = hashlib.md5(f"{name}|{company}".encode("utf-8")).hexdigest()[:8]
        mid = f"pending_{slug}_{digest}"
        if not quiet:
            print(f"[WARN] {name} 无法补全ID（网络不可达？），标记为 {mid}，可稍后重试。")

    # 加入 roster
    if name in existing and force:
        roster["managers"] = [r for r in roster["managers"] if r["name"] != name]
    roster["managers"].append({
        "id": mid,
        "name": name,
        "company": company,
        "manager_type": mtype,
        "category": entry.get("category", ""),
        "source": "seed_import",
        "added_at": _now(),
    })
    save_roster(roster)

    # 创建/更新经理档案（写入四维画像与能力字段）
    profile_path = _common.manager_path(mid)
    if not os.path.exists(profile_path) or force:
        profile = render_profile_template(mid, name, company, seed_entry=entry)
        _common.write_json(profile_path, profile)

    if not quiet:
        print(f"[OK] 导入 {name}（{company}）ID={mid} [{source}]，已写入投资风格/投资目标/代表性重仓/话术画像")

    # 可选：联网抓取实时数据
    if fetch:
        fetch_live_data(mid, name, quiet=quiet)


def fetch_live_data(mid, name, quiet=False):
    """调用 monthly_updater.update_one 抓取重仓/策略/业绩并蒸馏。"""
    if mid.startswith("pending_"):
        if not quiet:
            print(f"[SKIP] {name} ID未补全，跳过抓取。")
        return
    if not quiet:
        print(f"[FETCH] 正在抓取 {name}（ID={mid}）实时数据…")
    try:
        result = subprocess.run(
            [sys.executable, UPDATER_SCRIPT, "update_one", mid, "auto"],
            capture_output=True, text=True, timeout=180, encoding="utf-8",
            env=_child_env(),
        )
        if result.returncode == 0:
            if not quiet:
                print(f"[OK] {name} 实时数据抓取+蒸馏完成")
        else:
            if not quiet:
                print(f"[WARN] {name} 抓取未完全成功（可能网络受限），已保留种子库画像。")
                if result.stderr:
                    print(f"       {result.stderr[:200]}")
    except subprocess.TimeoutExpired:
        if not quiet:
            print(f"[WARN] {name} 抓取超时（180s），已保留种子库画像，可稍后重试。")
    except (OSError, UnicodeDecodeError) as e:
        if not quiet:
            print(f"[WARN] {name} 抓取失败：{e}")


def do_import_and_fetch(seed, name, explicit_id=None):
    do_import_one(seed, name, explicit_id=explicit_id, fetch=True, force=False, quiet=False)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main():
    args = sys.argv[1:]
    seed = load_seed()

    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return

    cmd = args[0]

    if cmd == "list":
        cat = args[1] if len(args) > 1 else None
        do_list(seed, cat)

    elif cmd == "knowledge":
        if len(args) < 2:
            print("[ERR] 用法：knowledge <姓名>")
            return
        do_knowledge(seed, args[1])

    elif cmd == "import_all":
        fetch = "--fetch" in args
        force = "--force" in args
        do_import_all(seed, fetch=fetch, force=force)

    elif cmd == "import_category":
        if len(args) < 2:
            print(f"[ERR] 用法：import_category <分类>  可选：{CATEGORIES}")
            return
        fetch = "--fetch" in args
        force = "--force" in args
        do_import_category(seed, args[1], fetch=fetch, force=force)

    elif cmd == "import_one":
        if len(args) < 2:
            print("[ERR] 用法：import_one <姓名> [--id X] [--fetch] [--force]")
            return
        name = args[1]
        explicit_id = None
        if "--id" in args:
            pos = args.index("--id")
            if pos + 1 >= len(args) or args[pos + 1].startswith("--"):
                print("[ERR] 用法：import_one <姓名> [--id X] [--fetch] [--force]；--id 后缺少 ID")
                return
            explicit_id = args[pos + 1]
        do_import_one(seed, name, explicit_id=explicit_id,
                      fetch="--fetch" in args, force="--force" in args)

    elif cmd == "import_and_fetch":
        if len(args) < 2:
            print("[ERR] 用法：import_and_fetch <姓名>")
            return
        do_import_and_fetch(seed, args[1])

    else:
        print(f"[ERR] 未知命令：{cmd}")
        print(__doc__)


if __name__ == "__main__":
    main()

# LOGGING_AND_COMMENTS_DECISIONS: 导入进度走 stdout，网络与写盘异常沿用共享 stderr 日志；不记录凭证或完整档案。
