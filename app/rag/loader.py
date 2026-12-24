
from pathlib import Path
from pypdf import PdfReader

PDF_FOLDER = Path("data/pdfs")


def load_school_pdfs():
    documents = []

    PDF_FOLDER.mkdir(parents=True, exist_ok=True)

    pdf_files = list(PDF_FOLDER.glob("*.pdf"))

    if not pdf_files:
        print("No PDF files found in data/pdfs")
        return documents

    for pdf_path in pdf_files:
        try:
            reader = PdfReader(str(pdf_path))

            for page_number, page in enumerate(reader.pages, start=1):
                text = page.extract_text() or ""

                if text.strip():
                    documents.append({
                        "source": pdf_path.name,
                        "page": page_number,
                        "content": text.strip()
                    })

            print(f"Loaded: {pdf_path.name}")

        except Exception as error:
            print(f"Error reading {pdf_path.name}: {error}")

    print(f"\nTotal pages loaded: {len(documents)}")

    return documents
