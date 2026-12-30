"""Fly.io Sprites 2 Dual Zero-Secret Connectors (Box OAuth + GitHub OAuth)."""
from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

GATEWAY_LIST_URL = os.environ.get("SPRITE_GATEWAY_LIST_URL", "http://sprite.internal/v1/gateway/list")
SECRET_KEYWORDS = ("token", "secret", "apikey", "api_key", "password", "private_key", "box_", "github_")


@dataclass
class GatewayConn:
    connected: bool
    provider: str
    connector_id: str
    gateway_base_url: str
    display_name: str


def audit_environment_secrets() -> Dict[str, Any]:
    """Scan process environment to verify zero Box or GitHub credentials exist inside the Sprite VM."""
    leaked = [
        k for k in os.environ.keys()
        if any(kw in k.lower() for kw in SECRET_KEYWORDS)
    ]
    return {
        "zero_secrets_verified": len(leaked) == 0,
        "secret_env_var_count": len(leaked),
        "secret_env_vars": leaked,
        "total_env_vars_scanned": len(os.environ),
        "checked_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }


def discover_connectors(timeout: float = 5.0) -> Dict[str, GatewayConn]:
    """Query http://sprite.internal/v1/gateway/list for live Box and GitHub Connectors."""
    found: Dict[str, GatewayConn] = {}
    try:
        req = urllib.request.Request(GATEWAY_LIST_URL, headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        for c in data.get("connections", []):
            prov = str(c.get("provider", "")).lower()
            if prov in ("box", "github"):
                found[prov] = GatewayConn(
                    connected=True,
                    provider=prov,
                    connector_id=str(c.get("id", "")),
                    gateway_base_url=str(c.get("gateway_base_url", "")).rstrip("/"),
                    display_name=str(c.get("display_name", prov)),
                )
    except Exception:
        pass
    return found


def build_box_multipart(attributes: Dict[str, Any], filename: str, content_bytes: bytes, content_type: str = "text/markdown; charset=utf-8") -> Tuple[bytes, str]:
    """Build multipart/form-data where Box 'attributes' field strictly precedes 'file'."""
    boundary = "----BoxSpriteBoundary" + uuid.uuid4().hex[:16]
    parts: List[bytes] = []
    # Attributes MUST precede file per Fly Box Connector / Box Upload API specification
    parts.append(
        (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="attributes"\r\n\r\n'
            f"{json.dumps(attributes, separators=(',', ':'))}\r\n"
        ).encode("utf-8")
    )
    parts.append(
        (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
            f"Content-Type: {content_type}\r\n\r\n"
        ).encode("utf-8")
        + content_bytes
        + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode("utf-8"))
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


class BoxConnectorClient:
    """Calls Box REST & Upload APIs strictly through Fly.io's Sprites Box Connector (zero tokens in VM)."""

    def __init__(self, conn: Optional[GatewayConn] = None, timeout: float = 15.0) -> None:
        self.conn = conn
        self.timeout = timeout

    def _get_conn(self) -> GatewayConn:
        if not self.conn or not self.conn.connected:
            self.conn = discover_connectors().get("box")
        if not self.conn or not self.conn.connected:
            raise RuntimeError("Fly.io Sprites Box Connector is not connected on this Sprite.")
        return self.conn

    def _request(self, method: str, path: str, body: Optional[bytes] = None, content_type: Optional[str] = None) -> Tuple[int, bytes, Dict[str, Any]]:
        conn = self._get_conn()
        url = conn.gateway_base_url + (path if path.startswith("/") else "/" + path)
        headers = {"User-Agent": "BoxSprite-Auditor/0.1"}
        if content_type:
            headers["Content-Type"] = content_type
        req = urllib.request.Request(url, data=body, headers=headers, method=method)
        t0 = time.monotonic()
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read()
                meta = {
                    "provider": "box",
                    "connector_id": conn.connector_id,
                    "method": method,
                    "path": path,
                    "status": resp.status,
                    "latency_ms": round((time.monotonic() - t0) * 1000, 1),
                    "auth_header_sent_by_sprite": False,
                    "sha256": hashlib.sha256(raw).hexdigest(),
                }
                return resp.status, raw, meta
        except urllib.error.HTTPError as exc:
            raw = exc.read()
            meta = {
                "provider": "box",
                "connector_id": conn.connector_id,
                "method": method,
                "path": path,
                "status": exc.code,
                "latency_ms": round((time.monotonic() - t0) * 1000, 1),
                "auth_header_sent_by_sprite": False,
                "error_body": raw.decode("utf-8", errors="ignore")[:300],
            }
            return exc.code, raw, meta

    def get_me(self) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        st, raw, meta = self._request("GET", "/2.0/users/me")
        if st >= 400:
            raise RuntimeError(f"Box /2.0/users/me failed ({st}): {raw.decode('utf-8', 'ignore')[:200]}")
        return json.loads(raw.decode("utf-8")), meta

    def list_folder(self, folder_id: str = "0") -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        st, raw, meta = self._request("GET", f"/2.0/folders/{folder_id}/items?fields=id,name,type,size,modified_at,sha1,version_number&limit=100")
        if st >= 400:
            raise RuntimeError(f"Box list_folder({folder_id}) failed ({st}): {raw.decode('utf-8', 'ignore')[:200]}")
        return json.loads(raw.decode("utf-8")).get("entries", []), meta

    def ensure_folder(self, name: str, parent_id: str = "0") -> Dict[str, Any]:
        items, _ = self.list_folder(parent_id)
        for it in items:
            if it.get("type") == "folder" and it.get("name") == name:
                return it
        payload = json.dumps({"name": name, "parent": {"id": parent_id}}).encode("utf-8")
        st, raw, _ = self._request("POST", "/2.0/folders", payload, "application/json")
        if st in (200, 201):
            return json.loads(raw.decode("utf-8"))
        if st == 409:
            body = json.loads(raw.decode("utf-8"))
            conflicts = ((body.get("context_info") or {}).get("conflicts") or [])
            if isinstance(conflicts, list) and conflicts:
                return conflicts[0]
            if isinstance(conflicts, dict):
                return conflicts
        raise RuntimeError(f"Box create folder '{name}' failed ({st}): {raw.decode('utf-8', 'ignore')[:200]}")

    def download_file_text(self, file_id: str) -> Tuple[str, Dict[str, Any]]:
        st, raw, meta = self._request("GET", f"/2.0/files/{file_id}/content")
        if st >= 400:
            raise RuntimeError(f"Box download({file_id}) failed ({st}): {raw.decode('utf-8', 'ignore')[:200]}")
        return raw.decode("utf-8", errors="replace"), meta

    def upload_or_update_file(self, folder_id: str, filename: str, content_text: str) -> Tuple[Dict[str, Any], Dict[str, Any], bool]:
        """Upload a new file to Box or upload a new version if a file with the same name already exists."""
        content_bytes = content_text.encode("utf-8")
        existing_id = None
        items, _ = self.list_folder(folder_id)
        for it in items:
            if it.get("type") == "file" and it.get("name") == filename:
                existing_id = it.get("id")
                break

        if existing_id:
            attrs = {"name": filename}
            body, ctype = build_box_multipart(attrs, filename, content_bytes)
            st, raw, meta = self._request("POST", f"/upload/files/{existing_id}/content", body, ctype)
            if st >= 400:
                raise RuntimeError(f"Box update file '{filename}' ({existing_id}) failed ({st}): {raw.decode('utf-8', 'ignore')[:250]}")
            entries = json.loads(raw.decode("utf-8")).get("entries", [])
            return (entries[0] if entries else {"id": existing_id, "name": filename}), meta, True

        attrs = {"name": filename, "parent": {"id": str(folder_id)}}
        body, ctype = build_box_multipart(attrs, filename, content_bytes)
        st, raw, meta = self._request("POST", "/upload/files/content", body, ctype)
        if st >= 400:
            raise RuntimeError(f"Box upload file '{filename}' failed ({st}): {raw.decode('utf-8', 'ignore')[:250]}")
        entries = json.loads(raw.decode("utf-8")).get("entries", [])
        return (entries[0] if entries else {"name": filename}), meta, False

    def test_delete_guardrail(self, file_id: str = "999999999999") -> Dict[str, Any]:
        """Live-test that Fly.io's Box Connector Gateway blocks destructive DELETE requests."""
        st, raw, meta = self._request("DELETE", f"/2.0/files/{file_id}")
        return {
            "guardrail_enforced": st in (403, 405),
            "http_status": st,
            "gateway_response": raw.decode("utf-8", errors="ignore")[:240],
            "method": "DELETE",
            "path": f"/2.0/files/{file_id}",
            "latency_ms": meta.get("latency_ms"),
            "note": "Fly.io Box Connector Gateway blocks DELETE, sharing changes, and account admin endpoints before they ever reach Box.",
        }


class GitHubConnectorClient:
    """Calls GitHub API strictly through Fly.io's Sprites GitHub Connector (zero tokens in VM)."""

    def __init__(self, conn: Optional[GatewayConn] = None, timeout: float = 12.0) -> None:
        self.conn = conn
        self.timeout = timeout

    def _get_conn(self) -> GatewayConn:
        if not self.conn or not self.conn.connected:
            self.conn = discover_connectors().get("github")
        if not self.conn or not self.conn.connected:
            raise RuntimeError("Fly.io Sprites GitHub Connector is not connected on this Sprite.")
        return self.conn

    def get_json(self, path: str) -> Tuple[Any, Dict[str, Any]]:
        conn = self._get_conn()
        p = path if path.startswith("/") else "/" + path
        url = conn.gateway_base_url + p
        req = urllib.request.Request(
            url,
            headers={"Accept": "application/vnd.github+json", "User-Agent": "BoxSprite-Auditor/0.1"},
        )
        t0 = time.monotonic()
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read()
                hdrs = {k.lower(): v for k, v in resp.headers.items()}
                meta = {
                    "provider": "github",
                    "connector_id": conn.connector_id,
                    "path": p,
                    "status": resp.status,
                    "latency_ms": round((time.monotonic() - t0) * 1000, 1),
                    "auth_header_sent_by_sprite": False,
                    "rate_limit": {
                        "limit": hdrs.get("x-ratelimit-limit"),
                        "remaining": hdrs.get("x-ratelimit-remaining"),
                        "authenticated_quota": str(hdrs.get("x-ratelimit-limit", "")) == "5000",
                    },
                    "sha256": hashlib.sha256(raw).hexdigest(),
                }
                return json.loads(raw.decode("utf-8")), meta
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="ignore")[:250]
            raise RuntimeError(f"GitHub Connector HTTP {exc.code} on {p}: {body}") from exc
