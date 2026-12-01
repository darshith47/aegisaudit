import hashlib

from app.models.assessment import Assessment, AssessmentStatus
from app.models.evidence import Evidence
from app.models.finding import Finding, FindingSeverity
from app.services.cvss import apply_cvss_vector
from app.services.report_renderer import render_html_report


def test_report_renderer_sections_xss_escaping_and_route(
    client, auth_headers, db_session, test_scope
):
    raw = "raw-output"
    ev = Evidence(raw_output=raw, sha256_hash=hashlib.sha256(raw.encode("utf-8")).hexdigest())
    ass = Assessment(
        title="<script>alert('xss')</script> Audit",
        target="10.0.0.25",
        engine="hydra",
        status=AssessmentStatus.COMPLETED,
        scope_id=test_scope.id,
    )
    db_session.add_all([ev, ass])
    db_session.flush()

    finding = Finding(
        assessment_id=ass.id,
        title="<script>alert(1)</script> Weak Password",
        severity=FindingSeverity.CRITICAL,
        vulnerability_type="Weak Authentication",
        target="10.0.0.25:22",
        details="<img src=x onerror=alert(1)>",
        remediation_status="accepted",
        remediation_note="Mitigated behind VPN",
        evidence_id=ev.id,
    )
    apply_cvss_vector(finding, "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H")
    db_session.add(finding)
    db_session.commit()

    rendered = render_html_report(db_session, ass.id)
    assert "<script>" not in rendered
    assert "&lt;script&gt;" in rendered
    assert "1. Executive Summary" in rendered
    assert "2. Scope Statement" in rendered
    assert "3. Findings Table" in rendered
    assert "4. Per-Finding Detail" in rendered
    assert "5. Evidence Appendix" in rendered
    assert test_scope.allowed_targets in rendered
    assert "accepted" in rendered
    assert f"python -m app.cli.verify {finding.id}" in rendered

    html_res = client.get(f"/api/v1/assessments/{ass.id}/report?format=html", headers=auth_headers)
    assert html_res.status_code == 200
    assert "text/html" in html_res.headers["content-type"]
    assert "<script>" not in html_res.text

    pdf_res = client.get(f"/api/v1/assessments/{ass.id}/report?format=pdf", headers=auth_headers)
    assert pdf_res.status_code in (200, 503)
    if pdf_res.status_code == 503:
        assert "WeasyPrint" in pdf_res.json()["detail"] or "PDF" in pdf_res.json()["detail"]
