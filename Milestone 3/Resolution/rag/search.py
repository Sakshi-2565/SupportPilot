"""Cosine similarity on normalized MiniLM embeddings in persistent ChromaDB."""
import hashlib
import json
import os
from pathlib import Path

import chromadb
import numpy as np
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer

CHUNKS = Path(__file__).with_name("chunks.jsonl")

HERE = Path(__file__).resolve().parent
MODEL = "sentence-transformers/all-MiniLM-L6-v2"
REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
CACHE = HERE / "embeddings.npz"


def passage(row):
    return f"{row['title']}. {row['category']}. {row['title']}. {row['text']}"


class Search:
    def __init__(self, directory=None, rebuild=False):
        self.rows = [json.loads(line) for line in CHUNKS.read_text(encoding="utf8").splitlines()]
        self.guides = {}
        for row in self.rows:
            self.guides.setdefault(row["document_id"], []).append(row)
        for rows in self.guides.values():
            rows.sort(key=lambda x: x["position"])
        self.encoder = SentenceTransformer(MODEL, revision=REVISION, device="cpu",
                                           local_files_only=os.getenv("HF_HUB_OFFLINE") == "1")
        self.client = chromadb.PersistentClient(path=str(directory or HERE / "chroma_db"),
                                                settings=Settings(anonymized_telemetry=False))
        text = [passage(row) for row in self.rows]
        digest = hashlib.sha256((MODEL + REVISION + json.dumps(self.rows, sort_keys=True)
                                 + json.dumps(text)).encode()).hexdigest()
        self.collection = self.client.get_or_create_collection(
            name="supportpilot-" + digest[:20], metadata={"hnsw:space": "cosine"}, embedding_function=None)
        if rebuild or self.collection.count() != len(text):
            vectors = None
            if not rebuild and CACHE.exists():
                with np.load(CACHE, allow_pickle=False) as cached:
                    if cached["digest"].item() == digest:
                        vectors = cached["vectors"]
            if vectors is None:
                vectors = self.encode(text)
                np.savez_compressed(CACHE, digest=digest, vectors=vectors)
            self.collection.upsert(ids=[r["chunk_id"] for r in self.rows], embeddings=vectors.tolist(),
                                   documents=[r["text"] for r in self.rows],
                                   metadatas=[{k:v for k,v in row.items() if k != "text"} for row in self.rows])

    def encode(self, text):
        return self.encoder.encode(text, normalize_embeddings=True, show_progress_bar=False)

    def search(self, query, k=3, threshold=0.35):
        if not query.strip() or k < 1:
            return []
        result = self.collection.query(query_embeddings=self.encode([query.strip()]).tolist(),
                                       n_results=min(k * max(r["count"] for r in self.rows), len(self.rows)),
                                       include=["distances", "metadatas"])
        found = {}
        for meta, distance in zip(result["metadatas"][0], result["distances"][0]):
            key = meta["document_id"]
            if key in found or 1 - distance < threshold:
                continue
            rows = self.guides[key]
            found[key] = {**{field: meta[field] for field in ("title","category","source","document_id")},
                          "score": round(1 - distance, 5), "matched_chunk": meta["chunk_id"],
                          "chunk_ids": [r["chunk_id"] for r in rows],
                          "text": "\n".join(r["text"] for r in rows)}
            if len(found) >= k:
                break
        return list(found.values())


if __name__ == "__main__":
    engine = Search(rebuild=True)
    print("Indexed", engine.collection.count(), "chunks")
    print(engine.search("My account is locked after too many password attempts", 1))
