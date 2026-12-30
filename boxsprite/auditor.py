"""Box Spec Parser + Live GitHub Compliance Auditor + Signed Report Generator."""
from __future__ import annotations

import hashlib
import json
import re
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple

from .connectors import BoxConnectorClient, GitHubConnectorClient, audit_environment_secrets

REPO_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})/[A-Za-z0-9._-]{1,100}$")
FORBIDDEN_FILES = {".env", ".env.local", ".env.production", "id_rsa", "credentials.json", "secrets.json"}

DEFAULT_BOX_SPECS: Dict[str, str] = {
    "SPEC-01-FlySprites-ZeroSecret-Policy.md": """# SPEC-01: Fly.io Sprites Zero-Secret Engineering Governance Policy

TARGET_REPO: shang309073819/knitroast-98
POLICY_OWNER: Security & Platform Governance
REQUIRE_LICENSE: true
REQUIRE_README: true
REQUIRE_CI_WORKFLOW: true
REQUIRE_ZERO_SECRET_FILES: true
MAX_DAYS_SINCE_PUSH: 30
REQUIRED_LANGUAGE: Python

## Governance Scope
All production AI agents running on Fly.io Sprites 2 must ship an open-source license,
a documented README, automated CI verification, zero committed secret files (.env / keys),
and active maintenance within 30 days.
""",
    "SPEC-02-Flyctl-Release-Readiness.md": """# SPEC-02: Core CLI Release & Maintenance SLA Policy

TARGET_REPO: superfly/flyctl
POLICY_OWNER: Developer Infrastructure
REQUIRE_LICENSE: true
REQUIRE_README: true
REQUIRE_CI_WORKFLOW: true
REQUIRE_ZERO_SECRET_FILES: true
MAX_DAYS_SINCE_PUSH: 14
REQUIRED_LANGUAGE: Go

## Governance Scope
Mission-critical developer CLIs must maintain open-source licensing, active pushes within 14 days,
automated CI pipelines, and clean root repository hygiene free of committed credentials.
""",
    "SPEC-03-TAORoute-AI-Router-Compliance.md": """# SPEC-03: Multi-Subnet AI Router Verification Policy

TARGET_REPO: shang309073819/taoroute-desk
POLICY_OWNER: AI Reliability Team
REQUIRE_LICENSE: true
REQUIRE_README: true
REQUIRE_CI_WORKFLOW: true
REQUIRE_ZERO_SECRET_FILES: true
MAX_DAYS_SINCE_PUSH: 30
REQUIRED_LANGUAGE: Python

## Governance Scope
Decentralized AI routing services must pass reproducible CI verification, declare an explicit
open-source license, include operational documentation, and maintain clean secret hygiene.
""",
}


def sanitize_repo(raw: str) -> str:
    cleaned = (raw or "").strip().strip("/")
    cleaned = re.sub(r"^https?://github\.com/", "", cleaned, flags=re.IGNORECASE).strip("/")
    parts = cleaned.split("/")
    if len(parts) >= 2:
        cleaned = f"{parts[0]}/{parts[1]}"
    if not REPO_RE.match(cleaned):
        raise ValueError("Provide a valid GitHub repository in owner/repo format (e.g. superfly/flyctl).")
    return cleaned


def parse_box_spec(markdown_text: str) -> Dict[str, Any]:
    """Extract structured policy directives from a Markdown governance spec stored in Box."""
    title = "Untitled Box Policy Spec"
    directives: Dict[str, str] = {}
    for line in (markdown_text or "").splitlines():
        s = line.strip()
        if s.startswith("# ") and title == "Untitled Box Policy Spec":
            title = s[2:].strip()
        m = re.match(r"^([A-Z0-9_]+)\s*:\s*(.+)$", s)
        if m:
            directives[m.group(1)] = m.group(2).strip()
    return {
        "title": title,
        "target_repo": directives.get("TARGET_REPO", ""),
        "policy_owner": directives.get("POLICY_OWNER", "Workspace Owner"),
        "require_license": directives.get("REQUIRE_LICENSE", "true").lower() == "true",
        "require_readme": directives.get("REQUIRE_README", "true").lower() == "true",
        "require_ci_workflow": directives.get("REQUIRE_CI_WORKFLOW", "true").lower() == "true",
        "require_zero_secret_files": directives.get("REQUIRE_ZERO_SECRET_FILES", "true").lower() == "true",
        "max_days_since_push": int(directives.get("MAX_DAYS_SINCE_PUSH", "30") or "30"),
        "required_language": directives.get("REQUIRED_LANGUAGE", ""),
    }


def evaluate_compliance(
    spec_file: Dict[str, Any],
    spec_parsed: Dict[str, Any],
    spec_sha256: str,
    repo: str,
    repo_meta: Dict[str, Any],
    root_entries: List[Dict[str, Any]],
    commits: List[Dict[str, Any]],
    ci_runs: List[Dict[str, Any]],
    connector_trace: List[Dict[str, Any]],
) -> Tuple[Dict[str, Any], str]:
    """Deterministically evaluate a GitHub repository against a Box governance spec."""
    checks: List[Dict[str, Any]] = []
    root_names = {str(e.get("name", "")): str(e.get("type", "")) for e in (root_entries or [])}
    root_lower = {k.lower(): k for k in root_names.keys()}

    # 1. License Check
    lic = (repo_meta.get("license") or {}).get("spdx_id") or "NONE"
    lic_ok = (not spec_parsed["require_license"]) or (lic not in ("NONE", "NOASSERTION", ""))
    checks.append({
        "rule": "OPEN_SOURCE_LICENSE",
        "required": spec_parsed["require_license"],
        "status": "PASS" if lic_ok else "FAIL",
        "evidence": f"Detected SPDX license: {lic}",
    })

    # 2. README Documentation Check
    has_readme = any(name.startswith("readme") for name in root_lower.keys())
    readme_ok = (not spec_parsed["require_readme"]) or has_readme
    checks.append({
        "rule": "DOCUMENTATION_README",
        "required": spec_parsed["require_readme"],
        "status": "PASS" if readme_ok else "FAIL",
        "evidence": f"Root documentation file found: {next((v for k, v in root_lower.items() if k.startswith('readme')), 'missing')}",
    })

    # 3. CI / Automated Verification Check
    has_github_dir = ".github" in root_lower
    latest_run = ci_runs[0] if ci_runs else None
    ci_concl = (latest_run or {}).get("conclusion") or (latest_run or {}).get("status") or ("configured" if has_github_dir else "none")
    ci_ok = (not spec_parsed["require_ci_workflow"]) or (ci_concl in ("success", "configured"))
    checks.append({
        "rule": "AUTOMATED_CI_PIPELINE",
        "required": spec_parsed["require_ci_workflow"],
        "status": "PASS" if ci_ok else ("WARN" if has_github_dir else "FAIL"),
        "evidence": (
            f"Latest GitHub Actions run #{latest_run.get('id')}: {latest_run.get('name')} -> {ci_concl}"
            if latest_run else (".github directory present" if has_github_dir else "No CI runs or .github workflows detected")
        ),
    })

    # 4. Zero Committed Secret Files Check
    flagged = sorted(k for k in root_lower.keys() if k in FORBIDDEN_FILES)
    sec_ok = (not spec_parsed["require_zero_secret_files"]) or (len(flagged) == 0)
    checks.append({
        "rule": "ZERO_COMMITTED_SECRET_FILES",
        "required": spec_parsed["require_zero_secret_files"],
        "status": "PASS" if sec_ok else "FAIL",
        "evidence": "0 forbidden secret files in repo root" if not flagged else f"Flagged root files: {', '.join(flagged)}",
    })

    # 5. Maintenance Freshness SLA
    pushed_at = repo_meta.get("pushed_at") or ""
    days_ago = None
    if pushed_at:
        try:
            dt = datetime.fromisoformat(pushed_at.replace("Z", "+00:00"))
            days_ago = max(0, int((datetime.now(timezone.utc) - dt).total_seconds() // 86400))
        except Exception:
            days_ago = None
    max_days = spec_parsed["max_days_since_push"]
    fresh_ok = days_ago is not None and days_ago <= max_days
    latest_sha = str((commits[0] or {}).get("sha", ""))[:7] if commits else "n/a"
    latest_msg = str(((commits[0] or {}).get("commit") or {}).get("message", "")).splitlines()[0][:65] if commits else ""
    checks.append({
        "rule": "MAINTENANCE_FRESHNESS_SLA",
        "required": f"<= {max_days} days",
        "status": "PASS" if fresh_ok else "WARN",
        "evidence": f"Last push {days_ago if days_ago is not None else '?'}d ago (SLA <= {max_days}d) · HEAD `{latest_sha}` \"{latest_msg}\"",
    })

    # 6. Primary Language Match (if specified in Box spec)
    req_lang = spec_parsed.get("required_language") or ""
    actual_lang = repo_meta.get("language") or "Unknown"
    if req_lang:
        lang_ok = req_lang.lower() == actual_lang.lower()
        checks.append({
            "rule": "PRIMARY_LANGUAGE_ALIGNMENT",
            "required": req_lang,
            "status": "PASS" if lang_ok else "WARN",
            "evidence": f"Expected {req_lang}, GitHub primary language is {actual_lang}",
        })

    passed = sum(1 for c in checks if c["status"] == "PASS")
    warns = sum(1 for c in checks if c["status"] == "WARN")
    fails = sum(1 for c in checks if c["status"] == "FAIL")
    score = round(((passed + 0.5 * warns) / max(1, len(checks))) * 100)
    verdict = "COMPLIANT" if fails == 0 and score >= 85 else ("NEEDS_REVIEW" if fails == 0 else "NON_COMPLIANT")

    now_utc = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    env_audit = audit_environment_secrets()

    audit_obj: Dict[str, Any] = {
        "audit_id": f"AUD-{int(time.time())}",
        "generated_at_utc": now_utc,
        "box_spec": {
            "file_id": spec_file.get("id"),
            "file_name": spec_file.get("name"),
            "title": spec_parsed["title"],
            "policy_owner": spec_parsed["policy_owner"],
            "content_sha256": spec_sha256,
        },
        "github_repo": {
            "full_name": repo_meta.get("full_name") or repo,
            "html_url": repo_meta.get("html_url") or f"https://github.com/{repo}",
            "stars": int(repo_meta.get("stargazers_count") or 0),
            "open_issues": int(repo_meta.get("open_issues_count") or 0),
            "language": actual_lang,
            "license": lic,
            "pushed_at": pushed_at,
            "latest_commit_sha": latest_sha,
        },
        "score": score,
        "verdict": verdict,
        "summary": {"total_rules": len(checks), "passed": passed, "warnings": warns, "failed": fails},
        "checks": checks,
        "env_audit": env_audit,
        "connector_trace": connector_trace,
    }
    receipt_sha256 = hashlib.sha256(
        json.dumps(audit_obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    audit_obj["receipt_sha256"] = receipt_sha256

    md_lines = [
        f"# BoxSprite Compliance Audit Report — `{audit_obj['github_repo']['full_name']}`",
        "",
        f"- **Audit ID:** `{audit_obj['audit_id']}`",
        f"- **Generated (UTC):** `{now_utc}`",
        f"- **Verdict:** **{verdict}** (`{score}/100` — {passed} PASS, {warns} WARN, {fails} FAIL)",
        f"- **Source Box Spec:** `{spec_file.get('name')}` (Box File ID `{spec_file.get('id')}`, SHA-256 `{spec_sha256[:16]}...`)",
        f"- **Target GitHub Repo:** {audit_obj['github_repo']['html_url']} (`{actual_lang}`, `{lic}`, ★ {audit_obj['github_repo']['stars']:,})",
        f"- **Zero-Secret Sprite Proof:** `{env_audit['secret_env_var_count']} secret env vars in Fly.io Sprite VM`",
        f"- **Receipt SHA-256:** `{receipt_sha256}`",
        "",
        "## Rule-by-Rule Compliance Verification",
        "",
        "| Rule | Status | Evidence |",
        "| --- | --- | --- |",
    ]
    for c in checks:
        md_lines.append(f"| `{c['rule']}` | **{c['status']}** | {c['evidence']} |")
    md_lines += [
        "",
        "## Connector Gateway Trace (No Credentials Inside Sprite)",
        "",
    ]
    for tr in connector_trace:
        md_lines.append(
            f"- `{tr.get('provider','').upper()}` connector `{tr.get('connector_id')}` -> `{tr.get('method','GET')} {tr.get('path')}` (`HTTP {tr.get('status')}`, `{tr.get('latency_ms')} ms`, `auth_header_sent_by_sprite=false`)"
        )
    md_lines.append("")
    return audit_obj, "\n".join(md_lines)


def run_dual_connector_audit(
    box: BoxConnectorClient,
    gh: GitHubConnectorClient,
    spec_file_id: str,
    spec_file_name: str,
    reports_folder_id: str,
    target_repo_override: str = "",
    upload_to_box: bool = True,
) -> Dict[str, Any]:
    """Execute full Box -> GitHub -> Box audit workflow via Fly.io Sprites zero-secret Connectors."""
    trace: List[Dict[str, Any]] = []
    spec_text, m_box_read = box.download_file_text(spec_file_id)
    trace.append(m_box_read)
    spec_parsed = parse_box_spec(spec_text)

    repo = sanitize_repo(target_repo_override or spec_parsed["target_repo"])

    repo_meta, m_gh1 = gh.get_json(f"/repos/{repo}")
    trace.append(m_gh1)
    try:
        root_entries, m_gh2 = gh.get_json(f"/repos/{repo}/contents")
        trace.append(m_gh2)
    except Exception:
        root_entries = []
    try:
        commits, m_gh3 = gh.get_json(f"/repos/{repo}/commits?per_page=5")
        trace.append(m_gh3)
    except Exception:
        commits = []
    try:
        runs_obj, m_gh4 = gh.get_json(f"/repos/{repo}/actions/runs?per_page=3")
        ci_runs = runs_obj.get("workflow_runs", [])
        trace.append(m_gh4)
    except Exception:
        ci_runs = []

    audit_obj, report_md = evaluate_compliance(
        spec_file={"id": spec_file_id, "name": spec_file_name},
        spec_parsed=spec_parsed,
        spec_sha256=m_box_read.get("sha256", ""),
        repo=repo,
        repo_meta=repo_meta,
        root_entries=root_entries if isinstance(root_entries, list) else [],
        commits=commits if isinstance(commits, list) else [],
        ci_runs=ci_runs,
        connector_trace=trace,
    )

    box_upload_info: Dict[str, Any] = {"uploaded": False}
    if upload_to_box:
        safe_slug = re.sub(r"[^A-Za-z0-9._-]+", "-", repo)
        report_filename = f"AUDIT-{safe_slug}.md"
        uploaded_entry, m_up, is_new_version = box.upload_or_update_file(reports_folder_id, report_filename, report_md)
        trace.append(m_up)
        box_upload_info = {
            "uploaded": True,
            "is_new_version": is_new_version,
            "file_id": uploaded_entry.get("id"),
            "file_name": uploaded_entry.get("name") or report_filename,
            "folder_id": reports_folder_id,
            "size_bytes": uploaded_entry.get("size") or len(report_md.encode("utf-8")),
            "version_number": uploaded_entry.get("version_number") or ("2+" if is_new_version else "1"),
            "sha1": uploaded_entry.get("sha1") or "",
        }

    audit_obj["box_report_upload"] = box_upload_info
    audit_obj["report_markdown"] = report_md
    return audit_obj
