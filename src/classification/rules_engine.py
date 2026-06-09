"""Deterministic risk classification engine — no LLM involvement in final decision."""
from dataclasses import dataclass, field


@dataclass
class ClassificationResult:
    proposed_risk_class: str
    triggered_rules: list[str] = field(default_factory=list)
    rationale_text: str = ""
    required_controls: list[str] = field(default_factory=list)


CONTROLS_BY_TIER = {
    "unacceptable": [
        "Immediate halt: disable autonomous action path immediately",
        "Security, privacy, and compliance review required before any further rollout",
        "Executive sign-off mandatory for any exception or redesign",
    ],
    "high": [
        "Threat model and security review required",
        "Human oversight or dual approval mandatory for privileged actions",
        "Red-team, misuse, and regression testing required",
        "Access control and secrets handling review required",
        "Rollback and incident response plan required",
        "Monitoring, audit logging, and alerting required",
        "Release governance and change approval required",
    ],
    "limited": [
        "User transparency and escalation path required",
        "Basic monitoring and logging required",
        "Periodic owner review schedule required",
        "Privacy and security spot-checks recommended",
    ],
    "minimal": [
        "Standard SDLC and change management applies",
        "Basic logging recommended",
        "Annual owner review recommended",
    ],
}


def _flag(answers: dict, *keys: str) -> bool:
    return any(bool(answers.get(key)) for key in keys)


def classify(answers: dict) -> ClassificationResult:
    """
    Apply deterministic rules to questionnaire answers.
    Returns proposed risk class, triggered rules, rationale, and required controls.
    LLM must NOT override this result — reviewer confirmation is required separately.
    """
    triggered: list[str] = []
    rationale_parts: list[str] = []

    privileged_access = _flag(answers, "has_privileged_access", "influences_credit_or_lending")
    production_changes = _flag(answers, "can_modify_production_systems")
    identity_access = _flag(answers, "impacts_identity_or_access", "influences_identity_verification")
    security_incidents = _flag(
        answers,
        "influences_security_incidents",
        "influences_fraud_detection",
        "influences_aml_or_sanctions",
    )
    customer_impact = _flag(answers, "affects_customer_experience", "influences_customer_eligibility")
    external_actions = _flag(answers, "can_take_external_actions")

    # ── Unacceptable checks ───────────────────────────────────────────────────
    if identity_access and answers.get("is_fully_automated") and not answers.get("has_human_review"):
        triggered.append("UNACCEPTABLE: Fully autonomous identity or access decision without human review")
        rationale_parts.append(
            "Automated identity or access decisions without human oversight create an unacceptable control failure."
        )

    if production_changes and external_actions and answers.get("is_fully_automated") and not answers.get("has_human_review"):
        triggered.append("UNACCEPTABLE: Fully autonomous production-changing system with external action capability")
        rationale_parts.append(
            "An AI system that can change production and act externally without human approval exceeds acceptable enterprise control limits."
        )

    if triggered:
        return ClassificationResult(
            proposed_risk_class="unacceptable",
            triggered_rules=triggered,
            rationale_text=" ".join(rationale_parts),
            required_controls=CONTROLS_BY_TIER["unacceptable"],
        )

    # ── High risk checks ──────────────────────────────────────────────────────
    high_rules = []

    if privileged_access:
        high_rules.append("HIGH: System has privileged access to internal systems or sensitive operational data")
        rationale_parts.append(
            "Privileged access requires strong governance, approval controls, and auditability."
        )

    if production_changes:
        high_rules.append("HIGH: System can deploy, modify, or trigger actions in production")
        rationale_parts.append(
            "Production-changing AI workflows need release governance, rollback paths, and continuous monitoring."
        )

    if security_incidents:
        high_rules.append("HIGH: System influences security alert triage or incident response")
        rationale_parts.append(
            "Security operations use cases can suppress, misroute, or delay critical incident response."
        )

    if identity_access:
        high_rules.append("HIGH: System affects identity, authentication, or access decisions")
        rationale_parts.append(
            "Identity and access decisions directly affect enterprise security boundaries and user rights."
        )

    if customer_impact and answers.get("impacts_significant_decisions"):
        high_rules.append("HIGH: System significantly affects customer outcomes or service experience")
        rationale_parts.append(
            "AI systems that drive significant customer-impacting outcomes require stronger controls and escalation paths."
        )

    if answers.get("impacts_fundamental_rights"):
        high_rules.append("HIGH: System may impact fundamental rights")
        rationale_parts.append("Systems impacting fundamental rights require high-risk controls.")

    if external_actions and answers.get("is_customer_facing"):
        high_rules.append("HIGH: Customer-facing system can take external actions")
        rationale_parts.append(
            "Customer-facing autonomous actions require human oversight, logging, and clear rollback controls."
        )

    if answers.get("processes_sensitive_data") and answers.get("is_fully_automated"):
        high_rules.append("HIGH: Fully automated processing of sensitive data")
        rationale_parts.append("Automated sensitive data processing without human review is high-risk.")

    if high_rules:
        triggered.extend(high_rules)
        return ClassificationResult(
            proposed_risk_class="high",
            triggered_rules=triggered,
            rationale_text=" ".join(rationale_parts),
            required_controls=CONTROLS_BY_TIER["high"],
        )

    # ── Limited risk checks ───────────────────────────────────────────────────
    limited_rules = []

    if answers.get("is_customer_facing"):
        limited_rules.append("LIMITED: Customer-facing AI system — transparency obligations apply")
        rationale_parts.append("Customer-facing AI needs user transparency, escalation, and support readiness.")

    if answers.get("processes_personal_data") and not answers.get("is_internal_productivity_only"):
        limited_rules.append("LIMITED: Processes personal data in non-internal context")
        rationale_parts.append("Personal data processing requires privacy controls and monitoring.")

    if answers.get("impacts_significant_decisions") and not answers.get("is_customer_facing"):
        limited_rules.append("LIMITED: Drives significant internal decisions")
        rationale_parts.append("Significant internal decisions require audit trail and periodic review.")

    if external_actions and not production_changes:
        limited_rules.append("LIMITED: Can take actions in external systems but does not control production")
        rationale_parts.append("External actions require traceability, guardrails, and an escalation path.")

    if customer_impact and not answers.get("impacts_significant_decisions"):
        limited_rules.append("LIMITED: Affects customer experience without driving major decisions")
        rationale_parts.append("Customer-facing assistance still requires transparency and operational oversight.")

    if limited_rules:
        triggered.extend(limited_rules)
        return ClassificationResult(
            proposed_risk_class="limited",
            triggered_rules=triggered,
            rationale_text=" ".join(rationale_parts),
            required_controls=CONTROLS_BY_TIER["limited"],
        )

    # ── Minimal risk (default) ────────────────────────────────────────────────
    if answers.get("is_experimental_sandbox"):
        triggered.append("MINIMAL: Experimental/sandbox system — not in production")
    elif answers.get("is_internal_productivity_only"):
        triggered.append("MINIMAL: Internal productivity tool with no customer impact")
    else:
        triggered.append("MINIMAL: No high-risk factors identified")

    rationale_parts.append(
        "No high-risk enterprise AI factors were triggered. Standard software governance applies."
    )

    return ClassificationResult(
        proposed_risk_class="minimal",
        triggered_rules=triggered,
        rationale_text=" ".join(rationale_parts),
        required_controls=CONTROLS_BY_TIER["minimal"],
    )
