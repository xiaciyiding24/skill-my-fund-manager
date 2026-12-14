# -*- coding: utf-8 -*-
"""clean.py — 上传前清理源码树的缓存与临时文件。

只清缓存/临时产物，不动 data/ 下的用户数据（名单、档案、导出、历史）。
需要核对是否干净时用 --check（有残留则退出码 1）。
"""
from __future__ import annotations

import os
import shutil
import sys

sys.dont_write_bytecode = True
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = os.path.dirname(os.path.abspath(__file__))
CACHE_DIRS = {"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
              ".coverage", ".git", "__MACOSX"}
TEMP_SUFFIX = (".pyc", ".pyo", ".log", ".tmp", ".swp")
TEMP_NAMES = {".DS_Store", "Thumbs.db", "desktop.ini"}


def scan():
    hits = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        for d in dirnames:
            if d in CACHE_DIRS:
                hits.append(os.path.relpath(os.path.join(dirpath, d), ROOT))
        for fn in filenames:
            if fn.endswith(TEMP_SUFFIX) or fn in TEMP_NAMES:
                hits.append(os.path.relpath(os.path.join(dirpath, fn), ROOT))
    return hits


def clean():
    removed, stuck = [], []
    for dirpath, dirnames, filenames in os.walk(ROOT, topdown=False):
        for d in list(dirnames):
            if d in CACHE_DIRS:
                target = os.path.join(dirpath, d)
                shutil.rmtree(target, ignore_errors=True)
                (removed if not os.path.exists(target) else stuck).append(
                    os.path.relpath(target, ROOT))
        for fn in filenames:
            if fn.endswith(TEMP_SUFFIX) or fn in TEMP_NAMES:
                target = os.path.join(dirpath, fn)
                try:
                    os.remove(target)
                except OSError as exc:
                    stuck.append("%s（%s）" % (os.path.relpath(target, ROOT), exc.strerror))
                else:
                    removed.append(os.path.relpath(target, ROOT))
    return removed, stuck


def main(argv):
    if "--check" in argv:
        hits = scan()
        if hits:
            print("❌ 发现 %d 项缓存/临时残留：" % len(hits))
            for item in hits:
                print("   - %s" % item)
            return 1
        print("✅ 源码树干净：无缓存/临时残留")
        return 0

    removed, stuck = clean()
    print("✅ 已清理 %d 项缓存/临时文件" % len(removed))
    for item in removed:
        print("   - %s" % item)
    if stuck:
        print("⚠ %d 项清不掉（可能被进程占用）：" % len(stuck))
        for item in stuck:
            print("   - %s" % item)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
