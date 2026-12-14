# Person 3 | Priority and severity

Train from the milestone root using the priority column prepared by Person 1.

~~~powershell
.\.venv\Scripts\python.exe -m person_3_triage.train
.\.venv\Scripts\python.exe -m pytest -q -k triage
~~~

The word TF-IDF and balanced logistic regression pipeline saves priority.joblib. The source labels are low, medium and high. [metrics.json](metrics.json) scores the raw prediction on 800 held-out tickets, with class-specific statistics and a confusion matrix.

The severity engine infers missing inputs and accepts explicit business impact, affected users and service criticality. Their maximum contributions are 40, 30 and 30 points respectively.

| Score before overrides | Level | Example inputs |
|---|---|---|
| Below 32 | Low | low, 1 user, tier_4 |
| 32 to 54 | Medium | medium, 1 user, tier_3 |
| 55 to 79 | High | high, 20 users, tier_2 |
| 80 or more | Critical | critical, 220 users, tier_1 |

Critical overrides include at least 200 affected users on Tier 1 or Tier 2. The service then aligns priority with severity. A Critical case receives Critical priority. A High prediction may also be capped for lower-tier services with limited severity. Compare raw_model_prediction, predicted_priority and alignment_notes. The response includes the SLA targets and the reasoning behind the score.
