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
        print("Starting OCR...")
        images = convert_from_path(file_path)
        ocr_text = []

        for image in images:
            page_text = pytesseract.image_to_string(image, lang="eng")
            if page_text.strip():
                ocr_text.append(page_text)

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


