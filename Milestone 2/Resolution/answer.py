"""Render grounded procedures with a reference attached to each line."""
import argparse
import json
from pathlib import Path
from person_3_rag.pipeline import run, provider_from_env


def format_answer(result):
    if not result["source"]:
        return "Needs review. " + result["reason"]
    source = result["source"]
    lines = [source["title"], ""]
    lines.extend(f"{step} [{source['document_id']}]" for step in result["steps"])
    lines.extend(["", f"Source: {source['title']} ({source['source']})",
                  "Chunks: " + ", ".join(source["chunk_ids"]), "Mode: " + result["mode"]])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--query")
    group.add_argument("--ticket", type=Path, help="JSON response from Milestone 1")
    parser.add_argument("--fallback", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    ticket = json.loads(args.ticket.read_text(encoding="utf-8-sig")) if args.ticket else {"description": args.query}
    from person_2_search.search import Search
    result = run(ticket, Search(), provider_from_env(), args.fallback)
    print(json.dumps(result, indent=2) if args.json else format_answer(result))


if __name__ == "__main__":
    main()
