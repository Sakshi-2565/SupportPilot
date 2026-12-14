"""Shared evaluation for the two independently trained classifiers."""
import json
from pathlib import Path
import joblib
import pandas as pd
from sklearn.metrics import classification_report, confusion_matrix

ROOT = Path(__file__).resolve().parent


def report(model, rows, target):
    pred = model.predict(rows.ticket_text)
    y = rows[target]
    return {"rows": len(rows), "labels": model.classes_.tolist(),
            "metrics": classification_report(y, pred, output_dict=True, zero_division=0),
            "confusion_matrix": confusion_matrix(y, pred, labels=model.classes_).tolist()}


def train(model, target, folder):
    rows = pd.read_csv(ROOT / "person_1_data" / "data" / f"{target}.csv")
    train_rows, test = rows[rows.split == "train"], rows[rows.split == "test"]
    assert set(train_rows.ticket_text.str.casefold()).isdisjoint(test.ticket_text.str.casefold())
    model.fit(train_rows.ticket_text, train_rows[target])
    scores = {"training_rows": len(train_rows), "test": report(model, test, target)}
    if target == "category":
        challenge = pd.read_csv(folder / "challenge_set.csv").fillna("")
        challenge["ticket_text"] = (challenge.subject + " " + challenge.description).str.strip()
        challenge = challenge[~challenge.ticket_text.str.casefold().isin(rows.ticket_text.str.casefold())]
        scores["challenge"] = report(model, challenge, target)
    joblib.dump(model, folder / f"{target}.joblib", compress=3)
    (folder / "metrics.json").write_text(json.dumps(scores, indent=2), encoding="utf8")
    print(target, scores["test"]["metrics"]["accuracy"])
