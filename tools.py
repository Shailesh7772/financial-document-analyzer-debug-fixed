from __future__ import annotations

from pathlib import Path
from typing import Any, Optional, Type

from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from pypdf import PdfReader


class ReadPDFInput(BaseModel):
    file_path: str = Field(..., description="Path to a PDF file on disk.")
    max_pages: int = Field(25, ge=1, le=300, description="Max number of pages to read.")


class ReadFinancialPDFTool(BaseTool):
    """
    Minimal PDF-to-text tool implemented without `crewai-tools` to avoid dependency conflicts.
    """

    name: str = "read_financial_pdf"
    description: str = "Read a financial PDF from disk and return extracted text."
    args_schema: Type[BaseModel] = ReadPDFInput

    def _run(self, file_path: str, max_pages: int = 25, **_: Any) -> str:
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"PDF not found: {file_path}")
        if path.suffix.lower() != ".pdf":
            raise ValueError(f"Expected a .pdf file, got: {file_path}")

        reader = PdfReader(str(path))
        pages = reader.pages[: max_pages]

        chunks: list[str] = []
        for idx, page in enumerate(pages, start=1):
            text = page.extract_text() or ""
            text = _normalize_text(text)
            if text:
                chunks.append(f"[Page {idx}]\n{text}")

        if not chunks:
            return "No extractable text found in the PDF (it may be scanned)."
        return "\n\n".join(chunks)


def _normalize_text(text: str) -> str:
    # Keep it simple and fast: normalize blank lines and strip.
    while "\n\n\n" in text:
        text = text.replace("\n\n\n", "\n\n")
    return text.strip()