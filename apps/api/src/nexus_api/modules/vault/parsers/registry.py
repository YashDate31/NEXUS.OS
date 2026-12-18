"""Open/Closed Document Parser Registry supporting PDF, TXT, MD, and DOCX."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Any

from docx import Document as DocxDocument
from pypdf import PdfReader

from nexus_api.core.exceptions import NexusError


@dataclass(frozen=True)
class ParsedDocument:
    """Normalized output from a Data Vault document parser."""

    text: str
    metadata: dict[str, Any]


class DocumentParser(ABC):
    """Base contract for pluggable Data Vault document parsers."""

    supported_extensions: set[str]

    @abstractmethod
    def parse(self, *, data: bytes, filename: str) -> ParsedDocument:
        """Extract clean UTF-8 text and structured metadata."""
        raise NotImplementedError


class PlainTextParser(DocumentParser):
    """Extracts text and line/word metadata from .txt and .md files."""

    supported_extensions = {".txt", ".md", ".markdown"}

    def parse(self, *, data: bytes, filename: str) -> ParsedDocument:
        text = data.decode("utf-8", errors="replace").strip()
        words = len(text.split())
        lines = len(text.splitlines())
        headings = [
            line.lstrip("# ").strip() for line in text.splitlines() if line.strip().startswith("#")
        ][:15]
        return ParsedDocument(
            text=text,
            metadata={"word_count": words, "line_count": lines, "headings": headings},
        )


class PdfParser(DocumentParser):
    """Extracts text and page metadata from PDF documents using pypdf."""

    supported_extensions = {".pdf"}

    def parse(self, *, data: bytes, filename: str) -> ParsedDocument:
        try:
            reader = PdfReader(BytesIO(data))
        except Exception as exc:
            raise NexusError(
                message=f"Could not parse PDF '{filename}'.",
                code="VAULT_PARSE_ERROR",
                status_code=400,
            ) from exc
        pages_text: list[str] = []
        for page in reader.pages:
            extracted = page.extract_text() or ""
            if extracted.strip():
                pages_text.append(extracted.strip())
        full_text = "\n\n".join(pages_text)
        return ParsedDocument(
            text=full_text,
            metadata={
                "page_count": len(reader.pages),
                "word_count": len(full_text.split()),
            },
        )


class DocxParser(DocumentParser):
    """Extracts paragraphs and word counts from DOCX documents."""

    supported_extensions = {".docx"}

    def parse(self, *, data: bytes, filename: str) -> ParsedDocument:
        try:
            doc = DocxDocument(BytesIO(data))
        except Exception as exc:
            raise NexusError(
                message=f"Could not parse DOCX '{filename}'.",
                code="VAULT_PARSE_ERROR",
                status_code=400,
            ) from exc
        paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        full_text = "\n\n".join(paragraphs)
        return ParsedDocument(
            text=full_text,
            metadata={
                "paragraph_count": len(paragraphs),
                "word_count": len(full_text.split()),
            },
        )


class ParserRegistry:
    """Maps file extensions to registered DocumentParser adapters."""

    def __init__(self) -> None:
        self._parsers: dict[str, DocumentParser] = {}
        self.register(PlainTextParser())
        self.register(PdfParser())
        self.register(DocxParser())

    def register(self, parser: DocumentParser) -> None:
        for ext in parser.supported_extensions:
            self._parsers[ext.lower()] = parser

    def parse(self, *, data: bytes, filename: str) -> ParsedDocument:
        ext = Path(filename).suffix.lower()
        parser = self._parsers.get(ext)
        if parser is None:
            raise NexusError(
                message=f"Unsupported file type '{ext}'. Allowed: PDF, TXT, MD, DOCX.",
                code="UNSUPPORTED_FILE_TYPE",
                status_code=400,
            )
        return parser.parse(data=data, filename=filename)


parser_registry = ParserRegistry()
