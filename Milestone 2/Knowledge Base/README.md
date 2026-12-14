# Person 1 | Knowledge base preparation

[guides.csv](guides.csv) collects the 90 troubleshooting procedures from the latest backend/data/knowledge_base_combined.csv. The existing FAQ and SOP identifiers are preserved as source names. These are project guides, not independently verified external references.

Run python -m person_1_knowledge.prepare from the milestone root. Pandas loads the rows. The cleaner removes navigation, scripts, markup, excess spacing and material outside numbered steps. LangChain Document objects carry the cleaned text and metadata. Input must use a numbered procedure with one complete step per line. Convert unstructured FAQs to that format before importing.

Each chunk targets 320 characters. A longer single instruction remains intact. Every [chunk](chunks.jsonl) has a stable document ID, ordered chunk ID, category, title, source name, position and total count. Duplicate rows are removed and conflicting IDs fail validation.

After editing guides, regenerate the chunks, rebuild the search index and rerun evaluation. Check that titles still correspond to the expected titles in the evaluation set.
