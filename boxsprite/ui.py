"""Executive Mission Control UI for BoxSprite Auditor on Fly.io Sprites 2."""
from __future__ import annotations

INDEX_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>BoxSprite Auditor — Zero-Secret Box × GitHub Compliance Agent on Fly.io Sprites 2</title>
<style>
  :root {
    --bg: #f6f8fb;
    --surface: #ffffff;
    --surface-2: #eef2f7;
    --ink: #0f172a;
    --muted: #475569;
    --accent: #0061d5;
    --accent-dark: #0047a3;
    --pass: #15803d;
    --pass-bg: #dcfce7;
    --warn: #b45309;
    --warn-bg: #fef3c7;
    --fail: #b91c1c;
    --fail-bg: #fee2e2;
    --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    --sans: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, sans-serif;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    background: var(--bg);
    color: var(--ink);
    font-family: var(--sans);
    line-height: 1.5;
  }
  .topbar {
    background: #0f172a;
    color: #fff;
    padding: 14px 24px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
  }
  .brand { display: flex; align-items: center; gap: 12px; }
  .brand-mark {
    width: 34px; height: 34px;
    background: var(--accent);
    color: #fff;
    font-weight: 800;
    display: grid;
    place-items: center;
    font-family: var(--mono);
    font-size: 14px;
  }
  .brand h1 { margin: 0; font-size: 18px; letter-spacing: -0.02em; }
  .brand small { color: #94a3b8; font-size: 12px; display: block; }
  .pills { display: flex; flex-wrap: wrap; gap: 8px; }
  .pill {
    font-family: var(--mono);
    font-size: 11px;
    padding: 4px 10px;
    background: #1e293b;
    color: #e2e8f0;
    font-weight: 600;
  }
  .pill.ok { background: #064e3b; color: #6ee7b7; }
  .pill.box { background: #0047a3; color: #dbeafe; }

  .container { max-width: 1160px; margin: 24px auto 56px; padding: 0 20px; }
  .hero-strip {
    background: var(--surface);
    padding: 20px 24px;
    margin-bottom: 18px;
    display: grid;
    grid-template-columns: 1.6fr 1fr;
    gap: 20px;
    align-items: center;
  }
  @media (max-width: 820px) { .hero-strip { grid-template-columns: 1fr; } }
  .hero-strip h2 { margin: 0 0 6px; font-size: 22px; letter-spacing: -0.02em; }
  .hero-strip p { margin: 0; color: var(--muted); font-size: 14px; }
  .kpi-row { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
  .kpi { background: var(--surface-2); padding: 12px; }
  .kpi-label { font-size: 11px; color: var(--muted); text-transform: uppercase; font-weight: 700; letter-spacing: 0.04em; }
  .kpi-val { font-size: 22px; font-weight: 800; color: var(--ink); margin-top: 2px; font-family: var(--mono); }

  .tabs { display: flex; gap: 6px; margin-bottom: 16px; flex-wrap: wrap; }
  .tab {
    background: var(--surface-2);
    color: var(--ink);
    border: none;
    padding: 10px 16px;
    font-weight: 700;
    font-size: 13px;
    cursor: pointer;
  }
  .tab.active { background: var(--accent); color: #fff; }
  .panel { display: none; }
  .panel.active { display: block; }

  .card { background: var(--surface); padding: 20px 24px; margin-bottom: 16px; }
  .card h3 { margin: 0 0 12px; font-size: 16px; }
  .controls { display: grid; grid-template-columns: 1.2fr 1.1fr auto; gap: 12px; align-items: end; }
  @media (max-width: 820px) { .controls { grid-template-columns: 1fr; } }
  label { display: block; font-size: 12px; font-weight: 700; color: var(--muted); margin-bottom: 5px; text-transform: uppercase; }
  select, input[type="text"] {
    width: 100%;
    padding: 10px 12px;
    font-size: 14px;
    font-family: var(--mono);
    background: var(--surface-2);
    border: none;
    color: var(--ink);
  }
  .btn {
    background: var(--accent);
    color: #fff;
    border: none;
    padding: 11px 18px;
    font-size: 13px;
    font-weight: 700;
    cursor: pointer;
    white-space: nowrap;
  }
  .btn:hover { background: var(--accent-dark); }
  .btn:disabled { opacity: 0.55; cursor: wait; }
  .btn.secondary { background: #1e293b; color: #fff; }
  .btn.danger { background: #b91c1c; color: #fff; }

  .status-line {
    margin-top: 12px;
    padding: 10px 14px;
    background: var(--surface-2);
    font-family: var(--mono);
    font-size: 12px;
    color: var(--ink);
    display: none;
  }

  .grid-2 { display: grid; grid-template-columns: 1.25fr 0.75fr; gap: 16px; }
  @media (max-width: 860px) { .grid-2 { grid-template-columns: 1fr; } }

  table { width: 100%; border-collapse: collapse; font-size: 13px; }
  th, td { text-align: left; padding: 10px 10px; border-bottom: 1px solid #e2e8f0; vertical-align: top; }
  th { font-size: 11px; text-transform: uppercase; color: var(--muted); background: var(--surface-2); letter-spacing: 0.04em; }
  .badge {
    display: inline-block;
    padding: 2px 8px;
    font-family: var(--mono);
    font-size: 11px;
    font-weight: 800;
  }
  .PASS, .COMPLIANT { background: var(--pass-bg); color: var(--pass); }
  .WARN, .NEEDS_REVIEW { background: var(--warn-bg); color: var(--warn); }
  .FAIL, .NON_COMPLIANT { background: var(--fail-bg); color: var(--fail); }

  pre.code {
    background: #0f172a;
    color: #e2e8f0;
    padding: 14px;
    overflow-x: auto;
    font-family: var(--mono);
    font-size: 12px;
    line-height: 1.5;
    margin: 0;
  }
  .file-list { list-style: none; padding: 0; margin: 0; }
  .file-list li {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 10px 12px;
    background: var(--surface-2);
    margin-bottom: 8px;
    gap: 10px;
  }
  .file-meta { font-family: var(--mono); font-size: 12px; color: var(--muted); }
  a { color: var(--accent); text-decoration: none; font-weight: 600; }
  a:hover { text-decoration: underline; }
</style>
</head>
<body>
<div class="topbar">
  <div class="brand">
    <div class="brand-mark">BS</div>
    <div>
      <h1>BoxSprite Auditor</h1>
      <small>Zero-Secret Box × GitHub Spec-to-Code Compliance Agent · Fly.io Sprites 2</small>
    </div>
  </div>
  <div class="pills">
    <span class="pill box">BOX OAUTH CONNECTOR</span>
    <span class="pill ok">GITHUB OAUTH CONNECTOR</span>
    <span class="pill ok" id="env-pill">0 SECRETS IN VM</span>
    <span class="pill">FLY.IO HACK-MAS 2026</span>
  </div>
</div>

<div class="container">
  <div class="hero-strip">
    <div>
      <h2>Verify GitHub Repositories Against Governance Specs Stored in Box</h2>
      <p>
        This personal agent runs inside a hardware-isolated <strong>Fly.io Sprite 2</strong> microVM with
        <strong>zero Box or GitHub credentials in memory</strong>. It reads real Markdown specs from Box via the
        <strong>Box Connector</strong>, audits live repositories via the <strong>GitHub Connector</strong>, and uploads
        SHA-256 signed compliance reports directly back to Box — while Fly's gateway hard-blocks destructive <code>DELETE</code> calls.
      </p>
    </div>
    <div class="kpi-row">
      <div class="kpi">
        <div class="kpi-label">Box Specs</div>
        <div class="kpi-val" id="kpi-specs">—</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Box Reports</div>
        <div class="kpi-val" id="kpi-reports">—</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">VM Secrets</div>
        <div class="kpi-val" style="color:var(--pass);" id="kpi-secrets">0</div>
      </div>
    </div>
  </div>

  <div class="tabs">
    <button class="tab active" data-tab="audit" onclick="switchTab('audit')">1. Live Box × GitHub Audit</button>
    <button class="tab" data-tab="box" onclick="switchTab('box')">2. Live Box Workspace Explorer</button>
    <button class="tab" data-tab="proof" onclick="switchTab('proof')">3. Dual Zero-Secret &amp; DELETE Guardrail Proof</button>
  </div>

  <!-- TAB 1: AUDIT -->
  <div id="tab-audit" class="panel active">
    <div class="card">
      <h3>Run Live Cross-Connector Audit (Box Spec → GitHub Verification → Box Report Upload)</h3>
      <div class="controls">
        <div>
          <label for="spec-select">Governance Spec Stored in Box (/BoxSprite-Specs)</label>
          <select id="spec-select" onchange="syncRepoHint()"></select>
        </div>
        <div>
          <label for="repo-input">Target GitHub Repository (owner/repo)</label>
          <input type="text" id="repo-input" placeholder="e.g. superfly/flyctl or shang309073819/knitroast-98" />
        </div>
        <div>
          <button class="btn" id="btn-run" onclick="runAudit()">Run Live Audit &amp; Upload to Box</button>
        </div>
      </div>
      <div class="status-line" id="audit-status"></div>
    </div>

    <div class="grid-2">
      <div class="card">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;gap:10px;flex-wrap:wrap;">
          <h3 style="margin:0;" id="audit-title">Latest Verified Audit</h3>
          <span class="badge PASS" id="audit-verdict">—</span>
        </div>
        <table>
          <thead><tr><th>Policy Rule</th><th>Status</th><th>Live Evidence</th></tr></thead>
          <tbody id="checks-body"><tr><td colspan="3">Loading latest audit from Sprite durable SQLite...</td></tr></tbody>
        </table>
      </div>

      <div class="card">
        <h3>Box Write-Back &amp; Cryptographic Receipt</h3>
        <div id="receipt-box" style="font-size:13px;line-height:1.65;">Loading...</div>
        <h3 style="margin-top:18px;">Connector Gateway Trace</h3>
        <pre class="code" id="trace-box">—</pre>
      </div>
    </div>
  </div>

  <!-- TAB 2: BOX WORKSPACE -->
  <div id="tab-box" class="panel">
    <div class="grid-2">
      <div class="card">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
          <h3 style="margin:0;">Box Folders (Live via Box Connector)</h3>
          <button class="btn secondary" onclick="loadWorkspace()">Refresh from Box</button>
        </div>
        <div style="font-size:12px;font-weight:700;color:var(--muted);margin:8px 0 6px;">/BoxSprite-Specs</div>
        <ul class="file-list" id="specs-list"></ul>
        <div style="font-size:12px;font-weight:700;color:var(--muted);margin:14px 0 6px;">/BoxSprite-Audit-Reports (Written by Sprite)</div>
        <ul class="file-list" id="reports-list"></ul>
      </div>
      <div class="card">
        <h3 id="preview-title">Live Box File Preview</h3>
        <div id="preview-meta" class="file-meta" style="margin-bottom:10px;">Select any file on the left to stream it directly through Fly.io's Box Connector.</div>
        <pre class="code" id="preview-body" style="min-height:320px;white-space:pre-wrap;">—</pre>
      </div>
    </div>
  </div>

  <!-- TAB 3: SECURITY PROOF -->
  <div id="tab-proof" class="panel">
    <div class="grid-2">
      <div class="card">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
          <h3 style="margin:0;">Live Dual-Connector Zero-Secret Audit</h3>
          <button class="btn secondary" onclick="loadProof()">Re-Verify Now</button>
        </div>
        <pre class="code" id="proof-json">Loading live proof...</pre>
      </div>
      <div class="card">
        <h3>Box Connector Gateway Guardrail Live Test</h3>
        <p style="font-size:13px;color:var(--muted);margin-top:0;">
          Fly.io's Box Connector forwards reads, folder creation, and uploads, while hard-blocking destructive
          <code>DELETE</code>, sharing changes, and admin endpoints at the host gateway. Click below to send a live
          <code>DELETE /2.0/files/999999999999</code> from inside this Sprite and inspect the gateway's live HTTP 403 block.
        </p>
        <button class="btn danger" id="btn-guard" onclick="runGuardrailTest()">Test Live DELETE Guardrail</button>
        <pre class="code" id="guard-json" style="margin-top:12px;">Click button to execute live gateway guardrail test...</pre>
      </div>
    </div>
  </div>

  <div style="text-align:center;font-size:12px;color:var(--muted);margin-top:20px;">
    Built by <a href="https://github.com/shang309073819/boxsprite-auditor" target="_blank" rel="noopener">Daniel Chen</a>
    for <a href="https://fly.io/hackmas" target="_blank" rel="noopener">Fly.io Hack-mas 2026 (Box Partner Track &amp; Main Prize)</a>
    · Durable Sprite SQLite Ledger · Zero Credentials Inside VM
  </div>
</div>

<script>
let workspaceCache = null;

function switchTab(name) {
  document.querySelectorAll('.tab').forEach(b => b.classList.toggle('active', b.dataset.tab === name));
  document.querySelectorAll('.panel').forEach(p => p.classList.toggle('active', p.id === 'tab-' + name));
  if (name === 'box') loadWorkspace();
  if (name === 'proof') loadProof();
}

function setStatus(msg) {
  const el = document.getElementById('audit-status');
  if (!msg) { el.style.display = 'none'; return; }
  el.style.display = 'block';
  el.textContent = msg;
}

function esc(s) {
  return String(s ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
}

async function loadWorkspace() {
  const res = await fetch('/api/workspace');
  const d = await res.json();
  workspaceCache = d;
  const specs = d.specs || [];
  const reports = d.reports || [];
  document.getElementById('kpi-specs').textContent = specs.length;
  document.getElementById('kpi-reports').textContent = reports.length;

  const sel = document.getElementById('spec-select');
  const prev = sel.value;
  sel.innerHTML = specs.map(f => `<option value="${esc(f.id)}" data-name="${esc(f.name)}">${esc(f.name)} (Box #${esc(f.id)})</option>`).join('');
  if (prev && specs.some(s => s.id === prev)) sel.value = prev;
  syncRepoHint();

  document.getElementById('specs-list').innerHTML = specs.map(f => `
    <li>
      <div><strong>${esc(f.name)}</strong><div class="file-meta">Box ID: ${esc(f.id)} · ${f.size || 0} B</div></div>
      <button class="btn secondary" style="padding:6px 10px;font-size:12px;" onclick="previewBoxFile('${esc(f.id)}','${esc(f.name)}')">Read via Box</button>
    </li>`).join('') || '<li>No spec files found</li>';

  document.getElementById('reports-list').innerHTML = reports.map(f => `
    <li>
      <div><strong>${esc(f.name)}</strong><div class="file-meta">Box ID: ${esc(f.id)} · v${esc(f.version_number || '1')} · ${f.size || 0} B</div></div>
      <button class="btn secondary" style="padding:6px 10px;font-size:12px;" onclick="previewBoxFile('${esc(f.id)}','${esc(f.name)}')">Read Report</button>
    </li>`).join('') || '<li>Run an audit to upload the first report to Box</li>';

  if (d.latest_audit) renderAudit(d.latest_audit);
}

function syncRepoHint() {
  const sel = document.getElementById('spec-select');
  const name = sel.selectedOptions[0]?.dataset?.name || '';
  const map = {
    'SPEC-01-FlySprites-ZeroSecret-Policy.md': 'shang309073819/knitroast-98',
    'SPEC-02-Flyctl-Release-Readiness.md': 'superfly/flyctl',
    'SPEC-03-TAORoute-AI-Router-Compliance.md': 'shang309073819/taoroute-desk'
  };
  if (map[name]) document.getElementById('repo-input').value = map[name];
}

async function runAudit() {
  const sel = document.getElementById('spec-select');
  const fileId = sel.value;
  const fileName = sel.selectedOptions[0]?.dataset?.name || '';
  const repo = document.getElementById('repo-input').value.trim();
  if (!fileId) return;
  const btn = document.getElementById('btn-run');
  btn.disabled = true;
  setStatus('Running live audit: reading ' + fileName + ' via Box Connector -> auditing ' + (repo || 'spec target') + ' via GitHub Connector -> uploading signed report back to Box...');
  try {
    const res = await fetch('/api/audit', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({spec_file_id: fileId, spec_file_name: fileName, target_repo: repo})
    });
    const d = await res.json();
    if (!res.ok) throw new Error(d.error || 'Audit failed');
    renderAudit(d.audit);
    const up = d.audit.box_report_upload || {};
    setStatus('Completed ' + d.audit.audit_id + ': ' + d.audit.verdict + ' (' + d.audit.score + '/100) · Uploaded ' + up.file_name + ' to Box (File ID ' + up.file_id + ', v' + up.version_number + ')');
    loadWorkspace();
  } catch (e) {
    setStatus('Error: ' + e.message);
  } finally {
    btn.disabled = false;
  }
}

function renderAudit(a) {
  document.getElementById('audit-title').textContent = a.github_repo.full_name + ' vs ' + a.box_spec.file_name;
  const v = document.getElementById('audit-verdict');
  v.textContent = a.verdict + ' · ' + a.score + '/100';
  v.className = 'badge ' + a.verdict;

  document.getElementById('checks-body').innerHTML = (a.checks || []).map(c => `
    <tr>
      <td><code>${esc(c.rule)}</code></td>
      <td><span class="badge ${esc(c.status)}">${esc(c.status)}</span></td>
      <td>${esc(c.evidence)}</td>
    </tr>`).join('');

  const up = a.box_report_upload || {};
  document.getElementById('receipt-box').innerHTML = `
    <div><strong>Audit ID:</strong> <code>${esc(a.audit_id)}</code></div>
    <div><strong>Box Spec ID:</strong> <code>${esc(a.box_spec.file_id)}</code> (${esc(a.box_spec.file_name)})</div>
    <div><strong>Uploaded Box Report:</strong> <code>${esc(up.file_name || '—')}</code> (Box ID <code>${esc(up.file_id || '—')}</code>, v${esc(up.version_number || '1')})</div>
    <div><strong>GitHub Target:</strong> <a href="${esc(a.github_repo.html_url)}" target="_blank" rel="noopener">${esc(a.github_repo.full_name)}</a> (${esc(a.github_repo.language)}, ★${Number(a.github_repo.stars).toLocaleString()})</div>
    <div><strong>Zero-Secret VM Env:</strong> <span class="badge PASS">${a.env_audit.secret_env_var_count} secrets in os.environ</span></div>
    <div><strong>Receipt SHA-256:</strong> <code style="word-break:break-all;font-size:11px;">${esc(a.receipt_sha256)}</code></div>
  `;

  const lines = (a.connector_trace || []).map(t =>
    `[${(t.provider||'').toUpperCase()} ${t.connector_id}] ${t.method||'GET'} ${t.path} -> HTTP ${t.status} (${t.latency_ms}ms) auth_header_by_sprite=false`
  );
  document.getElementById('trace-box').textContent = lines.join('\n') || '—';
}

async function previewBoxFile(id, name) {
  document.getElementById('preview-title').textContent = name + ' (Box #' + id + ')';
  document.getElementById('preview-meta').textContent = 'Streaming live from Box via http://sprite.internal/v1/gateway/box/...';
  const res = await fetch('/api/box/file?id=' + encodeURIComponent(id));
  const d = await res.json();
  if (!res.ok) {
    document.getElementById('preview-body').textContent = 'Error: ' + d.error;
    return;
  }
  document.getElementById('preview-meta').textContent = 'Live Box Connector fetch · HTTP ' + d.meta.status + ' · ' + d.meta.latency_ms + 'ms · SHA-256: ' + d.meta.sha256;
  document.getElementById('preview-body').textContent = d.content;
}

async function loadProof() {
  const res = await fetch('/api/zero-secret-proof');
  const d = await res.json();
  document.getElementById('proof-json').textContent = JSON.stringify(d, null, 2);
  const cnt = d.environment_secret_audit?.secret_env_var_count ?? 0;
  document.getElementById('kpi-secrets').textContent = cnt;
  document.getElementById('env-pill').textContent = cnt + ' SECRETS IN VM';
}

async function runGuardrailTest() {
  const btn = document.getElementById('btn-guard');
  btn.disabled = true;
  try {
    const res = await fetch('/api/guardrail-test', {method: 'POST'});
    const d = await res.json();
    document.getElementById('guard-json').textContent = JSON.stringify(d, null, 2);
  } finally {
    btn.disabled = false;
  }
}

loadWorkspace();
loadProof();
</script>
</body>
</html>
"""
