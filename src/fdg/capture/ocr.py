"""Extract text from receipt and invoice images or PDFs with Google Cloud Vision.

The Vision key is never stored in the repo. Its path comes from GOOGLE_APPLICATION_CREDENTIALS,
set in the shell or in .env, and the key file itself lives outside the repo folder.
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from pydantic import BaseModel

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".tif", ".tiff"}
PDF_EXT = {".pdf"}
MAX_BYTES = 25 * 1024 * 1024
LANGUAGE_HINTS = ["ar", "en"]


class OcrError(Exception):
    """Raised when a file cannot be read. The message is safe to show to the user."""


class PageText(BaseModel):
    page: int
    text: str


class OcrResult(BaseModel):
    filename: str
    pages: list[PageText]

    @property
    def text(self) -> str:
        return "\n\n".join(p.text for p in self.pages)


class TextDetector(Protocol):
    """Anything that turns image bytes into text. Real Vision in the app, a fake in tests."""

    def __call__(self, image: bytes) -> str: ...


def vision_detector() -> TextDetector:
    """Build the real Google Vision detector. Needs GOOGLE_APPLICATION_CREDENTIALS."""
    from dotenv import load_dotenv
    from google.cloud import vision

    load_dotenv()
    client = vision.ImageAnnotatorClient()

    def detect(image: bytes) -> str:
        response = client.document_text_detection(
            image=vision.Image(content=image),
            image_context=vision.ImageContext(language_hints=LANGUAGE_HINTS),
        )
        if response.error.message:
            raise OcrError(f"Google Vision error: {response.error.message}")
        annotation = response.full_text_annotation
        return annotation.text if annotation and annotation.text else ""

    return detect


def pdf_to_images(content: bytes, zoom: float = 2.0) -> list[bytes]:
    """Render each PDF page to PNG bytes. zoom=2 roughly doubles the resolution for better OCR."""
    import pymupdf

    try:
        with pymupdf.open(stream=content, filetype="pdf") as doc:
            matrix = pymupdf.Matrix(zoom, zoom)
            return [page.get_pixmap(matrix=matrix).tobytes("png") for page in doc]
    except (pymupdf.FileDataError, RuntimeError) as e:
        raise OcrError("The PDF file is damaged or cannot be opened.") from e


def ocr_file(filename: str, content: bytes, detect: TextDetector) -> OcrResult:
    """OCR one uploaded file. Each PDF page is a separate Vision call (and a separate cost)."""
    if len(content) > MAX_BYTES:
        raise OcrError("The file is larger than 25 MB.")
    ext = Path(filename).suffix.lower()
    if ext in PDF_EXT:
        images = pdf_to_images(content)
    elif ext in IMAGE_EXT:
        images = [content]
    else:
        raise OcrError(f"Unsupported file type: {ext or 'no extension'}")
    pages = [PageText(page=i, text=detect(img)) for i, img in enumerate(images, start=1)]
    return OcrResult(filename=filename, pages=pages)
