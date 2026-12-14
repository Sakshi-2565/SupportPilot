# Person 4 | Resolution generation and evaluation

Use python -m person_4_resolution.answer with --query for free text or --ticket for Milestone 1 JSON. The formatter displays the numbered instructions, a document reference on each line, the title, source identifier, chunk IDs and generation mode. Use --json to inspect the structured response. A needs_review response contains no generated steps.

Run python -m pytest -q to test cleaning, chunk integrity, policy decisions, unsupported completions, both provider adapters, category mismatches, fallback, real MiniLM retrieval and a temporary ChromaDB index.

Run python -m person_4_resolution.evaluate to measure search and local responses on [104 scenarios](cases.json). These are the project queries from backend/scripts/evaluate.py and eval_queries.py. The script writes per-query evidence to [results.json](results.json). The [report](REPORT.md) is a snapshot of the packaged run. Update its figures after changing the guides or retrieval logic.
