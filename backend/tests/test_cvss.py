import pytest

from app.models.assessment import Assessment, AssessmentStatus
from app.models.finding import Finding, FindingSeverity
from app.services.cvss import apply_cvss_vector, compute_from_vector


def test_cvss_known_vectors():
    # Critical (9.8)
    score, severity = compute_from_vector("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H")
    assert score == 9.8
    assert severity == "critical"

    # Medium (4.2)
    score, severity = compute_from_vector("CVSS:3.1/AV:N/AC:H/PR:L/UI:N/S:U/C:L/I:L/A:N")
    assert score == 4.2
    assert severity == "medium"

    # None (0.0)
    score, severity = compute_from_vector("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:N")
    assert score == 0.0
    assert severity == "none"


def test_cvss_invalid_vector_raises():
    with pytest.raises(ValueError):
        compute_from_vector("NOT_A_VECTOR")


def test_findings_severity_filter_and_null_cvss_default(
    client, auth_headers, db_session, test_scope
):
    assessment = Assessment(
        title="CVSS Filter Assessment",
        target="10.0.0.15",
        engine="hydra",
        status=AssessmentStatus.COMPLETED,
        scope_id=test_scope.id,
    )
    db_session.add(assessment)
    db_session.flush()

    f_crit = Finding(
        assessment_id=assessment.id,
        title="Critical SSH Creds",
        severity=FindingSeverity.CRITICAL,
        vulnerability_type="Weak Auth",
        target="10.0.0.15:22",
        details="Critical credential leak",
    )
    apply_cvss_vector(f_crit, "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H")

    f_low = Finding(
        assessment_id=assessment.id,
        title="Informational Banner",
        severity=FindingSeverity.INFO,
        vulnerability_type="Banner",
        target="10.0.0.15:22",
        details="Banner info",
    )
    apply_cvss_vector(f_low, None)  # Must remain NULL when omitted

    db_session.add_all([f_crit, f_low])
    db_session.commit()

    assert f_low.cvss_vector is None
    assert f_low.cvss_score is None
    assert f_low.cvss_severity is None

    res = client.get("/api/v1/findings/?severity=critical,high", headers=auth_headers)
    assert res.status_code == 200
    items = res.json()
    assert len(items) == 1
    assert items[0]["title"] == "Critical SSH Creds"
    assert items[0]["cvss_score"] == 9.8
    assert items[0]["cvss_severity"] == "critical"
