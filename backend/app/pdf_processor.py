import pymupdf as fitz
import re
from pathlib import Path


def clean_cell(value):
    """Normalize whitespace inside a table cell."""
    if value is None:
        return ""
    return re.sub(r"\s+", " ", str(value)).strip()


def header_key(header):
    return re.sub(r"[\s_{}]", "", header.lower())


def enrich_field(header, value, headers):
    """Keep the original field and add conservative retrieval aliases."""
    original = f"{header} = {value}"
    key = header_key(header)
    keys = {header_key(h) for h in headers}
    aliases = []

    # Recognize an architecture-table schema, not a particular paper or value.
    architecture = {"dmodel", "dff", "h"}.issubset(keys)
    if architecture:
        alias = {
            "dmodel": "model dimension",
            "dff": "feed-forward network dimension",
            "h": "number of attention heads",
            "pdrop": "dropout rate",
        }.get(key)
        if alias:
            aliases.append(f"{alias} = {value}")

    if key == "trainsteps":
        aliases.append(f"training steps = {value}")

    # Accept common PDF renderings of an explicitly scaled parameter header.
    if re.fullmatch(r"(?:params|parameters)[×x]10(?:\^?6|⁶)", key):
        if re.fullmatch(r"\d+(?:\.\d+)?", value):
            aliases.append(f"number of parameters = {value} million")
    elif key in {"params", "parameters"}:
        aliases.append(f"number of parameters = {value}")

    return original + (" (" + "; ".join(aliases) + ")" if aliases else "")


def extract_table_rows(page):
    """Convert reliable table rows into labeled text."""
    structured_rows = []
    try:
        tables = page.find_tables(strategy="text")
        for table_number, table in enumerate(tables.tables, start=1):
            markdown = table.to_markdown()
            rows = []
            for line in markdown.splitlines():
                line = line.strip()
                if not line.startswith("|"):
                    continue
                cells = [cell.strip() for cell in line.strip("|").split("|")]
                if all(re.fullmatch(r"[:\-\s]+", cell) for cell in cells):
                    continue
                rows.append(cells)
            if len(rows) < 2:
                continue
            headers = [clean_cell(cell.replace("<br>", " ")) for cell in rows[0]]
            if len(headers) < 2:
                continue
            named_headers = [header.lower() for header in headers[1:] if header]
            if len(named_headers) != len(headers) - 1:
                continue
            if len(set(named_headers)) != len(named_headers):
                continue
            for row in rows[1:]:
                if len(row) != len(headers):
                    continue
                row_label = clean_cell(row[0])
                if not row_label or any("<br>" in cell for cell in row):
                    continue
                fields = []
                for header, cell in zip(headers[1:], row[1:]):
                    value = clean_cell(cell.replace("**", ""))
                    if value:
                        fields.append(enrich_field(header, value, headers))
                if not fields:
                    continue
                architecture = {"dmodel", "dff", "h"}.issubset({header_key(h) for h in headers})
                # Add a descriptive row label only for recognized model variants.
                label = f"Row: {row_label}. "
                if architecture and row_label.lower() in {"base", "big", "small", "large"}:
                    label += f"Model variant: {row_label}. "
                    if re.search(r"\btransformer\b", page.get_text("text"), re.I):
                        label += f"Transformer ({row_label}). "
                structured_rows.append(f"Extracted table {table_number}. " + label + "; ".join(fields) + ".")
    except Exception as e:
        print(f"Table extraction warning: {e}")
    return structured_rows


def extract_text_from_pdf(pdf_path: str):
    pdf_path = Path(pdf_path)
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")
    if pdf_path.suffix.lower() != ".pdf":
        raise ValueError("Only PDF files are supported")
    pages = []
    with fitz.open(pdf_path) as document:
        if len(document) == 0:
            raise ValueError("The PDF contains no pages.")
        for page_number, page in enumerate(document, start=1):
            text = page.get_text("text").strip()
            if not text:
                continue
            table_rows = extract_table_rows(page)
            if table_rows:
                print(f"Page {page_number}: {len(table_rows)} structured table rows extracted.")
            pages.append({"page_number": page_number, "text": text, "table_rows": table_rows})
    if not pages:
        raise ValueError("No extractable text found. The PDF may contain scanned images and require OCR.")
    return pages
