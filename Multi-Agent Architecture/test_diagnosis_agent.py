
from app.agents.agents import DiagnosisAgent
from app.agents.base import AgentContext


def create_context(
    ticket_text,
    category="VPN",
    confidence=0.95,
    severity="High",
    priority="High",
    affected_users=1,
):
    return AgentContext(
        ticket={
            "ticket_id": "TKT-TEST001",
            "ticket_text": ticket_text,
            "subject": "VPN connection error",
            "description": ticket_text,
        },
        classification={
            "category": category,
            "confidence": confidence,
        },
        triage={
            "severity": severity,
            "priority": priority,
            "affected_users": affected_users,
        },
    )


def test_diagnosis_detects_error_code():
    ctx = create_context(
        "VPN connection failed with error 0x80070005"
    )

    result = DiagnosisAgent().run(ctx)

    assert "0x80070005" in result["error_codes"]


def test_diagnosis_identifies_single_user_scope():
    ctx = create_context("My VPN is not connecting.")

    result = DiagnosisAgent().run(ctx)

    assert result["scope"] == "single user"


def test_diagnosis_identifies_team_scope():
    ctx = create_context(
        "The entire department is experiencing VPN problems."
    )

    result = DiagnosisAgent().run(ctx)

    assert result["scope"] == "team/department"


def test_diagnosis_identifies_company_wide_scope():
    ctx = create_context(
        "The whole company cannot access the VPN.",
        affected_users=250,
    )

    result = DiagnosisAgent().run(ctx)

    assert result["scope"] == "company-wide"


def test_diagnosis_uses_ticket_category_and_severity():
    ctx = create_context(
        "Outlook is not syncing emails.",
        category="Email",
        severity="Critical",
        priority="Critical",
    )

    result = DiagnosisAgent().run(ctx)

    assert result["category"] == "Email"
    assert result["severity"] == "Critical"
    assert result["priority"] == "Critical"


def test_diagnosis_builds_retrieval_query():
    ctx = create_context("VPN disconnects every ten minutes.")

    result = DiagnosisAgent().run(ctx)

    assert "VPN" in result["query"]
    assert "VPN connection error" in result["query"]
    assert "disconnects" in result["query"]


def test_diagnosis_stores_result_in_shared_context():
    ctx = create_context("VPN connection failed.")

    result = DiagnosisAgent().run(ctx)

    assert ctx.diagnosis == result
    assert result["summary"]
    assert result["affected_users"] == 1
