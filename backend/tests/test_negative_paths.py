import asyncio
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

import jwt
import pytest
from pydantic import ValidationError

from app.adapters.cewl_adapter import CewlAdapter
from app.adapters.hashcat_adapter import HashcatAdapter
from app.adapters.hydra_adapter import HydraAdapter
from app.adapters.patator_adapter import PatatorAdapter
from app.config import Settings, settings
from app.core.security import create_access_token, get_password_hash
from app.models.assessment import Assessment, AssessmentStatus
from app.models.job import Job, JobStatus
from app.models.user import User, UserRole
from app.services.job_runner import JobRunnerService


def _make_user_headers(db_session, username: str, role: UserRole, is_active: bool = True):
    user = User(
        username=username,
        email=f"{username}@test.local",
        hashed_password=get_password_hash("StrongPass123!"),
        role=role,
        is_active=is_active,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    token = create_access_token({"sub": user.username, "role": user.role.value})
    return user, {"Authorization": f"Bearer {token}"}


def test_aud01_register_ignores_caller_role_and_omits_role_from_schema(client, db_session):
    schema_res = client.get("/openapi.json")
    assert schema_res.status_code == 200
    user_create_props = schema_res.json()["components"]["schemas"]["UserCreate"]["properties"]
    assert "role" not in user_create_props

    reg_res = client.post(
        "/api/v1/auth/register",
        json={
            "username": "escalation_probe",
            "email": "escalate@example.com",
            "password": "SecurePassword2026!",
            "role": "admin",
        },
    )
    assert reg_res.status_code == 201
    assert reg_res.json()["role"] == "viewer"
    assert reg_res.json()["role"] != "admin"

    db_user = db_session.query(User).filter(User.username == "escalation_probe").first()
    assert db_user is not None
    assert db_user.role == UserRole.VIEWER


def test_aud02_production_startup_skips_demo_seed_and_rejects_demo_admin(db_session, monkeypatch):
    from app.main import app, lifespan

    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    monkeypatch.setattr("app.main.SessionLocal", lambda: db_session)

    async def _run_lifespan():
        async with lifespan(app):
            pass

    asyncio.run(_run_lifespan())
    assert db_session.query(User).filter(User.username == "admin").first() is None

    # Pre-seed default demo admin -> production startup must fail-closed
    demo_admin = User(
        username="admin",
        email="admin@aegisaudit.local",
        hashed_password=get_password_hash("DemoAdmin2026!"),
        role=UserRole.ADMIN,
        is_active=True,
    )
    db_session.add(demo_admin)
    db_session.commit()

    with pytest.raises(RuntimeError, match="DemoAdmin|demo admin"):
        asyncio.run(_run_lifespan())


def test_aud07_viewer_and_auditor_rbac_boundaries_return_403(client, db_session, test_scope):
    scope_id = test_scope.id
    _, viewer_hdrs = _make_user_headers(db_session, "rbac_viewer", UserRole.VIEWER)
    _, auditor_hdrs = _make_user_headers(db_session, "rbac_auditor", UserRole.AUDITOR)
    _, admin_hdrs = _make_user_headers(db_session, "rbac_admin", UserRole.ADMIN)

    # Viewer cannot reach write/audit routes
    assert (
        client.post(
            "/api/v1/scope/",
            headers=viewer_hdrs,
            json={"name": "vscope", "allowed_targets": "10.0.0.0/24"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/assessments/",
            headers=viewer_hdrs,
            json={
                "title": "vass",
                "target": "10.0.0.5",
                "engine": "hydra",
                "scope_id": scope_id,
            },
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/jobs/launch", headers=viewer_hdrs, json={"assessment_id": 1}
        ).status_code
        == 403
    )
    assert client.get("/api/v1/audit/", headers=viewer_hdrs).status_code == 403

    # Auditor CANNOT create scope (Admin-only); Admin CAN create scope
    aud_scope_res = client.post(
        "/api/v1/scope/",
        headers=auditor_hdrs,
        json={"name": "aud_scope", "allowed_targets": "0.0.0.0/0"},
    )
    assert aud_scope_res.status_code == 403

    adm_scope_res = client.post(
        "/api/v1/scope/",
        headers=admin_hdrs,
        json={"name": "adm_scope", "allowed_targets": "10.0.0.0/24"},
    )
    assert adm_scope_res.status_code == 201


def test_aud08_jwt_barrier_rejects_default_secret_in_staging():
    with pytest.raises(ValidationError, match="FATAL SECURITY BARRIER"):
        Settings(
            ENVIRONMENT="staging",
            JWT_SECRET="CHANGE_ME_FOR_LOCAL_DEVELOPMENT_SECRET_KEY_32_CHARS_MIN",
        )


def test_aud11_expired_and_invalid_jwt_and_inactive_login(client, db_session):
    _make_user_headers(db_session, "jwt_active", UserRole.AUDITOR, is_active=True)
    _make_user_headers(db_session, "jwt_inactive", UserRole.AUDITOR, is_active=False)

    expired_token = create_access_token(
        {"sub": "jwt_active", "role": "auditor"}, expires_delta=timedelta(minutes=-5)
    )
    assert (
        client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {expired_token}"}
        ).status_code
        == 401
    )

    bad_sig = jwt.encode(
        {"sub": "jwt_active"}, "wrong-secret-key-at-least-32-chars", algorithm="HS256"
    )
    assert (
        client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {bad_sig}"}).status_code
        == 401
    )

    inactive_login = client.post(
        "/api/v1/auth/login",
        data={"username": "jwt_inactive", "password": "StrongPass123!"},
    )
    assert inactive_login.status_code == 401


def test_aud03_aud04_aud10_aud11_scope_bypasses_and_subprocess_not_called(
    db_session, test_scope, monkeypatch
):
    monkeypatch.setattr(settings, "MOCK_ENGINE", False)

    # 1. ".txt" target on network Hydra must be REJECTED and never call subprocess.run
    ass_txt = Assessment(
        title="Txt Bypass Attempt",
        target="payload.txt",
        engine="hydra",
        status=AssessmentStatus.CREATED,
        scope_id=test_scope.id,
    )
    # 2. "::ffff:10.0.0.1" IPv6-mapped IPv4 target rejected cleanly
    ass_ipv6 = Assessment(
        title="IPv6 Mapped Attempt",
        target="::ffff:10.0.0.1",
        engine="hydra",
        status=AssessmentStatus.CREATED,
        scope_id=test_scope.id,
    )
    # 3. port=None on network adapter Hydra must be rejected (tuple drift regression)
    ass_noport = Assessment(
        title="Port None Attempt",
        target="10.0.0.15",
        engine="hydra",
        status=AssessmentStatus.CREATED,
        scope_id=test_scope.id,
    )
    # 4. CeWL requires network -> out-of-scope 8.8.8.8 must be rejected
    ass_cewl = Assessment(
        title="CeWL Out of Scope",
        target="8.8.8.8",
        engine="cewl",
        status=AssessmentStatus.CREATED,
        scope_id=test_scope.id,
    )
    db_session.add_all([ass_txt, ass_ipv6, ass_noport, ass_cewl])
    db_session.flush()

    jobs = [
        Job(
            assessment_id=ass_txt.id,
            engine_name="hydra",
            status=JobStatus.QUEUED,
            parameters={"port": 22, "service": "ssh"},
            mock_mode=False,
        ),
        Job(
            assessment_id=ass_ipv6.id,
            engine_name="hydra",
            status=JobStatus.QUEUED,
            parameters={"port": 22, "service": "ssh"},
            mock_mode=False,
        ),
        Job(
            assessment_id=ass_noport.id,
            engine_name="hydra",
            status=JobStatus.QUEUED,
            parameters={"service": "ssh"},
            mock_mode=False,
        ),
        Job(
            assessment_id=ass_cewl.id,
            engine_name="cewl",
            status=JobStatus.QUEUED,
            parameters={"port": 80, "service": "http"},
            mock_mode=False,
        ),
    ]
    db_session.add_all(jobs)
    db_session.commit()

    assert CewlAdapter().requires_network is True
    with patch("app.services.job_runner.subprocess.run") as mock_run:
        for job in jobs:
            executed = JobRunnerService.execute_job(db=db_session, job_id=job.id)
            assert executed.status == JobStatus.REJECTED_OUT_OF_SCOPE
        mock_run.assert_not_called()

    # 5. In-scope IP on disallowed port 22 when allowlist is "80,443" -> REJECTED
    test_scope.allowed_ports = "80,443"
    db_session.commit()
    ok_port80, _ = HydraAdapter().validate_scope(
        test_scope, "10.0.0.15", {"port": 80, "service": "http"}
    )
    bad_port22, _ = HydraAdapter().validate_scope(
        test_scope, "10.0.0.15", {"port": 22, "service": "ssh"}
    )
    assert ok_port80 is True
    assert bad_port22 is False


def test_aud06_input_injection_module_allowlist_and_path_containment(monkeypatch, tmp_path):
    wordlist_dir = tmp_path / "wordlists"
    artifact_dir = tmp_path / "artifacts"
    wordlist_dir.mkdir()
    artifact_dir.mkdir()
    default_wl = wordlist_dir / "rockyou.txt"
    default_wl.write_text("password123\n")
    outside_file = tmp_path / "secret.txt"
    outside_file.write_text("root:x:0:0\n")

    monkeypatch.setattr(settings, "WORDLIST_PATH", str(default_wl))
    monkeypatch.setattr(settings, "WORDLIST_ARTIFACT_DIR", str(artifact_dir))

    with pytest.raises(ValueError):
        HydraAdapter().build_command("10.0.0.15", {"username": "-oProxyCommand=id", "port": 22})

    with pytest.raises(ValueError):
        PatatorAdapter().build_command("10.0.0.15", {"module": "exec", "port": 22})

    with pytest.raises(ValueError):
        HydraAdapter().build_command("10.0.0.15", {"wordlist": "/etc/passwd", "port": 22})

    with pytest.raises(ValueError):
        HashcatAdapter().build_command(
            "5f4dcc3b5aa765d61d8327deb882cf99",
            {"wordlist": str(artifact_dir / ".." / "secret.txt")},
        )

    valid_cmd = HydraAdapter().build_command(
        "10.0.0.15", {"username": "admin", "wordlist": str(default_wl), "port": 22}
    )
    assert str(Path(default_wl).resolve()) in valid_cmd


def test_aud12_port_bounds_and_strict_cidr_validation(client, db_session, test_scope):
    _, admin_hdrs = _make_user_headers(db_session, "cidr_admin", UserRole.ADMIN)

    bad_cidr = client.post(
        "/api/v1/scope/",
        headers=admin_hdrs,
        json={"name": "badcidr", "allowed_targets": "10.0.0.5/24"},
    )
    assert bad_cidr.status_code == 422

    bad_port_zero = client.post(
        "/api/v1/scope/validate",
        headers=admin_hdrs,
        json={"scope_id": test_scope.id, "target": "10.0.0.5", "port": 0},
    )
    assert bad_port_zero.status_code == 422

    bad_port_high = client.post(
        "/api/v1/scope/validate",
        headers=admin_hdrs,
        json={"scope_id": test_scope.id, "target": "10.0.0.5", "port": 65536},
    )
    assert bad_port_high.status_code == 422


def test_aud15_max_concurrent_jobs_limit(client, db_session, test_scope, auth_headers):
    ass = Assessment(
        title="Concurrency Audit",
        target="10.0.0.15",
        engine="hydra",
        status=AssessmentStatus.CREATED,
        scope_id=test_scope.id,
    )
    db_session.add(ass)
    db_session.flush()

    for _ in range(settings.MAX_CONCURRENT_JOBS):
        db_session.add(
            Job(
                assessment_id=ass.id,
                engine_name="hydra",
                status=JobStatus.RUNNING,
                parameters={"port": 22},
            )
        )
    db_session.commit()

    res = client.post(
        "/api/v1/jobs/launch",
        headers=auth_headers,
        json={"assessment_id": ass.id, "parameters": {"port": 22, "service": "ssh"}},
    )
    assert res.status_code == 429


def test_aud16_health_hides_runtime_details(client):
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "online"
    assert "mock_engine" not in data
    assert "environment" not in data


def test_aud17_unique_default_output_filenames(monkeypatch, tmp_path):
    from app.adapters.crunch_adapter import CrunchAdapter
    from app.adapters.medusa_adapter import MedusaAdapter

    monkeypatch.setattr(settings, "WORDLIST_ARTIFACT_DIR", str(tmp_path))
    m1 = MedusaAdapter().resolve_network_tuple("10.0.0.1", {"port": 22})
    assert m1[1] == 22
    cmd1 = MedusaAdapter().build_command("10.0.0.1", {"port": 22})
    cmd2 = MedusaAdapter().build_command("10.0.0.1", {"port": 22})
    assert cmd1[-1] != cmd2[-1]

    c1 = CrunchAdapter().build_command("local", {"min": 4, "max": 4, "charset": "ab"})
    c2 = CrunchAdapter().build_command("local", {"min": 4, "max": 4, "charset": "ab"})
    assert c1[-1] != c2[-1]
