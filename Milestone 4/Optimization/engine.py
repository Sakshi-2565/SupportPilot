"""One warmed encoder per process and a bounded, retrieval-only cache."""
from functools import lru_cache
from copy import deepcopy
from threading import Lock
from .rag.search import Search


class WarmSearch:
    def __init__(self, folder=None):
        self.base = Search(directory=folder)
        self.lock = Lock()
        self.cached = lru_cache(maxsize=256)(self.base.search)
        self.base.search("connection troubleshooting", k=1)

    def search(self, query, k=3):
        key = " ".join(query.casefold().split())
        with self.lock:
            return deepcopy(self.cached(key, k=k))

    def stats(self):
        return self.cached.cache_info()._asdict()
