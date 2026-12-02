import enum
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, Enum, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.assessment import Assessment
    from app.models.evidence import Evidence


class FindingSeverity(str, enum.Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INFO = "INFO"


class RemediationStatus(str, enum.Enum):
    OPEN = "open"
    ACCEPTED = "accepted"
    FIXED = "fixed"
    FALSE_POSITIVE = "false_positive"


class Finding(Base):
    __tablename__ = "findings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    assessment_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("assessments.id"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    severity: Mapped[FindingSeverity] = mapped_column(Enum(FindingSeverity), nullable=False)
    vulnerability_type: Mapped[str] = mapped_column(String(128), nullable=False)
    target: Mapped[str] = mapped_column(String(255), nullable=False)
    details: Mapped[str] = mapped_column(Text, nullable=False)
    remediation: Mapped[str] = mapped_column(Text, nullable=True)
    evidence_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("evidence.id"), nullable=True
    )
    is_mock: Mapped[bool] = mapped_column(default=True)
    cvss_vector: Mapped[Optional[str]] = mapped_column(String(128), nullable=True, default=None)
    cvss_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True, default=None)
    cvss_severity: Mapped[Optional[str]] = mapped_column(String(16), nullable=True, default=None)
    remediation_status: Mapped[Optional[str]] = mapped_column(
        String(32), nullable=True, default=None
    )
    remediation_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True, default=None)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True, default=None)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )

    assessment: Mapped["Assessment"] = relationship("Assessment", back_populates="findings")
    evidence: Mapped[Optional["Evidence"]] = relationship("Evidence", back_populates="findings")
