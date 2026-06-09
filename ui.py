"""
Model Risk Platform - Streamlit Web UI
Connects to the FastAPI backend on a configurable local port.
Run with: streamlit run ui.py
"""
import os
import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
from typing import Optional

# ── Config ────────────────────────────────────────────────────────────────────
DEFAULT_API_BASE = "http://localhost:8000"
FALLBACK_API_BASE = "http://localhost:8090"
API_BASE_STATE_KEY = "mrp_api_base"
API_OVERRIDE_STATE_KEY = "mrp_api_base_override"
REPORT_TYPE_LABELS = {
    "governance_summary": "Governance Summary",
    "security_review": "Security Review",
    "production_readiness": "Production Readiness",
    "customer_impact": "Customer Impact",
    "evidence_pack": "Evidence Pack",
    "full": "Full Governance Pack",
}

st.set_page_config(
    page_title="AI Governance Platform",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Helpers ───────────────────────────────────────────────────────────────────

def _normalize_api_base(base: Optional[str]) -> str:
    return (base or "").strip().rstrip("/")


def _configured_api_base() -> str:
    return _normalize_api_base(
        st.session_state.get(API_OVERRIDE_STATE_KEY) or os.getenv("MRP_API_BASE", "")
    )


def format_report_type(report_type: str) -> str:
    return REPORT_TYPE_LABELS.get(report_type, report_type.replace("_", " ").title())


def _candidate_api_bases() -> list[str]:
    configured = _configured_api_base()
    current = _normalize_api_base(st.session_state.get(API_BASE_STATE_KEY))
    candidates = []
    for base in [configured, current, FALLBACK_API_BASE, DEFAULT_API_BASE]:
        if base and base not in candidates:
            candidates.append(base)
    return candidates


def _looks_like_mrp_api(base: str) -> bool:
    try:
        r = requests.get(f"{base}/health", timeout=2)
        if r.status_code != 200:
            return False
        data = r.json()
        return (
            isinstance(data, dict)
            and data.get("status") == "ok"
            and "database" in data
            and "version" in data
        )
    except Exception:
        return False


def resolve_api_base() -> str:
    current = _normalize_api_base(st.session_state.get(API_BASE_STATE_KEY))
    if current and _looks_like_mrp_api(current):
        return current

    candidates = _candidate_api_bases()
    for base in candidates:
        if _looks_like_mrp_api(base):
            st.session_state[API_BASE_STATE_KEY] = base
            return base
    fallback = _configured_api_base() or current or FALLBACK_API_BASE
    st.session_state[API_BASE_STATE_KEY] = fallback
    return fallback


API_CONNECTION_HINT = "Start the FastAPI backend on port 8090 or set MRP_API_BASE to the correct URL."


def api_request(method: str, path: str, timeout: int = 5, **kwargs) -> Optional[requests.Response]:
    preferred = resolve_api_base()
    candidates = [preferred] + [base for base in _candidate_api_bases() if base != preferred]
    last_error = None

    for base in candidates:
        try:
            response = requests.request(method, f"{base}{path}", timeout=timeout, **kwargs)
            if response.status_code == 404 and not _looks_like_mrp_api(base):
                last_error = f"{base} is not the Model Risk Platform API. Retrying another backend."
                continue
            response.raise_for_status()
            st.session_state[API_BASE_STATE_KEY] = base
            return response
        except requests.exceptions.ConnectionError:
            last_error = f"Cannot connect to API at {base}. {API_CONNECTION_HINT}"
            continue
        except requests.exceptions.HTTPError as e:
            last_error = f"API error from {base}: {e}"
            break
        except Exception as e:
            last_error = f"API error from {base}: {e}"
            break

    st.error(last_error or f"Cannot connect to API. {API_CONNECTION_HINT}")
    return None


def api_get(path: str) -> Optional[dict]:
    response = api_request("GET", path, timeout=5)
    if response is None:
        return None
    return response.json()


def api_post(path: str, payload: dict) -> Optional[dict]:
    response = api_request("POST", path, json=payload, timeout=10)
    if response is None:
        return None
    return response.json()


def risk_color(tier: str) -> str:
    return {
        "unacceptable": "#d32f2f",
        "high": "#f57c00",
        "limited": "#fbc02d",
        "minimal": "#388e3c",
        "unknown": "#9e9e9e",
    }.get(tier.lower() if tier else "unknown", "#9e9e9e")


def status_badge(status: str) -> str:
    colors = {
        "draft": "gray", "submitted": "blue", "under_review": "orange",
        "approved_dev": "lightgreen", "approved_staging": "green",
        "approved_production": "darkgreen", "rejected": "red", "retired": "purple",
    }
    c = colors.get(status, "gray")
    return f'<span style="background:{c};color:white;padding:2px 8px;border-radius:4px;font-size:0.8em">{status}</span>'


# ── Sidebar Navigation ────────────────────────────────────────────────────────

st.sidebar.image("https://img.icons8.com/color/96/artificial-intelligence.png", width=60)
st.sidebar.title("AI Governance Platform")
st.sidebar.caption("IT, Security, DevOps & Customer AI Controls")
st.sidebar.divider()

page = st.sidebar.radio(
    "Navigate",
    [
        "📊 Dashboard",
        "🗂️ AI Service Inventory",
        "➕ Register Service",
        "🔍 Risk Classification",
        "📎 Evidence Management",
        "✅ Approvals",
        "📋 Reports & Evidence Pack",
        "🚨 Incidents",
        "⚙️ Health",
    ],
)

st.sidebar.divider()
active_api_base = resolve_api_base()
st.sidebar.caption("🔗 API: " + active_api_base)
if active_api_base != DEFAULT_API_BASE:
    st.sidebar.caption("Auto-detected backend port")
with st.sidebar.expander("Backend Settings"):
    manual_api_base = st.text_input(
        "API Base URL",
        value=_configured_api_base() or active_api_base,
        placeholder="http://localhost:8090",
        key="api_base_url_input",
    )
    btn_col1, btn_col2 = st.columns(2)
    if btn_col1.button("Use", use_container_width=True):
        cleaned = _normalize_api_base(manual_api_base)
        if cleaned:
            st.session_state[API_OVERRIDE_STATE_KEY] = cleaned
            st.session_state[API_BASE_STATE_KEY] = cleaned
            st.rerun()
    if btn_col2.button("Auto", use_container_width=True):
        st.session_state.pop(API_OVERRIDE_STATE_KEY, None)
        st.session_state.pop(API_BASE_STATE_KEY, None)
        st.rerun()
st.sidebar.caption("Built with Streamlit + FastAPI")

# ── Page: Dashboard ───────────────────────────────────────────────────────────

if page == "📊 Dashboard":
    st.title("📊 AI Portfolio Dashboard")
    st.caption("Real-time summary of your enterprise AI inventory and governance status.")

    data = api_get("/dashboard/summary")
    if data:
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total AI Services", data.get("total_systems", 0))
        col2.metric("Overdue Reviews", data.get("overdue_reviews", 0), delta_color="inverse")
        col3.metric("Missing Evidence", data.get("missing_evidence", 0), delta_color="inverse")
        col4.metric("Open Incidents", data.get("open_incidents", 0), delta_color="inverse")

        st.divider()
        col_a, col_b, col_c = st.columns(3)

        with col_a:
            st.subheader("By Risk Tier")
            risk_data = data.get("by_risk_tier", {})
            if risk_data:
                fig = px.pie(
                    names=list(risk_data.keys()),
                    values=list(risk_data.values()),
                    color=list(risk_data.keys()),
                    color_discrete_map={
                        "unacceptable": "#d32f2f", "high": "#f57c00",
                        "limited": "#fbc02d", "minimal": "#388e3c", "unknown": "#9e9e9e"
                    },
                    hole=0.4,
                )
                fig.update_layout(margin=dict(t=0, b=0, l=0, r=0), height=280)
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No data yet.")

        with col_b:
            st.subheader("By Approval Status")
            status_data = data.get("by_approval_status", {})
            if status_data:
                fig2 = px.bar(
                    x=list(status_data.keys()),
                    y=list(status_data.values()),
                    color=list(status_data.keys()),
                    labels={"x": "Status", "y": "Count"},
                )
                fig2.update_layout(showlegend=False, margin=dict(t=0, b=0), height=280)
                st.plotly_chart(fig2, use_container_width=True)
            else:
                st.info("No data yet.")

        with col_c:
            st.subheader("By System Type")
            type_data = data.get("by_system_type", {})
            if type_data:
                fig3 = px.bar(
                    x=list(type_data.values()),
                    y=list(type_data.keys()),
                    orientation="h",
                    labels={"x": "Count", "y": "Type"},
                )
                fig3.update_layout(showlegend=False, margin=dict(t=0, b=0), height=280)
                st.plotly_chart(fig3, use_container_width=True)
            else:
                st.info("No data yet.")
        # ── Business Value Section ─────────────────────────────────────────────
        bv = data.get("business_value")
        if bv:
            st.divider()
            st.subheader("Business Value")

            bv_col1, bv_col2, bv_col3 = st.columns(3)
            bv_col1.metric("Systems with KPIs", bv.get("systems_with_kpis", 0))
            bv_col2.metric("Total KPIs Tracked", bv.get("total_kpis_tracked", 0))
            bv_col3.metric("Top Value Driver", bv.get("top_value_driver", "—"))

            bv_chart1, bv_chart2 = st.columns(2)

            with bv_chart1:
                st.caption("Top KPIs by Value")
                top_kpis = bv.get("top_kpis", [])
                if top_kpis:
                    labels = [
                        f"{k['system_name']}: {k['kpi_name']}" for k in top_kpis
                    ]
                    values = [k["kpi_value"] for k in top_kpis]
                    units = [k.get("kpi_unit", "") for k in top_kpis]
                    hover = [f"{v} {u}" for v, u in zip(values, units)]
                    fig_kpi = px.bar(
                        x=values,
                        y=labels,
                        orientation="h",
                        labels={"x": "Value", "y": ""},
                        hover_name=hover,
                    )
                    fig_kpi.update_layout(
                        showlegend=False,
                        margin=dict(t=0, b=0),
                        height=280,
                    )
                    st.plotly_chart(fig_kpi, use_container_width=True)
                else:
                    st.info("No KPIs recorded yet.")

            with bv_chart2:
                st.caption("KPIs by Business Unit")
                unit_data = bv.get("kpis_by_business_unit", {})
                if unit_data:
                    fig_unit = px.bar(
                        x=list(unit_data.values()),
                        y=list(unit_data.keys()),
                        orientation="h",
                        labels={"x": "KPI Count", "y": ""},
                    )
                    fig_unit.update_layout(
                        showlegend=False,
                        margin=dict(t=0, b=0),
                        height=280,
                    )
                    st.plotly_chart(fig_unit, use_container_width=True)
                else:
                    st.info("No KPIs recorded yet.")

    else:
        st.warning("Start the FastAPI backend to see live data.")
        st.code("venv/bin/uvicorn src.main:app --reload --port 8090", language="bash")


# ── Page: AI Service Inventory ────────────────────────────────────────────────

elif page == "🗂️ AI Service Inventory":
    st.title("🗂️ AI Service Inventory")

    data = api_get("/systems")
    if data and data.get("items"):
        systems = data["items"]
        st.caption(f"{data['total']} services registered")

        # Search / filter
        col1, col2, col3 = st.columns(3)
        search = col1.text_input("Search by name")
        filter_type = col2.selectbox("System Type", ["All", "classic_ml", "llm_app", "rag", "document_ai", "agentic_workflow", "hybrid"])
        filter_risk = col3.selectbox("Risk Tier", ["All", "unacceptable", "high", "limited", "minimal", "unknown"])

        filtered = systems
        if search:
            filtered = [s for s in filtered if search.lower() in s["name"].lower()]
        if filter_type != "All":
            filtered = [s for s in filtered if s["system_type"] == filter_type]
        if filter_risk != "All":
            filtered = [s for s in filtered if (s.get("final_risk_classification") or s.get("preliminary_risk_classification") or "unknown") == filter_risk]

        for sys in filtered:
            risk = sys.get("final_risk_classification") or sys.get("preliminary_risk_classification") or "unknown"
            with st.expander(f"**{sys['name']}** — {sys['system_type']} | Risk: {risk.upper()} | Status: {sys['approval_status']}"):
                c1, c2, c3 = st.columns(3)
                c1.write(f"**ID:** `{sys['id']}`")
                c1.write(f"**Version:** {sys['version']}")
                c1.write(f"**Business Unit:** {sys.get('business_unit', '—')}")
                c2.write(f"**Service Owner:** {sys['business_owner']}")
                c2.write(f"**Technical Owner:** {sys['technical_owner']}")
                c2.write(f"**Provider:** {sys.get('model_provider', '—')}")
                c3.write(f"**Model:** {sys.get('model_name', '—')}")
                c3.write(f"**Deployment:** {sys.get('deployment_pattern', '—')}")
                reval = sys.get("revalidation_due_date")
                if reval:
                    due = datetime.fromisoformat(reval.replace("Z", "+00:00"))
                    overdue = due < datetime.now(due.tzinfo)
                    c3.write(f"**Revalidation Due:** {'🔴 ' if overdue else ''}{due.strftime('%Y-%m-%d')}")

                if sys.get("purpose"):
                    st.write(f"**Purpose:** {sys['purpose']}")
                if sys.get("description"):
                    st.write(f"**Description:** {sys['description']}")

                st.write("---")
                btn_col1, btn_col2, btn_col3 = st.columns(3)
                if btn_col1.button("View Report", key=f"report_{sys['id']}"):
                    st.session_state["report_system_id"] = sys["id"]
                    st.session_state["report_system_name"] = sys["name"]
                if btn_col2.button("View Evidence", key=f"ev_{sys['id']}"):
                    st.session_state["evidence_system_id"] = sys["id"]
                if btn_col3.button("View Approvals", key=f"ap_{sys['id']}"):
                    st.session_state["approval_system_id"] = sys["id"]
    else:
        st.info("No AI services registered yet. Use 'Register Service' to add one.")


# ── Page: Register Service ────────────────────────────────────────────────────

elif page == "➕ Register Service":
    st.title("➕ Register New AI Service")
    st.caption("Track copilots, customer assistants, security automations, and DevOps workflows in one inventory.")

    with st.form("register_form"):
        st.subheader("Core Information")
        c1, c2 = st.columns(2)
        name = c1.text_input("Service Name *")
        system_type = c2.selectbox("System Type *", ["classic_ml", "llm_app", "rag", "document_ai", "agentic_workflow", "hybrid"])
        version = c1.text_input("Version", value="1.0.0")
        business_unit = c2.text_input("Business Unit")
        business_owner = c1.text_input("Service Owner / Business Owner *")
        technical_owner = c2.text_input("Technical Owner *")
        model_provider = c1.text_input("Model Provider (e.g. Azure OpenAI, Anthropic, internal)")
        model_name = c2.text_input("Model Name (e.g. gpt-4.1, claude-sonnet, xgboost-v2)")
        deployment_pattern = st.selectbox("Deployment Pattern", ["batch", "real-time API", "embedded", "human-in-loop", "hybrid"])
        purpose = st.text_area("Purpose / Operational Use Case *")
        description = st.text_area("Description")

        st.subheader("Technical Details (optional)")
        d1, d2 = st.columns(2)
        training_data = d1.text_area("Training / Retrieval Data Summary")
        inference_data = d2.text_area("Runtime Input Summary")
        human_oversight = d1.text_area("Human Oversight / Escalation Method")
        fallback = d2.text_area("Fallback / Rollback Procedure")
        privacy_notes = d1.text_area("Privacy / Data Handling Notes")
        security_notes = d2.text_area("Security / Access Boundary Notes")
        monitoring_notes = st.text_area("Monitoring / Alerting Notes")
        geo_scope = st.text_input("Operating Scope (e.g. internal, EU, global)")

        submitted = st.form_submit_button("Register Service", type="primary")

    if submitted:
        if not all([name, business_owner, technical_owner, purpose]):
            st.error("Please fill in all required fields (*).")
        else:
            payload = {
                "name": name, "system_type": system_type, "version": version,
                "business_owner": business_owner, "technical_owner": technical_owner,
                "purpose": purpose, "description": description,
                "business_unit": business_unit, "model_provider": model_provider,
                "model_name": model_name, "deployment_pattern": deployment_pattern,
                "details": {
                    "training_data_summary": training_data,
                    "inference_data_summary": inference_data,
                    "human_oversight_method": human_oversight,
                    "fallback_procedure": fallback,
                    "privacy_notes": privacy_notes,
                    "security_notes": security_notes,
                    "monitoring_notes": monitoring_notes,
                    "geographic_scope": geo_scope,
                }
            }
            result = api_post("/systems", payload)
            if result:
                st.success(f"Service registered successfully! ID: `{result['id']}`")
                st.json(result)


# ── Page: Risk Classification ─────────────────────────────────────────────────

elif page == "🔍 Risk Classification":
    st.title("🔍 Risk Classification")
    st.caption("Deterministic enterprise AI risk classification for IT, security, DevOps, and customer-facing workflows.")

    systems_data = api_get("/systems")
    systems = systems_data["items"] if systems_data else []
    system_options = {s["name"]: s["id"] for s in systems}

    if not system_options:
        st.info("No services registered yet.")
    else:
        selected_name = st.selectbox("Select AI Service", list(system_options.keys()))
        system_id = system_options[selected_name]

        st.subheader("Governance Questionnaire")
        st.info("Answer based on real production behavior. The engine applies deterministic rules — no AI decides the classification.")

        with st.form("classify_form"):
            st.write("**Control Surface & Operational Impact**")
            c1, c2 = st.columns(2)
            q = {}
            q["has_privileged_access"] = c1.checkbox("Has privileged access to internal systems or sensitive operational data")
            q["can_modify_production_systems"] = c2.checkbox("Can deploy, modify, or trigger actions in production")
            q["impacts_identity_or_access"] = c1.checkbox("Affects identity, authentication, or access decisions")
            q["influences_security_incidents"] = c2.checkbox("Influences security alert triage or incident response")
            q["affects_customer_experience"] = c1.checkbox("Affects customer support, communications, or experience")
            q["can_take_external_actions"] = c2.checkbox("Can send messages, tickets, or actions to external users or systems")

            st.write("**Exposure & Impact**")
            c3, c4 = st.columns(2)
            q["is_customer_facing"] = c3.checkbox("Customer-facing system")
            q["impacts_fundamental_rights"] = c4.checkbox("May impact fundamental rights")
            q["impacts_significant_decisions"] = c3.checkbox("Drives significant automated decisions")
            q["is_fully_automated"] = c4.checkbox("Fully automated (no human in loop)")
            q["has_human_review"] = c3.checkbox("Has human review step", value=True)

            st.write("**Data & Scope**")
            c5, c6 = st.columns(2)
            q["processes_sensitive_data"] = c5.checkbox("Processes secrets, credentials, regulated, or otherwise sensitive data")
            q["processes_personal_data"] = c6.checkbox("Processes personal data")
            q["is_internal_productivity_only"] = c5.checkbox("Internal productivity tool only")
            q["is_experimental_sandbox"] = c6.checkbox("Experimental / sandbox only")

            st.write("**Controls**")
            c7, c8 = st.columns(2)
            q["has_monitoring"] = c7.checkbox("Has ongoing monitoring / alerting")
            q["has_fallback"] = c8.checkbox("Has fallback / rollback / manual override")

            assessed_by = st.text_input("Assessed By (your name/role)", value="reviewer")
            reviewer_override = st.selectbox("Reviewer Override (optional)", ["", "unacceptable", "high", "limited", "minimal"])
            rationale = st.text_area("Rationale / Comments")

            submitted = st.form_submit_button("Run Classification", type="primary")

        if submitted:
            payload = {
                "questionnaire": q,
                "assessed_by": assessed_by,
                "reviewer_override": reviewer_override or None,
                "rationale": rationale or None,
            }
            result = api_post(f"/systems/{system_id}/classify", payload)
            if result:
                final = result.get("final_decision") or result.get("deterministic_classification_result", "unknown")
                color = risk_color(final)
                st.markdown(f"### Classification Result: <span style='color:{color};font-weight:bold'>{final.upper()}</span>", unsafe_allow_html=True)

                detail = result.get("classification_detail", {})
                if detail:
                    st.write("**Triggered Rules:**")
                    for rule in detail.get("triggered_rules", []):
                        st.write(f"- {rule}")
                    st.write("**Required Controls:**")
                    for ctrl in detail.get("required_controls", []):
                        st.write(f"- {ctrl}")
                    st.write("**Rationale:**")
                    st.info(detail.get("rationale_text", ""))

                st.warning("⚠️ This is a deterministic preliminary result. A qualified reviewer must confirm the final classification.")


# ── Page: Evidence Management ─────────────────────────────────────────────────

elif page == "📎 Evidence Management":
    st.title("📎 Evidence Management")

    systems_data = api_get("/systems")
    systems = systems_data["items"] if systems_data else []
    system_options = {s["name"]: s["id"] for s in systems}

    if not system_options:
        st.info("No services registered yet.")
    else:
        selected_name = st.selectbox("Select AI Service", list(system_options.keys()))
        system_id = system_options[selected_name]

        # Upload evidence
        st.subheader("Upload Evidence Artifact")
        with st.form("evidence_form"):
            artifact_type = st.selectbox("Artifact Type", [
                "evaluation", "test_results", "screenshot", "policy_exception",
                "validation_memo", "model_card", "fairness_report", "other"
            ])
            uploaded_file = st.file_uploader("Choose file", type=["json", "csv", "pdf", "md", "txt", "png", "jpg", "yaml"])
            description = st.text_area("Description")
            uploaded_by = st.text_input("Uploaded By", value="reviewer")
            submit_ev = st.form_submit_button("Upload Evidence", type="primary")

        if submit_ev and uploaded_file:
            try:
                files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
                data_fields = {"artifact_type": artifact_type, "description": description, "uploaded_by": uploaded_by}
                response = api_request(
                    "POST",
                    f"/systems/{system_id}/evidence",
                    files=files,
                    data=data_fields,
                    timeout=15,
                )
                if response is None:
                    raise RuntimeError("Evidence upload did not reach the Model Risk Platform API.")
                st.success(f"Evidence uploaded: `{uploaded_file.name}`")
            except Exception as e:
                st.error(f"Upload failed: {e}")

        # List existing evidence
        st.subheader("Existing Evidence")
        ev_data = api_get(f"/systems/{system_id}/evidence")
        if ev_data and ev_data.get("items"):
            df = pd.DataFrame([{
                "Type": e["artifact_type"],
                "File": e["file_name"],
                "Uploaded By": e["uploaded_by"],
                "Description": e.get("description", ""),
                "Date": e["created_at"][:10],
            } for e in ev_data["items"]])
            st.dataframe(df, use_container_width=True)
        else:
            st.info("No evidence artifacts yet.")


# ── Page: Approvals ───────────────────────────────────────────────────────────

elif page == "✅ Approvals":
    st.title("✅ Approval Workflow")
    st.caption("Approval lifecycle: draft → submitted → under_review → approved_dev → approved_staging → approved_production")

    systems_data = api_get("/systems")
    systems = systems_data["items"] if systems_data else []
    system_options = {s["name"]: s["id"] for s in systems}

    if not system_options:
        st.info("No services registered yet.")
    else:
        selected_name = st.selectbox("Select AI Service", list(system_options.keys()))
        system_id = system_options[selected_name]

        sys_detail = api_get(f"/systems/{system_id}")
        if sys_detail:
            current_status = sys_detail.get("approval_status", "draft")
            st.markdown(f"**Current Status:** {status_badge(current_status)}", unsafe_allow_html=True)

        st.subheader("Submit Approval Decision")
        with st.form("approval_form"):
            environment = st.selectbox("Environment", ["dev", "staging", "production"])
            decision = st.selectbox("Decision", ["approve", "reject"])
            approver = st.text_input("Approver Name / Role *")
            comments = st.text_area("Comments / Conditions")
            submit_ap = st.form_submit_button("Submit Decision", type="primary")

        if submit_ap:
            if not approver:
                st.error("Approver name is required.")
            else:
                result = api_post(f"/systems/{system_id}/approve", {
                    "environment": environment, "decision": decision,
                    "approver": approver, "comments": comments
                })
                if result:
                    st.success(f"Decision recorded: **{decision.upper()}** for {environment}")

        st.subheader("Approval History")
        ap_data = api_get(f"/systems/{system_id}/approvals")
        if ap_data and ap_data.get("items"):
            df = pd.DataFrame([{
                "Environment": a["environment"],
                "Decision": a["decision"].upper(),
                "Approver": a["approver"],
                "Comments": a.get("comments", ""),
                "Date": a["decided_at"][:10],
            } for a in ap_data["items"]])
            st.dataframe(df, use_container_width=True)
        else:
            st.info("No approval records yet.")


# ── Page: Reports & Evidence Pack ─────────────────────────────────────────────

elif page == "📋 Reports & Evidence Pack":
    st.title("📋 Reports & Evidence Pack")
    st.caption("Generate governance summaries, security reviews, production-readiness reports, customer-impact reports, and evidence packs.")

    systems_data = api_get("/systems")
    systems = systems_data["items"] if systems_data else []
    system_options = {s["name"]: s["id"] for s in systems}

    if not system_options:
        st.info("No services registered yet.")
    else:
        selected_name = st.selectbox("Select AI Service", list(system_options.keys()))
        system_id = system_options[selected_name]

        report_type = st.selectbox(
            "Report Type",
            list(REPORT_TYPE_LABELS.keys()),
            format_func=format_report_type,
        )

        col1, col2 = st.columns(2)
        if col1.button("Generate Report", type="primary"):
            with st.spinner("Generating report..."):
                result = api_get(f"/systems/{system_id}/report?report_type={report_type}")
                if result:
                    st.session_state["last_report"] = result
                    st.success("Report generated.")

        if "last_report" in st.session_state:
            report = st.session_state["last_report"]
            st.subheader(f"Report: {format_report_type(report.get('report_type', ''))}")
            st.caption(f"Generated: {report.get('generated_at', '')[:19]} | By: {report.get('generated_by', '')}")

            content = report.get("content", "")
            st.markdown(content)

            col_dl1, col_dl2 = st.columns(2)
            col_dl1.download_button(
                "⬇️ Download Markdown",
                data=content,
                file_name=f"report_{system_id}_{report_type}.md",
                mime="text/markdown",
            )
            col_dl2.download_button(
                "⬇️ Download JSON",
                data=str(report),
                file_name=f"report_{system_id}_{report_type}.json",
                mime="application/json",
            )

        # Validation runs
        st.divider()
        st.subheader("Validation Runs")
        val_data = api_get(f"/systems/{system_id}/validations")
        if val_data and val_data.get("items"):
            for v in val_data["items"]:
                status_icon = {"passed": "✅", "failed": "❌", "warning": "⚠️", "pending": "⏳"}.get(v["status"], "❓")
                with st.expander(f"{status_icon} {v['validation_type']} — {v['status']} ({v['executed_at'][:10]})"):
                    st.write(f"**Executed by:** {v['executed_by']}")
                    st.write(f"**Summary:** {v.get('summary', '—')}")
                    if v.get("metrics_json"):
                        st.json(v["metrics_json"])
        else:
            st.info("No validation runs yet.")

        # Bias check trigger
        st.divider()
        st.subheader("Run Bias / Fairness Check")
        st.caption("Upload predictions CSV with protected attributes to run Fairlearn analysis.")
        with st.form("bias_form"):
            bias_file = st.file_uploader("Predictions CSV", type=["csv"])
            protected_attrs = st.text_input("Protected Attribute Columns (comma-separated)", value="age,gender")
            bias_by = st.text_input("Executed By", value="validator")
            run_bias = st.form_submit_button("Run Bias Check")

        if run_bias and bias_file:
            try:
                files = {"file": (bias_file.name, bias_file.getvalue(), "text/csv")}
                response = api_request(
                    "POST",
                    f"/systems/{system_id}/validate/bias",
                    files=files,
                    data={"protected_attributes": protected_attrs, "executed_by": bias_by},
                    timeout=30,
                )
                if response is None:
                    raise RuntimeError("Bias check did not reach the Model Risk Platform API.")
                result = response.json()
                st.success("Bias check complete.")
                st.json(result.get("metrics_json", {}))
            except Exception as e:
                st.error(f"Bias check failed: {e}")


# ── Page: Incidents ───────────────────────────────────────────────────────────

elif page == "🚨 Incidents":
    st.title("🚨 Incident Log")

    systems_data = api_get("/systems")
    systems = systems_data["items"] if systems_data else []
    system_options = {s["name"]: s["id"] for s in systems}

    if not system_options:
        st.info("No services registered yet.")
    else:
        selected_name = st.selectbox("Select AI Service", list(system_options.keys()))
        system_id = system_options[selected_name]

        with st.form("incident_form"):
            st.subheader("Log New Incident")
            c1, c2 = st.columns(2)
            incident_type = c1.text_input("Incident Type (e.g. model_drift, data_quality, bias_detected)")
            severity = c2.selectbox("Severity", ["low", "medium", "high", "critical"])
            description = st.text_area("Description *")
            remediation = st.text_area("Remediation Steps")
            submit_inc = st.form_submit_button("Log Incident", type="primary")

        if submit_inc:
            if not description:
                st.error("Description is required.")
            else:
                result = api_post(f"/systems/{system_id}/incidents", {
                    "incident_type": incident_type, "severity": severity,
                    "description": description, "remediation": remediation
                })
                if result:
                    st.success("Incident logged.")

        st.subheader("Incident History")
        inc_data = api_get(f"/systems/{system_id}/incidents")
        if isinstance(inc_data, dict):
            incidents = inc_data.get("items", [])
        elif isinstance(inc_data, list):
            incidents = inc_data
        else:
            incidents = []

        if incidents:
            for inc in incidents:
                sev_color = {"low": "🟢", "medium": "🟡", "high": "🟠", "critical": "🔴"}.get(inc["severity"], "⚪")
                with st.expander(f"{sev_color} {inc['incident_type']} — {inc['severity'].upper()} ({inc['opened_at'][:10]})"):
                    st.write(f"**Description:** {inc['description']}")
                    if inc.get("remediation"):
                        st.write(f"**Remediation:** {inc['remediation']}")
                    if inc.get("closed_at"):
                        st.write(f"**Closed:** {inc['closed_at'][:10]}")
                    else:
                        st.warning("Status: OPEN")
        else:
            st.info("No incidents logged.")

# ── Page: Health ──────────────────────────────────────────────────────────────

elif page == "⚙️ Health":
    st.title("⚙️ System Health")

    health = api_get("/health")
    if health:
        status = health.get("status", "unknown")
        if status == "ok":
            st.success(f"API Status: {status.upper()}")
        else:
            st.error(f"API Status: {status.upper()}")
        st.json(health)
    else:
        st.error("API unreachable.")

    st.divider()
    st.subheader("Tech Stack")
    st.markdown("""
| Component | Technology |
|-----------|-----------|
| Backend API | FastAPI + SQLAlchemy |
| Database | SQLite / PostgreSQL |
| UI | Streamlit |
| AI Narratives | Azure OpenAI (optional) |
| Bias Analysis | Fairlearn |
| Explainability | SHAP |
| Containerisation | Docker + Docker Compose |
| Azure Deployment | Container Apps / App Service |
    """)

    st.subheader("LangChain Integration Note")
    st.info("""
**Should you add an orchestration framework?**

The AI layer in `src/ai/` is already abstracted. LangChain would add value for:
- Chaining prompts for multi-step audit narrative generation
- RAG over internal policy documents (via Azure AI Search)
- Conversational audit assistant with memory
- Structured output parsing for classification rationale

It's not needed for the core governance platform, but is a natural next step
for the narrative generation and policy retrieval features.
Add it to `src/ai/narrative_generator.py` when ready — no other code changes needed.
    """)
