"""MCP 协议与子进程端到端测试。

协议层用进程内 `serve()`/`main()` 验证（安全沙箱内也能跑）；真实子进程端到端
在环境禁止启动子进程（IDE 安全沙箱）时优雅跳过。
"""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = SKILL_DIR / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import mcp_server

try:
    subprocess.run([sys.executable, "-c", "pass"], capture_output=True, timeout=15)
    _SUBPROCESS_OK = True
except PermissionError:
    _SUBPROCESS_OK = False

_SKIP_REASON = "环境禁止启动子进程（安全沙箱）；进程内等效测试已覆盖同等逻辑"


class _FakeIO:
    """替换 sys.stdin/stdout 的薄包装，serve() 只访问 .buffer。"""

    def __init__(self, buffer):
        self.buffer = buffer


def test_tool_registry_is_complete():
    names = {tool["name"] for tool in mcp_server.TOOLS}
    assert names == set(mcp_server.TOOL_FUNCTIONS)
    assert len(names) == 12
    assert all(tool["inputSchema"]["type"] == "object" for tool in mcp_server.TOOLS)


def test_seed_tools_are_read_only_and_searchable():
    result = mcp_server.search_seed_managers("张坤", limit=5)
    assert result["total"] >= 1
    assert result["managers"][0]["name"] == "张坤"
    profile = mcp_server.get_seed_manager("张坤")
    assert profile["investment_style"]
    assert profile["rhetoric"]["phrases"]


def test_manager_ids_are_sanitized(monkeypatch):
    captured = {}

    def fake_context(manager_id, question, top_k=2):
        captured["manager_id"] = manager_id
        return ""

    monkeypatch.setattr(mcp_server.qa_memory, "get_context_for_prompt", fake_context)
    mcp_server.get_qa_context("../../outside", "问题", top_k=1)
    assert "/" not in captured["manager_id"]
    assert ".." not in captured["manager_id"]


def test_data_status_falls_back_to_packaged_index(monkeypatch, tmp_path):
    monkeypatch.setattr(mcp_server._common, "DATA_DIR", str(tmp_path))
    status = mcp_server.get_data_status()
    # 与随包分发的索引文件保持一致（索引会定期刷新，避免硬编码人数导致误报）
    packaged = json.loads(
        Path(mcp_server._common.SKILL_ROOT, "data", "manager_index.json").read_text(encoding="utf-8")
    )
    assert status["manager_index"]["total"] == len(packaged["managers"])


def test_notifications_do_not_emit_responses():
    assert mcp_server.handle_request({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None


def test_mcp_check_mode_is_clean_json(tmp_path, monkeypatch, capsys):
    """进程内 --check：stdout 必须是纯 JSON，data_dir 跟随运行目录。"""
    data_dir = tmp_path / "runtime"
    monkeypatch.setattr(mcp_server._common, "DATA_DIR", str(data_dir))
    monkeypatch.setattr(sys, "argv", ["mcp_server.py", "--check"])
    code = mcp_server.main()
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["server"] == "my-fund-manager"
    assert len(payload["tools"]) == 12
    assert Path(payload["data_dir"]).resolve() == data_dir.resolve()


@pytest.mark.skipif(not _SUBPROCESS_OK, reason=_SKIP_REASON)
def test_mcp_check_mode_subprocess(tmp_path):
    """子进程 --check 冒烟：验证可执行入口与编码（沙箱内跳过）。"""
    import pytest
    data_dir = tmp_path / "runtime"
    env = os.environ.copy()
    env["MY_FUND_MANAGER_DATA_DIR"] = str(data_dir)
    result = subprocess.run(
        [sys.executable, "-B", str(SCRIPTS_DIR / "mcp_server.py"), "--check"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=20,
        env=env,
    )
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["server"] == "my-fund-manager"
    assert len(payload["tools"]) == 12
    assert Path(payload["data_dir"]).resolve() == data_dir.resolve()


def test_mcp_stdio_end_to_end(tmp_path, monkeypatch):
    """进程内 stdio 端到端：initialize → notification → tools/list → tools/call。"""
    data_dir = tmp_path / "runtime"
    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "get_data_status", "arguments": {}}},
    ]
    monkeypatch.setattr(mcp_server._common, "DATA_DIR", str(data_dir))
    stream_in = io.BytesIO("".join(json.dumps(item, ensure_ascii=False) + "\n" for item in requests).encode("utf-8"))
    stream_out = io.BytesIO()
    monkeypatch.setattr(sys, "stdin", _FakeIO(stream_in))
    monkeypatch.setattr(sys, "stdout", _FakeIO(stream_out))
    mcp_server.serve()

    lines = [line for line in stream_out.getvalue().decode("utf-8").splitlines() if line.strip()]
    assert len(lines) == 3, stream_out.getvalue()
    responses = {item["id"]: item for item in map(json.loads, lines)}
    assert responses[1]["result"]["serverInfo"]["name"] == "my-fund-manager"
    assert len(responses[2]["result"]["tools"]) == 12
    payload = json.loads(responses[3]["result"]["content"][0]["text"])
    assert payload["seed"]["total"] == 99
    assert payload["server_version"] == mcp_server.SERVER_VERSION
    assert Path(payload["data_dir"]).resolve() == data_dir.resolve()
    assert SKILL_DIR / "data" not in data_dir.resolve().parents


@pytest.mark.skipif(not _SUBPROCESS_OK, reason=_SKIP_REASON)
def test_mcp_stdio_subprocess_end_to_end(tmp_path):
    """子进程 stdio 端到端：验证真实可执行入口（沙箱内跳过）。"""
    data_dir = tmp_path / "runtime"
    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "get_data_status", "arguments": {}}},
    ]
    env = os.environ.copy()
    env["MY_FUND_MANAGER_DATA_DIR"] = str(data_dir)
    result = subprocess.run(
        [sys.executable, "-B", str(SCRIPTS_DIR / "mcp_server.py")],
        input="".join(json.dumps(item, ensure_ascii=False) + "\n" for item in requests),
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
        env=env,
    )
    assert result.returncode == 0, result.stderr
    lines = [line for line in result.stdout.splitlines() if line.strip()]
    assert len(lines) == 3, result.stdout
    responses = {item["id"]: item for item in map(json.loads, lines)}
    assert responses[1]["result"]["serverInfo"]["name"] == "my-fund-manager"
    assert len(responses[2]["result"]["tools"]) == 12
    payload = json.loads(responses[3]["result"]["content"][0]["text"])
    assert payload["seed"]["total"] == 99
    assert payload["server_version"] == mcp_server.SERVER_VERSION
    assert Path(payload["data_dir"]).resolve() == data_dir.resolve()
    assert SKILL_DIR / "data" not in data_dir.resolve().parents

# LOGGING_AND_COMMENTS_DECISIONS: 协议测试保留子进程 stderr 于失败消息中；正常路径不打印业务日志。
