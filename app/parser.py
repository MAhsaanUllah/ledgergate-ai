"""Docling-powered PDF and image to Markdown parser."""

from functools import lru_cache
from pathlib import Path

SUPPORTED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg"}


@lru_cache(maxsize=1)
def _get_ocr_converter():
    from docling.document_converter import DocumentConverter

    return DocumentConverter()


def _parse_digital_pdf_docling(file_path: Path) -> str:
    """Fast native Docling C++ textline extraction for digital PDFs (avoids 2GB PyTorch load)."""
    from docling_parse.pdf_parser import DoclingPdfParser

    parser = DoclingPdfParser()
    doc = parser.load(str(file_path))
    lines: list[str] = []
    for _, page in doc.iterate_pages():
        for cell in page.textline_cells:
            text = cell.text.strip()
            if text:
                lines.append(text)
    return "\n".join(lines).strip()


def parse_document_to_markdown(file_path: Path) -> str:
    """Convert a PDF or image invoice into layout-preserving Markdown using Docling."""
    if not file_path.exists():
        raise FileNotFoundError(f"Document not found: {file_path}")

    suffix = file_path.suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file extension '{file_path.suffix}'. "
            f"Supported: {sorted(SUPPORTED_EXTENSIONS)}"
        )

    if suffix == ".pdf":
        markdown = _parse_digital_pdf_docling(file_path)
        if markdown:
            return markdown

    markdown = _get_ocr_converter().convert(str(file_path)).document.export_to_markdown().strip()
    if not markdown:
        raise ValueError("Docling returned empty Markdown output for the document.")

    return markdown
