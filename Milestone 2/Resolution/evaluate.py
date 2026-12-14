"""Single-request local timings. No external LLM calls."""
import json
import math
from pathlib import Path
from statistics import median
from time import perf_counter

HERE = Path(__file__).parent


def evaluate():
    start = perf_counter()
    from person_2_search.search import Search
    from person_3_rag.pipeline import resolve
    from .answer import format_answer
    engine = Search()
    startup = perf_counter() - start
    cases = json.loads((HERE / "cases.json").read_text(encoding="utf8"))
    rows = []
    for case in cases:
        q = case["query"]
        t = perf_counter()
        docs = engine.search(q)
        rt = perf_counter() - t
        result = resolve({"description": q}, docs)
        response = format_answer(result)
        elapsed = perf_counter() - t
        src = result["source"]
        supported = bool(src and any(d["document_id"] == src["document_id"] and
                         d["text"].splitlines() == result["steps"] and d["title"] == src["title"] and
                         response.count("[" + d["document_id"] + "]") == len(result["steps"]) for d in docs))
        rows.append({**case, "titles": [d["title"] for d in docs],
                     "score": docs[0]["score"] if docs else 0, "source": src["title"] if src else None,
                     "supported": supported, "answer": response, "retrieval_ms": round(rt*1000, 3),
                     "total_ms": round(elapsed*1000, 3)})
    pos = [r for r in rows if r["expected"]]
    neg = [r for r in rows if not r["expected"]]
    answered = [r for r in rows if r["source"]]
    times = sorted(r["total_ms"] for r in rows)
    metrics = dict(positive=len(pos), negative=len(neg),
                   top1=sum(r["titles"][:1] == [r["expected"]] for r in pos),
                   top3=sum(r["expected"] in r["titles"] for r in pos),
                   answered=len(answered), grounded=sum(r["supported"] for r in answered),
                   correct_source=sum(r["expected"] == r["source"] for r in answered),
                   positive_review=sum(not r["source"] for r in pos),
                   negative_review=sum(not r["source"] for r in neg),
                   startup_seconds=round(startup, 2), median_retrieval_ms=median(r["retrieval_ms"] for r in rows),
                   median_total_ms=median(times), p95_total_ms=times[math.ceil(.95*len(times))-1])
    (HERE / "results.json").write_text(json.dumps({"metrics": metrics,"cases":rows}, indent=2), encoding="utf8")
    print(metrics)


if __name__ == "__main__":
    evaluate()
