"""Clean the SupportPilot guides and split only at procedure boundaries."""
import html
import json
import re
from pathlib import Path

import pandas as pd
from langchain_core.documents import Document

HERE = Path(__file__).resolve().parent
CHUNKS = HERE / "chunks.jsonl"


def clean(raw):
    text = re.sub(r"(?is)<(script|style|nav)\b[^>]*>.*?</\1>", "", raw)
    text = re.sub(r"(?i)<br\s*/?>|</(?:p|li)>", "\n", text)
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    steps = []
    for line in text.splitlines():
        line = " ".join(line.split())
        if re.match(r"^\d+[.)]\s+\S", line):
            steps.append(line)
    if not steps:
        raise ValueError("Expected numbered troubleshooting instructions")
    return steps


def chunks(record, limit=320):
    groups, current = [], []
    for line in clean(record["content"]):
        if current and len("\n".join(current + [line])) > limit:
            groups.append(current)
            current = []
        current.append(line)
    groups.append(current)
    metadata = {k: record[k].strip() for k in ("document_id", "title", "category", "source")}
    if not all(metadata.values()):
        raise ValueError("Incomplete guide metadata")
    for i, group in enumerate(groups, 1):
        key = f"{metadata['document_id']}_CHUNK{i:03}"
        yield Document(page_content="\n".join(group), metadata={
            **metadata, "chunk_id": key, "position": i, "count": len(groups)})


def prepare():
    table = pd.read_csv(HERE / "guides.csv", dtype=str, keep_default_na=False)
    table = table.drop_duplicates()
    if table.document_id.str.strip().duplicated().any():
        raise ValueError("Duplicate document ID with conflicting content")
    docs = [doc for row in table.to_dict("records") for doc in chunks(row)]
    if not docs:
        raise ValueError("Empty knowledge base")
    with CHUNKS.open("w", encoding="utf8", newline="\n") as f:
        for doc in docs:
            print(json.dumps(dict(text=doc.page_content, **doc.metadata), ensure_ascii=False), file=f)
    print(len(table), "guides,", len(docs), "chunks")


if __name__ == "__main__":
    prepare()
