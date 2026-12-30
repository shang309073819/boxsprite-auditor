from __future__ import annotations

import json
import threading
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from boxsprite.auditor import DEFAULT_BOX_SPECS, parse_box_spec, sanitize_repo
from boxsprite.connectors import BoxConnectorClient, GatewayConn, GitHubConnectorClient, build_box_multipart
from boxsprite.mcp_server import handle_request
from boxsprite.server import BoxSpriteApp, make_handler


class FakeBox(BoxConnectorClient):
    def __init__(self):
        super().__init__(GatewayConn(True, "box", "EeYROua0q9RZdcJG_pC4nA", "http://sprite.internal/v1/gateway/box/EeYROua0q9RZdcJG_pC4nA", "Box"))
        self.folders = {"0": []}
        self.files = {}
        self._seq = 1000

    def get_me(self):
        return {"id": "53987860618", "name": "Daniel Chen", "space_amount": 10737418240}, {"status": 200, "latency_ms": 15.0}

    def list_folder(self, folder_id="0"):
        return list(self.folders.get(str(folder_id), [])), {"provider": "box", "connector_id": "EeYROua0q9RZdcJG_pC4nA", "method": "GET", "path": f"/2.0/folders/{folder_id}/items", "status": 200, "latency_ms": 9.1, "auth_header_sent_by_sprite": False}

    def ensure_folder(self, name, parent_id="0"):
        for it in self.folders.get(parent_id, []):
            if it["type"] == "folder" and it["name"] == name:
                return it
        self._seq += 1
        entry = {"id": str(self._seq), "type": "folder", "name": name}
        self.folders.setdefault(parent_id, []).append(entry)
        self.folders.setdefault(entry["id"], [])
        return entry

    def download_file_text(self, file_id):
        return self.files[str(file_id)], {"provider": "box", "connector_id": "EeYROua0q9RZdcJG_pC4nA", "method": "GET", "path": f"/2.0/files/{file_id}/content", "status": 200, "latency_ms": 11.2, "auth_header_sent_by_sprite": False, "sha256": "a" * 64}

    def upload_or_update_file(self, folder_id, filename, content_text):
        for it in self.folders.get(str(folder_id), []):
            if it["type"] == "file" and it["name"] == filename:
                self.files[it["id"]] = content_text
                it["version_number"] = str(int(it.get("version_number", "1")) + 1)
                it["size"] = len(content_text.encode())
                return it, {"provider": "box", "connector_id": "EeYROua0q9RZdcJG_pC4nA", "method": "POST", "path": f"/upload/files/{it['id']}/content", "status": 201, "latency_ms": 22.0, "auth_header_sent_by_sprite": False}, True
        self._seq += 1
        fid = str(self._seq)
        self.files[fid] = content_text
        entry = {"id": fid, "type": "file", "name": filename, "size": len(content_text.encode()), "version_number": "1"}
        self.folders.setdefault(str(folder_id), []).append(entry)
        return entry, {"provider": "box", "connector_id": "EeYROua0q9RZdcJG_pC4nA", "method": "POST", "path": "/upload/files/content", "status": 201, "latency_ms": 24.0, "auth_header_sent_by_sprite": False}, False

    def test_delete_guardrail(self, file_id="999999999999"):
        return {"guardrail_enforced": True, "http_status": 403, "gateway_response": '{"error":"endpoint is not supported by the Box connector"}'}


class FakeGitHub(GitHubConnectorClient):
    def __init__(self):
        super().__init__(GatewayConn(True, "github", "FfL8o4kXE6cW7L40c1A6NA", "http://sprite.internal/v1/gateway/github/FfL8o4kXE6cW7L40c1A6NA", "GitHub"))

    def get_json(self, path):
        meta = {"provider": "github", "connector_id": "FfL8o4kXE6cW7L40c1A6NA", "method": "GET", "path": path, "status": 200, "latency_ms": 14.0, "auth_header_sent_by_sprite": False, "rate_limit": {"limit": "5000", "remaining": "4995", "authenticated_quota": True}}
        if path == "/user":
            return {"login": "shang309073819"}, meta
        if path.endswith("/contents"):
            return [{"name": "README.md", "type": "file"}, {"name": ".github", "type": "dir"}], meta
        if "/commits" in path:
            return [{"sha": "abc1234567", "commit": {"message": "feat: verified release"}}], meta
        if "/actions/runs" in path:
            return {"workflow_runs": [{"id": 52716838423, "name": "CI", "conclusion": "success"}]}, meta
        return {
            "full_name": "shang309073819/knitroast-98",
            "html_url": "https://github.com/shang309073819/knitroast-98",
            "stargazers_count": 42,
            "open_issues_count": 0,
            "language": "Python",
            "license": {"spdx_id": "MIT"},
            "pushed_at": "2026-12-30T09:00:00Z",
        }, meta


def test_multipart_attributes_precedes_file():
    body, ctype = build_box_multipart({"name": "a.md", "parent": {"id": "0"}}, "a.md", b"hello")
    assert "multipart/form-data; boundary=" in ctype
    assert body.index(b'name="attributes"') < body.index(b'name="file"')


def test_spec_parser_and_sanitize():
    spec = parse_box_spec(DEFAULT_BOX_SPECS["SPEC-01-FlySprites-ZeroSecret-Policy.md"])
    assert spec["target_repo"] == "shang309073819/knitroast-98"
    assert spec["max_days_since_push"] == 30
    assert sanitize_repo("https://github.com/superfly/flyctl/") == "superfly/flyctl"
    with pytest.raises(ValueError):
        sanitize_repo("not-a-repo")


def test_full_http_workflow_and_mcp(tmp_path):
    app = BoxSpriteApp(db_path=str(tmp_path / "audits.db"), box=FakeBox(), gh=FakeGitHub())
    ws = app.ensure_box_workspace()
    assert len(ws["specs"]) == 3

    srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(app))
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        base = f"http://127.0.0.1:{port}"
        assert "BoxSprite Auditor" in urllib.request.urlopen(f"{base}/").read().decode()
        first = ws["specs"][0]
        req = urllib.request.Request(
            f"{base}/api/audit",
            data=json.dumps({"spec_file_id": first["id"], "spec_file_name": first["name"]}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        res = json.loads(urllib.request.urlopen(req).read().decode())
        assert res["audit"]["verdict"] == "COMPLIANT"
        assert res["audit"]["score"] == 100
        assert res["audit"]["box_report_upload"]["uploaded"] is True

        # Second run should increment Box file version
        res2 = json.loads(urllib.request.urlopen(req).read().decode())
        assert res2["audit"]["box_report_upload"]["is_new_version"] is True

        guard = json.loads(urllib.request.urlopen(urllib.request.Request(f"{base}/api/guardrail-test", method="POST")).read().decode())
        assert guard["guardrail_enforced"] is True and guard["http_status"] == 403

        # MCP server tool list & guardrail call
        tools = handle_request(app, {"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        assert len(tools["result"]["tools"]) == 4
    finally:
        srv.shutdown()
