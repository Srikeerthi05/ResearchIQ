from backend.app.pdf_processor import extract_text_from_pdf

pages = extract_text_from_pdf(
    "data/uploads/717f39e24a74403c804d47d69af28a37.pdf"
)

for page in pages:

    if page["page_number"] == 9:

        print("\nSTRUCTURED TABLE ROWS:\n")

        for row in page["table_rows"]:
            print(row)
            print()