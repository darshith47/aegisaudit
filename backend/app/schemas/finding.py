from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.models.finding import FindingSeverity, RemediationStatus


class RemediationUpdateRequest(BaseModel):
    status: RemediationStatus
    note: Optional[str] = None


class FindingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    assessment_id: int
    title: str
    severity: FindingSeverity
    vulnerability_type: str
    target: str
    details: str
    remediation: Optional[str]
    evidence_id: Optional[int]
    is_mock: bool
    cvss_vector: Optional[str] = None
    cvss_score: Optional[float] = None
    cvss_severity: Optional[str] = None
    remediation_status: Optional[str] = None
    remediation_note: Optional[str] = None
    resolved_at: Optional[datetime] = None
    created_at: datetime
