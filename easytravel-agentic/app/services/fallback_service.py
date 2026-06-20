import json
import os
from typing import Optional

import chromadb
from chromadb.config import Settings as ChromaSettings
from app.config import settings


class FallbackService:
    """Static recommendation fallback when real-time APIs are unavailable.

    Provides a degraded but functional experience by querying a local
    ChromaDB vector store of pre-indexed travel recommendations.
    If the vector store is also unavailable, returns a minimal stub.
    """

    def __init__(self, chroma_path: Optional[str] = None):
        self.chroma_path = chroma_path or settings.CHROMA_PATH
        self._client: Optional[chromadb.PersistentClient] = None

    @property
    def client(self) -> chromadb.PersistentClient:
        if self._client is None:
            os.makedirs(self.chroma_path, exist_ok=True)
            self._client = chromadb.PersistentClient(
                path=self.chroma_path,
                settings=ChromaSettings(anonymized_telemetry=False),
            )
        return self._client

    def query_fallback(self, destination: str, tags: Optional[list[str]] = None) -> list[dict]:
        """Query static recommendation data from ChromaDB.

        Args:
            destination: City or region name.
            tags: Optional preference tags to refine the query.

        Returns:
            List of spot dicts with at least "spot_name" and "source" keys.
        """
        try:
            collection = self.client.get_or_create_collection("static_recommendations")
            query_text = f"{destination} {' '.join(tags or [])}"
            results = collection.query(query_texts=[query_text], n_results=5)

            if results and results.get("documents") and results["documents"][0]:
                return [
                    {"spot_name": doc, "source": "static_db"}
                    for doc in results["documents"][0]
                ]
        except Exception:
            pass

        # Ultimate fallback: generic suggestions
        return [
            {
                "spot_name": f"{destination} \u70ed\u95e8\u666f\u70b9{i}",
                "source": "static_fallback",
                "note": "\u8bf7\u901a\u8fc7\u641c\u7d22\u5f15\u64ce\u83b7\u53d6\u6700\u65b0\u4fe1\u606f",
            }
            for i in range(1, 4)
        ]

    def index_static_data(self, spots: list[dict]) -> None:
        """Pre-load static travel data into ChromaDB for offline use.

        Args:
            spots: List of dicts with "name", "city", "tags", "description" keys.
        """
        collection = self.client.get_or_create_collection("static_recommendations")
        ids = [f"spot_{i}" for i in range(len(spots))]
        documents = [json.dumps(s, ensure_ascii=False) for s in spots]
        metadatas = [{"city": s.get("city", ""), "tags": ",".join(s.get("tags", []))} for s in spots]
        collection.upsert(ids=ids, documents=documents, metadatas=metadatas)
