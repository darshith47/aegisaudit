import hashlib
import os
import subprocess
import sys
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.cli.verify import verify_finding_evidence
from app.db.base import Base
from app.models.assessment import Assessment, AssessmentStatus
from app.models.evidence import Evidence
from app.models.finding import Finding, FindingSeverity
from app.models.scope import Scope


def _create_finding_with_evidence(db_session, test_scope) -> Finding:
    raw = "[DEMO / MOCK] Validated SSH weak login admin:Password123!"
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()

    evidence = Evidence(raw_output=raw, sha256_hash=digest)
    assessment = Assessment(
        title="Verify CLI Assessment",
        target="10.0.0.15",
        engine="hydra",
        status=AssessmentStatus.COMPLETED,
        scope_id=test_scope.id,
    )
    db_session.add_all([evidence, assessment])
    db_session.flush()

    finding = Finding(
        assessment_id=assessment.id,
        title="Weak SSH Password",
        severity=FindingSeverity.CRITICAL,
        vulnerability_type="Weak Service Authentication",
        target="10.0.0.15:22",
        details="Simulated weak password finding",
        evidence_id=evidence.id,
    )
    db_session.add(finding)
    db_session.commit()
    db_session.refresh(finding)
    return finding


def test_cli_verify_ok_mismatch_and_not_found(db_session, test_scope):
    finding = _create_finding_with_evidence(db_session, test_scope)

    code, out = verify_finding_evidence(finding.id, db_session)
    assert code == 0
    assert out.startswith(f"OK {finding.id} ")

    # Tamper with stored raw output without updating sha256_hash
    finding.evidence.raw_output = "[TAMPERED] output modified"
    db_session.commit()

    code_bad, out_bad = verify_finding_evidence(finding.id, db_session)
    assert code_bad == 2
    assert out_bad.startswith(f"MISMATCH {finding.id} expected=")

    code_missing, out_missing = verify_finding_evidence(999999, db_session)
    assert code_missing == 1
    assert out_missing == "NOT_FOUND 999999"


def test_cli_verify_subprocess_execution(tmp_path):
    db_file = tmp_path / "cli_verify_subproc.db"
    db_url = f"sqlite:///{db_file}"
    temp_engine = create_engine(db_url, connect_args={"check_same_thread": False})
    TempSession = sessionmaker(autocommit=False, autoflush=False, bind=temp_engine)
    Base.metadata.create_all(bind=temp_engine)

    with TempSession() as session:
        scope = Scope(name="S", allowed_targets="10.0.0.0/24")
        session.add(scope)
        session.flush()
        ass = Assessment(
            title="A",
            target="10.0.0.1",
            engine="hydra",
            status=AssessmentStatus.COMPLETED,
            scope_id=scope.id,
        )
        raw = "sample-raw-evidence"
        ev = Evidence(raw_output=raw, sha256_hash=hashlib.sha256(raw.encode("utf-8")).hexdigest())
        session.add_all([ass, ev])
        session.flush()
        finding = Finding(
            assessment_id=ass.id,
            title="F",
            severity=FindingSeverity.HIGH,
            vulnerability_type="Auth",
            target="10.0.0.1",
            details="D",
            evidence_id=ev.id,
        )
        session.add(finding)
        session.commit()
        finding_id = str(finding.id)
        evidence_id = ev.id

    backend_dir = Path(__file__).resolve().parents[1]
    env = os.environ.copy()
    env["DATABASE_URL"] = db_url

    ok_res = subprocess.run(  # noqa: S603
        [sys.executable, "-m", "app.cli.verify", finding_id],
        cwd=backend_dir,
        env=env,
        capture_output=True,
        text=True,
    )
    assert ok_res.returncode == 0
    assert ok_res.stdout.startswith(f"OK {finding_id} ")

    with TempSession() as session:
        ev_row = session.query(Evidence).filter(Evidence.id == evidence_id).first()
        assert ev_row is not None
        ev_row.raw_output = "tampered-raw-evidence"
        session.commit()

    bad_res = subprocess.run(  # noqa: S603
        [sys.executable, "-m", "app.cli.verify", finding_id],
        cwd=backend_dir,
        env=env,
        capture_output=True,
        text=True,
    )
    assert bad_res.returncode == 2
    assert bad_res.stdout.startswith(f"MISMATCH {finding_id} expected=")
    temp_engine.dispose()
