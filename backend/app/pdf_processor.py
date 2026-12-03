
import pymupdf as fitz
import re
from pathlib import Path


def clean_cell(value):
    """Normalize whitespace inside a table cell."""

    if value is None:
        return ""

    return re.sub(r"\s+", " ", str(value)).strip()


def extract_table_rows(page):
    """Convert reliable table rows into labeled text."""

    structured_rows = []

    try:
        tables = page.find_tables(strategy="text")

        for table_number, table in enumerate(
            tables.tables,
            start=1
        ):

            # Use Markdown to preserve decimal values
            markdown = table.to_markdown()

            rows = []

            for line in markdown.splitlines():

                line = line.strip()

                if not line.startswith("|"):
                    continue

                cells = [
                    cell.strip()
                    for cell in line.strip("|").split("|")
                ]

                # Skip Markdown separator rows
                if all(
                    re.fullmatch(r"[:\-\s]+", cell)
                    for cell in cells
                ):
                    continue

                rows.append(cells)

            if len(rows) < 2:
                continue

            # Normalize column headers
            headers = [
                clean_cell(
                    cell.replace("<br>", " ")
                )
                for cell in rows[0]
            ]

            if len(headers) < 2:
                continue

            # Reject missing or duplicate column headers
            named_headers = [
                header.lower()
                for header in headers[1:]
                if header
            ]

            if len(named_headers) != len(headers) - 1:
                continue

            if len(set(named_headers)) != len(named_headers):
                continue

            # Process individual table rows
            for row in rows[1:]:

                if len(row) != len(headers):
                    continue

                row_label = clean_cell(row[0])

                if not row_label:
                    continue

                # Skip ambiguous merged or multiline rows
                if any("<br>" in cell for cell in row):
                    continue

                fields = []

                for header, cell in zip(
                    headers[1:],
                    row[1:]
                ):

                    # Remove Markdown bold formatting
                    value = clean_cell(
                        cell.replace("**", "")
                    )

                    if not value:
                        continue

                    fields.append(
                        f"{header} = {value}"
                    )

                if not fields:
                    continue

                # Convert row into self-contained text
                structured_text = (
                    f"Extracted table {table_number}. "
                    f"Row: {row_label}. "
                    + "; ".join(fields)
                    + "."
                )

                structured_rows.append(
                    structured_text
                )

    except Exception as e:

        print(
            f"Table extraction warning: {e}"
        )

    return structured_rows


def extract_text_from_pdf(pdf_path: str):

    pdf_path = Path(pdf_path)

    # Validate file existence
    if not pdf_path.exists():
        raise FileNotFoundError(
            f"PDF not found: {pdf_path}"
        )

    # Validate file extension
    if pdf_path.suffix.lower() != ".pdf":
        raise ValueError(
            "Only PDF files are supported"
        )

    pages = []

    # Safely open and close PDF
    with fitz.open(pdf_path) as document:

        if len(document) == 0:
            raise ValueError(
                "The PDF contains no pages."
            )

        for page_number, page in enumerate(
            document,
            start=1
        ):

            # Normal text extraction
            text = page.get_text("text").strip()

            if not text:
                continue

            # Structured table extraction
            table_rows = extract_table_rows(page)

            if table_rows:

                print(
                    f"Page {page_number}: "
                    f"{len(table_rows)} structured "
                    "table rows extracted."
                )

            pages.append({
                "page_number": page_number,
                "text": text,
                "table_rows": table_rows
            })

    # Detect PDFs with no extractable text
    if not pages:
        raise ValueError(
            "No extractable text found. "
            "The PDF may contain scanned images "
            "and require OCR."
        )

    return pages
