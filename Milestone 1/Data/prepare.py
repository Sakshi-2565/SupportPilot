"""Build both labelled tables without modifying the input archive."""
import argparse
import json
import re
import zipfile
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split
from . import generate_dataset, lexicon

OUT = Path(__file__).parent / "data"


def clean(df, text_columns, labels):
    df = df.copy()
    parts = [df[col].fillna("").astype(str).str.strip() for col in text_columns]
    text = parts[0].str.cat(parts[1:], sep=" ").str.replace(r"\s+", " ", regex=True).str.strip()
    df["ticket_text"] = text
    for name in labels:
        df[name] = df[name].fillna("").astype(str).str.strip()
    valid = df.ticket_text.ne("") & df[labels].ne("").all(axis=1)
    stats = {"input": len(df), "empty_or_missing_label": int((~valid).sum())}
    df = df.loc[valid].copy()
    df["key"] = df.ticket_text.str.casefold()
    conflicts = df.groupby("key")[labels].nunique().max(axis=1).gt(1)
    stats["conflicting_text_groups"] = int(conflicts.sum())
    # Exclude ambiguous examples instead of guessing a correct label.
    df = df[~df.key.isin(conflicts[conflicts].index)]
    stats["duplicates_removed"] = int(df.key.duplicated().sum())
    df = df.drop_duplicates("key").drop(columns="key").reset_index(drop=True)
    return df, stats


def load(source):
    if source.suffix.lower() == ".zip":
        with zipfile.ZipFile(source) as z:
            matches = [n for n in z.namelist() if n.endswith("/dataset/general_dataset.csv")]
            with z.open(min(matches, key=len)) as stream:
                return pd.read_csv(stream)
    return pd.read_csv(source)


def prepare(source):
    OUT.mkdir(exist_ok=True)
    raw = load(source)
    fields = ["subject", "body", "type", "priority"]
    raw = raw[fields].copy()
    for col in ("subject", "body"):
        raw[col] = (raw[col].fillna("").str.replace(r"[\w.+-]+@[\w.-]+\.\w+", "[email]", regex=True)
                    .str.replace(r"https?://\S+", "[url]", regex=True)
                    .str.replace(r"\b\d{7,}\b", "[number]", regex=True))
    raw["priority"] = raw.priority.str.strip().str.lower()
    priority, audit = clean(raw, ["subject", "body"], ["type", "priority"])
    _, test = train_test_split(priority.index, random_state=42, test_size=0.2, stratify=priority.priority)
    priority["split"] = "train"
    priority.loc[test, "split"] = "test"
    priority = priority[["ticket_text", "type", "priority", "split"]]
    priority.to_csv(OUT / "priority.csv", index=False)
    audit["types"] = priority.type.value_counts().to_dict()
    audit["priorities"] = priority.groupby(["priority", "split"]).size().unstack().to_dict()

    scenarios = generate_dataset.main()
    extra = pd.DataFrame(lexicon.rows(), columns=["subject", "category"])
    extra["description"], extra["split"], extra["scenario_id"] = "", "train", "vocabulary"
    combined = pd.concat([scenarios, extra], ignore_index=True)
    category, stats = clean(combined, ["subject", "description"], ["category"])
    category = category[["ticket_text", "category", "scenario_id", "split"]]
    category.to_csv(OUT / "category.csv", index=False)
    stats["categories"] = category.groupby(["category", "split"]).size().unstack().to_dict()
    report = {"priority": audit, "category": stats}
    (OUT / "inspection.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    print(report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path, help="general_dataset.csv or the original repository ZIP")
    prepare(parser.parse_args().source)
