# BoxSprite Auditor — Zero-Secret Box × GitHub Compliance Agent on Fly.io Sprites 2

> Built for **Fly.io Hack-mas 2026** (targeting the **Box Partner Prize ($1,500)** + **Grand Prize ($2,500)**)

- **Live Public Fly.io Sprite App:** [https://hackmas-boxvault-catac.sprites.app/](https://hackmas-boxvault-catac.sprites.app/)
- **Live Box Workspace API:** [https://hackmas-boxvault-catac.sprites.app/api/workspace](https://hackmas-boxvault-catac.sprites.app/api/workspace)
- **Live Dual Zero-Secret Proof:** [https://hackmas-boxvault-catac.sprites.app/api/zero-secret-proof](https://hackmas-boxvault-catac.sprites.app/api/zero-secret-proof)

## What It Does

**BoxSprite Auditor** is an autonomous spec-to-code governance agent running live inside a hardware-isolated **Fly.io Sprite 2** microVM (`hackmas-boxvault`) using **two simultaneous zero-secret Sprites Connectors** (**Box OAuth** + **GitHub OAuth**):

1. **Reads real Markdown governance specs from Box** (`/BoxSprite-Specs/`) through Fly.io's Box Connector Gateway (`http://sprite.internal/v1/gateway/box/...`) with **zero Box tokens inside the VM**.
2. **Audits any GitHub repository live** through Fly.io's GitHub Connector Gateway (`http://sprite.internal/v1/gateway/github/...`) — verifying SPDX license, README documentation, GitHub Actions CI status, committed secret-file hygiene, maintenance freshness SLA, and primary language alignment.
3. **Uploads SHA-256 signed Markdown compliance reports back to Box** (`/BoxSprite-Audit-Reports/`) using multipart `/upload/files/content` (and `/upload/files/{id}/content` for automatic Box file versioning on re-audits).
4. **Live-proves Fly.io's Box Gateway Guardrail**: includes an interactive `Test Live DELETE Guardrail` button that fires `DELETE /2.0/files/...` from inside the Sprite and displays the live `HTTP 403 {"error":"endpoint is not supported by the Box connector"}` block — proving a compromised agent cannot delete or share your Box files.

## Dual Zero-Secret Architecture

```
Browser / Judge / MCP Client
        │ HTTPS (public Sprites 2 service URL, auto-wakes <1s)
        ▼
┌────────────────────────────────────────────────────────────────┐
│  Fly.io Sprite 2: hackmas-boxvault (Python 3.14 stdlib)        │
│  - ENV_SECRET_KEYS = [] (0 Box tokens, 0 GitHub tokens in VM)  │
│  - Durable SQLite Audit Ledger (/home/sprite/boxsprite/data)   │
└──────────────────┬──────────────────────────┬──────────────────┘
                   │ NO Authorization header  │ NO Authorization header
                   ▼                          ▼
   ┌───────────────────────────┐  ┌─────────────────────────────┐
   │ Fly.io Box Connector      │  │ Fly.io GitHub Connector     │
   │ /2.0 read + /upload write │  │ Authenticated 5,000 req/hr  │
   │ DELETE/share HARD-BLOCKED │  │ Prefix policy: hackmas-*    │
   └──────────────┬────────────┘  └──────────────┬──────────────┘
                  ▼                              ▼
             api.box.com                    api.github.com
```

## Local Tests & MCP Server

```bash
pip install -e .
pytest -v
python3 -m boxsprite.mcp_server
```

## License

MIT
