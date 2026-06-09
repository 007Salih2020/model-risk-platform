"""Pydantic schemas for evidence artifacts."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel
from src.db.models import ArtifactType


class EvidenceArtifactResponse(BaseModel):
    id: str
    ai_system_id: str
    artifact_type: ArtifactType
    file_name: str
    file_path: str
    uploaded_by: str
    description: Optional[str]
    metadata_json: Optional[dict]
    created_at: datetime

    model_config = {"from_attributes": True}


class EvidenceArtifactList(BaseModel):
    items: list[EvidenceArtifactResponse]
    total: int
