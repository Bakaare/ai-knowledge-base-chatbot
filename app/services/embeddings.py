from openai import OpenAI

from app.config import Settings
from app.constants import EMBEDDING_MODEL
from app.utils.logging import logger


class EmbeddingServiceError(Exception):
    """Raised when embeddings cannot be generated."""


class EmbeddingService:
    """Generates embeddings using the OpenAI embeddings API."""

    def __init__(self, settings: Settings, client: OpenAI | None = None) -> None:
        self.settings = settings
        self.client = client

    def create_embeddings(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []

        if not self.settings.openai_api_key and self.client is None:
            raise EmbeddingServiceError("OPENAI_API_KEY is not configured.")

        client = self.client or OpenAI(api_key=self.settings.openai_api_key)
        logger.info("Generating embeddings: count=%s model=%s", len(texts), EMBEDDING_MODEL)

        try:
            response = client.embeddings.create(
                model=EMBEDDING_MODEL,
                input=texts,
            )
        except Exception as exc:
            raise EmbeddingServiceError("Failed to generate embeddings.") from exc

        embeddings = [item.embedding for item in response.data]
        logger.info("Generated embeddings: count=%s", len(embeddings))
        return embeddings
