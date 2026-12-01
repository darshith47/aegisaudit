from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.adapters.registry import engine_registry
from app.core.security import get_current_user, require_role
from app.db.session import get_db
from app.models.assessment import Assessment, AssessmentStatus
from app.models.scope import Scope
from app.models.user import User, UserRole
from app.schemas.assessment import AssessmentCreate, AssessmentResponse
from app.services.report_renderer import (
    PdfRendererUnavailableError,
    render_html_report,
    render_pdf_report,
)

router = APIRouter(prefix="/assessments", tags=["Assessment Management"])


@router.post("/", response_model=AssessmentResponse, status_code=status.HTTP_201_CREATED)
def create_assessment(
    ass_in: AssessmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.ADMIN, UserRole.AUDITOR])),
) -> Assessment:
    """Create a new authorized security assessment."""
    scope = db.query(Scope).filter(Scope.id == ass_in.scope_id).first()
    if not scope:
        raise HTTPException(status_code=404, detail="Selected Scope policy does not exist.")

    # Check if engine exists in registry
    adapter = engine_registry.get_adapter(ass_in.engine)
    if not adapter:
        raise HTTPException(
            status_code=400,
            detail=f"Engine '{ass_in.engine}' is not supported. See /api/v1/engines for matrix.",
        )

    assessment = Assessment(
        title=ass_in.title,
        description=ass_in.description,
        target=ass_in.target,
        engine=ass_in.engine.lower(),
        scope_id=ass_in.scope_id,
        status=AssessmentStatus.CREATED,
    )
    db.add(assessment)
    db.commit()
    db.refresh(assessment)
    return assessment


@router.get("/", response_model=List[AssessmentResponse])
def list_assessments(
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
) -> List[Assessment]:
    """List all credential security assessments."""
    return db.query(Assessment).order_by(Assessment.id.desc()).all()


@router.get("/{assessment_id}", response_model=AssessmentResponse)
def get_assessment(
    assessment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Assessment:
    """Get assessment details by ID."""
    assessment = db.query(Assessment).filter(Assessment.id == assessment_id).first()
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found.")
    return assessment


@router.get("/{assessment_id}/report")
def export_assessment_report(
    assessment_id: int,
    format: str = Query(default="html", description="Output format: html or pdf"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    """Render an assessment executive report in sanitized HTML or WeasyPrint PDF."""
    assessment = db.query(Assessment).filter(Assessment.id == assessment_id).first()
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found.")

    fmt = format.strip().lower()
    if fmt == "html":
        return HTMLResponse(content=render_html_report(db, assessment_id))
    if fmt == "pdf":
        try:
            pdf_bytes = render_pdf_report(db, assessment_id)
        except PdfRendererUnavailableError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="aegisaudit-assessment-{assessment_id}.pdf"'
            },
        )

    raise HTTPException(status_code=400, detail="Unsupported format. Expected 'html' or 'pdf'.")
