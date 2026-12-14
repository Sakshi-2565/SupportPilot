# Person 1 | Dataset and preprocessing

Run all commands from the milestone root. The two target columns have different meanings.

- [priority.csv](data/priority.csv) contains ticket_text, type, priority and split. The source is the top-level dataset/general_dataset.csv in the supplied GitHub archive. Its 4,000 tickets use Incident, Request, Problem and Change as request types. Those labels cannot teach a model to distinguish Hardware from Network.
- [category.csv](data/category.csv) contains ticket_text, category, scenario_id and split. It uses the latest SupportPilot scenario bank and domain vocabulary. These are synthetic examples. The scenario split keeps variants of the same problem together.
- [inspection.json](data/inspection.json) records target counts, empty rows, conflicting groups, duplicates and split membership counts.

## Rebuild only when needed

~~~powershell
.\.venv\Scripts\python.exe -m person_1_data.prepare "$HOME\Desktop\SupportPilot-main.zip"
~~~

Alternatively pass a path to general_dataset.csv. The script reads the source without extracting the repository. It rewrites only the prepared outputs in this folder.

1. Keep subject, body, type and priority from the general dataset. Remove email, URL and long number patterns. This is limited masking, not full anonymization.
2. Treat missing subject or body as empty. Join with a space and collapse whitespace. Drop empty tickets and incomplete labels.
3. Compare normalized text case-insensitively. Exclude conflicting groups and retain one record per duplicate group.
4. Use stratified priority splitting with seed 42. There are 3,200 train and 800 test rows. No duplicate source texts were found.
5. Generate category scenarios using the project's fixed split and add vocabulary only to training. After removing 114 duplicates, 6,071 rows train the model and 720 test it.

The split column avoids storing duplicate copies of each training table. Review class counts before handing both files to People 2 and 3.
