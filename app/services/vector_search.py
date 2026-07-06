import json
import math
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any

from app.config import Settings
from app.constants import VECTOR_STORE_FILE
from app.utils.logging import logger


class VectorSearchServiceError(Exception):
    """Raised when vector search cannot be completed."""


class VectorSearchService:
    """Stores document chunk vectors locally for future search workflows."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.vector_store_path = settings.vector_store_dir / VECTOR_STORE_FILE
        self.vector_store_path.parent.mkdir(parents=True, exist_ok=True)

    def add_vectors(self, vectors: list[dict[str, Any]]) -> None:
        store = self._read_store()

        for vector in vectors:
            store[str(vector["chunk_id"])] = vector

        self._write_store(store)
        logger.info("Added vectors to store: count=%s", len(vectors))

    def delete_vectors(self, document_id: int) -> None:
        store = self._read_store()
        filtered = {
            key: value
            for key, value in store.items()
            if value.get("document_id") != document_id
        }
        removed = len(store) - len(filtered)
        self._write_store(filtered)
        logger.info("Deleted vectors from store: document_id=%s count=%s", document_id, removed)

    def rebuild_vectors(self, vectors: list[dict[str, Any]]) -> None:
        self._write_store({str(vector["chunk_id"]): vector for vector in vectors})
        logger.info("Rebuilt vector store: count=%s", len(vectors))

    def similarity_search(self, query_embedding: list[float], top_k: int) -> list[dict[str, Any]]:
        if not query_embedding:
            raise VectorSearchServiceError("Query embedding is empty.")

        store = self._read_store()
        ranked: list[dict[str, Any]] = []

        for vector in store.values():
            embedding = vector.get("embedding") or []
            score = self._cosine_similarity(query_embedding, embedding)
            if score <= 0:
                continue

            result = dict(vector)
            result["score"] = score
            ranked.append(result)

        ranked.sort(key=lambda item: item["score"], reverse=True)
        results = ranked[:top_k]
        logger.info("Vector search completed: top_k=%s results=%s", top_k, len(results))
        return results

    def count_vectors(self) -> int:
        return len(self._read_store())

    def _cosine_similarity(self, left: list[float], right: list[float]) -> float:
        if len(left) != len(right) or not left:
            return 0.0

        dot = sum(a * b for a, b in zip(left, right, strict=True))
        left_norm = math.sqrt(sum(a * a for a in left))
        right_norm = math.sqrt(sum(b * b for b in right))
        if left_norm == 0 or right_norm == 0:
            return 0.0

        return dot / (left_norm * right_norm)

    def _read_store(self) -> dict[str, Any]:
        if not self.vector_store_path.exists():
            return {}

        with self.vector_store_path.open("r", encoding="utf-8") as file:
            return json.load(file)

    def _write_store(self, store: dict[str, Any]) -> None:
        with NamedTemporaryFile(
            "w",
            delete=False,
            dir=self.vector_store_path.parent,
            encoding="utf-8",
        ) as temp_file:
            json.dump(store, temp_file)
            temp_path = Path(temp_file.name)

        temp_path.replace(self.vector_store_path)
