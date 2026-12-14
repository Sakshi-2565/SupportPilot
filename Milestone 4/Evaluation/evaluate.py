"""Run the milestone benchmark without touching the dashboard database."""
import json
import math
import statistics as stats
import tempfile
from pathlib import Path
from time import perf_counter

HERE = Path(__file__).parent


def evaluate():
    started = perf_counter()
    from main import make_app
    from fastapi.testclient import TestClient
    from person_2_workflow.service import Service
    cases = json.loads((HERE/"cases.json").read_text(encoding="utf8"))
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        service = Service(offline=True)
        with TestClient(make_app(Path(tmp)/"eval.sqlite3", service)) as client:
            startup = perf_counter()-started
            for case in cases:
                query = case["query"]
                cut = query.index(" ",5)
                body = {"subject":query[:cut], "description":query[cut+1:]}
                t = perf_counter()
                response = client.post("/api/v1/tickets", json=body)
                wall = (perf_counter()-t)*1000
                assert response.status_code==201, (body,response.text)
                ticket = response.json()
                assert not any(r["status"]=="failed" for r in ticket["agent_runs"])
                source = ticket["resolution"].get("source")
                results.append({**case, "category":ticket["category"], "status":ticket["status"],
                    "title":source["title"] if source else None, "reason":ticket["reason"],
                    "pipeline_ms":ticket["elapsed_ms"], "request_ms":round(wall,3)})
            assert client.get("/api/v1/dashboard").json()["ratings"] == 0
            repeated = []
            for case in cases:
                q=case["query"]
                cut=q.index(" ",5)
                row=client.post("/api/v1/tickets", json={"subject":q[:cut],"description":q[cut+1:]}).json()
                repeated.append(row["elapsed_ms"])
    answers=[r for r in results if r["title"]]
    negatives=[r for r in results if not r["expected"]]
    times=sorted(r["pipeline_ms"] for r in answers)
    correct=sum(r["title"]==r["expected"] for r in answers)
    assert answers
    summary=dict(total=len(results), startup_seconds=round(startup,2), answers=len(answers),
        correct_sources=correct, exact_reference_pct=round(100*correct/len(answers),2),
        off_topic=len(negatives), off_topic_deferred=sum(not r["title"] for r in negatives),
        mean_ai_ms=round(stats.mean(times),3), p95_ai_ms=times[math.ceil(.95*len(times))-1],
        max_ai_ms=max(times), mean_ai_request_ms=round(stats.mean(r["request_ms"] for r in answers),3),
        all_first_ms=round(stats.mean(r["pipeline_ms"] for r in results),3),
        all_repeat_ms=round(stats.mean(repeated),3), cache=service.search.stats())
    print(summary,flush=True)
    (HERE/"results.json").write_text(json.dumps({"metrics":summary,"cases":results},indent=2),encoding="utf8")
    assert summary["mean_ai_ms"]<5000, "Mean generation time exceeds the 5 second target"


if __name__=="__main__":
    evaluate()
