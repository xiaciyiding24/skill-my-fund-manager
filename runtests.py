# -*- coding: utf-8 -*-
"""runtests.py — 唯一干净的测试入口。

必须在启动 pytest **之前**设置 PYTHONDONTWRITEBYTECODE，否则 conftest.py 与 scripts/
会当场生成 __pycache__/*.pyc 留在源码树里（平台按二进制拒收，构建闸也会报不干净）。
顺带关掉 pytest 的 cacheprovider，避免 .pytest_cache。

用法（技能目录内）：py -3.14 runtests.py [额外的 pytest 参数]
"""
from __future__ import annotations

import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))


def main(argv):
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    cmd = [sys.executable, "-m", "pytest", "-p", "no:cacheprovider"]
    # pytest.ini 的 addopts 已含 -q，这里不再叠加（叠成 -qq 会吞掉通过数汇总）
    cmd.extend(argv)
    try:
        return subprocess.call(cmd, cwd=ROOT, env=env)
    except PermissionError:
        # 安全沙箱禁止启动子进程（WinError 5）：回退进程内 pytest，行为等价且同样不落缓存。
        print("[runtests] 环境禁止启动子进程，回退为进程内 pytest")
        os.chdir(ROOT)
        sys.dont_write_bytecode = True
        import pytest
        return pytest.main(["-p", "no:cacheprovider"] + list(argv))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
