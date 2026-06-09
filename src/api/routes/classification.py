"""API routes for risk classification."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from src.db.session import get_db
from src.schemas.classification import ClassificationRequest, RiskAssessmentResponse, ClassificationResult
from src.services import classification_service

router = APIRouter(prefix="/systems", tags=["classification"])


@router.post("/{system_id}/classify", response_model=RiskAssessmentResponse)
def classify_system(system_id: str, request: ClassificationRequest, db: Session = Depends(get_db)):
    try:
        assessment = classification_service.run_classification(db, system_id, request)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    response = RiskAssessmentResponse.model_validate(assessment)
    if hasattr(assessment, "_classification_detail") and assessment._classification_detail:
        d = assessment._classification_detail
        response.classification_detail = ClassificationResult(
            proposed_risk_class=d.proposed_risk_class,
            triggered_rules=d.triggered_rules,
            rationale_text=d.rationale_text,
            required_controls=d.required_controls,
        )
    return response


@router.get("/{system_id}/classifications", response_model=list[RiskAssessmentResponse])
def list_classifications(system_id: str, db: Session = Depends(get_db)):
    return classification_service.list_classifications(db, system_id)
