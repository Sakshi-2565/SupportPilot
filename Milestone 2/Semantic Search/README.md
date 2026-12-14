# Person 2 | Semantic search

The pinned sentence-transformers/all-MiniLM-L6-v2 encoder creates normalized 384-dimensional vectors for titles, categories and procedure text. Repeating the title emphasizes the symptom. A local ChromaDB collection ranks chunks by cosine distance. Search converts distance to similarity and returns up to three distinct guides above 0.35 by default.

The engine reconstructs all chunks of a matched guide in order to avoid losing later troubleshooting steps. Results contain the winning chunk ID, all source chunks, title, category, score and text. Similarity is not a calibrated probability.

Run python -m person_2_search.search to recompute vectors and populate ChromaDB. The ZIP includes embeddings.npz. On first launch, Search creates a persistent ChromaDB collection from these vectors. The collection name and cache digest depend on the data, passage text, model and revision. Stale collections remain on disk but are not used for a changed digest.

~~~python
from person_2_search.search import Search

engine = Search()
for guide in engine.search("Printer says offline and nothing prints", k=3):
    print(guide["title"], guide["score"], guide["matched_chunk"])
~~~
