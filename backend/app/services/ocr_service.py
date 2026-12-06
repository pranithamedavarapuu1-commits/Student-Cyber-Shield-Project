import io
import os
import shutil
from pathlib import Path
from typing import List, Tuple

import fitz  # PyMuPDF
import numpy as np
import pytesseract
from PIL import Image
from pypdf import PdfReader

from app.core.config import get_settings
from app.services.qr_scanner import decode_qr_from_bytes

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".pdf"}

_rapid_ocr_instance = None


def _get_rapid_ocr():
    global _rapid_ocr_instance
    if _rapid_ocr_instance is None:
        from rapidocr_onnxruntime import RapidOCR

        _rapid_ocr_instance = RapidOCR()
    return _rapid_ocr_instance


def _find_tesseract_binary() -> str | None:
    settings = get_settings()
    if settings.TESSERACT_CMD and Path(settings.TESSERACT_CMD).exists():
        return settings.TESSERACT_CMD
    which = shutil.which("tesseract")
    if which:
        return which
    for candidate in (
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    ):
        if Path(candidate).exists():
            return candidate
    return None


def validate_upload_file(filename: str, content: bytes) -> Tuple[str, str]:
    """Validate file extension, size, and magic bytes. Returns (safe_name, ext)."""
    settings = get_settings()
    if not filename:
        raise ValueError("Missing filename.")

    safe_name = os.path.basename(filename)
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError("Unsupported file type. Allowed formats: JPG, JPEG, PNG, PDF.")

    if not content:
        raise ValueError("Uploaded file is empty.")

    if len(content) > settings.max_upload_bytes:
        raise ValueError(f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB.")

    # Verify magic headers to reject spoofed executables/scripts
    if ext in {".jpg", ".jpeg"}:
        if not content.startswith(b"\xff\xd8\xff"):
            raise ValueError("Invalid JPEG file signature.")
    elif ext == ".png":
        if not content.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError("Invalid PNG file signature.")
    elif ext == ".pdf":
        if not content.lstrip().startswith(b"%PDF-"):
            raise ValueError("Invalid PDF file signature.")

    return safe_name, ext


def _ocr_pil_image(image: Image.Image) -> Tuple[str, str]:
    """Run Tesseract OCR if available, otherwise RapidOCR fallback."""
    rgb = image.convert("RGB")
    tesseract_cmd = _find_tesseract_binary()
    if tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
        text = pytesseract.image_to_string(rgb)
        return text.strip(), "Tesseract OCR"

    # Fallback using RapidOCR so OCR works even on systems without tesseract.exe
    ocr = _get_rapid_ocr()
    arr = np.array(rgb)
    result, _ = ocr(arr)
    if not result:
        return "", "RapidOCR (Tesseract binary not installed)"
    lines = [item[1] for item in result if len(item) >= 2 and item[1]]
    return "\n".join(lines).strip(), "RapidOCR (Tesseract binary not installed)"


def extract_text_and_qr_from_upload(filename: str, content: bytes) -> Tuple[str, str, List[str], str]:
    """Validate uploaded JPG/PNG/PDF, extract text (OCR/PDF) and any QR payloads.

    Returns: (file_type, ocr_engine, qr_payloads, extracted_text)
    """
    _, ext = validate_upload_file(filename, content)

    if ext == ".pdf":
        try:
            reader = PdfReader(io.BytesIO(content))
        except Exception as exc:
            raise ValueError("Invalid or corrupted PDF file.") from exc
        # Reject PDFs containing suspicious JavaScript actions
        root_str = str(reader.trailer.get("/Root", ""))
        if "/JavaScript" in root_str or "/JS" in root_str:
            raise ValueError("Rejected PDF containing embedded JavaScript actions.")

        page_texts: List[str] = []
        for page in reader.pages[:10]:
            txt = page.extract_text() or ""
            if txt.strip():
                page_texts.append(txt.strip())

        if page_texts:
            return "pdf", "PyPDF Embedded Text Extractor", [], "\n\n".join(page_texts)

        # Scanned image-only PDF: render pages via PyMuPDF and run OCR
        doc = fitz.open(stream=content, filetype="pdf")
        ocr_texts: List[str] = []
        qr_payloads: List[str] = []
        engine_used = "Tesseract OCR"
        for page in doc[:5]:
            pix = page.get_pixmap(dpi=180)
            img_bytes = pix.tobytes("png")
            img = Image.open(io.BytesIO(img_bytes))
            txt, engine_used = _ocr_pil_image(img)
            if txt:
                ocr_texts.append(txt)
            for payload in decode_qr_from_bytes(img_bytes):
                if payload not in qr_payloads:
                    qr_payloads.append(payload)
        return "pdf", f"{engine_used} (PDF Rasterized)", qr_payloads, "\n\n".join(ocr_texts)

    # Image file (.jpg, .jpeg, .png)
    try:
        img = Image.open(io.BytesIO(content))
        img.verify()
        img = Image.open(io.BytesIO(content))
    except Exception as exc:
        raise ValueError("Corrupted or unreadable image file.") from exc

    extracted_text, engine_used = _ocr_pil_image(img)
    qr_payloads = []
    try:
        qr_payloads = decode_qr_from_bytes(content)
    except Exception:
        qr_payloads = []

    return ext.lstrip("."), engine_used, qr_payloads, extracted_text
