from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader

from app.utils.logging import logger


@dataclass(frozen=True)
class ExtractedPage:
    page_number: int
    text: str


class PDFService:
    """Extracts page-level text from PDF documents."""

    def extract_pages(self, file_path: str | Path) -> list[ExtractedPage]:
        path = Path(file_path)
        logger.info("Starting PDF extraction: path=%s", path)

        reader = PdfReader(str(path))
        pages: list[ExtractedPage] = []

        for index, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            pages.append(ExtractedPage(page_number=index, text=text.strip()))

        logger.info("Completed PDF extraction: path=%s pages=%s", path, len(pages))
        return pages
