import json
import pytest
from person_1_knowledge.prepare import CHUNKS, clean, chunks
from person_3_rag.pipeline import resolve, run
from person_3_rag.providers import Gemini, WorkersAI, CloudUnavailable
from person_4_resolution.answer import format_answer

TICKET = {"subject": "Account locked", "description": "My account is locked after too many password attempts.",
          "category": "Access", "severity": "Medium"}
DOC = {"title": "Account Locked Out", "document_id": "DOC011", "category": "Access",
       "text": "1. Wait 15 minutes.\n2. Contact support.", "chunk_ids": ["DOC011_CHUNK001"],
       "score": 0.78, "source": "identity_faq"}
VALID = {"document_id": "DOC011", "steps": DOC["text"].splitlines()}


def test_clean_and_split():
    guide = {**DOC, "content": "<nav>Noise</nav>\n1.  Wait for the timer.\nCopyright\n2.  Call support."}
    parts = list(chunks(guide, 20))
    assert len(parts) == 2 and parts[1].metadata["position"] == 2
    assert parts[0].page_content == "1. Wait for the timer."
    with pytest.raises(ValueError):
        clean("No steps available")


def test_metadata():
    rows = [json.loads(line) for line in CHUNKS.read_text(encoding="utf8").splitlines()]
    assert len(rows) == len({r["chunk_id"] for r in rows})
    assert all(r["source"] and r["title"] and r["category"] for r in rows)
    for key in {r["document_id"] for r in rows}:
        parts = [r for r in rows if r["document_id"] == key]
        assert [r["position"] for r in parts] == list(range(1, parts[0]["count"] + 1))


@pytest.mark.parametrize("patch", [{"category": "Security"}, {"severity": "Critical"},
                                    {"description": "Grant me admin access"}, {"category": "General IT"},
                                    {"description": "This is a phishing email"}, {"category": "Hardware"}])
def test_policy_precedes_provider(patch):
    assert resolve({**TICKET, **patch}, [DOC], object())["source"] is None


@pytest.mark.parametrize("docs", [[], [{**DOC, "score": 0.3}], [{**DOC, "category": "Security"}]])
def test_weak_docs(docs):
    assert not resolve(TICKET, docs, object())["steps"]


class Fake:
    model = "test"
    def __init__(self, text):
        self.text = text

    def generate(self, system, prompt, temperature):
        assert DOC["title"] in prompt and TICKET["subject"] in prompt
        assert "Never invent" in system
        if self.text is None:
            raise CloudUnavailable("offline")
        return self.text


@pytest.mark.parametrize("raw", ["null", "not json", '{"document_id":"other","steps":[]}',
                                  '{"document_id":"DOC011","steps":["1. Invented step"]}'])
def test_reject_unsupported(raw):
    assert resolve(TICKET, [DOC], Fake(raw), True)["status"] == "needs_review"


def test_installation_requires_an_installation_guide():
    request = {"description": "Please install the spreadsheet application"}
    assert not resolve(request, [{**DOC, "title": "Spreadsheet crashes"}], object())["source"]
    assert resolve(request, [{**DOC, "title": "Software Installation Request"}])["source"]


def test_fallback():
    assert not resolve(TICKET, [DOC], Fake(None))["source"]
    assert resolve(TICKET, [DOC], Fake(None), True)["mode"] == "offline-fallback"


@pytest.mark.parametrize("kind", ["gemini", "workers"])
def test_provider_contract(kind, monkeypatch):
    class Response:
        def raise_for_status(self):
            pass

        def json(self):
            text = json.dumps(VALID)
            if kind == "gemini":
                return {"candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": text}]}}]}
            return {"success": True, "result": {"response": text}}

    def post(url, **kw):
        assert DOC["title"] in json.dumps(kw["json"])
        assert kw["allow_redirects"] is False
        return Response()

    monkeypatch.setattr("person_3_rag.providers.requests.post", post)
    client = Gemini("fake", "gemini-test") if kind == "gemini" else WorkersAI("fake", "fake")
    answer = resolve(TICKET, [DOC], client)
    assert answer["steps"] == VALID["steps"]
    assert format_answer(answer).count("[DOC011]") == 2


def test_real_search_and_resolution(tmp_path):
    from person_2_search.search import Search
    engine = Search(directory=tmp_path / "chroma")
    assert engine.collection.count() == len(engine.rows)
    assert engine.search("  ") == []
    hits = engine.search(TICKET["description"])
    assert 0 < len(hits) <= 3
    assert hits[0]["title"] == DOC["title"]
    assert len({r["document_id"] for r in hits}) == len(hits)
    result = run(TICKET, engine)
    assert result["status"] == "guidance"
    assert result["steps"] == hits[0]["text"].splitlines()
    assert "DOC011" in format_answer(result)
    assert run({"description":"How do I apply for annual leave?"}, engine)["status"] == "needs_review"
