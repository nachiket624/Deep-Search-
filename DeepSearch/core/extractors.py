"""Modular document text extractors mapped by file extension."""

import logging
import os
import xml.etree.ElementTree as ET
import zipfile
from typing import Callable, Dict

import chardet

logger = logging.getLogger(__name__)

EXTENSION_CATEGORY: Dict[str, str] = {
    ".txt": "text",
    ".rtf": "text",
    ".pdf": "document",
    ".doc": "document",
    ".docx": "document",
    ".odt": "document",
    ".xls": "spreadsheet",
    ".xlsx": "spreadsheet",
    ".ppt": "presentation",
    ".pptx": "presentation",
}


def extract_txt(filepath: str) -> str:
    """Extract text from a plain text file with encoding detection."""
    with open(filepath, "rb") as f:
        raw = f.read()
    if not raw:
        return ""
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        detected = chardet.detect(raw)
        encoding = detected.get("encoding") or "latin-1"
        return raw.decode(encoding, errors="ignore")


def extract_pdf(filepath: str) -> str:
    """Extract text from all pages of a PDF file using PyMuPDF."""
    import fitz  # PyMuPDF

    with fitz.open(filepath) as doc:
        return "\n".join(page.get_text() for page in doc)


def extract_docx(filepath: str) -> str:
    """Extract paragraphs and table cells from a .docx file."""
    from docx import Document

    doc = Document(filepath)
    parts = [p.text for p in doc.paragraphs if p.text]
    for table in doc.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    return "\n".join(parts)


def extract_xlsx(filepath: str) -> str:
    """Extract cell values across all sheets in an .xlsx workbook."""
    import openpyxl

    wb = openpyxl.load_workbook(filepath, read_only=True, data_only=True)
    parts = []
    try:
        for sheet in wb.worksheets:
            for row in sheet.iter_rows(values_only=True):
                vals = [str(v) for v in row if v is not None]
                if vals:
                    parts.append(" ".join(vals))
    finally:
        wb.close()
    return "\n".join(parts)


def extract_xls(filepath: str) -> str:
    """Extract cell values across all sheets in a legacy .xls workbook."""
    import xlrd

    wb = xlrd.open_workbook(filepath)
    parts = []
    for sheet in wb.sheets():
        for row_idx in range(sheet.nrows):
            vals = [str(v) for v in sheet.row_values(row_idx) if v != ""]
            if vals:
                parts.append(" ".join(vals))
    return "\n".join(parts)


def extract_pptx(filepath: str) -> str:
    """Extract text from shapes and tables across all slides in a .pptx deck."""
    from pptx import Presentation

    prs = Presentation(filepath)
    parts = []
    for slide in prs.slides:
        for shape in slide.shapes:
            if shape.has_text_frame:
                text = shape.text_frame.text.strip()
                if text:
                    parts.append(text)
            if shape.has_table:
                for row in shape.table.rows:
                    cells = [c.text.strip() for c in row.cells if c.text.strip()]
                    if cells:
                        parts.append(" | ".join(cells))
    return "\n".join(parts)


def extract_odt(filepath: str) -> str:
    """Extract text from an OpenDocument .odt archive via content.xml."""
    with zipfile.ZipFile(filepath, "r") as zf:
        if "content.xml" not in zf.namelist():
            return ""
        root = ET.fromstring(zf.read("content.xml"))
    return " ".join(text.strip() for text in root.itertext() if text.strip())


def extract_rtf(filepath: str) -> str:
    """Extract plain text from an .rtf document."""
    from striprtf.striprtf import rtf_to_text

    raw = extract_txt(filepath)
    return rtf_to_text(raw) if raw else ""


def extract_legacy_textract(filepath: str) -> str:
    """Extract text from legacy binary formats (.doc, .ppt) via textract."""
    import textract

    return textract.process(filepath).decode("utf-8", errors="ignore")


EXTRACTOR_REGISTRY: Dict[str, Callable[[str], str]] = {
    ".txt": extract_txt,
    ".pdf": extract_pdf,
    ".docx": extract_docx,
    ".doc": extract_legacy_textract,
    ".xlsx": extract_xlsx,
    ".xls": extract_xls,
    ".pptx": extract_pptx,
    ".ppt": extract_legacy_textract,
    ".odt": extract_odt,
    ".rtf": extract_rtf,
}

SUPPORTED_DOC_EXTENSIONS = set(EXTRACTOR_REGISTRY.keys())


def get_category(filepath: str) -> str:
    """Return the document category for a file path based on its extension."""
    ext = os.path.splitext(filepath)[1].lower()
    return EXTENSION_CATEGORY.get(ext, "other")


def extract_text(filepath: str) -> str:
    """Extract text from any supported document type, returning '' on failure."""
    ext = os.path.splitext(filepath)[1].lower()
    extractor = EXTRACTOR_REGISTRY.get(ext)
    if extractor is None:
        return ""
    try:
        return extractor(filepath) or ""
    except Exception as exc:
        logger.warning("Failed extracting text from %s: %s", filepath, exc)
        return ""
