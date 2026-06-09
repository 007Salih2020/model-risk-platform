"""API routes for evidence artifact management."""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from src.db.session import get_db
from src.schemas.evidence import EvidenceArtifactResponse, EvidenceArtifactList
from src.services import evidence_service

router = APIRouter(prefix="/systems", tags=["evidence"])


@router.post("/{system_id}/evidence", response_model=EvidenceArtifactResponse, status_code=201)
async def upload_evidence(
    system_id: str,
    file: UploadFile = File(...),
    artifact_type: str = Form("other"),
    description: str = Form(""),
    uploaded_by: str = Form("api"),
    db: Session = Depends(get_db),
):
    content = await file.read()
    try:
        artifact = evidence_service.attach_evidence(
            db, system_id, artifact_type, file.filename or "upload", content, uploaded_by, description
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return artifact


@router.get("/{system_id}/evidence", response_model=EvidenceArtifactList)
def list_evidence(system_id: str, db: Session = Depends(get_db)):
    items = evidence_service.list_evidence(db, system_id)
    return {"items": items, "total": len(items)}
