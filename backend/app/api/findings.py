from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.security import get_current_user, require_role
from app.db.session import get_db
from app.models.audit import AuditLog
from app.models.finding import Finding, FindingSeverity, RemediationStatus
from app.models.user import User, UserRole
from app.schemas.finding import FindingResponse, RemediationUpdateRequest

router = APIRouter(prefix="/findings", tags=["Findings & Evidence"])


@router.get("/", response_model=List[FindingResponse])
def list_findings(
    assessment_id: Optional[int] = None,
    severity: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[Finding]:
    """List identified security findings, optionally filtered by assessment_id or severity."""
    query = db.query(Finding)
    if assessment_id is not None:
        query = query.filter(Finding.assessment_id == assessment_id)

    if severity:
        tokens = [token.strip().lower() for token in severity.split(",") if token.strip()]
        if tokens:
            enum_matches = [
                FindingSeverity[token.upper()]
                for token in tokens
                if token.upper() in FindingSeverity.__members__
            ]
            clauses = [Finding.cvss_severity.in_(tokens)]
            if enum_matches:
                clauses.append(Finding.severity.in_(enum_matches))
            query = query.filter(or_(*clauses))

    return query.order_by(Finding.id.desc()).all()


@router.get("/{finding_id}", response_model=FindingResponse)
def get_finding(
    finding_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
) -> Finding:
    """Get finding details by ID."""
    finding = db.query(Finding).filter(Finding.id == finding_id).first()
    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found.")
    return finding


@router.patch("/{finding_id}/remediation", response_model=FindingResponse)
def update_finding_remediation(
    finding_id: int,
    req: RemediationUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.ADMIN, UserRole.AUDITOR])),
) -> Finding:
    """Update remediation tracking status and note for a finding (Admin / Auditor)."""
    finding = db.query(Finding).filter(Finding.id == finding_id).first()
    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found.")

    previous_status = finding.remediation_status
    finding.remediation_status = req.status.value
    finding.remediation_note = req.note
    if req.status in (RemediationStatus.FIXED, RemediationStatus.FALSE_POSITIVE):
        finding.resolved_at = datetime.now(timezone.utc)
    else:
        finding.resolved_at = None

    audit = AuditLog(
        user_id=current_user.id,
        action="FINDING_REMEDIATION_UPDATED",
        resource=f"finding:{finding.id}",
        details={
            "previous_status": previous_status,
            "status": req.status.value,
            "note": req.note,
        },
    )
    db.add(audit)
    db.commit()
    db.refresh(finding)
    return finding
