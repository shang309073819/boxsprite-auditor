"""Stdio JSON-RPC 2.0 MCP Server exposing BoxSprite Auditor tools to coding agents."""
from __future__ import annotations

import json
import os
import sys
from typing import Any, Dict

from .server import BoxSpriteApp

TOOLS = [
    {
        "name": "list_box_workspace",
        "description": "List governance specs and audit reports stored in Box via Fly.io Sprites zero-secret Box Connector.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "read_box_file",
        "description": "Stream a Box file's live content via Fly.io Sprites Box Connector with SHA-256 verification.",
        "inputSchema": {"type": "object", "properties": {"file_id": {"type": "string"}}, "required": ["file_id"]},
    },
    {
        "name": "run_box_github_audit",
        "description": "Audit a GitHub repository against a Box governance spec and upload the signed Markdown report back to Box.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "spec_file_id": {"type": "string"},
                "spec_file_name": {"type": "string"},
                "target_repo": {"type": "string"},
            },
            "required": ["spec_file_id"],
        },
    },
    {
        "name": "test_box_delete_guardrail",
        "description": "Verify live that Fly.io's Box Connector Gateway blocks destructive DELETE requests with HTTP 403.",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


def handle_request(app: BoxSpriteApp, req: Dict[str, Any]) -> Dict[str, Any]:
    rid = req.get("id")
    method = req.get("method")
    params = req.get("params") or {}
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": rid,
            "result": {
                "protocolVersion": "2024-11-05",
                "serverInfo": {"name": "boxsprite-auditor", "version": "0.1.0"},
                "capabilities": {"tools": {}},
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": rid, "result": {"tools": TOOLS}}
    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") or {}
        if name == "list_box_workspace":
            out = app.workspace_snapshot()
        elif name == "read_box_file":
            txt, meta = app.box.download_file_text(str(args["file_id"]))
            out = {"file_id": args["file_id"], "content": txt, "meta": meta}
        elif name == "run_box_github_audit":
            out = app.run_audit(str(args["spec_file_id"]), str(args.get("spec_file_name", "spec.md")), str(args.get("target_repo", "")))
        elif name == "test_box_delete_guardrail":
            out = app.box.test_delete_guardrail("999999999999")
        else:
            return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": f"Unknown tool: {name}"}}
        return {"jsonrpc": "2.0", "id": rid, "result": {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False)}]}}
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": f"Unknown method: {method}"}}


def main() -> None:
    db_path = os.environ.get("BOXSPRITE_DB_PATH", os.path.expanduser("~/boxsprite-auditor/data/audits.db"))
    app = BoxSpriteApp(db_path=db_path)
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        req = json.loads(line)
        if "id" not in req:
            continue
        sys.stdout.write(json.dumps(handle_request(app, req)) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
