"""Pydantic schemas for approval records."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class ApprovalRequest(BaseModel):
    environment: str  # dev, staging, production
    decision: str     # approve, reject
    approver: str
    comments: Optional[str] = None


class ApprovalRecordResponse(BaseModel):
    id: str
    ai_system_id: str
    environment: str
    decision: str
    approver: str
    comments: Optional[str]
    decided_at: datetime

    model_config = {"from_attributes": True}


class ApprovalRecordList(BaseModel):
    items: list[ApprovalRecordResponse]
    total: int
