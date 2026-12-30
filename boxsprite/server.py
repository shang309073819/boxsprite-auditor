"""HTTP server for BoxSprite Auditor on Fly.io Sprites 2 (0.0.0.0:8080)."""
from __future__ import annotations

import json
import os
import platform
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, Optional

from .auditor import DEFAULT_BOX_SPECS, run_dual_connector_audit
from .connectors import (
    BoxConnectorClient,
    GitHubConnectorClient,
    audit_environment_secrets,
    discover_connectors,
)
from .storage import AuditLedgerDB
from .ui import INDEX_HTML

STARTED_AT = time.time()


class BoxSpriteApp:
    def __init__(
        self,
        db_path: str,
        box: Optional[BoxConnectorClient] = None,
        gh: Optional[GitHubConnectorClient] = None,
    ) -> None:
        self.db = AuditLedgerDB(db_path)
        self.box = box or BoxConnectorClient()
        self.gh = gh or GitHubConnectorClient()
        self.specs_folder_id: Optional[str] = None
        self.reports_folder_id: Optional[str] = None

    def ensure_box_workspace(self) -> Dict[str, Any]:
        specs_folder = self.box.ensure_folder("BoxSprite-Specs", "0")
        reports_folder = self.box.ensure_folder("BoxSprite-Audit-Reports", "0")
        self.specs_folder_id = str(specs_folder["id"])
        self.reports_folder_id = str(reports_folder["id"])

        existing_specs, _ = self.box.list_folder(self.specs_folder_id)
        existing_names = {e.get("name") for e in existing_specs}
        for fname, content in DEFAULT_BOX_SPECS.items():
            if fname not in existing_names:
                self.box.upload_or_update_file(self.specs_folder_id, fname, content)

        specs, _ = self.box.list_folder(self.specs_folder_id)
        reports, _ = self.box.list_folder(self.reports_folder_id)
        return {
            "specs_folder_id": self.specs_folder_id,
            "reports_folder_id": self.reports_folder_id,
            "specs": [e for e in specs if e.get("type") == "file"],
            "reports": [e for e in reports if e.get("type") == "file"],
        }

    def workspace_snapshot(self) -> Dict[str, Any]:
        ws = self.ensure_box_workspace()
        ws["latest_audit"] = self.db.get_latest()
        ws["recent_audits"] = self.db.list_recent(10)
        return ws

    def run_audit(self, spec_file_id: str, spec_file_name: str, target_repo: str = "") -> Dict[str, Any]:
        if not self.reports_folder_id:
            self.ensure_box_workspace()
        audit = run_dual_connector_audit(
            box=self.box,
            gh=self.gh,
            spec_file_id=spec_file_id,
            spec_file_name=spec_file_name,
            reports_folder_id=self.reports_folder_id or "0",
            target_repo_override=target_repo,
            upload_to_box=True,
        )
        self.db.save(audit)
        return audit

    def zero_secret_proof(self) -> Dict[str, Any]:
        conns = discover_connectors()
        env_audit = audit_environment_secrets()
        box_probe: Dict[str, Any] = {"connected": "box" in conns}
        gh_probe: Dict[str, Any] = {"connected": "github" in conns}

        if "box" in conns:
            box_probe["connector_id"] = conns["box"].connector_id
            box_probe["gateway_base_url"] = conns["box"].gateway_base_url
            try:
                me, meta = self.box.get_me()
                box_probe["live_user"] = {"id": me.get("id"), "name": me.get("name"), "space_gb": round((me.get("space_amount") or 0) / (1024**3), 2)}
                box_probe["latency_ms"] = meta.get("latency_ms")
            except Exception as exc:
                box_probe["error"] = str(exc)[:200]

        if "github" in conns:
            gh_probe["connector_id"] = conns["github"].connector_id
            gh_probe["gateway_base_url"] = conns["github"].gateway_base_url
            try:
                u, meta = self.gh.get_json("/user")
                gh_probe["live_user"] = u.get("login")
                gh_probe["rate_limit"] = meta.get("rate_limit")
                gh_probe["latency_ms"] = meta.get("latency_ms")
            except Exception as exc:
                gh_probe["error"] = str(exc)[:200]

        return {
            "service": "boxsprite-auditor",
            "runtime": {
                "hostname": platform.node(),
                "python": platform.python_version(),
                "uptime_sec": round(time.time() - STARTED_AT, 1),
                "durable_ledger_path": self.db.db_path,
                "audits_recorded": len(self.db.list_recent(100)),
            },
            "environment_secret_audit": env_audit,
            "dual_sprites_connectors": {
                "box": box_probe,
                "github": gh_probe,
                "auth_headers_sent_by_sprite": False,
            },
        }


def make_handler(app: BoxSpriteApp):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:
            pass

        def _send(self, code: int, body: bytes, ctype: str) -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, code: int, obj: Dict[str, Any]) -> None:
            self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

        def do_GET(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            qs = urllib.parse.parse_qs(parsed.query)
            p = parsed.path

            if p in ("/", "/index.html"):
                self._send(200, INDEX_HTML.encode("utf-8"), "text/html; charset=utf-8")
                return
            if p == "/health":
                self._json(200, {"status": "ok", "service": "boxsprite-auditor", "uptime_sec": round(time.time() - STARTED_AT, 1)})
                return
            if p == "/api/workspace":
                try:
                    self._json(200, app.workspace_snapshot())
                except Exception as exc:
                    self._json(502, {"error": str(exc)})
                return
            if p == "/api/box/file":
                fid = (qs.get("id") or [""])[0].strip()
                if not fid.isdigit():
                    self._json(400, {"error": "Invalid Box file id"})
                    return
                try:
                    content, meta = app.box.download_file_text(fid)
                    self._json(200, {"file_id": fid, "content": content, "meta": meta})
                except Exception as exc:
                    self._json(502, {"error": str(exc)})
                return
            if p == "/api/zero-secret-proof":
                self._json(200, app.zero_secret_proof())
                return
            self._json(404, {"error": "not_found"})

        def do_POST(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            p = parsed.path
            length = int(self.headers.get("Content-Length") or "0")
            raw = self.rfile.read(min(length, 65536)) if length > 0 else b"{}"

            if p == "/api/audit":
                try:
                    body = json.loads(raw.decode("utf-8") or "{}")
                    fid = str(body.get("spec_file_id") or "").strip()
                    fname = str(body.get("spec_file_name") or "spec.md").strip()
                    repo = str(body.get("target_repo") or "").strip()
                    if not fid.isdigit():
                        raise ValueError("Valid numeric Box spec_file_id is required.")
                    audit = app.run_audit(fid, fname, repo)
                    self._json(200, {"audit": audit})
                except ValueError as exc:
                    self._json(400, {"error": str(exc)})
                except Exception as exc:
                    self._json(502, {"error": str(exc)})
                return

            if p == "/api/guardrail-test":
                try:
                    self._json(200, app.box.test_delete_guardrail("999999999999"))
                except Exception as exc:
                    self._json(502, {"error": str(exc)})
                return

            self._json(404, {"error": "not_found"})

    return Handler


def main() -> None:
    port = int(os.environ.get("PORT", "8080"))
    db_path = os.environ.get("BOXSPRITE_DB_PATH", os.path.expanduser("~/boxsprite-auditor/data/audits.db"))
    app = BoxSpriteApp(db_path=db_path)

    # Seed Box specs and run one live initial audit if ledger is empty
    try:
        ws = app.ensure_box_workspace()
        if not app.db.list_recent(1) and ws["specs"]:
            first = ws["specs"][0]
            app.run_audit(str(first["id"]), str(first["name"]))
    except Exception as exc:
        print(f"Bootstrap warning: {exc}", flush=True)

    srv = ThreadingHTTPServer(("0.0.0.0", port), make_handler(app))
    print(f"BoxSprite Auditor listening on http://0.0.0.0:{port} (db={db_path})", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
