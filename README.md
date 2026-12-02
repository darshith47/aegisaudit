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

AegisAudit orchestrates credential auditing workflows against explicitly authorized hosts, CIDRs, ports, and protocols. Every network-facing job is validated by the Centralized Scope Engine against admin-defined scope rules before transitioning to `RUNNING`, rejecting out-of-scope targets and recording each decision in the audit log. Completed jobs hash raw tool output with SHA-256 to support tamper-evident evidence checks and render findings into HTML or optional PDF reports.

---

## Why It Matters

- **Weak credentials drive most breaches:** Recurring, scoped password and login audits surface exposed defaults before attackers do.
- **Unbounded offensive tooling is unsafe:** A pre-execution scope gate prevents network-facing adapters from dispatching against unapproved hosts, CIDRs, or ports.
- **Raw scanner output is not actionable:** Structured findings, CVSS v3 scoring, and severity-rated reports translate telemetry into remediation steps.

---

## Security Guardrails & Known Limitations

> [!IMPORTANT]
> **Authorized Security Testing Only.** Never run live assessments against systems without explicit written permission.

- **Mock Mode by Default (`MOCK_ENGINE=true`):** Simulates output tagged `[DEMO / MOCK]` without invoking OS subprocesses or sending network packets.
- **Pre-Execution Scope Gate:** `BaseEngineAdapter.validate_scope()` resolves `(target, port, protocol)` and calls `ScopeEngine.validate_target()` before any network-facing job enters `RUNNING`. Missing ports on network engines are rejected.
- **No Shell Expansion:** Tool commands are constructed strictly as argument vectors (`List[str]`) with `shell=False` and `JOB_TIMEOUT_SECONDS`; leading `-` flag injection and `..`/out-of-tree file paths are rejected.
- **Environment Security Barriers:** Outside `development`/`local`/`test`, `Settings` refuses short or `CHANGE_ME` `JWT_SECRET` values; outside `development`, startup skips demo seeding and aborts if the default `DemoAdmin2026!` password remains active.
- **Admin-Only Scope Creation & Restricted Self-Registration:** Only `ADMIN` users may create scopes (`POST /api/v1/scope/`); public `POST /api/v1/auth/register` always assigns `VIEWER`.
- **Verifiable Evidence Hashing:** Raw output is hashed with SHA-256 prior to DB persistence (`python -m app.cli.verify <finding_id>`).
- **Scope Exclusion:** Responder is deliberately excluded — network poisoning contradicts the scope-enforcement guarantee.

### Known Limitations

- **String-Based Target Matching (AUD-05):** `ScopeEngine.validate_target()` normalizes strings/CIDRs without live DNS resolution; DNS rebinding is not mitigated.
- **Writable SQL Storage for Audit Log & Evidence (AUD-09):** `audit_logs` and `evidence` live in standard mutable PostgreSQL/SQLite tables without cryptographic hash-chaining or WORM storage; `app.cli.verify` detects post-collection edits to `raw_output`, not simultaneous database modification of both `raw_output` and `sha256_hash`.
- **Single-Tenant Model (AUD-14):** Authenticated endpoints are role-scoped (`Admin`/`Auditor`/`Viewer`) without per-user object ownership (`owner_id`).
- **No Login Rate Limiting (AUD-13):** `/api/v1/auth/login` rejects inactive accounts (`is_active=False`), but Redis-backed brute-force throttling is not wired yet.
- **Synchronous Request Execution:** `POST /api/v1/jobs/launch` runs `JobRunnerService.execute_job()` inline after checking `MAX_CONCURRENT_JOBS`; Celery/Redis async workers are deferred.

### Reporting & Evidence

- **Integrity Verification CLI:** `python -m app.cli.verify <finding_id>` re-hashes stored evidence (`OK`, `MISMATCH` exit `2`, `NOT_FOUND` exit `1`).
- **CVSS v3 Classification:** `compute_from_vector()` computes optional `cvss_score` and `cvss_severity`, filterable via `GET /api/v1/findings/?severity=critical,high`.
- **Sanitized HTML & PDF Export:** `GET /api/v1/assessments/{id}/report?format=html|pdf` renders autoescaped Jinja2 HTML reports and optional WeasyPrint PDFs (`503` when unavailable).
- **Remediation Tracking:** `PATCH /api/v1/findings/{id}/remediation` updates status (`open`, `accepted`, `fixed`, `false_positive`), sets `resolved_at`, and appends an audit log entry.

---

## Architecture

AegisAudit is a scope-enforced job orchestrator wrapped around pluggable credential-auditing engines. No network-facing adapter may dispatch a subprocess command until the Centralized Scope Engine approves the resolved `(target, port, protocol)` tuple.

```mermaid
flowchart TD
    classDef navy fill:#0B1220,stroke:#00E5FF,stroke-width:2px,color:#00E5FF
    classDef cyan fill:#00E5FF,stroke:#0B1220,stroke-width:2px,color:#0B1220
    classDef green fill:#00C853,stroke:#0B1220,stroke-width:2px,color:#0B1220
    classDef amber fill:#FFB300,stroke:#0B1220,stroke-width:2px,color:#0B1220
    classDef red fill:#FF5252,stroke:#0B1220,stroke-width:2px,color:#0B1220

    SPA["React 18 + TypeScript SPA\n(frontend/src/App.tsx)"]:::cyan -->|"HTTP /api/v1/*"| Proxy["Nginx Reverse Proxy\n(frontend/nginx.conf)"]:::navy
    Proxy -->|"http://backend:8000"| API["FastAPI API Layer\n(backend/app/main.py, app/api/*)"]:::navy
    API -->|"HS256 JWT + RBAC"| Auth["Auth & Role Enforcement\n(backend/app/core/security.py)"]:::navy
    Auth -->|"POST /api/v1/jobs/launch"| Job["JobRunnerService\n(backend/app/services/job_runner.py)"]:::navy
    Job -->|"resolve (target, port, protocol)"| Scope{"Centralized Scope Engine\n(backend/app/core/scope_engine.py)"}:::amber
    Scope -->|"rejected"| Reject["JobStatus.REJECTED_OUT_OF_SCOPE\n+ AuditLog (audit_logs)"]:::red
    Scope -->|"approved (or requires_network=False)"| Exec["Adapter build_command() -> List[str]\nMock Mode or subprocess.run(shell=False)"]:::green
    Exec -->|"SHA-256 raw_output"| DB[("PostgreSQL 15 / SQLite\nusers, scopes, assessments,\njobs, findings, evidence, audit_logs")]:::navy
    DB -->|"python -m app.cli.verify"| Verify["Evidence Verify CLI\n(backend/app/cli/verify.py)"]:::cyan
    DB -->|"HTML / PDF Render"| Report["Report Renderer\n(backend/app/services/report_renderer.py)"]:::cyan
    API -.->|"Configured REDIS_URL"| Redis[("Redis 7")]:::navy
```

### Component Responsibilities

| Component | Path | Responsibility |
| :--- | :--- | :--- |
| **SPA & Reverse Proxy** | `frontend/src/App.tsx`, `frontend/nginx.conf` | Serves Vite-built UI assets on port `80` (`3000` host) and proxies `/api/` and `/health` to `backend:8000`. |
| **API Layer** | `backend/app/main.py`, `backend/app/api/*` | Exposes `/health` (`SELECT 1` DB check) and `/api/v1` endpoints (`auth`, `scope`, `assessments`, `jobs`, `findings`, `reports`, `audit`, `engines`); enforces `MAX_CONCURRENT_JOBS` on job launch. |
| **Auth Middleware** | `backend/app/core/security.py`, `backend/app/config.py` | Verifies `bcrypt` credentials, issues/validates HS256 JWTs (`pyjwt`), enforces `is_active` and RBAC roles (`Admin`, `Auditor`, `Viewer`). |
| **Scope Engine** | `backend/app/core/scope_engine.py` | Validates resolved `(target, port, protocol)` tuples against authorized `scopes` CIDRs, IPs, domains, ports (`1..65535`), and protocols; returns rejection reason on failure. |
| **Adapter Registry & Adapters** | `backend/app/adapters/base.py`, `registry.py`, `*_adapter.py` | Resolves final tuples, enforces CLI `-` flag & safe wordlist path checks, builds `List[str]` commands, parses output, and generates `[DEMO / MOCK]` data. |
| **Job Orchestrator** | `backend/app/services/job_runner.py` | Executes scope gate before `JobStatus.RUNNING`, runs mock mode or `subprocess.run(..., shell=False, timeout=JOB_TIMEOUT_SECONDS)`, hashes output, and stores `Evidence`, `Finding`, and `AuditLog`. |
| **Evidence CLI & Reports** | `backend/app/cli/verify.py`, `report_renderer.py`, `services/cvss.py` | Re-hashes stored `evidence.raw_output`, computes CVSS v3 scores (`cvss`), and renders autoescaped Jinja2 HTML (`report.html.j2`) and optional WeasyPrint PDFs. |
| **Persistence & Migrations** | `backend/app/models/*`, `backend/alembic/versions/*` | SQLAlchemy 2.0 ORM and Alembic migrations (`0001_initial_schema`, `0002_add_cvss_and_remediation`) across `users`, `scopes`, `assessments`, `jobs`, `findings`, `evidence`, and `audit_logs`. |

### Data Flow (`request -> scope -> adapter -> evidence -> report`)

1. **Request:** Client authenticates (`POST /api/v1/auth/login`) and invokes `POST /api/v1/jobs/launch`; `jobs.py` checks `Admin`/`Auditor` role and `MAX_CONCURRENT_JOBS`.
2. **Scope:** `JobRunnerService.execute_job()` calls `adapter.validate_scope()`; network engines (`requires_network=True`) resolve `(target, port, protocol)`, reject `port is None`, and invoke `ScopeEngine.validate_target()`. Out-of-scope targets stop as `rejected_out_of_scope` without calling `subprocess.run`.
3. **Adapter:** In-scope jobs enter `running`; mock mode invokes `adapter.generate_mock_results()`, while live mode (`MOCK_ENGINE=false`) validates arguments/paths in `adapter.build_command()` and dispatches `subprocess.run(cmd, shell=False, timeout=settings.JOB_TIMEOUT_SECONDS)`.
4. **Evidence:** `raw_output` is hashed via `hashlib.sha256` before committing `evidence`, `findings`, and `audit_logs`; `python -m app.cli.verify <finding_id>` checks stored integrity on demand.
5. **Report:** `GET /api/v1/assessments/{id}/report?format=html|pdf` joins assessment, scope, findings, and evidence into sanitized HTML or optional PDF (`503` if WeasyPrint is missing).

### Trust Boundaries

- **Edge -> API:** Unauthenticated requests reach only `/health`, `/api/v1/auth/register` (`VIEWER`-locked), and `/api/v1/auth/login`.
- **Caller -> Scope/Execution:** User-supplied `target`, `port`, `protocol`, `module`, flags, and `wordlist` paths cross validation in `BaseEngineAdapter` and `ScopeEngine` before reaching `build_command()` or `subprocess.run`.
- **Database -> Reports:** Stored `findings` and `assessments` fields pass through Jinja2 `autoescape=True` (zero `|safe`) and `html.escape()` before browser/PDF rendering.

### Five Foundational Invariants

1. **Pre-Dispatch Scope Gate:** Network-facing adapters (`requires_network=True`) cannot transition a job to `RUNNING` or reach `subprocess.run` without explicit `(target, port, protocol)` approval by `ScopeEngine.validate_target()`.
2. **Zero Shell Evaluation:** All commands are constructed as `List[str]` and dispatched with `shell=False`; leading `-` flags, unapproved Patator modules, and out-of-tree paths fail validation with `ValueError`.
3. **Fail-Closed Non-Development Barriers:** Non-dev environments enforce non-default `JWT_SECRET` (`>=32` chars) and abort startup if default demo `admin` credentials exist.
4. **Least-Privilege Auth Defaults:** Public self-registration cannot assign elevated roles (`VIEWER` forced), scope creation requires `ADMIN`, and inactive accounts are rejected at login.
5. **Escaped Reports & Verified Collection Digests:** Report output is always autoescaped, and `Evidence.sha256_hash` is computed before database insertion prior to CLI verification.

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
| **CeWL** | Wordlist Gen | ✅ Implemented | Yes | Required | Custom dictionary generator (`WORDLIST_ARTIFACT_DIR`) |
| **Crunch** | Wordlist Gen | ✅ Implemented | No | N/A | Pattern and charset wordlist generator (`WORDLIST_ARTIFACT_DIR`) |

**Roadmap:** DNS resolution/pinning (`AUD-05`), hash-chained `audit_logs` (`AUD-09`), Redis login rate limiting (`AUD-13`), multi-tenant object ownership (`AUD-14`), and planned adapters (Nmap, Nuclei, Kerbrute, NetExec, BloodHound, Impacket, Nikto, ZAP, Subfinder, httpx, Amass, Pack, Mentalist; Responder excluded by design).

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

When `ENVIRONMENT=development`, startup seeds an *Internal Lab Network Scope* (`10.0.0.0/24, 192.168.1.0/24, 127.0.0.1, localhost, demo.lab`) and three demonstration users:

| Role | Username | Password | Permissions |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin` | `DemoAdmin2026!` | Full access: create scopes, assessments, launch jobs, view reports & audit logs |
| **Auditor** | `auditor` | `DemoAuditor2026!` | Create assessments, launch jobs, update finding remediation, view audit logs & reports |
| **Viewer** | `viewer` | `DemoViewer2026!` | Read-only access to assessments, findings, and reports |

---

<details>
<summary><strong>Configuration Parameters (.env &amp; app/config.py)</strong></summary>

| Parameter | Default | Description |
| :--- | :--- | :--- |
| `ENVIRONMENT` | `development` | Runtime environment (`development`, `local`, `test`, `staging`, `production`) |
| `LOG_LEVEL` | `INFO` | Logging verbosity |
| `DATABASE_URL` | `postgresql+psycopg://...` | PostgreSQL (`psycopg` v3) or SQLite connection string |
| `REDIS_URL` | `redis://redis:6379/0` | Redis connection URL |
| `JWT_SECRET` | `CHANGE_ME_...` | JWT signing key (must be ≥ 32 chars and non-placeholder outside local/dev/test) |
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
| `MAX_CONCURRENT_JOBS` | `2` | Maximum concurrent running jobs enforced on launch |
| `JOB_TIMEOUT_SECONDS` | `1800` | Subprocess execution timeout in seconds |
| `MAX_WORDLIST_SIZE_MB` | `1024` | Maximum wordlist file size enforced by adapter path checks |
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
