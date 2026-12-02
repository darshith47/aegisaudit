import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any, Dict

from fastapi import Depends, FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api import api_router
from app.config import settings
from app.core.security import get_password_hash, verify_password
from app.db.base import Base
from app.db.session import SessionLocal, engine, get_db
from app.models.scope import Scope
from app.models.user import User, UserRole

logger = logging.getLogger("aegisaudit")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Database tables initialization and default demonstration seed setup."""
    try:
        Base.metadata.create_all(bind=engine)
    except SQLAlchemyError as exc:
        logger.error(
            "Database initialization failed while connecting to '%s': %s",
            settings.DATABASE_URL.split("@")[-1],
            exc,
        )
        raise

    # Seed default demonstration accounts & sample scope ONLY in development
    db = SessionLocal()
    try:
        if settings.ENVIRONMENT.lower() == "development":
            demo_accounts = [
                ("admin", "admin@aegisaudit.local", "DemoAdmin2026!", UserRole.ADMIN),
                ("auditor", "auditor@aegisaudit.local", "DemoAuditor2026!", UserRole.AUDITOR),
                ("viewer", "viewer@aegisaudit.local", "DemoViewer2026!", UserRole.VIEWER),
            ]
            for username, email, raw_pwd, role in demo_accounts:
                existing = db.query(User).filter(User.username == username).first()
                if not existing:
                    user = User(
                        username=username,
                        email=email,
                        hashed_password=get_password_hash(raw_pwd),
                        role=role,
                        is_active=True,
                    )
                    db.add(user)

            scope = db.query(Scope).first()
            if not scope:
                demo_scope = Scope(
                    name="Internal Lab Network Scope",
                    description="Authorized lab targets for credential auditing",
                    allowed_targets="10.0.0.0/24, 192.168.1.0/24, 127.0.0.1, localhost, demo.lab",
                    allowed_ports="22,80,443,3389,8080",
                    allowed_protocols="ssh,http,https,rdp,ftp",
                )
                db.add(demo_scope)

            db.commit()
        else:
            existing_admin = db.query(User).filter(User.username == "admin").first()
            if existing_admin and verify_password("DemoAdmin2026!", existing_admin.hashed_password):
                raise RuntimeError(
                    "FATAL SECURITY BARRIER: Default demo admin password is active outside development."
                )
    except SQLAlchemyError as exc:
        db.rollback()
        logger.error("Failed to seed initial AegisAudit records: %s", exc)
        raise
    finally:
        db.close()

    yield


app = FastAPI(
    title="AegisAudit API",
    description="Authorized Credential Security Assessment Platform REST API Engine",
    version="0.1.0",
    lifespan=lifespan,
)

# Configure CORS
origins = settings.cors_origins_list if settings.cors_origins_list else ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API v1 router
app.include_router(api_router)


@app.get("/health", tags=["Health"], response_model=None)
def health_check(db: Session = Depends(get_db)) -> Dict[str, Any] | JSONResponse:
    """Health check endpoint verifying API and database connectivity."""
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        logger.error("Health check database probe failed: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "degraded",
                "database": "unreachable",
                "app": settings.APP_NAME,
                "version": "0.1.0",
            },
        )

    return {
        "status": "online",
        "database": "connected",
        "app": settings.APP_NAME,
        "version": "0.1.0",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
