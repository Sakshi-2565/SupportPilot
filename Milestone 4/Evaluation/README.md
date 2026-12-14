# Person 4 | Verification and feedback

Run the three verification commands from the root README. The end-to-end suite uses a temporary SQLite database and real local inference. It checks validation, ticket readback, security and critical routing, unsupported issues, cached queries, missing records, human resolution, pagination, feedback integrity and measured counts.

The evaluator sends the 104 Milestone 2 queries through FastAPI TestClient. It splits each query into a subject and a description without giving the expected guide to the model. Results include one timing and selected title per first-pass query. A second pass measures repeated work. A failing agent or a mean AI pipeline time of at least 5 seconds causes evaluation to fail. The generated results.json and the written report are separate. Refresh the report after a new run.

## Collect actual user feedback

1. Start the app with a clean study database. Keep rehearsal and automated test responses separate. Use non-sensitive examples and a supervised device.
2. Ask participants to submit realistic issues, try the proposed instructions and provide their own rating. Do not suggest a rating. Record the outcome separately from satisfaction.
3. Ask “How satisfied were you with this support experience?” and “Did the fix work?” The first response uses a 1 to 5 scale. Optional comments can identify confusing steps.
4. Run python -m person_4_evaluation.feedback_report from the root with the same M4_DATABASE. Report the total, distribution, satisfied count, CSAT and confirmed AI fixes. The report exposes no IDs or free-text comments.
5. Divide the count of ratings 4 or 5 by all valid ratings. The goal is at least 85%. For example, 17 of 20 would reach exactly 85%. This is an illustration only. One response per ticket does not guarantee one distinct person per response.
6. Review low ratings and unsuccessful outcomes. Improve the relevant guide or routing rule and conduct another evaluation. Preserve the first study results for comparison.
