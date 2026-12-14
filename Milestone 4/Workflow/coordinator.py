from dataclasses import dataclass, field
from time import perf_counter
from .routing import ERROR_CODE_RX, SCOPE_HINTS, TEAM_BY_CATEGORY
import re


@dataclass
class Context:
    ticket: dict
    diagnosis: dict = field(default_factory=dict)
    documents: list = field(default_factory=list)
    resolution: dict = field(default_factory=dict)
    decision: dict = field(default_factory=dict)
    runs: list = field(default_factory=list)


class DiagnosisAgent:
    def run(self, ctx):
        t = ctx.ticket
        text = f"{t['subject']} {t['description']}"
        users = t.get("affected_users") or t.get("triage", {}).get("severity", {}).get("inputs", {}).get("affected_users", 1)
        scope = next(name for name, pattern in SCOPE_HINTS if re.search(pattern, text, re.I))
        ctx.diagnosis = dict(category=t["category"], priority=t["priority"], severity=t["severity"],
                             affected_users=users, scope="company-wide" if users >= 200 else scope,
                             query=text[:600], error_codes=sorted(set(ERROR_CODE_RX.findall(text))),
                             confidence=t.get("classification", {}).get("confidence"))
        return ctx.diagnosis


class EscalationAgent:
    def run(self, ctx):
        ok = ctx.resolution.get("status") == "guidance" and bool(ctx.resolution.get("source"))
        ctx.decision = {"status": "AI Resolved" if ok else "Escalated",
                        "team": None if ok else TEAM_BY_CATEGORY.get(ctx.ticket["category"], "IT Service Desk"),
                        "reason": "Source-verified guidance" if ok else ctx.resolution.get("reason", "Review required")}
        return ctx.decision


class Coordinator:
    def __init__(self, retrieval, resolution):
        self.agents = [DiagnosisAgent(), retrieval, resolution, EscalationAgent()]

    def process(self, ticket):
        ctx = Context(ticket)
        for agent in self.agents:
            start = perf_counter()
            log = {"agent": type(agent).__name__, "status": "ok"}
            try:
                if ctx.resolution.get("status") == "needs_review" and not isinstance(agent, EscalationAgent):
                    log["status"] = "skipped"
                else:
                    log["output"] = agent.run(ctx)
            except Exception as exc:
                log.update(status="failed", error=type(exc).__name__)
                ctx.resolution = {"status": "needs_review", "steps": [], "source": None,
                                  "reason": "Automated review was unavailable."}
                ctx.decision = {"status": "Escalated", "team": "IT Service Desk", "reason": ctx.resolution["reason"]}
            log["duration_ms"] = round((perf_counter() - start) * 1000, 2)
            ctx.runs.append(log)
        return ctx
