# AegisAudit

<p align="center">
  <a href="https://github.com/darshith47/aegisaudit/actions/workflows/ci.yml">
    <img src="https://img.shields.io/github/actions/workflow/status/darshith47/aegisaudit/ci.yml?branch=main&style=for-the-badge&label=CI&color=00C853&labelColor=0B1220" alt="CI Status" />
  </a>
  <img src="https://img.shields.io/badge/Python-3.10%2B-00E5FF?style=for-the-badge&logo=python&logoColor=0B1220" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/FastAPI-0.109%2B-00C853?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI 0.109+" />
  <img src="https://img.shields.io/badge/React-18.2%2B-00E5FF?style=for-the-badge&logo=react&logoColor=0B1220" alt="React 18.2+" />
  <img src="https://img.shields.io/badge/TypeScript-5.2%2B-0B1220?style=for-the-badge&logo=typescript&logoColor=00E5FF" alt="TypeScript 5.2+" />
  <img src="https://img.shields.io/badge/PostgreSQL-15-0B1220?style=for-the-badge&logo=postgresql&logoColor=00E5FF" alt="PostgreSQL 15" />
  <img src="https://img.shields.io/badge/Redis-7.0-FF5252?style=for-the-badge&logo=redis&logoColor=white" alt="Redis 7.0" />
  <img src="https://img.shields.io/badge/License-MIT-00C853?style=for-the-badge" alt="MIT License" />
</p>

<p align="center">
  <strong>A scope-enforced credential auditing platform that validates passwords and logins only against explicitly authorized targets.</strong>
</p>

![AegisAudit Dashboard](docs/images/stage1-dashboard.png)

*Additional UI preview notes are in [docs/images/](docs/images/).*

---

## What is AegisAudit?

AegisAudit orchestrates credential auditing workflows against explicitly authorized hosts, CIDRs, ports, and protocols. Every assessment job passes through a non-bypassable Centralized Scope Engine before execution, rejecting any out-of-scope target and recording the decision in an audit log. Completed jobs hash raw tool output with SHA-256 to create a tamper-evident evidence record and render findings as executive Markdown or HTML reports.

---

## Why It Matters

- **Weak credentials drive most breaches:** Recurring, scoped password and login audits surface exposed defaults before attackers do.
- **Unbounded offensive tooling is unsafe:** A pre-execution scope gate prevents adapters from targeting unapproved hosts, subnets, or ports.
- **Raw scanner output is not actionable:** Structured findings and severity-rated reports translate technical telemetry into concrete remediation steps.

---

## Security Guardrails & Limitations

> [!IMPORTANT]
> **Authorized Security Testing Only.** Never run live assessments against systems without explicit written permission.

- **Mock Mode by Default (`MOCK_ENGINE=true`):** Simulates assessment output tagged `[DEMO / MOCK]` without invoking external binaries or sending network packets.
- **Non-Bypassable Scope Gate:** `ScopeEngine.validate_target()` runs prior to execution and marks unauthorized targets `rejected_out_of_scope` while logging an audit event.
- **No Shell Expansion:** Tool commands are built as explicit argument lists (`List[str]`); shell evaluation (`shell=True`) is never used.
- **Production Secret Barrier:** When `ENVIRONMENT=production`, startup aborts if `JWT_SECRET` is under 32 characters or retains a `CHANGE_ME` placeholder.
- **Tamper-Evident Evidence:** Raw output is stamped with a SHA-256 digest on completion. *Limitation: SHA-256 proves integrity of stored output, not the legality of the scan — authorization is enforced by the Scope Engine before execution.*
- **Verifiable Integrity:** Evidence integrity is independently verifiable: `python -m app.cli.verify <finding_id>`.
- **Scope Exclusion:** Responder is deliberately excluded — network poisoning contradicts the scope-enforcement guarantee.

### Reporting & Evidence

- **Integrity Verification CLI:** `python -m app.cli.verify <finding_id>` re-hashes stored evidence (`OK`, `MISMATCH` exit `2`, `NOT_FOUND` exit `1`).
- **CVSS v3 Classification:** `compute_from_vector()` computes optional `cvss_score` and `cvss_severity`, filterable via `GET /api/v1/findings/?severity=critical,high`.
- **Sanitized HTML & PDF Export:** `GET /api/v1/assessments/{id}/report?format=html|pdf` renders autoescaped Jinja2 HTML reports and optional WeasyPrint PDFs.
- **Remediation Tracking:** `PATCH /api/v1/findings/{id}/remediation` updates status (`open`, `accepted`, `fixed`, `false_positive`), sets `resolved_at`, and appends an audit log entry.

---

## Architecture

```mermaid
graph TD
    classDef navy fill:#0B1220,stroke:#00E5FF,stroke-width:2px,color:#FFFFFF;
    classDef cyan fill:#00E5FF,stroke:#0B1220,stroke-width:2px,color:#0B1220;
    classDef green fill:#00C853,stroke:#0B1220,stroke-width:2px,color:#FFFFFF;
    classDef amber fill:#FFB300,stroke:#0B1220,stroke-width:2px,color:#0B1220;
    classDef red fill:#FF5252,stroke:#0B1220,stroke-width:2px,color:#FFFFFF;

    ReactUI["React 18 + TypeScript SPA"]:::cyan -->|"HTTP / Nginx /api proxy"| FastAPI["FastAPI REST API (/api/v1)"]:::navy
    FastAPI --> Auth["JWT + RBAC (Admin / Auditor / Viewer)"]:::navy
    Auth --> Runner["JobRunnerService"]:::navy
    Runner --> ScopeEngine["Centralized Scope Engine"]:::amber
    ScopeEngine -->|"Out of Scope"| Reject["rejected_out_of_scope + AuditLog"]:::red
    ScopeEngine -->|"In Scope"| Registry["Engine Adapter Registry"]:::green
    Registry --> Hashcat["Hashcat Adapter"]:::green
    Registry --> John["John the Ripper Adapter"]:::green
    Registry --> Hydra["Hydra Adapter"]:::green
    Runner -->|"SHA-256 Digest + Findings"| DB[("PostgreSQL 15 / SQLite")]:::navy
    FastAPI -.->|"Configured Cache/Queue"| Redis[("Redis 7")]:::navy
```

---

## Security Engine Matrix

| Engine | Category | Status | Network | Scope Validation | Description |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **Hashcat** | Password Audit | ✅ Implemented | No | N/A | Dictionary and ruleset password recovery |
| **John the Ripper** | Password Audit | ✅ Implemented | No | N/A | Multi-algorithm offline hash auditing |
| **Hydra** | Authentication | ✅ Implemented | Yes | Required | Network login auditing (SSH, HTTP, FTP, RDP) |
| **Medusa** | Authentication | ✅ Implemented | Yes | Required | Parallelized network authentication testing |
| **Ncrack** | Authentication | ✅ Implemented | Yes | Required | High-speed network service login auditing |
| **Patator** | Authentication | ✅ Implemented | Yes | Required | Modular multi-protocol credential auditing |
| **Crowbar** | Authentication | ✅ Implemented | Yes | Required | Remote access credential auditing (RDP, SSH keys, VNC, OpenVPN) |
| **Name-That-Hash** | Identification | ✅ Implemented | No | N/A | Offline hash type classifier with JSON output |
| **Hash-Identifier** | Identification | ✅ Implemented | No | N/A | Offline interactive hash format classifier |
| **CeWL** | Wordlist Gen | ✅ Implemented | No | N/A | Custom dictionary generator (`WORDLIST_ARTIFACT_DIR`) |
| **Crunch** | Wordlist Gen | ✅ Implemented | No | N/A | Pattern and charset wordlist generator (`WORDLIST_ARTIFACT_DIR`) |

**Roadmap:** Nmap, Nuclei, Kerbrute, NetExec, BloodHound, Impacket, Nikto, ZAP, Subfinder, httpx, Amass, Pack, and Mentalist (Responder excluded by design).

---

## Quick Start

```bash
git clone https://github.com/darshith47/aegisaudit.git
cd aegisaudit
cp .env.example .env
docker compose up --build -d
```

- **Web Dashboard:** [http://localhost:3000](http://localhost:3000) (Nginx proxies `/api/` to `backend:8000`)
- **API Docs (Swagger):** [http://localhost:8000/docs](http://localhost:8000/docs)
- **Health Check:** [http://localhost:8000/health](http://localhost:8000/health)

### Pre-Seeded Development Accounts

On first startup, the backend seeds an *Internal Lab Network Scope* (`10.0.0.0/24, 192.168.1.0/24, 127.0.0.1, localhost, demo.lab`) and three demonstration users:

| Role | Username | Password | Permissions |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin` | `DemoAdmin2026!` | Full access: scopes, assessments, jobs, reports, audit logs |
| **Auditor** | `auditor` | `DemoAuditor2026!` | Create scopes/assessments, launch jobs, view audit logs & reports |
| **Viewer** | `viewer` | `DemoViewer2026!` | Read-only access to assessments, findings, and reports |

---

<details>
<summary><strong>Configuration Parameters (.env &amp; app/config.py)</strong></summary>

| Parameter | Default | Description |
| :--- | :--- | :--- |
| `ENVIRONMENT` | `development` | Runtime environment (`development`, `staging`, `production`) |
| `LOG_LEVEL` | `INFO` | Logging verbosity |
| `DATABASE_URL` | `postgresql+psycopg://...` | PostgreSQL (`psycopg` v3) or SQLite connection string |
| `REDIS_URL` | `redis://redis:6379/0` | Redis connection URL |
| `JWT_SECRET` | `CHANGE_ME_...` | JWT signing key (must be ≥ 32 chars and non-placeholder in production) |
| `JWT_ALGORITHM` | `HS256` | JWT signature algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Access token lifetime in minutes |
| `CORS_ORIGINS` | `http://localhost:3000,...` | Comma-separated allowed browser origins |
| `MOCK_ENGINE` | `true` | Enables safe `[DEMO / MOCK]` simulation mode |
| `HASHCAT_PATH` | `/usr/bin/hashcat` | Hashcat binary path when `MOCK_ENGINE=false` |
| `JOHN_PATH` | `/usr/sbin/john` | John the Ripper binary path when `MOCK_ENGINE=false` |
| `HYDRA_PATH` | `/usr/bin/hydra` | Hydra binary path when `MOCK_ENGINE=false` |
| `MEDUSA_PATH` | `/usr/bin/medusa` | Medusa binary path |
| `NCRACK_PATH` | `/usr/bin/ncrack` | Ncrack binary path |
| `PATATOR_PATH` | `/usr/bin/patator` | Patator path reference |
| `CROWBAR_PATH` | `/usr/bin/crowbar` | Crowbar binary path |
| `NTH_PATH` | `/usr/bin/nth` | Name-That-Hash binary path |
| `HASHID_PATH` | `/usr/bin/hash-identifier` | Hash-Identifier binary path |
| `CEWL_PATH` | `/usr/bin/cewl` | CeWL binary path |
| `CRUNCH_PATH` | `/usr/bin/crunch` | Crunch binary path |
| `WORDLIST_PATH` | `/usr/share/wordlists/rockyou.txt` | Default dictionary wordlist path |
| `WORDLIST_ARTIFACT_DIR` | `/var/lib/aegisaudit/wordlists` | Directory for generated CeWL/Crunch wordlists |
| `REPORT_OUTPUT_DIR` | `/var/lib/aegisaudit/reports` | Directory for generated assessment report exports |
| `REPORT_PDF_ENABLED` | `true` | Enables WeasyPrint PDF generation (`503` when unavailable) |
| `MAX_CONCURRENT_JOBS` | `2` | Maximum concurrent job policy limit |
| `JOB_TIMEOUT_SECONDS` | `1800` | Maximum job timeout in seconds |
| `MAX_WORDLIST_SIZE_MB` | `1024` | Wordlist upload size limit in MB |
| `VITE_API_URL` | `http://localhost:8000` | Optional explicit API origin for standalone frontend builds |

</details>

<details>
<summary><strong>Kali Linux Native Setup, Local Testing &amp; Troubleshooting</strong></summary>

### Native Deployment on Kali Linux (Direct Tool Binaries)

```bash
sudo apt update
sudo apt install -y python3-venv python3-pip nodejs npm hashcat john hydra wordlists
sudo gzip -d /usr/share/wordlists/rockyou.txt.gz 2>/dev/null || true

git clone https://github.com/darshith47/aegisaudit.git
cd aegisaudit
cp .env.example .env
# Edit .env to set DATABASE_URL (e.g. sqlite:///./aegisaudit.db), REDIS_URL=redis://localhost:6379/0, and MOCK_ENGINE=false if authorized

cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload &

cd ../frontend
npm ci
npm run dev
```

### Local Checks (Backend &amp; Frontend)

```bash
# Backend checks
cd backend
source .venv/bin/activate
ruff check . && black --check . && mypy app && pytest -v

# Frontend TypeScript check & production build
cd frontend
npm ci
npm run build
```

### Docker Compose Checks on Kali

```bash
sudo docker compose config --quiet
sudo docker compose up --build -d
sudo docker compose ps
curl -fsS http://localhost:8000/health
curl -fsS http://localhost:3000/health
```

### Docker Compose `panic: slice bounds out of range [1:0]`

Docker Compose v2.30–v2.32 BuildKit Bake can panic during image builds. Upgrade `docker-compose-v2` or run `sudo env COMPOSE_BAKE=false docker compose up --build -d`.

</details>

---

## Documentation & License

Architecture, security model, and adapter guides live in [docs/](docs/) ([Architecture](docs/architecture.md), [Security Model](docs/security-model.md), [Engine Adapters](docs/engine-adapters.md)). Licensed under the [MIT License](LICENSE).
