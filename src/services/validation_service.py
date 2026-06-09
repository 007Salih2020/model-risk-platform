"""Service layer for bias and explainability validation."""
import uuid
import io
import pandas as pd
from sqlalchemy.orm import Session
from src.db.models import ValidationRun, ValidationStatus, EvidenceArtifact, ArtifactType
from src.utils.time import utcnow


def run_bias_check(
    db: Session,
    system_id: str,
    file_content: bytes,
    protected_attributes: list[str],
    executed_by: str,
) -> ValidationRun:
    try:
        df = pd.read_csv(io.BytesIO(file_content))
    except Exception as e:
        raise ValueError(f"Could not parse CSV: {e}")

    required_cols = {"y_true", "y_pred"}
    if not required_cols.issubset(df.columns):
        raise ValueError(f"CSV must contain columns: {required_cols}. Found: {list(df.columns)}")

    metrics = {}
    status = ValidationStatus.passed
    issues = []

    for attr in protected_attributes:
        attr = attr.strip()
        if attr not in df.columns:
            issues.append(f"Protected attribute '{attr}' not found in CSV")
            continue

        try:
            from fairlearn.metrics import demographic_parity_difference, equalized_odds_difference
            dpd = demographic_parity_difference(
                y_true=df["y_true"], y_pred=df["y_pred"], sensitive_features=df[attr]
            )
            eod = equalized_odds_difference(
                y_true=df["y_true"], y_pred=df["y_pred"], sensitive_features=df[attr]
            )
            metrics[attr] = {
                "demographic_parity_difference": round(float(dpd), 4),
                "equalized_odds_difference": round(float(eod), 4),
            }
            if abs(dpd) > 0.1 or abs(eod) > 0.1:
                status = ValidationStatus.warning
                issues.append(f"Fairness threshold exceeded for '{attr}': DPD={dpd:.4f}, EOD={eod:.4f}")
        except ImportError:
            metrics[attr] = {"error": "fairlearn not installed"}
            status = ValidationStatus.warning

    summary = "Bias check completed."
    if issues:
        summary += " Issues: " + "; ".join(issues)

    run = ValidationRun(
        id=str(uuid.uuid4()),
        ai_system_id=system_id,
        validation_type="bias",
        status=status,
        summary=summary,
        metrics_json={"protected_attributes": protected_attributes, "results": metrics},
        executed_by=executed_by,
        executed_at=utcnow(),
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    return run


def run_explainability_check(
    db: Session,
    system_id: str,
    file_content: bytes,
    target_column: str,
    executed_by: str,
) -> ValidationRun:
    try:
        df = pd.read_csv(io.BytesIO(file_content))
    except Exception as e:
        raise ValueError(f"Could not parse CSV: {e}")

    if target_column not in df.columns:
        raise ValueError(f"Target column '{target_column}' not found in CSV")

    metrics = {}
    status = ValidationStatus.passed
    summary = "Explainability check completed."

    try:
        import shap
        from sklearn.ensemble import GradientBoostingClassifier

        X = df.drop(columns=[target_column]).select_dtypes(include="number")
        y = df[target_column]

        model = GradientBoostingClassifier(n_estimators=50, max_depth=3, random_state=42)
        model.fit(X, y)

        explainer = shap.TreeExplainer(model)
        shap_values = explainer.shap_values(X)

        import numpy as np
        mean_abs_shap = dict(zip(X.columns, np.abs(shap_values).mean(axis=0).tolist()))
        top_features = sorted(mean_abs_shap.items(), key=lambda x: x[1], reverse=True)[:10]

        metrics = {
            "top_features": [{"feature": k, "mean_abs_shap": round(v, 6)} for k, v in top_features],
            "n_features": len(X.columns),
            "n_samples": len(X),
        }
    except ImportError:
        metrics = {"error": "shap or sklearn not installed"}
        status = ValidationStatus.warning
        summary = "Explainability check skipped — dependencies not available."
    except Exception as e:
        metrics = {"error": str(e)}
        status = ValidationStatus.failed
        summary = f"Explainability check failed: {e}"

    run = ValidationRun(
        id=str(uuid.uuid4()),
        ai_system_id=system_id,
        validation_type="explainability",
        status=status,
        summary=summary,
        metrics_json=metrics,
        executed_by=executed_by,
        executed_at=utcnow(),
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    return run


def list_validations(db: Session, system_id: str) -> list[ValidationRun]:
    return db.query(ValidationRun).filter(ValidationRun.ai_system_id == system_id).all()
