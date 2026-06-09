"""Pydantic schemas for validation runs."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel
from src.db.models import ValidationStatus


class ValidationRunResponse(BaseModel):
    id: str
    ai_system_id: str
    validation_type: str
    status: ValidationStatus
    summary: Optional[str]
    metrics_json: Optional[dict]
    executed_by: str
    executed_at: datetime

    model_config = {"from_attributes": True}


class ValidationRunList(BaseModel):
    items: list[ValidationRunResponse]
    total: int
