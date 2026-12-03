from pathlib import Path
from pypdf import PdfReader
from docx import Document
from pdf2image import convert_from_path
import pytesseract


def extract_pdf(file_path: str) -> str:
    reader = PdfReader(file_path)
    text = []

    for page in reader.pages:
        page_text = page.extract_text()
        if page_text and page_text.strip():
            text.append(page_text)

    extracted_text = "\n".join(text).strip()

    if not extracted_text:
        print("Starting optimized OCR...")

        ocr_text = []
        total_pages = len(reader.pages)

        for page_number in range(1, total_pages + 1):
            print(f"Processing OCR page {page_number}/{total_pages}")

            images = convert_from_path(
                file_path,
                first_page=page_number,
                last_page=page_number,
                dpi=150,
                grayscale=True,
                fmt="png",
                thread_count=1
            )

            if not images:
                continue

            try:
                page_text = pytesseract.image_to_string(
                    images[0],
                    lang="eng",
                    config="--oem 3 --psm 3"
                )

                if page_text.strip():
                    ocr_text.append(page_text)

            finally:
                images[0].close()

        extracted_text = "\n".join(ocr_text).strip()

    return extracted_text


def extract_docx(file_path: str) -> str:
    document = Document(file_path)

    paragraphs = [
        paragraph.text
        for paragraph in document.paragraphs
        if paragraph.text.strip()
    ]

    return "\n".join(paragraphs)


def extract_resume(file_path: str) -> str:
    extension = Path(file_path).suffix.lower()

    if extension == ".pdf":
        return extract_pdf(file_path)
    elif extension == ".docx":
        return extract_docx(file_path)
    else:
        raise ValueError("Unsupported file format. Use PDF or DOCX.")
