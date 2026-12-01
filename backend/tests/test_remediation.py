from app.core.security import create_access_token, get_password_hash
from app.models.assessment import Assessment, AssessmentStatus
from app.models.audit import AuditLog
from app.models.finding import Finding, FindingSeverity
from app.models.user import User, UserRole


def test_remediation_patch_transitions_audit_and_rbac(client, db_session, test_scope):
    auditor = User(
        username="rem_auditor",
        email="rem_auditor@test.local",
        hashed_password=get_password_hash("AuditorPass123!"),
        role=UserRole.AUDITOR,
    )
    viewer = User(
        username="rem_viewer",
        email="rem_viewer@test.local",
        hashed_password=get_password_hash("ViewerPass123!"),
        role=UserRole.VIEWER,
    )
    assessment = Assessment(
        title="Remediation Tracking Audit",
        target="10.0.0.15",
        engine="hydra",
        status=AssessmentStatus.COMPLETED,
        scope_id=test_scope.id,
    )
    db_session.add_all([auditor, viewer, assessment])
    db_session.flush()

    finding = Finding(
        assessment_id=assessment.id,
        title="Default Credentials Active",
        severity=FindingSeverity.HIGH,
        vulnerability_type="Weak Password",
        target="10.0.0.15:22",
        details="Accepted default credential pair",
    )
    db_session.add(finding)
    db_session.commit()

    auditor_token = create_access_token({"sub": auditor.username, "role": auditor.role.value})
    viewer_token = create_access_token({"sub": viewer.username, "role": viewer.role.value})
    auditor_hdrs = {"Authorization": f"Bearer {auditor_token}"}
    viewer_hdrs = {"Authorization": f"Bearer {viewer_token}"}

    # Viewer cannot mutate remediation state
    viewer_res = client.patch(
        f"/api/v1/findings/{finding.id}/remediation",
        headers=viewer_hdrs,
        json={"status": "fixed", "note": "Attempted by viewer"},
    )
    assert viewer_res.status_code == 403

    # Auditor marks accepted (resolved_at remains None)
    acc_res = client.patch(
        f"/api/v1/findings/{finding.id}/remediation",
        headers=auditor_hdrs,
        json={"status": "accepted", "note": "Risk accepted pending maintenance"},
    )
    assert acc_res.status_code == 200
    assert acc_res.json()["remediation_status"] == "accepted"
    assert acc_res.json()["resolved_at"] is None

    # Auditor marks fixed (resolved_at populated + audit log written)
    fix_res = client.patch(
        f"/api/v1/findings/{finding.id}/remediation",
        headers=auditor_hdrs,
        json={"status": "fixed", "note": "Rotated keys and disabled password login"},
    )
    assert fix_res.status_code == 200
    fix_data = fix_res.json()
    assert fix_data["remediation_status"] == "fixed"
    assert fix_data["remediation_note"] == "Rotated keys and disabled password login"
    assert fix_data["resolved_at"] is not None

    audit_entries = (
        db_session.query(AuditLog).filter(AuditLog.action == "FINDING_REMEDIATION_UPDATED").all()
    )
    assert len(audit_entries) == 2
    assert audit_entries[-1].resource == f"finding:{finding.id}"
    assert audit_entries[-1].details["status"] == "fixed"
