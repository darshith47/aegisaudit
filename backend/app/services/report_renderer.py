from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from jinja2 import Environment, FileSystemLoader, select_autoescape
from sqlalchemy.orm import Session

from app.config import settings
from app.models.assessment import Assessment
from app.models.finding import Finding, FindingSeverity

TEMPLATES_DIR = Path(__file__).resolve().parents[1] / "templates"

_jinja_env = Environment(
    loader=FileSystemLoader(str(TEMPLATES_DIR)),
    autoescape=select_autoescape(enabled_extensions=("html", "j2", "xml"), default=True),
)


class PdfRendererUnavailableError(RuntimeError):
    """Raised when PDF rendering is requested but WeasyPrint or PDF export is unavailable."""


def _build_report_context(db: Session, assessment_id: int) -> Dict[str, Any]:
    assessment = db.query(Assessment).filter(Assessment.id == assessment_id).first()
    if not assessment:
        raise ValueError(f"Assessment #{assessment_id} not found.")

    findings: List[Finding] = (
        db.query(Finding)
        .filter(Finding.assessment_id == assessment_id)
        .order_by(Finding.id.asc())
        .all()
    )

    severity_counts: Dict[str, int] = {sev.value: 0 for sev in FindingSeverity}
    finding_items: List[Dict[str, Any]] = []
    for finding in findings:
        sev_label = finding.severity.value
        severity_counts[sev_label] = severity_counts.get(sev_label, 0) + 1

        full_hash = finding.evidence.sha256_hash if finding.evidence else "N/A"
        short_hash = full_hash[:12] if full_hash != "N/A" else "N/A"

        finding_items.append(
            {
                "id": finding.id,
                "title": finding.title,
                "severity": sev_label,
                "severity_lower": sev_label.lower(),
                "vulnerability_type": finding.vulnerability_type,
                "target": finding.target,
                "details": finding.details,
                "remediation": finding.remediation,
                "remediation_status": finding.remediation_status or "open",
                "remediation_note": finding.remediation_note,
                "cvss_vector": finding.cvss_vector,
                "cvss_score": finding.cvss_score,
                "cvss_severity": finding.cvss_severity,
                "evidence_id": finding.evidence_id,
                "full_hash": full_hash,
                "short_hash": short_hash,
            }
        )

    total = len(finding_items)
    high_or_crit = severity_counts["CRITICAL"] + severity_counts["HIGH"]
    summary_sentences = (
        f"This assessment evaluated target {assessment.target} with the {assessment.engine} "
        f"engine under authorized scope policy {assessment.scope.name}. "
        f"A total of {total} finding(s) were recorded, including {high_or_crit} Critical or High "
        "severity issue(s). "
        "Each finding retains its linked evidence digest and remediation status for audit "
        "verification."
    )

    return {
        "assessment": assessment,
        "scope": assessment.scope,
        "findings": finding_items,
        "severity_counts": severity_counts,
        "summary_sentences": summary_sentences,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
    }


def render_html_report(db: Session, assessment_id: int) -> str:
    """Render an assessment's executive report cleanly as sanitized HTML."""
    context = _build_report_context(db, assessment_id)
    template = _jinja_env.get_template("report.html.j2")
    return template.render(**context)


def render_pdf_report(db: Session, assessment_id: int) -> bytes:
    """Render an assessment report as PDF via WeasyPrint if enabled and installed."""
    if not settings.REPORT_PDF_ENABLED:
        raise PdfRendererUnavailableError("PDF export is disabled via REPORT_PDF_ENABLED=false.")

    html_body = render_html_report(db, assessment_id)
    try:
        from weasyprint import HTML  # type: ignore[import-not-found]
    except Exception as exc:
        raise PdfRendererUnavailableError(
            f"WeasyPrint PDF renderer is unavailable in this environment: {exc}"
        ) from exc

    try:
        pdf_bytes: bytes = HTML(string=html_body).write_pdf()
        return pdf_bytes
    except Exception as exc:
        raise PdfRendererUnavailableError(f"Failed to render PDF with WeasyPrint: {exc}") from exc
