# Model Risk Platform

A banking-grade AI Model Risk Management Platform for regulated financial institutions.
Covers the full lifecycle of AI governance: registration, risk classification, validation,
approval, monitoring, and audit — aligned with EU AI Act and SR 11-7 principles.

---

## What it does

Banks operating AI systems face a core governance question: *what do we have, who owns it,
what risk does it carry, and can we prove it was properly validated and approved?*

This platform answers that. It provides:

- A central inventory of all AI and ML systems across the organisation
- Deterministic EU AI Act-aligned risk classification (no LLM decides the tier)
- Evidence management for validation artefacts, model cards, and fairness reports
- A structured approval workflow from dev through to production
- Bias and explainability checks via Fairlearn and SHAP
- Governance reports, SR 11-7 summaries, and full audit pack exports
- A Streamlit web UI and a REST API

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Streamlit UI (ui.py)                  │
│              http://localhost:8501                       │
└────────────────────────┬────────────────────────────────┘
                         │ HTTP
┌────────────────────────▼────────────────────────────────┐
│                 FastAPI Backend (src/main.py)            │
│                 http://localhost:8000                    │
│                                                         │
│  ┌─────────────┐  ┌──────────────┐  ┌───────────────┐  │
│  │  API Routes │  │   Services   │  │ Rules Engine  │  │
│  │  /systems   │  │  system_svc  │  │ (deterministic│  │
│  │  /classify  │  │  approval_svc│  │  risk tiers)  │  │
│  │  /evidence  │  │  report_svc  │  └───────────────┘  │
│  │  /validate  │  │  valid_svc   │                     │
│  │  /approve   │  └──────────────┘  ┌───────────────┐  │
│  │  /report    │                    │  Azure OpenAI │  │
│  │  /dashboard │                    │  (narrative   │  │
│  └─────────────┘                    │   assist only)│  │
│                                     └───────────────┘  │
└────────────────────────┬────────────────────────────────┘
                         │ SQLAlchemy ORM
┌────────────────────────▼────────────────────────────────┐
│          SQLite (local) / PostgreSQL (production)        │
│  ai_systems · risk_assessments · evidence_artifacts      │
│  validation_runs · approval_records · incident_logs      │
│  audit_events                                            │
└─────────────────────────────────────────────────────────┘
```

**Key design decisions:**

- Risk classification is fully deterministic — rules engine only, no LLM in the decision path
- Azure OpenAI is used only for narrative drafting (rationale text, report summaries)
- Every classify, approve, and upload action writes an immutable audit event
- The same service layer is used by both the API and the CLI

---

## Features

| Area | Capability |
|------|-----------|
| Inventory | Register, update, version, and retire AI systems |
| Risk Classification | Deterministic EU AI Act tier assignment with questionnaire |
| Evidence | Upload and track model cards, fairness reports, validation memos |
| Bias Checks | Fairlearn demographic parity and equal opportunity metrics |
| Explainability | SHAP feature importance for tabular ML models |
| Approvals | Dev → Staging → Production approval workflow with audit trail |
| Reporting | Governance summary, EU AI Act, SR 11-7, full audit pack |
| Dashboard | Portfolio view — risk tiers, approval status, overdue reviews |
| Incidents | Log, track, and remediate model incidents |
| Audit Trail | Immutable event log for every governance action |
| CLI | Typer-based CLI for seeding, registering, and reporting |

---

## Quick Start

### 1. Clone and set up

```bash
git clone <your-repo>
cd model-risk-platform
python3 -m venv venv
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env — minimum required: DATABASE_URL
# Azure OpenAI, Search, and ML keys are optional
```

For local testing, SQLite works out of the box:
```
DATABASE_URL=sqlite:///./mrp_local.db
```

### 3. One-click start

```bash
./start.sh
```

This will:
- Clean Python and Streamlit caches
- Activate the venv
- Install dependencies if needed
- Kill any stale processes on ports 8000/8501
- Start FastAPI on http://localhost:8000
- Start Streamlit on http://localhost:8501

### 4. Seed demo data

```bash
venv/bin/python -m src.cli.app seed-demo
venv/bin/python seed_extra.py
```

Populates the database with 3 realistic systems (Credit Risk, RAG Assistant, AML Prioritisation)
plus assessments, approvals, evidence, validation runs, and incidents.

---

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `DATABASE_URL` | Yes | SQLite or PostgreSQL connection string |
| `SECRET_KEY` | Yes | Random secret for token signing — generate with `python3 -c "import secrets; print(secrets.token_hex(32))"` |
| `AZURE_OPENAI_ENDPOINT` | No | Azure OpenAI endpoint for narrative generation |
| `AZURE_OPENAI_API_KEY` | No | Azure OpenAI API key |
| `AZURE_OPENAI_DEPLOYMENT` | No | Deployment name (e.g. `gpt-4`) |
| `AZURE_OPENAI_API_VERSION` | No | API version (e.g. `2024-02-01`) |
| `AZURE_SEARCH_ENDPOINT` | No | Azure AI Search endpoint for policy retrieval |
| `AZURE_SEARCH_API_KEY` | No | Azure AI Search admin key |
| `AZURE_SEARCH_INDEX_NAME` | No | Search index name |
| `AZURE_ML_WORKSPACE` | No | Azure ML workspace name |
| `AZURE_ML_SUBSCRIPTION_ID` | No | Azure subscription ID |
| `AZURE_ML_RESOURCE_GROUP` | No | Azure resource group |
| `UPLOAD_DIR` | No | Local file upload directory (default: `./uploads`) |
| `LOG_LEVEL` | No | Logging level (default: `INFO`) |

The platform runs fully offline without any Azure keys. AI narrative features are simply skipped.

---

## API Reference

Base URL: `http://localhost:8000`
Interactive docs: `http://localhost:8000/docs`

### Systems

```
POST   /systems                          Register a new AI system
GET    /systems                          List all systems
GET    /systems/{id}                     Get system detail
PUT    /systems/{id}                     Update system
DELETE /systems/{id}                     Delete system
```

### Classification

```
POST   /systems/{id}/classify            Run risk classification
GET    /systems/{id}/classifications     List all assessments
```

### Evidence

```
POST   /systems/{id}/evidence            Upload evidence artifact (multipart)
GET    /systems/{id}/evidence            List evidence for a system
```

### Validation

```
POST   /systems/{id}/validate/bias       Run Fairlearn bias check (CSV upload)
POST   /systems/{id}/validate/explainability  Run SHAP explainability (CSV upload)
GET    /systems/{id}/validations         List validation runs
```

### Approvals

```
POST   /systems/{id}/approve             Submit approval decision
GET    /systems/{id}/approvals           List approval history
```

### Reporting

```
GET    /systems/{id}/report              Generate governance report
GET    /systems/{id}/incidents           List incidents
POST   /systems/{id}/incidents           Log new incident
GET    /dashboard/summary                Portfolio dashboard data
GET    /health                           Health check
```

### Example: Register a system

```bash
curl -X POST http://localhost:8000/systems \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Fraud Detection Model",
    "system_type": "classic_ml",
    "version": "1.0.0",
    "business_owner": "Jane Smith",
    "technical_owner": "John Doe",
    "purpose": "Real-time transaction fraud scoring",
    "business_unit": "Payments",
    "model_provider": "Internal",
    "deployment_pattern": "real-time API"
  }'
```

### Example: Run risk classification

```bash
curl -X POST http://localhost:8000/systems/{id}/classify \
  -H "Content-Type: application/json" \
  -d '{
    "questionnaire": {
      "influences_fraud_detection": true,
      "is_customer_facing": true,
      "has_human_review": true,
      "has_monitoring": true
    },
    "assessed_by": "Model Risk Team"
  }'
```

### Example: Approve for production

```bash
curl -X POST http://localhost:8000/systems/{id}/approve \
  -H "Content-Type: application/json" \
  -d '{
    "environment": "production",
    "decision": "approve",
    "approver": "CRO",
    "comments": "Validation complete. Approved with quarterly monitoring."
  }'
```

---

## CLI Reference

```bash
# Seed demo data
venv/bin/python -m src.cli.app seed-demo

# List all registered systems
venv/bin/python -m src.cli.app list-systems
```

---

## Running Tests

Tests use SQLite in-memory — no database setup required.

```bash
venv/bin/python -m pytest tests/ -v
```

Current coverage:

| Test File | Tests | Coverage |
|-----------|-------|----------|
| test_systems_api.py | 8 | CRUD, 404 handling, health |
| test_classification_rules.py | 11 | All risk tiers, API integration |
| test_approval_workflow.py | 6 | Full lifecycle, rejection |
| test_reporting.py | 8 | All report types, dashboard, incidents |

---

## Risk Classification Logic

The classification engine (`src/classification/rules_engine.py`) applies deterministic rules
to questionnaire answers. No LLM is involved in the classification decision.

| Tier | Triggers |
|------|---------|
| Unacceptable | Automated identity verification without human review |
| High | Credit/lending, fraud detection, AML/sanctions, customer eligibility, fundamental rights impact |
| Limited | Customer-facing AI, personal data processing outside internal tools |
| Minimal | Internal productivity tools, experimental/sandbox systems |

The LLM (if configured) may assist with drafting the rationale narrative, but the tier
assignment is always deterministic and requires stored reviewer confirmation to finalise.

---

## Compliance Mapping

| Requirement | Implementation |
|-------------|---------------|
| EU AI Act Art. 5 — Prohibited practices | Unacceptable tier blocks deployment |
| EU AI Act Art. 9 — Risk management | Risk assessment questionnaire + deterministic engine |
| EU AI Act Art. 10 — Data governance | Training/inference data fields in system details |
| EU AI Act Art. 13 — Transparency | Audit event log on every governance action |
| EU AI Act Art. 14 — Human oversight | Human oversight method field + approval workflow |
| EU AI Act Art. 17 — Quality management | Validation runs + evidence artifact management |
| SR 11-7 — Model inventory | AI system registry with ownership and versioning |
| SR 11-7 — Model validation | Independent validation evidence + validation runs |
| SR 11-7 — Ongoing monitoring | Monitoring notes + incident log + revalidation dates |
| SR 11-7 — Model approval | Structured approval workflow with approver audit trail |

---

## Azure Deployment

The platform is container-ready. Recommended Azure architecture:

```
Azure Container Apps
├── FastAPI container  (src/main.py via uvicorn)
├── Streamlit container (ui.py)
├── Azure Database for PostgreSQL Flexible Server
├── Azure Blob Storage  (evidence file storage)
├── Azure Key Vault     (secrets — replace .env)
├── Azure Entra ID      (SSO authentication)
└── Azure AI Search     (policy document retrieval)
```

To switch from SQLite to PostgreSQL, update one line in `.env`:
```
DATABASE_URL=postgresql://user:password@your-server.postgres.database.azure.com/mrp_db
```

Everything else — ORM, migrations, services — works unchanged.

---

## Security Notes

- No secrets are committed to source control — use `.env` locally, Key Vault in production
- The `.env` file is gitignored by default — never commit it
- LLM outputs are advisory only — final risk classification requires human reviewer confirmation
- All governance actions (classify, approve, upload, delete) write immutable audit events
- File uploads are validated for extension and size before storage
- CORS is restricted to known origins (localhost in dev, your domain in production)
- For production: enable Azure Entra ID authentication, enforce HTTPS, rotate the SECRET_KEY

---

## Limitations and Roadmap

**Current limitations:**
- Authentication is a placeholder — not suitable for production without Entra ID integration
- File storage is local disk — use Azure Blob Storage for production
- No email/Teams notifications for overdue reviews or approval requests
- PDF export not yet implemented (markdown reports only)
- LangChain integration is stubbed — narrative generation uses direct Azure OpenAI calls

**Roadmap:**
- Azure Entra ID SSO with AD group-based RBAC
- Azure Blob Storage for evidence files
- Revalidation alert notifications via Azure Communication Services
- LangChain RAG over internal policy documents
- PDF audit pack export
- Azure ML Model Registry integration
- Automated bias monitoring on scheduled cadence
- Multi-tenancy support for group-level deployments


####
- 22.3.2026 - calisiyor

# # # #
- Next

Immediate improvements (next sprint)

Authentication — right now there's no login. Add Azure AD / Entra ID SSO via msal library. Every bank already has this. One config change and you get RBAC for free from AD groups (admin, reviewer, auditor, viewer)

PostgreSQL on Azure — swap the SQLite URL for Azure Database for PostgreSQL Flexible Server. Change one line in .env. Everything else stays the same

LangChain for narrative generation — plug it into 
narrative_generator.py
. Use it to auto-draft the rationale text when classifying, and to generate the audit pack narrative sections from evidence artifacts. Your Azure OpenAI key is already configured

Real evidence storage — currently saves files locally. Replace 
files.py
 with Azure Blob Storage (azure-storage-blob). Files get a blob URL instead of a local path. Audit-safe, immutable, versioned

Real-world scenario gaps to fill

Revalidation alerts — email/Teams notification when revalidation_due_date is approaching. Use Azure Logic Apps or a simple cron job calling the /dashboard/summary endpoint

Model registry integration — connect to Azure ML Model Registry so when a new model version is registered there, it auto-creates a draft entry here. The stub is already in .env

Workflow approvals via email — approvers get an email with approve/reject links instead of logging into the UI. Achievable with Azure Communication Services

Audit pack PDF export — the markdown report is there, add weasyprint or reportlab to render it as a signed PDF for regulators

Azure AI Search over policy docs — your search key is already configured. Index your internal AI policy documents so the classification questionnaire can pull relevant policy text as context

For Azure deployment when ready

Azure Container Apps
├── container: fastapi (src/main.py)
├── container: streamlit (ui.py)
├── Azure Database for PostgreSQL
├── Azure Blob Storage (evidence files)
├── Azure Key Vault (secrets, not .env)
└── Azure Entra ID (authentication)
Cost for a dev/staging environment: roughly £150-300/month. Production with HA: £500-800/month depending on scale.

The architecture is already clean enough — no rewrites needed, just swap the infrastructure layer under it.