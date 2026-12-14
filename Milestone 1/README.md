# SupportPilot | Milestone 1

Ticket processing and classification for a four-person team. This standalone local API uses the latest project's category features, safety rules, priority service and severity engine. It excludes the frontend, later milestones, cloud services and live accounts. No changes to the original repository are required.

## Work in this order

| Owner | Start here | Deliverable |
|---|---|---|
| Person 1 | [Data and preprocessing](person_1_data/README.md) | Clean text, labels, inspection and reproducible splits |
| Person 2 | [Category classifier](person_2_classification/README.md) | Trained word and character TF-IDF model, evaluation and inference |
| Person 3 | [Priority and severity](person_3_triage/README.md) | Trained priority model, four severity levels and SLA rules |
| Person 4 | [API and integration](person_4_api/README.md) | FastAPI submission, SQLite persistence and ticket readback |

People 2 and 3 can work in parallel after data preparation. Person 4 integrates both. The shared training.py computes identical metrics for both models. Tests for all four deliverables live under tests/.

## Run the included models

Open PowerShell inside the extracted SupportPilot-Milestone-1 directory. Use Python 3.11. The trained models and prepared data are included. Only load trusted joblib artifacts.

~~~powershell
py -3.11 -m venv .venv
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install -r requirements.txt
& $py -m pytest -q
& $py -m uvicorn person_4_api.main:app --host 127.0.0.1 --port 8000
~~~

Open [API documentation](http://127.0.0.1:8000/docs) and [health](http://127.0.0.1:8000/api/v1/health). Both model flags should be true. Use a second terminal for the [ticket example](person_4_api/README.md). The first successful POST creates the local database. The API is for local coursework and has no authentication.

## Reproduce the models

Run these commands from the project root after installing the requirements. Rebuilding the CSVs is optional and requires the original dataset or GitHub ZIP. Training uses the prepared files directly.

~~~powershell
$py = '.\.venv\Scripts\python.exe'
& $py -m person_2_classification.train
& $py -m person_3_triage.train
& $py -m pytest -q
~~~

Restart the server after retraining. Each module writes its own model and metrics.json. Only training rows are fitted. The models are retrained for this milestone, so results can differ from the full application.

## Evaluation snapshot

| Model and set | Test rows | Accuracy | Macro precision | Macro recall | Macro F1 |
|---|---:|---:|---:|---:|---:|
| Category, unseen synthetic scenarios | 720 | 87.92% | 89.97% | 87.92% | 87.83% |
| Category, separate challenge examples | 160 | 96.25% | 96.64% | 96.25% | 96.28% |
| Priority, stratified holdout | 800 | 58.75% | 56.44% | 57.70% | 56.70% |

These scores measure raw models before API overrides. The scenario result falls below 90%. The challenge result cannot replace it. The priority dataset contains multiple languages and only three labels. Treat the prediction as a starting point. A useful next experiment is to evaluate errors by language and add representative labelled IT tickets. Severity tests verify specified behavior. A statistical severity accuracy claim would require independently labelled severity cases.

## Repository handoff

Keep this folder intact as one milestone. Do not commit the virtual environment, local tickets, credentials or the original archive. Before publishing externally, confirm permission to redistribute the supplied training data and review ticket text for personal information. This package uses the submitted dataset and project source without fetching external datasets.
