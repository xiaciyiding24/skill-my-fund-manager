# -*- coding: utf-8 -*-
"""包内 data/ 泄漏守卫（文件名 test_zz_* 保证在其余用例之后运行）。

conftest 把运行期数据指到包外临时目录，但任何一处顺序写错、或某个用例自己
把 ``_common.DATA_DIR`` 改回包内，都会把名单、经理档案、导出表写进交付包——
上一版 conftest 就是这样污染了 ``data/roster.json``。

本文件在收集阶段（所有用例跑之前）给包内 ``data/`` 拍快照，跑完后比对：
新增文件、被改写的文件都会让这里失败，并把肇事者指向"某个用例没做隔离"。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def _snapshot():
    out = {}
    if not DATA_DIR.is_dir():
        return out
    for p in sorted(DATA_DIR.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(DATA_DIR).as_posix()
        if "__pycache__" in rel:
            continue
        digest = hashlib.sha256(p.read_bytes()).hexdigest()[:16]
        out[rel] = (p.stat().st_size, digest)
    return out


_AT_COLLECTION = _snapshot()


def test_package_data_dir_untouched_by_suite():
    now = _snapshot()
    added = sorted(set(now) - set(_AT_COLLECTION))
    removed = sorted(set(_AT_COLLECTION) - set(now))
    changed = sorted(k for k in set(now) & set(_AT_COLLECTION) if now[k] != _AT_COLLECTION[k])
    problem = []
    if added:
        problem.append("新增: " + ", ".join(added))
    if changed:
        problem.append("被改写: " + ", ".join(changed))
    if removed:
        problem.append("被删除: " + ", ".join(removed))
    assert not problem, (
        "用例把运行期数据写进了交付包 data/（%s）。"
        "请在该用例里用临时目录（conftest 已把 _common 的运行期路径指到包外；"
        "自行改常量时要恢复，或设置 MY_FUND_MANAGER_DATA_DIR）。" % "；".join(problem)
    )


def test_common_runtime_paths_stay_outside_package():
    import sys
    sys.path.insert(0, str(DATA_DIR.parent / "scripts"))
    import _common

    pkg_data = str(DATA_DIR.resolve())
    for name in ("DATA_DIR", "MANAGERS_DIR", "PROGRESS_DIR", "EXPORTS_DIR", "ROSTER_PATH"):
        value = str(getattr(_common, name))
        assert not value.startswith(pkg_data), "%s 指向包内 data/：%s" % (name, value)
