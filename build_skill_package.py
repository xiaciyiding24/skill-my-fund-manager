# -*- coding: utf-8 -*-
"""build_skill_package.py — 构建 my-fund-manager 纯技能上传包。

产物：单一顶层 my-fund-manager/，根 SKILL.md，仅运行脚本、参考文档、种子库与索引。
约束：≤3MB、零二进制、目录不超过两级、不含测试/README/专家清单/运行期数据。
默认在构建后解压到包外临时目录，执行 MCP 与 CLI 冒烟，并复查零残留。

用法：
    py -3.14 build_skill_package.py
    py -3.14 build_skill_package.py --check
    py -3.14 build_skill_package.py --clean
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import tempfile
import zipfile

sys.dont_write_bytecode = True
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

NAME = "my-fund-manager"
BANNED_DIRS = {"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".git", "__MACOSX"}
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
PACKAGED_DATA = {"famous_managers_2025_2026.json", "manager_index.json"}

ROOT = os.path.dirname(os.path.abspath(__file__))
EXPERT_SKILL_ROOT = os.path.join(ROOT, "skills", NAME)
SOURCE_SKILL_ROOT = EXPERT_SKILL_ROOT if os.path.isdir(EXPERT_SKILL_ROOT) else ROOT
OUT_DIR = os.path.join(ROOT, "dist") if SOURCE_SKILL_ROOT != ROOT else os.path.join(os.path.dirname(ROOT), "dist", NAME)
MAX_BYTES = 3 * 1024 * 1024
ALLOWED_EXT = {".py", ".md", ".json"}


def parse_frontmatter(text, label="SKILL.md"):
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("%s 必须以 --- 开始" % label)
    closing = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if closing is None:
        raise ValueError("%s 的 --- 未闭合" % label)
    result = {}
    index = 1
    while index < closing:
        line = lines[index]
        if not line.strip() or line.lstrip().startswith("#") or line[:1].isspace():
            index += 1
            continue
        key, separator, raw = line.partition(":")
        if not separator:
            raise ValueError("%s frontmatter 存在非法行：%s" % (label, line))
        key = key.strip()
        raw = raw.strip()
        index += 1
        if key in result:
            raise ValueError("%s frontmatter 键重复：%s" % (label, key))
        if raw in {">", "|"}:
            chunks = []
            while index < closing and (not lines[index].strip() or lines[index][:1].isspace()):
                chunks.append(lines[index].strip())
                index += 1
            result[key] = (" " if raw == ">" else "\n").join(chunks)
        elif raw.startswith('"'):
            result[key] = json.loads(raw)
        elif raw.startswith("'") and raw.endswith("'"):
            result[key] = raw[1:-1].replace("''", "'")
        elif raw.startswith(("[", "{")):
            result[key] = json.loads(raw)
        else:
            result[key] = raw
    return result


def clean_skill_source():
    removed = []
    for dirpath, dirnames, filenames in os.walk(SOURCE_SKILL_ROOT, topdown=False):
        for dirname in list(dirnames):
            if dirname in BANNED_DIRS:
                target = os.path.join(dirpath, dirname)
                shutil.rmtree(target, ignore_errors=True)
                if not os.path.exists(target):
                    removed.append(os.path.relpath(target, SOURCE_SKILL_ROOT))
        for filename in filenames:
            if filename.endswith((".pyc", ".pyo", ".log", ".tmp")):
                target = os.path.join(dirpath, filename)
                try:
                    os.remove(target)
                except OSError:
                    continue
                removed.append(os.path.relpath(target, SOURCE_SKILL_ROOT))
    return removed


def assemble(staging):
    shutil.copy2(os.path.join(SOURCE_SKILL_ROOT, "SKILL.md"), os.path.join(staging, "SKILL.md"))
    for dirname, names in (("scripts", RUNTIME_SCRIPTS), ("references", REFERENCE_FILES)):
        target_dir = os.path.join(staging, dirname)
        os.makedirs(target_dir)
        for name in sorted(names):
            shutil.copy2(os.path.join(SOURCE_SKILL_ROOT, dirname, name), os.path.join(target_dir, name))
    data_dir = os.path.join(staging, "data")
    os.makedirs(data_dir)
    for name in sorted(PACKAGED_DATA):
        shutil.copy2(os.path.join(SOURCE_SKILL_ROOT, "data", name), os.path.join(data_dir, name))


def validate(staging):
    checks = []
    with open(os.path.join(staging, "SKILL.md"), encoding="utf-8") as handle:
        skill_text = handle.read()
    frontmatter = parse_frontmatter(skill_text, "SKILL.md")
    for key in ("name", "display_name", "display_name_en", "description", "description_zh",
                "description_en", "version", "author"):
        if not frontmatter.get(key):
            raise AssertionError("SKILL.md 缺字段：%s" % key)
    if frontmatter["name"] != NAME:
        raise AssertionError("SKILL.md name 与目录不一致：%s" % frontmatter["name"])
    if not re.fullmatch(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)", str(frontmatter["version"])):
        raise AssertionError("SKILL.md version 必须为语义化版本：%r" % frontmatter["version"])
    if len(skill_text.splitlines()) > 450:
        raise AssertionError("SKILL.md 超过 450 行")
    checks.append(("SKILL frontmatter 与行数", "OK"))

    expected = {"SKILL.md"}
    for dirname, names in (("scripts", RUNTIME_SCRIPTS), ("references", REFERENCE_FILES), ("data", PACKAGED_DATA)):
        for name in names:
            expected.add("%s/%s" % (dirname, name))
    actual = set()
    odd = []
    deep = []
    for dirpath, _, filenames in os.walk(staging):
        for filename in filenames:
            full = os.path.join(dirpath, filename)
            rel = os.path.relpath(full, staging).replace(os.sep, "/")
            actual.add(rel)
            if os.path.splitext(filename)[1].lower() not in ALLOWED_EXT:
                odd.append(rel)
            if rel.count("/") > 1:
                deep.append(rel)
    if actual != expected:
        raise AssertionError("技能包成员不符：多=%s 少=%s" % (sorted(actual - expected), sorted(expected - actual)))
    if odd:
        raise AssertionError("技能包含非文本文件：%s" % odd)
    if deep:
        raise AssertionError("技能包目录超过两级：%s" % deep)
    checks.append(("成员白名单", "%d 个文件" % len(actual)))
    checks.append(("零二进制与两级目录", "OK"))
    return checks, frontmatter["version"]


def verify_zip(zip_path):
    with zipfile.ZipFile(zip_path) as archive:
        bad = archive.testzip()
        if bad:
            raise AssertionError("zip 内部文件损坏：%s" % bad)
        names = [name for name in archive.namelist() if not name.endswith("/")]
        roots = {name.split("/")[0] for name in names}
        if roots != {NAME}:
            raise AssertionError("zip 顶层目录必须唯一且为 %s，实际：%s" % (NAME, roots))
        if "%s/SKILL.md" % NAME not in names:
            raise AssertionError("zip 根目录缺 SKILL.md")
        forbidden = [name for name in names if "/tests/" in name or name.endswith("/README.md")
                     or name.endswith("/roster.json") or "/data/managers/" in name
                     or os.path.splitext(name)[1].lower() not in ALLOWED_EXT]
        if forbidden:
            raise AssertionError("zip 含禁项：%s" % forbidden[:8])
    size = os.path.getsize(zip_path)
    if size > MAX_BYTES:
        raise AssertionError("技能包超过 3MB：%.2fMB" % (size / 1048576))
    return size


def _run(command, cwd, env):
    import subprocess

    result = subprocess.run(
        command, cwd=cwd, env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=90,
    )
    if result.returncode:
        raise RuntimeError("冒烟失败：%s\n%s\n%s" % (command, result.stdout[-3000:], result.stderr[-3000:]))
    return result


def smoke_extracted(package_root, verify_parent):
    runtime_dir = os.path.join(verify_parent, "runtime-data")
    os.makedirs(runtime_dir)
    env = dict(os.environ)
    env["MY_FUND_MANAGER_DATA_DIR"] = runtime_dir
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    scripts = os.path.join(package_root, "scripts")

    result = _run([sys.executable, "-B", os.path.join(scripts, "mcp_server.py"), "--check"], package_root, env)
    payload = json.loads(result.stdout)
    if payload.get("server") != NAME or len(payload.get("tools", [])) != 12:
        raise AssertionError("MCP --check 输出不符合预期：%s" % payload)
    if os.path.abspath(payload.get("data_dir", "")) != os.path.abspath(runtime_dir):
        raise AssertionError("MCP 未跟随 MY_FUND_MANAGER_DATA_DIR：%s" % payload.get("data_dir"))

    result = _run([sys.executable, "-B", os.path.join(scripts, "famous_manager_importer.py"), "list", "公募明星"],
                  package_root, env)
    if "张坤" not in result.stdout:
        raise AssertionError("种子库 CLI 冒烟未返回张坤")
    _run([sys.executable, "-B", os.path.join(scripts, "monthly_updater.py"), "status"], package_root, env)
    if not os.path.isfile(os.path.join(runtime_dir, "runtime_status.json")):
        raise AssertionError("运行状态未写入外部数据目录")

    leftovers = []
    for dirpath, dirnames, filenames in os.walk(package_root):
        for dirname in dirnames:
            if dirname in BANNED_DIRS:
                leftovers.append(os.path.relpath(os.path.join(dirpath, dirname), package_root))
        for filename in filenames:
            if filename.endswith((".pyc", ".pyo", ".log", ".tmp")):
                leftovers.append(os.path.relpath(os.path.join(dirpath, filename), package_root))
    data_dir = os.path.join(package_root, "data")
    if leftovers:
        raise AssertionError("技能包冒烟后留下缓存：%s" % leftovers[:8])
    if set(os.listdir(data_dir)) != PACKAGED_DATA:
        raise AssertionError("技能包冒烟后运行期数据泄漏：%s" % sorted(os.listdir(data_dir)))
    return "MCP + 种子 CLI + 运行状态隔离"


def _write_zip(staging, zip_path):
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for dirpath, _, filenames in os.walk(staging):
            for filename in filenames:
                full = os.path.join(dirpath, filename)
                rel = os.path.relpath(full, staging).replace(os.sep, "/")
                archive.write(full, "%s/%s" % (NAME, rel))


def main(argv=None):
    parser = argparse.ArgumentParser(description="构建 my-fund-manager 纯技能上传包")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="只组装并静态校验")
    mode.add_argument("--clean", action="store_true", help="只清理技能源目录缓存")
    mode.add_argument("--test", action="store_true", help="只运行源目录全量测试")
    args = parser.parse_args(argv)

    if args.clean:
        print("清理完成：%d 项" % len(clean_skill_source()))
        return 0

    if args.test:
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        result = _run(
            [sys.executable, "-B", "-m", "pytest", "-p", "no:cacheprovider"],
            SOURCE_SKILL_ROOT, env,
        )
        print("源目录全量测试通过：%s" % result.stdout.strip().splitlines()[-1])
        return 0

    os.makedirs(OUT_DIR, exist_ok=True)
    staging_parent = tempfile.mkdtemp(prefix="mfm-skill-build-", dir=OUT_DIR)
    verify_parent = None
    temp_zip = None
    try:
        staging = os.path.join(staging_parent, NAME)
        os.makedirs(staging)
        assemble(staging)
        checks, version = validate(staging)
        print("① 技能包静态自检通过：%d 项" % len(checks))
        if args.check:
            for name, detail in checks:
                print("   - %s：%s" % (name, detail))
            return 0

        fd, temp_zip = tempfile.mkstemp(prefix=".mfm-skill-", suffix=".zip", dir=OUT_DIR)
        os.close(fd)
        _write_zip(staging, temp_zip)
        size = verify_zip(temp_zip)
        print("② zip 结构与体积校验通过：%.2fMB" % (size / 1048576))

        verify_parent = tempfile.mkdtemp(prefix="mfm-skill-verify-", dir=OUT_DIR)
        with zipfile.ZipFile(temp_zip) as archive:
            archive.extractall(verify_parent)
        summary = smoke_extracted(os.path.join(verify_parent, NAME), verify_parent)
        checks.append(("解压副本冒烟", summary))
        print("③ 解压副本冒烟通过：%s" % summary)

        final_zip = os.path.join(OUT_DIR, "%s-v%s.zip" % (NAME, version))
        os.replace(temp_zip, final_zip)
        temp_zip = None
        print("✅ 技能包构建完成：%s（%d 个文件，%.2fMB）" % (final_zip, len(RUNTIME_SCRIPTS) + len(REFERENCE_FILES) + len(PACKAGED_DATA) + 1, os.path.getsize(final_zip) / 1048576))
        for name, detail in checks:
            print("   - %s：%s" % (name, detail))
        return 0
    finally:
        shutil.rmtree(staging_parent, ignore_errors=True)
        if verify_parent:
            shutil.rmtree(verify_parent, ignore_errors=True)
        if temp_zip and os.path.exists(temp_zip):
            os.remove(temp_zip)


if __name__ == "__main__":
    sys.exit(main())

# LOGGING_AND_COMMENTS_DECISIONS: 构建摘要走 stdout；子进程业务输出仅在失败时回显，避免淹没发布闸结果。
