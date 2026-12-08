"""Docling-powered PDF and image to Markdown parser."""

from pathlib import Path

SUPPORTED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg"}


def parse_document_to_markdown(file_path: Path) -> str:
    """Convert a PDF or image invoice into layout-preserving Markdown using Docling."""
    if not file_path.exists():
        raise FileNotFoundError(f"Document not found: {file_path}")

    if file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file extension '{file_path.suffix}'. "
            f"Supported: {sorted(SUPPORTED_EXTENSIONS)}"
        )

    from docling.document_converter import DocumentConverter

    converter = DocumentConverter()
    result = converter.convert(str(file_path))
    markdown = result.document.export_to_markdown().strip()

    if not markdown:
        raise ValueError("Docling returned empty Markdown output for the document.")

    return markdown
