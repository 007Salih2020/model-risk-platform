"""Typer CLI for the AI Governance Platform."""
import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(name="model-risk", help="AI Governance Platform CLI")
console = Console()


@app.command("seed-demo")
def seed_demo():
    """Seed 3 realistic enterprise AI service examples into the database."""
    from src.db.session import get_session_factory, get_engine
    from src.db.base import Base
    from src.db import models  # noqa
    from src.services.system_service import create_system
    from src.schemas.system import AISystemCreate, AISystemDetailsSchema
    from src.db.models import ApprovalStatus, RiskTier
    from src.utils.time import utcnow
    from datetime import timedelta
    import uuid

    Base.metadata.create_all(bind=get_engine())
    SessionLocal = get_session_factory()
    db = SessionLocal()

    demo_systems = [
        {
            "payload": AISystemCreate(
                name="DevOps Release Copilot",
                system_type="agentic_workflow",
                version="2.3.1",
                business_owner="Sarah Mitchell",
                technical_owner="James Okafor",
                purpose="Summarize deployment risk, suggest rollout steps, and assist release managers during production changes.",
                business_unit="Platform Engineering",
                model_provider="Azure OpenAI",
                model_name="gpt-4.1",
                deployment_pattern="human-in-loop",
                revalidation_due_date=utcnow() - timedelta(days=15),  # overdue
                details=AISystemDetailsSchema(
                    training_data_summary="Release histories, incident postmortems, service runbooks, and deployment metadata.",
                    inference_data_summary="CI/CD events, deployment manifests, service health signals, and release notes.",
                    human_oversight_method="Release manager approves every recommended production action before execution.",
                    fallback_procedure="Manual release checklist and rollback playbook activated if assistant output is unavailable or low-confidence.",
                    fairness_notes="Not applicable to the primary use case; operational quality reviewed monthly.",
                    privacy_notes="No customer PII required for standard operation; access to internal logs is read-only.",
                    security_notes="Least-privilege access to deployment metadata. No direct production write token stored in the service.",
                    monitoring_notes="Deployment outcome tracking, recommendation accuracy review, and rollback event alerts.",
                    geographic_scope="Internal",
                ),
            ),
            "risk": RiskTier.high,
            "status": ApprovalStatus.approved_staging,
        },
        {
            "payload": AISystemCreate(
                name="Customer Support RAG Assistant",
                system_type="rag",
                version="1.1.0",
                business_owner="Priya Sharma",
                technical_owner="Tom Brennan",
                purpose="Answer customer queries using retrieval-augmented generation over internal help content and product documentation.",
                business_unit="Customer Support",
                model_provider="Azure OpenAI",
                model_name="gpt-4",
                deployment_pattern="real-time API",
                revalidation_due_date=utcnow() + timedelta(days=180),
                details=AISystemDetailsSchema(
                    system_prompt="You are a support assistant. Only answer using retrieved support content and escalate uncertain cases.",
                    retrieval_sources="Azure AI Search index: support-docs, product-docs, FAQ-2026.",
                    training_data_summary="No fine-tuning. Base GPT-4 with RAG over 1,200 internal documents.",
                    inference_data_summary="Customer chat messages. No PII stored in prompt context.",
                    human_oversight_method="Agent escalation available at any point. All conversations reviewed weekly by QA team.",
                    fallback_procedure="Escalate to human agent if confidence score <0.7 or query contains complaint keywords.",
                    privacy_notes="Chat logs anonymised after 30 days. No PII in retrieval index.",
                    security_notes="Prompt injection guardrails active. Output filtered for PII before display.",
                    monitoring_notes="Hallucination rate tracked weekly. Escalation rate monitored daily.",
                    geographic_scope="EU",
                ),
            ),
            "risk": RiskTier.limited,
            "status": ApprovalStatus.approved_staging,
        },
        {
            "payload": AISystemCreate(
                name="Security Alert Triage Assistant",
                system_type="hybrid",
                version="3.0.0",
                business_owner="David Chen",
                technical_owner="Fatima Al-Hassan",
                purpose="Summarize SIEM alerts and recommend next actions for security analysts without auto-closing incidents.",
                business_unit="Security Operations",
                model_provider="Azure OpenAI",
                model_name="gpt-4.1-mini",
                deployment_pattern="batch",
                revalidation_due_date=utcnow() + timedelta(days=60),
                details=AISystemDetailsSchema(
                    training_data_summary="Historic SIEM incidents, analyst notes, and detection engineering playbooks.",
                    inference_data_summary="Security alerts, telemetry summaries, and incident metadata from the SOC pipeline.",
                    human_oversight_method="Analysts approve all recommended actions. The assistant cannot suppress alerts automatically.",
                    fallback_procedure="Revert to rules-only triage queue if model latency or quality thresholds are breached.",
                    fairness_notes="Bias not central to the use case; focus is on false negative rate and containment speed.",
                    privacy_notes="Security telemetry may contain user identifiers and host metadata; retention aligned to SOC policy.",
                    security_notes="Runs in a restricted SOC environment with no outbound delivery other than analyst dashboards.",
                    monitoring_notes="Precision, analyst override rate, and missed-severity reviews tracked weekly.",
                    geographic_scope="Global",
                ),
            ),
            "risk": RiskTier.high,
            "status": ApprovalStatus.under_review,
        },
    ]

    seeded = 0
    for item in demo_systems:
        system = create_system(db, item["payload"], actor="seed-demo")
        system.preliminary_risk_classification = item["risk"]
        system.final_risk_classification = item["risk"]
        system.approval_status = item["status"]
        db.commit()
        seeded += 1
        console.print(f"  ✅ [green]{system.name}[/green] — {item['risk'].value.upper()} risk — {item['status'].value}")

    db.close()
    console.print(f"\n[bold green]✓ Seeded {seeded} demo systems.[/bold green]")
    console.print("Refresh the Streamlit UI to see them in the inventory.")


@app.command("list-systems")
def list_systems():
    """List all registered AI systems."""
    from src.db.session import get_session_factory
    from src.db.models import AISystem

    db = get_session_factory()()
    systems = db.query(AISystem).all()
    db.close()

    if not systems:
        console.print("[yellow]No AI services registered.[/yellow]")
        return

    table = Table(title="AI Service Inventory")
    table.add_column("Name", style="cyan")
    table.add_column("Type")
    table.add_column("Risk Tier", style="bold")
    table.add_column("Status")
    table.add_column("Owner")

    for s in systems:
        risk = (s.final_risk_classification or s.preliminary_risk_classification or "unknown")
        risk_val = risk.value if hasattr(risk, "value") else str(risk)
        status_val = s.approval_status.value if hasattr(s.approval_status, "value") else str(s.approval_status)
        table.add_row(s.name, s.system_type.value, risk_val.upper(), status_val, s.business_owner)

    console.print(table)


if __name__ == "__main__":
    app()
