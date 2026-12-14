# -*- coding: utf-8 -*-
"""pytest 全局装置：测试只在一次性目录里读写，源码树保持零产物。

各测试文件通过 ``__file__`` 定位 scripts/ 与 data/ 读取真实种子库；
但导出、备份、名单、进度这类会写盘的用例必须落在临时目录。

顺序是这里唯一的要害：``_common`` 在导入时就把 ``MY_FUND_MANAGER_DATA_DIR``
读成模块常量，所以环境变量必须先设好、再导入，且只能导入一次。
先导入再设变量是无效的——第二次 ``import _common`` 只会命中 sys.modules 缓存，
测试就会写进包内 ``data/``（名单、档案、exports 全被污染）。
测试不得删除并重导 ``_common``，否则会破坏模块单例身份；下面的 setattr 是第二道闸，
保证任何模块对象都不会指回包内 data/。"""
import atexit
import os
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

sys.dont_write_bytecode = True

SKILL_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = SKILL_DIR / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

_TMP_ROOT = tempfile.mkdtemp(prefix="my-fund-manager-pytest-")
_TMP_DATA = os.path.join(_TMP_ROOT, "data")
os.environ["MY_FUND_MANAGER_DATA_DIR"] = _TMP_DATA

import _common  # noqa: E402

_common.DATA_DIR = _TMP_DATA
_common.MANAGERS_DIR = os.path.join(_TMP_DATA, "managers")
_common.PROGRESS_DIR = os.path.join(_TMP_DATA, "progress")
_common.EXPORTS_DIR = os.path.join(_TMP_DATA, "exports")
_common.ROSTER_PATH = os.path.join(_TMP_DATA, "roster.json")
for _d in (_TMP_DATA, _common.MANAGERS_DIR, _common.PROGRESS_DIR, _common.EXPORTS_DIR):
    os.makedirs(_d, exist_ok=True)

assert not os.path.abspath(_common.DATA_DIR).startswith(str(SKILL_DIR / "data")), \
    "测试运行期数据必须落在包外，当前指向 %s" % _common.DATA_DIR

for _name in ("famous_managers_2025_2026.json", "manager_index.json"):
    _src = SKILL_DIR / "data" / _name
    if _src.is_file():
        shutil.copy2(_src, os.path.join(_TMP_DATA, _name))

atexit.register(shutil.rmtree, _TMP_ROOT, True)


@pytest.fixture(autouse=True)
def _run_in_tmp(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

# LOGGING_AND_COMMENTS_DECISIONS: 测试初始化不打印业务日志；路径隔离失败直接断言，避免误写源码树。
