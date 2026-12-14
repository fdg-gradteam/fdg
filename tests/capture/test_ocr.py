"""OCR tests. They use a fake detector, so they need no key, no network and cost nothing."""

import pymupdf
import pytest

from fdg.capture.ocr import MAX_BYTES, OcrError, ocr_file


class FakeDetector:
    """Returns a fixed text per call and counts calls (one call = one paid Vision request)."""

    def __init__(self):
        self.calls = 0

    def __call__(self, image: bytes) -> str:
        self.calls += 1
        return f"page text {self.calls}"


def make_pdf(pages: int) -> bytes:
    doc = pymupdf.open()
    for i in range(pages):
        doc.new_page().insert_text((72, 72), f"Invoice page {i + 1}")
    data = doc.tobytes()
    doc.close()
    return data


def test_image_is_one_page():
    detect = FakeDetector()
    result = ocr_file("receipt.JPG", b"fake-image-bytes", detect)
    assert detect.calls == 1
    assert [p.page for p in result.pages] == [1]
    assert result.text == "page text 1"


def test_pdf_sends_one_request_per_page():
    detect = FakeDetector()
    result = ocr_file("invoice.pdf", make_pdf(3), detect)
    assert detect.calls == 3
    assert [p.page for p in result.pages] == [1, 2, 3]
    assert result.text == "page text 1\n\npage text 2\n\npage text 3"


def test_unsupported_type_is_refused_before_any_request():
    detect = FakeDetector()
    with pytest.raises(OcrError, match="Unsupported"):
        ocr_file("notes.docx", b"x", detect)
    assert detect.calls == 0


def test_too_large_is_refused_before_any_request():
    detect = FakeDetector()
    with pytest.raises(OcrError, match="25 MB"):
        ocr_file("big.png", b"x" * (MAX_BYTES + 1), detect)
    assert detect.calls == 0


def test_broken_pdf_gives_a_clear_error():
    with pytest.raises(OcrError, match="PDF"):
        ocr_file("broken.pdf", b"not a pdf", FakeDetector())
