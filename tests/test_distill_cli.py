# -*- coding: utf-8 -*-
"""distill_manager.py CLI 回归：对话 LLM 蒸馏结果的写回入口。

v5.0.0 之前 `apply_distill_result()` 只能靠导入函数调用，`task` 生成的任务没有
对应的 CLI 写回路径，LLM 蒸馏闭环断在这里。这里覆盖 apply 子命令的正常与失败分支。

测试分两层：
- 进程内层：直接调用 `distill_manager.main(argv)`，不启动子进程，在安全沙箱内也能跑；
- 子进程层：真实 `python distill_manager.py apply ...` 端到端（编码/退出码/stdout），
  环境禁止启动子进程（IDE 安全沙箱）时优雅跳过，进程内层已覆盖同等逻辑。
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPT = SKILL_DIR / "scripts" / "distill_manager.py"
SCRIPTS_DIR = SKILL_DIR / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

try:
    subprocess.run([sys.executable, "-c", "pass"], capture_output=True, timeout=15)
    _SUBPROCESS_OK = True
except PermissionError:
    _SUBPROCESS_OK = False

_SKIP_REASON = "环境禁止启动子进程（安全沙箱）；进程内等效测试已覆盖同等逻辑"


# ============================================================
# 进程内执行装置
# ============================================================

def _isolate(data_dir):
    """把 _common 的运行期常量切到测试目录，返回恢复函数。

    distill_manager 通过 _common.load_manager/save_manager 读写档案，
    这些函数动态读取 _common 常量，切常量即改道。
    """
    import _common
    keys = ("DATA_DIR", "MANAGERS_DIR", "PROGRESS_DIR", "EXPORTS_DIR", "ROSTER_PATH")
    original = {k: getattr(_common, k) for k in keys}
    data_dir = str(data_dir)
    for sub in ("managers", "progress", "exports"):
        os.makedirs(os.path.join(data_dir, sub), exist_ok=True)
    _common.DATA_DIR = data_dir
    _common.MANAGERS_DIR = os.path.join(data_dir, "managers")
    _common.PROGRESS_DIR = os.path.join(data_dir, "progress")
    _common.EXPORTS_DIR = os.path.join(data_dir, "exports")
    _common.ROSTER_PATH = os.path.join(data_dir, "roster.json")

    def restore():
        import _common
        for key, value in original.items():
            setattr(_common, key, value)

    return restore


def _run_inproc(args, data_dir, stdin=None):
    """进程内执行 distill_manager.main()，返回 (exit_code, stdout)。"""
    import distill_manager
    restore = _isolate(data_dir)
    out = io.StringIO()
    code = 0
    try:
        with patch.object(sys, "stdin", io.StringIO(stdin or "")), \
             contextlib.redirect_stdout(out):
            try:
                distill_manager.main(list(args))
            except SystemExit as exc:  # main 用 sys.exit(1) 报告用法/数据错误
                code = exc.code if isinstance(exc.code, int) else 1
    finally:
        restore()
    return code, out.getvalue()


def _profile(data_dir, mgr_id):
    path = Path(data_dir) / "managers" / ("%s.json" % mgr_id)
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


# ============================================================
# 进程内回归（无沙箱限制，始终运行）
# ============================================================

def test_apply_writes_result_from_file(tmp_path):
    result = {
        "bio": "我长期持有生意模式稳定的公司。",
        "viewpoint_human": "短期波动不改变企业内在价值。",
        "style_dna": {"决策框架": "好生意/好公司/好价格"},
        "rhetoric": {"phrases": ["长期主义"], "style": "内敛克制"},
        "engine": "llm",
    }
    payload = tmp_path / "result.json"
    payload.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")

    code, stdout = _run_inproc(["apply", "99000001", str(payload)], tmp_path)
    assert code == 0, stdout
    assert "蒸馏完成" in stdout

    mgr = _profile(tmp_path, "99000001")
    assert mgr["bio"] == result["bio"]
    assert mgr["style_dna"]["决策框架"] == "好生意/好公司/好价格"
    assert mgr["rhetoric"]["phrases"] == ["长期主义"]
    assert mgr["distill_engine"] == "llm"
    assert mgr["distill_date"]


def test_apply_reads_stdin_and_keeps_existing_fields(tmp_path):
    data_dir = tmp_path / "data"
    existing = {"id": "99000002", "name": "测试经理", "top_holdings": [{"code": "600519"}]}
    (Path(data_dir) / "managers").mkdir(parents=True)
    (Path(data_dir) / "managers" / "99000002.json").write_text(
        json.dumps(existing, ensure_ascii=False), encoding="utf-8")

    code, stdout = _run_inproc(
        ["apply", "99000002", "-"], data_dir,
        stdin=json.dumps({"specialty": "消费", "style_code": "VALUE-HIGH_CONC"}))
    assert code == 0, stdout

    mgr = _profile(data_dir, "99000002")
    assert mgr["name"] == "测试经理", "apply 不应丢已有档案字段"
    assert mgr["top_holdings"] == existing["top_holdings"]
    assert mgr["specialty"] == "消费"
    assert mgr["style_code"] == "VALUE-HIGH_CONC"
    assert mgr["distill_engine"] == "llm", "未指定 engine 时默认记为 llm"


def test_apply_rejects_invalid_json(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("这不是 JSON", encoding="utf-8")
    code, stdout = _run_inproc(["apply", "99000003", str(bad)], tmp_path)
    assert code == 1
    assert "不是合法 JSON" in stdout
    assert _profile(tmp_path, "99000003") is None


def test_apply_rejects_json_array(tmp_path):
    arr = tmp_path / "arr.json"
    arr.write_text('["bio", "x"]', encoding="utf-8")
    code, stdout = _run_inproc(["apply", "99000004", str(arr)], tmp_path)
    assert code == 1
    assert "必须是对象" in stdout


def test_apply_without_args_prints_usage(tmp_path):
    code, stdout = _run_inproc(["apply", "99000005"], tmp_path)
    assert code == 1
    assert "distill_manager.py apply" in stdout
    code, stdout = _run_inproc([], tmp_path)
    assert code == 1
    assert "apply" in stdout, "用法说明需包含 apply 子命令"


# ============================================================
# 真实子进程冒烟（环境允许时运行）
# ============================================================

def _run(args, data_dir, stdin=None):
    env = dict(os.environ)
    env["MY_FUND_MANAGER_DATA_DIR"] = str(data_dir)
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        [sys.executable, str(SCRIPT)] + list(args),
        cwd=str(SCRIPTS_DIR), env=env, input=stdin,
        capture_output=True, text=True, encoding="utf-8", timeout=60,
    )


@pytest.mark.skipif(not _SUBPROCESS_OK, reason=_SKIP_REASON)
def test_apply_subprocess_end_to_end(tmp_path):
    """子进程端到端：验证可执行入口、退出码与 UTF-8 stdout（沙箱内跳过）。"""
    result = {"bio": "我是子进程冒烟。", "viewpoint_human": "我认为长期有效。"}
    payload = tmp_path / "result.json"
    payload.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")

    proc = _run(["apply", "98000001", str(payload)], tmp_path)
    assert proc.returncode == 0, proc.stderr
    assert "蒸馏完成" in proc.stdout

    mgr = _profile(tmp_path, "98000001")
    assert mgr["bio"] == result["bio"]
    assert mgr["distill_engine"] == "llm"

# LOGGING_AND_COMMENTS_DECISIONS: 进程内层不打印业务日志；子进程层保留 stderr 于失败消息中。
