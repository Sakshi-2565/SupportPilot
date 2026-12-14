from .rag.pipeline import resolve, provider_from_env
from .rag.policy import restricted_reason
from .rag.pipeline import SECURITY, handoff


class KnowledgeRetrievalAgent:
    def __init__(self, search=None):
        self.search = search

    def run(self, ctx):
        d = ctx.diagnosis
        text = ctx.ticket["subject"] + " " + ctx.ticket["description"]
        category = "Security" if SECURITY.search(text) else d["category"]
        reason = restricted_reason(category, d["severity"], text)
        if reason:
            ctx.resolution = handoff(reason)
            return {"restricted": True, "reason": reason}
        if self.search is None:
            from .rag.search import Search
            self.search = Search()
        ctx.documents = self.search.search(d["query"], k=3)
        return [{"id": doc["document_id"], "title": doc["title"], "score": doc["score"]}
                for doc in ctx.documents]


class ResolutionAgent:
    def __init__(self, provider=None, fallback=False):
        self.provider = provider
        self.fallback = fallback

    def run(self, ctx):
        result = resolve(ctx.ticket, ctx.documents, self.provider, self.fallback)
        if result["status"] == "guidance":
            src = result["source"]
            if not any(doc["document_id"] == src["document_id"] and doc["text"].splitlines() == result["steps"]
                       and src["title"] == doc["title"] for doc in ctx.documents):
                result = handoff("Evidence check failed.")
        ctx.resolution = result
        return result
