"""Run from the Milestone 3 root with python main.py --help."""
import argparse
import json
import os
from pathlib import Path
from person_2_resolution.rag.pipeline import provider_from_env
from person_3_jira.client import Jira
from workflow import Workflow, FIELDS


def main():
    parser = argparse.ArgumentParser()
    subs = parser.add_subparsers(dest="command", required=True)
    submit = subs.add_parser("submit")
    submit.add_argument("file", type=Path)
    submit.add_argument("--to", required=True)
    for name in ("show", "history", "update", "link", "compare", "push", "pull"):
        p = subs.add_parser(name)
        p.add_argument("id")
        if name in ("push", "pull"):
            p.add_argument("fields", choices=FIELDS, nargs="+")
        if name == "update":
            for field in FIELDS:
                p.add_argument("--" + field)
    args = parser.parse_args()
    cmd = args.command
    local = cmd in ("show", "history")
    flow = Workflow(jira=None if local else Jira.configured(),
                    provider=provider_from_env() if cmd == "submit" else None,
                    mail=os.getenv("M3_ENABLE_EMAIL") == "1",
                    fallback=os.getenv("LLM_ALLOW_OFFLINE_FALLBACK") == "true")
    if cmd == "submit":
        result = flow.submit(json.loads(args.file.read_text(encoding="utf-8-sig")), args.to)
    elif cmd == "show":
        result = flow.get(args.id)
    elif cmd == "history":
        result = flow.history(args.id)
    elif cmd == "update":
        changes = {f:getattr(args, f) for f in FIELDS if getattr(args, f) is not None}
        if changes.get("assignee") == "clear":
            changes["assignee"] = None
        result = flow.update(args.id, changes)
    else:
        result = flow.sync(args.id, cmd, getattr(args, "fields", FIELDS))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
