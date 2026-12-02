import ipaddress
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ScopeCreate(BaseModel):
    name: str = Field(..., description="Scope title or client identifier")
    description: Optional[str] = None
    allowed_targets: str = Field(
        ..., description="Comma-separated IP addresses, strict CIDRs, or hostnames"
    )
    allowed_ports: str = "22,80,443,3389,8080"
    allowed_protocols: str = "ssh,http,https,rdp,ftp"

    @field_validator("allowed_targets")
    @classmethod
    def validate_allowed_targets(cls, value: str) -> str:
        rules = [r.strip() for r in value.split(",") if r.strip()]
        if not rules:
            raise ValueError("allowed_targets must contain at least one target.")
        for rule in rules:
            if "/" in rule:
                ipaddress.ip_network(rule, strict=True)
        return value

    @field_validator("allowed_ports")
    @classmethod
    def validate_allowed_ports(cls, value: str) -> str:
        ports = [p.strip() for p in value.split(",") if p.strip()]
        for p in ports:
            if p == "*":
                continue
            if not p.isdigit() or not (1 <= int(p) <= 65535):
                raise ValueError(f"Invalid port '{p}' in allowed_ports (expected 1..65535 or '*').")
        return value


class ScopeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: Optional[str]
    allowed_targets: str
    allowed_ports: str
    allowed_protocols: str
    created_at: datetime


class ScopeValidationRequest(BaseModel):
    scope_id: int
    target: str
    port: Optional[int] = Field(default=None, ge=1, le=65535)
    protocol: Optional[str] = None


class ScopeValidationResult(BaseModel):
    is_allowed: bool
    scope_id: int
    target: str
    reason: str
