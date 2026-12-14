# Milestone 2 evaluation | 14 December 2026

## Results

The run used the current 90 project guides, 112 chunks, MiniLM on CPU, persistent ChromaDB and offline extraction. The 104 queries came from project fixtures. These are regression examples, not an independent production sample.

| Measure | Result | Interpretation |
|---|---:|---|
| Top-1 retrieval | 78/84 (92.86%) | First title exactly matches the reference |
| Top-3 retrieval | 82/84 (97.62%) | Reference appears in the first three distinct guides |
| Positive cases answered | 66/84 (78.57%) | The remaining 18 were sent to review, including restricted cases |
| Exact source among answers | 63/66 (95.45%) | The cited title matches the reference title |
| Source and step fidelity | 66/66 (100%) | All lines came from one retrieved article with matching citations |
| Off-topic queries deferred | 20/20 (100%) | No procedure was returned for these negative examples |

Exact source and step fidelity does not measure whether a user solved the problem. Offline extraction copies approved text by design. A reviewer should assess applicability and safe execution before assigning a human quality score. The three answered title mismatches involved VPN disconnection, Outlook mail receipt and docking-station display output. Inspect those cases in results.json before changing labels.

## Timing

| Stage | Observed time |
|---|---:|
| Startup including imports, local encoder and existing index | 27.89 s |
| Median retrieval | 27.91 ms |
| Median retrieval through formatted answer | 28.05 ms |
| 95th percentile through formatted answer | 40.07 ms |

Timing used a single sequential process, a cached model and no remote calls. It excludes installation, first download, index construction, hosted generation, API transport and concurrent requests. The 95th percentile uses the nearest-rank method. Reuse the loaded search engine across requests.

## Failure analysis

The initial run offered a PDF opening procedure for an Acrobat installation request. The revised pipeline checks for installation intent and withholds a procedure without installation evidence. The final run deferred this request. That case informed the rule and is included in the regression figures.

A fake invoice query retrieved a specific finance scam guide instead of the expected phishing guide. The policy still required human review. Similar titles and overlapping symptoms can cause ranking errors even when citation checks pass.

## Reproduction

From the package root run python -m person_4_resolution.evaluate. Check metrics and individual answers in results.json. The provider tests use simulated HTTP responses. There is no measured cloud LLM quality or latency result. For a deployment benchmark, repeat with new independently labelled cases, measure live provider calls separately and collect requester feedback.
