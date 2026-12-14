# Milestone 4 evaluation | 14 December 2026

## What was measured

The offline workflow used the packaged classifiers, severity rules, MiniLM, local ChromaDB, extractive RAG and temporary SQLite storage. The evaluation sent 104 sequential ticket requests through FastAPI TestClient. There were 84 queries with a reference guide and 20 off-topic requests. These are existing project regression cases.

| Measure | Observed result |
|---|---:|
| AI guidance returned | 65 of 104 |
| Escalations | 39 of 104 |
| Answered cases matching the exact reference guide | 62 of 65 (95.38%) |
| Reference cases answered with the expected guide | 62 of 84 (73.81%) |
| Off-topic cases deferred | 20 of 20 |
| Mean AI pipeline time, answered cases | 40.541 ms |
| 95th percentile AI pipeline time | 57.969 ms |
| Slowest answered pipeline | 87.490 ms |
| Mean TestClient request time, answered cases | 84.237 ms |
| Mean across all initial requests, pipeline only | 34.782 ms |
| Mean across all repeated requests, pipeline only | 7.639 ms |
| Startup including imports, model loading and warm-up | 27.05 s |

## Interpretation

The local mean for answered requests is below 5 seconds. Timing begins with classification and ends with the agent decision. TestClient time also includes request handling, SQLite persistence and response serialization. Neither is a hosted network benchmark. The repeated pass benefited from 89 retrieval cache hits. Other cases bypassed retrieval. Initial model download, concurrent users and live LLM calls were excluded.

The exact-title score is a proxy for resolution quality. It cannot establish whether a user fixed the issue. The three title mismatches involved VPN disconnections, missing Outlook mail and docking-station displays. The retrieval results picked related but different articles. Review these cases with support engineers before expanding automatic coverage. See [per-ticket results](results.json).

## User outcomes

The 85% satisfaction target is unverified. No real participant ratings were supplied with this milestone. The dashboard and feedback report compute CSAT from submitted responses only. The browser test used isolated synthetic feedback that is absent from the delivered workspace. Confirmed AI fixes must be measured from actual requester outcomes. See the [collection protocol](README.md).
