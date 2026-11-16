from types import SimpleNamespace

from app.agents.agents import KnowledgeRetrievalAgent, ResolutionAgent
from app.agents.base import AgentContext


class FakeKnowledgeService:
    mode = "test"

    def search(self, query, top_k=None):
        return [
            SimpleNamespace(
                doc_id="DOC001",
                title="Password Reset Guide",
                category="Login",
                source="Knowledge Base",
                relevance_score=0.92,
                content="Follow the approved password reset procedure."
            )
        ]

    def resolve(self, ticket, docs=None):
        return SimpleNamespace(
            grounding=SimpleNamespace(
                is_grounded=True,
                confidence_score=0.90,
                needs_escalation=False,
                unsupported_detected=False
            ),
            resolution="Follow the password reset instructions.",
            step_by_step_steps=["Open the password reset portal."],
            sources_cited=["DOC001"],
            provider="test",
            model_name="test-model",
            processing_time_ms=15
        )


def create_context():
    return AgentContext(
        ticket={
            "ticket_id": "TKT-001",
            "ticket_text": "My account is locked",
            "subject": "Account locked",
            "description": "Unable to log in."
        },
        classification={
            "category": "Login",
            "confidence": 0.95
        },
        triage={
            "severity": "Medium",
            "priority": "Medium",
            "affected_users": 1,
            "severity_score": 40,
            "sla": {}
        }
    )


def test_knowledge_retrieval_agent():
    kb = FakeKnowledgeService()
    ctx = create_context()
    ctx.diagnosis = {"query": "Login account locked"}

    result = KnowledgeRetrievalAgent(kb).run(ctx)

    assert result["count"] == 1
    assert result["retrieval_mode"] == "test"
    assert ctx.docs[0].title == "Password Reset Guide"


def test_resolution_agent_generates_grounded_solution():
    kb = FakeKnowledgeService()
    ctx = create_context()
    ctx.docs = [
        SimpleNamespace(
            title="Password Reset Guide",
            content="Follow the approved password reset procedure."
        )
    ]

    result = ResolutionAgent(kb).run(ctx)

    assert result["grounded"] is True
    assert result["confidence"] > 0
    assert result["steps"] == 1
    assert result["sources"] == ["DOC001"]
    assert ctx.rag.resolution


def test_resolution_agent_uses_retrieved_documents():
    kb = FakeKnowledgeService()
    ctx = create_context()
    ctx.docs = ["retrieved_document"]

    ResolutionAgent(kb).run(ctx)

    assert ctx.rag is not None