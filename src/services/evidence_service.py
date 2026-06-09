"""Service layer for evidence artifact management."""
import uuid
from pathlib import Path
from sqlalchemy.orm import Session
from src.db.models import EvidenceArtifact, AuditEvent, ArtifactType
from src.utils.time import utcnow
from src.utils.files import get_safe_upload_path, allowed_extension, file_size_ok


def attach_evidence(
    db: Session,
    system_id: str,
    artifact_type: str,
    file_name: str,
    file_content: bytes,
    uploaded_by: str,
    description: str = "",
) -> EvidenceArtifact:
    if not allowed_extension(file_name):
        raise ValueError(f"File type not allowed: {file_name}")
    if not file_size_ok(len(file_content)):
        raise ValueError("File exceeds maximum allowed size")

    save_path = get_safe_upload_path(file_name, subdir=system_id)
    save_path.write_bytes(file_content)

    try:
        atype = ArtifactType(artifact_type)
    except ValueError:
        atype = ArtifactType.other

    artifact = EvidenceArtifact(
        id=str(uuid.uuid4()),
        ai_system_id=system_id,
        artifact_type=atype,
        file_name=file_name,
        file_path=str(save_path),
        uploaded_by=uploaded_by,
        description=description,
        metadata_json={"size_bytes": len(file_content), "original_name": file_name},
        created_at=utcnow(),
    )
    db.add(artifact)
    db.add(AuditEvent(
        id=str(uuid.uuid4()),
        entity_type="EvidenceArtifact",
        entity_id=artifact.id,
        action="upload",
        actor=uploaded_by,
        details_json={"system_id": system_id, "file": file_name, "type": artifact_type},
        created_at=utcnow(),
    ))
    db.commit()
    db.refresh(artifact)
    return artifact


def list_evidence(db: Session, system_id: str) -> list[EvidenceArtifact]:
    return db.query(EvidenceArtifact).filter(EvidenceArtifact.ai_system_id == system_id).all()
