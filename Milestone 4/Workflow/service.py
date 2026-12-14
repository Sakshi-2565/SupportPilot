import os
from time import perf_counter
from .models.classifier import get_classifier
from .models.priority_severity_service import PrioritySeverityService
from .coordinator import Coordinator
from person_3_optimization.agents import KnowledgeRetrievalAgent, ResolutionAgent
from person_3_optimization.rag.pipeline import provider_from_env


class Service:
    def __init__(self, folder=None, offline=False):
        from person_3_optimization.engine import WarmSearch
        self.classifier = get_classifier()
        self.triage = PrioritySeverityService()
        if not self.classifier.ready or self.triage.model is None:
            raise RuntimeError("Both trained ticket models must load")
        self.search = WarmSearch(folder)
        provider = None if offline else provider_from_env()
        self.mode = provider.model if provider else "offline-extractive"
        self.agents = Coordinator(KnowledgeRetrievalAgent(self.search), ResolutionAgent(
            provider, fallback=os.getenv("LLM_ALLOW_OFFLINE_FALLBACK") == "true"))

    def process(self, ticket):
        start = perf_counter()
        text = ticket.subject + " " + ticket.description
        classification = self.classifier.predict(text)
        triage = self.triage.evaluate_ticket(text, ticket.business_impact, ticket.affected_users,
                                             ticket.service_criticality)
        data = {**ticket.model_dump(), "classification":classification, "triage":triage,
                "category":classification["category"], "priority":triage["priority"]["predicted_priority"],
                "severity":triage["severity"]["level"]}
        stage = perf_counter()
        ctx = self.agents.process(data)
        end = perf_counter()
        return {**data, **ctx.decision, "agent_runs":ctx.runs, "resolution":ctx.resolution,
                "agent_ms":round(1000*(end-stage),3), "elapsed_ms":round(1000*(end-start),3)}
