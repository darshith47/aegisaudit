from typing import Optional, Tuple

from cvss import CVSS3, CVSSError

from app.models.finding import Finding


def compute_from_vector(vector: str) -> Tuple[float, str]:
    """Compute base CVSS v3 score and lowercase severity label from a vector string."""
    if not vector or not vector.strip():
        raise ValueError("CVSS vector cannot be empty.")

    try:
        parsed = CVSS3(vector.strip())
    except CVSSError as exc:
        raise ValueError(f"Invalid CVSS v3 vector '{vector}': {exc}") from exc

    score = float(parsed.base_score)
    severity = str(parsed.severities()[0]).lower()
    return score, severity


def apply_cvss_vector(finding: Finding, vector: Optional[str]) -> None:
    """Populate CVSS fields on a Finding when a vector is provided; keep NULL otherwise."""
    if not vector:
        return
    score, severity = compute_from_vector(vector)
    finding.cvss_vector = vector.strip()
    finding.cvss_score = score
    finding.cvss_severity = severity
