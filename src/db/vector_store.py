import os
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any
import chromadb
from sentence_transformers import SentenceTransformer

# Local fast embedding model (100% free, zero API rate-limit)
_EMBEDDER = None


def get_embedder() -> SentenceTransformer:
    global _EMBEDDER
    if _EMBEDDER is None:
        _EMBEDDER = SentenceTransformer("all-MiniLM-L6-v2")
    return _EMBEDDER


class BaseVectorStore(ABC):
    @abstractmethod
    def upsert_texts(self, collection_name: str, texts: list[str], metadatas: list[dict], ids: list[str]) -> None:
        pass

    @abstractmethod
    def query(self, collection_name: str, query_text: str, top_k: int = 3) -> list[dict[str, Any]]:
        pass

    @abstractmethod
    def clear_collection(self, collection_name: str) -> None:
        pass


class ChromaVectorStore(BaseVectorStore):
    def __init__(self, persist_dir: str = "data/chroma_db"):
        Path(persist_dir).mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(path=persist_dir)
        self.embedder = get_embedder()

    def clear_collection(self, collection_name: str) -> None:
        try:
            self.client.delete_collection(name=collection_name)
        except Exception:
            pass

    def upsert_texts(self, collection_name: str, texts: list[str], metadatas: list[dict], ids: list[str]) -> None:
        if not texts:
            return
        collection = self.client.get_or_create_collection(name=collection_name)
        embeddings = self.embedder.encode(texts).tolist()
        collection.upsert(
            documents=texts,
            embeddings=embeddings,
            metadatas=metadatas,
            ids=ids,
        )

    def query(self, collection_name: str, query_text: str, top_k: int = 3) -> list[dict[str, Any]]:
        try:
            collection = self.client.get_collection(name=collection_name)
        except Exception:
            return []

        query_emb = self.embedder.encode([query_text]).tolist()
        results = collection.query(query_embeddings=query_emb, n_results=top_k)

        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]
        dists = results.get("distances", [[]])[0]

        return [
            {"text": d, "metadata": m, "distance": round(float(dist), 4)}
            for d, m, dist in zip(docs, metas, dists)
        ]


class QdrantVectorStore(BaseVectorStore):
    """Future Qdrant adapter — jab switch karna ho to pip install qdrant-client karein."""
    def __init__(self):
        raise NotImplementedError("Qdrant switch karne ke liye: pip install qdrant-client aur QDRANT_URL set karein.")

    def upsert_texts(self, collection_name, texts, metadatas, ids):
        pass

    def query(self, collection_name, query_text, top_k=3):
        return []

    def clear_collection(self, collection_name):
        pass


def get_vector_store() -> BaseVectorStore:
    provider = os.getenv("VECTOR_DB", "chroma").lower()
    if provider == "qdrant":
        return QdrantVectorStore()
    return ChromaVectorStore()
