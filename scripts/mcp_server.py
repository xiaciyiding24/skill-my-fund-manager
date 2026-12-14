#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""my-fund-manager 只读 MCP Server（stdio，纯标准库）。"""
from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_ROOT = os.path.dirname(SCRIPTS_DIR)
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import _common
import manager_compare
import qa_memory
import roster_manager
import style_cluster
import style_drift
import turnover_tracker

SEED_PATH = os.path.join(SKILL_ROOT, "data", "famous_managers_2025_2026.json")
SERVER_NAME = "my-fund-manager"
SERVER_VERSION = _common.get_skill_version()


def _safe_manager_id(manager_id):
    return re.sub(r"[^\w\-]", "_", str(manager_id))


def _load_seed():
    return _common.read_json(SEED_PATH, default={"meta": {}, "managers": []})


def _seed_summary(entry):
    return {
        "name": entry.get("name", ""),
        "company": entry.get("company", ""),
        "manager_type": entry.get("manager_type", ""),
        "category": entry.get("category", ""),
        "status": entry.get("status", ""),
        "tags": entry.get("tags", []),
        "representative_fund": entry.get("representative_fund", ""),
        "investment_style": entry.get("investment_style", ""),
    }


def list_seed_managers(category=None, limit=20):
    limit = max(1, min(int(limit), 100))
    managers = _load_seed().get("managers", [])
    if category:
        managers = [m for m in managers if m.get("category") == category]
    return {
        "total": len(managers),
        "returned": min(limit, len(managers)),
        "managers": [_seed_summary(m) for m in managers[:limit]],
    }


def search_seed_managers(query, limit=10):
    query = str(query or "").strip().casefold()
    limit = max(1, min(int(limit), 50))
    if not query:
        return {"query": query, "total": 0, "managers": []}
    scored = []
    for entry in _load_seed().get("managers", []):
        name = str(entry.get("name", "")).casefold()
        company = str(entry.get("company", "")).casefold()
        tags = " ".join(entry.get("tags", [])).casefold()
        style = str(entry.get("investment_style", "")).casefold()
        if query in name:
            score = 100 if name == query else 90
        elif query in company:
            score = 80
        elif query in tags:
            score = 70
        elif query in style:
            score = 60
        else:
            continue
        scored.append((score, entry))
    scored.sort(key=lambda item: (-item[0], item[1].get("name", "")))
    return {
        "query": query,
        "total": len(scored),
        "managers": [dict(_seed_summary(entry), match_score=score) for score, entry in scored[:limit]],
    }


def get_seed_manager(name):
    query = str(name or "").strip()
    exact = [m for m in _load_seed().get("managers", []) if m.get("name") == query]
    if len(exact) == 1:
        return exact[0]
    partial = [m for m in _load_seed().get("managers", []) if query in m.get("name", "")]
    if len(partial) == 1:
        return partial[0]
    return {"error": "未找到唯一匹配的种子经理", "query": query, "matches": len(partial)}


def list_roster():
    return roster_manager.get_roster()


def get_manager_profile(manager_id):
    manager_id = _safe_manager_id(manager_id)
    profile = _common.load_manager(manager_id)
    if not profile:
        return {"error": "经理档案不存在", "manager_id": manager_id}
    return profile


def compare_managers(manager_ids):
    if not isinstance(manager_ids, list) or not 2 <= len(manager_ids) <= 4:
        return {"available": False, "reason": "manager_ids 必须包含 2-4 个经理 ID"}
    return manager_compare.compare_managers([_safe_manager_id(mid) for mid in manager_ids])


def get_manager_metrics(manager_id):
    manager_id = _safe_manager_id(manager_id)
    profile = _common.load_manager(manager_id)
    if not profile:
        return {"error": "经理档案不存在", "manager_id": manager_id}

    import capability_score
    import performance_attribution
    import risk_metrics
    import style_radar

    result = {"manager_id": manager_id, "name": profile.get("name", manager_id)}
    for key, fn in (
        ("capability_scores", capability_score.compute_scores),
        ("attribution", performance_attribution.attribute_performance),
        ("risk_metrics", risk_metrics.compute_risk_metrics),
        ("style_radar", style_radar.compute_radar),
    ):
        try:
            result[key] = fn(profile)
        except Exception as exc:
            result[key] = {"error": str(exc)}
    return result


def find_similar_managers(manager_id, top_k=5):
    manager_id = _safe_manager_id(manager_id)
    return {
        "manager_id": manager_id,
        "similar": style_cluster.find_similar(manager_id, top_k=max(1, min(int(top_k), 20))),
    }


def detect_style_drift(manager_id, threshold=15.0):
    manager_id = _safe_manager_id(manager_id)
    return {
        "manager_id": manager_id,
        "drift": style_drift.detect_drift(manager_id, threshold=float(threshold)),
    }


def get_turnover_changes(manager_id):
    manager_id = _safe_manager_id(manager_id)
    return turnover_tracker.track_changes(manager_id)


def get_qa_context(manager_id, question, top_k=2):
    manager_id = _safe_manager_id(manager_id)
    context = qa_memory.get_context_for_prompt(manager_id, str(question), top_k=max(1, min(int(top_k), 5)))
    return {"manager_id": manager_id, "question": str(question), "context": context}


def get_data_status():
    seed = _load_seed()
    index_path = os.path.join(_common.DATA_DIR, "manager_index.json")
    if not os.path.isfile(index_path):
        index_path = os.path.join(SKILL_ROOT, "data", "manager_index.json")
    index = _common.read_json(index_path, default={"meta": {}, "managers": []})
    roster = roster_manager.get_roster()
    status_path = os.path.join(_common.DATA_DIR, "runtime_status.json")
    return {
        "server_version": SERVER_VERSION,
        "data_dir": _common.DATA_DIR,
        "seed": {
            "total": len(seed.get("managers", [])),
            "meta": seed.get("meta", {}),
        },
        "manager_index": {
            "total": len(index.get("managers", [])),
            "meta": index.get("meta", {}),
        },
        "roster_count": len(roster.get("managers", [])),
        "runtime_status": _common.read_json(status_path, default=None),
        "checked_at": datetime.now().isoformat(timespec="seconds"),
    }


def _object(properties, required=None):
    schema = {"type": "object", "properties": properties, "additionalProperties": False}
    if required:
        schema["required"] = required
    return schema


TOOLS = [
    {
        "name": "list_seed_managers",
        "description": "列出内置知名基金经理种子画像，可按四大分类过滤。",
        "inputSchema": _object({
            "category": {"type": "string", "enum": ["公募明星", "私募百亿", "QDII海外", "当红经理"]},
            "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 20},
        }),
    },
    {
        "name": "search_seed_managers",
        "description": "按姓名、公司、标签或投资风格搜索种子经理。",
        "inputSchema": _object({
            "query": {"type": "string"},
            "limit": {"type": "integer", "minimum": 1, "maximum": 50, "default": 10},
        }, ["query"]),
    },
    {
        "name": "get_seed_manager",
        "description": "读取唯一匹配经理的完整种子画像；歧义时返回候选数量。",
        "inputSchema": _object({"name": {"type": "string"}}, ["name"]),
    },
    {
        "name": "list_roster",
        "description": "读取当前跟踪名单与元数据。",
        "inputSchema": _object({}),
    },
    {
        "name": "get_manager_profile",
        "description": "读取本地经理档案，包括持仓、业绩、风格 DNA 与量化字段。",
        "inputSchema": _object({"manager_id": {"type": "string"}}, ["manager_id"]),
    },
    {
        "name": "compare_managers",
        "description": "对比 2-4 位本地经理的风格、业绩、重仓重叠与风险。",
        "inputSchema": _object({
            "manager_ids": {"type": "array", "items": {"type": "string"}, "minItems": 2, "maxItems": 4},
        }, ["manager_ids"]),
    },
    {
        "name": "get_manager_metrics",
        "description": "计算经理能力评分、业绩归因、风险指标与六维风格雷达。",
        "inputSchema": _object({"manager_id": {"type": "string"}}, ["manager_id"]),
    },
    {
        "name": "find_similar_managers",
        "description": "基于风格雷达寻找相似经理。",
        "inputSchema": _object({
            "manager_id": {"type": "string"},
            "top_k": {"type": "integer", "minimum": 1, "maximum": 20, "default": 5},
        }, ["manager_id"]),
    },
    {
        "name": "detect_style_drift",
        "description": "检测最近两期风格雷达的漂移程度。",
        "inputSchema": _object({
            "manager_id": {"type": "string"},
            "threshold": {"type": "number", "minimum": 0, "default": 15},
        }, ["manager_id"]),
    },
    {
        "name": "get_turnover_changes",
        "description": "读取当前持仓相对上一期快照的新增、退出与占比变化。",
        "inputSchema": _object({"manager_id": {"type": "string"}}, ["manager_id"]),
    },
    {
        "name": "get_qa_context",
        "description": "检索经理历史问答记忆，为第一人称答疑提供上下文。",
        "inputSchema": _object({
            "manager_id": {"type": "string"},
            "question": {"type": "string"},
            "top_k": {"type": "integer", "minimum": 1, "maximum": 5, "default": 2},
        }, ["manager_id", "question"]),
    },
    {
        "name": "get_data_status",
        "description": "查看种子库、公募索引、名单与运行期更新状态。",
        "inputSchema": _object({}),
    },
]

TOOL_FUNCTIONS = {
    "list_seed_managers": list_seed_managers,
    "search_seed_managers": search_seed_managers,
    "get_seed_manager": get_seed_manager,
    "list_roster": list_roster,
    "get_manager_profile": get_manager_profile,
    "compare_managers": compare_managers,
    "get_manager_metrics": get_manager_metrics,
    "find_similar_managers": find_similar_managers,
    "detect_style_drift": detect_style_drift,
    "get_turnover_changes": get_turnover_changes,
    "get_qa_context": get_qa_context,
    "get_data_status": get_data_status,
}


def _result(request_id, result):
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


def _error(request_id, code, message):
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


def handle_request(request):
    if not isinstance(request, dict) or request.get("jsonrpc") != "2.0":
        return _error(None, -32600, "Invalid Request")
    request_id = request.get("id")
    method = request.get("method")
    params = request.get("params") or {}
    if not isinstance(params, dict):
        return _error(request_id, -32602, "Invalid params: expected object")

    if request_id is None:
        return None
    if method == "initialize":
        return _result(request_id, {
            "protocolVersion": params.get("protocolVersion", "2024-11-05"),
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
        })
    if method == "ping":
        return _result(request_id, {})
    if method == "tools/list":
        return _result(request_id, {"tools": TOOLS})
    if method == "tools/call":
        name = params.get("name")
        arguments = params.get("arguments") or {}
        fn = TOOL_FUNCTIONS.get(name)
        if fn is None:
            return _error(request_id, -32602, "Unknown tool: %s" % name)
        if not isinstance(arguments, dict):
            return _error(request_id, -32602, "Tool arguments must be an object")
        try:
            value = fn(**arguments)
            text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)
            return _result(request_id, {"content": [{"type": "text", "text": text}], "isError": False})
        except Exception as exc:
            return _result(request_id, {
                "content": [{"type": "text", "text": "%s: %s" % (type(exc).__name__, exc)}],
                "isError": True,
            })
    return _error(request_id, -32601, "Method not found: %s" % method)


def serve():
    input_stream = sys.stdin.buffer
    output_stream = sys.stdout.buffer
    for raw in input_stream:
        if not raw.strip():
            continue
        try:
            request = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            response = _error(None, -32700, "Parse error")
        else:
            try:
                response = handle_request(request)
            except Exception as exc:  # 单条坏消息不能终止 stdio 服务
                response = _error(None, -32603, "Internal error: %s" % type(exc).__name__)
        if response is not None:
            output_stream.write((json.dumps(response, ensure_ascii=False) + "\n").encode("utf-8"))
            output_stream.flush()


def main():
    if "--check" in sys.argv[1:]:
        print(json.dumps({
            "server": SERVER_NAME,
            "version": SERVER_VERSION,
            "tools": [tool["name"] for tool in TOOLS],
            "data_dir": _common.DATA_DIR,
        }, ensure_ascii=False, indent=2))
        return 0
    serve()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

# LOGGING_AND_COMMENTS_DECISIONS: 协议 stdout 只写 JSON-RPC；业务日志沿用 _common 的 stderr 配置。
