from dataclasses import dataclass

from app.constants import CHUNK_MAX_SIZE
from app.constants import CHUNK_MIN_SIZE
from app.constants import CHUNK_OVERLAP
from app.services.pdf import ExtractedPage


@dataclass(frozen=True)
class TextChunk:
    page_number: int
    chunk_index: int
    text: str


class ChunkingService:
    """Splits extracted page text into overlapping chunks."""

    def chunk_pages(self, pages: list[ExtractedPage]) -> list[TextChunk]:
        chunks: list[TextChunk] = []
        chunk_index = 0

        for page in pages:
            for text in self._chunk_text(page.text):
                chunks.append(
                    TextChunk(
                        page_number=page.page_number,
                        chunk_index=chunk_index,
                        text=text,
                    )
                )
                chunk_index += 1

        return chunks

    def _chunk_text(self, text: str) -> list[str]:
        normalized = " ".join(text.split())
        if not normalized:
            return []

        chunks: list[str] = []
        start = 0

        while start < len(normalized):
            end = min(start + CHUNK_MAX_SIZE, len(normalized))
            if end < len(normalized):
                boundary = normalized.rfind(" ", start + CHUNK_MIN_SIZE, end)
                if boundary != -1:
                    end = boundary

            chunk = normalized[start:end].strip()
            if chunk:
                chunks.append(chunk)

            if end >= len(normalized):
                break

            start = max(end - CHUNK_OVERLAP, start + 1)

        return chunks
