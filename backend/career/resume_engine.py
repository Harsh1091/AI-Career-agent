"""Resume Intelligence pipeline (section 8):
upload -> text extraction -> normalization -> AI structured extraction -> validation -> profile
"""
import io
import logging

logger = logging.getLogger("career.resume")


def extract_text(data: bytes, filename: str, content_type: str) -> str:
    name = (filename or "").lower()
    if name.endswith(".pdf") or content_type == "application/pdf":
        return _pdf_text(data)
    if name.endswith(".docx") or "word" in (content_type or ""):
        return _docx_text(data)
    try:
        return data.decode("utf-8", errors="ignore")
    except Exception:
        return ""


def _pdf_text(data: bytes) -> str:
    try:
        import pdfplumber
        out = []
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            for page in pdf.pages:
                out.append(page.extract_text() or "")
        return normalize("\n".join(out))
    except Exception as e:
        logger.warning(f"pdf extract failed: {e}")
        return ""


def _docx_text(data: bytes) -> str:
    try:
        import docx
        doc = docx.Document(io.BytesIO(data))
        return normalize("\n".join(p.text for p in doc.paragraphs))
    except Exception as e:
        logger.warning(f"docx extract failed: {e}")
        return ""


def normalize(text: str) -> str:
    lines = [ln.rstrip() for ln in (text or "").splitlines()]
    # collapse excessive blank lines
    out, blank = [], 0
    for ln in lines:
        if ln.strip() == "":
            blank += 1
            if blank <= 1:
                out.append("")
        else:
            blank = 0
            out.append(ln)
    return "\n".join(out).strip()


ALLOWED_EXT = {".pdf", ".docx"}
ALLOWED_MIME = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/octet-stream",
}


def validate_file(filename: str, content_type: str, size: int, max_bytes: int) -> str | None:
    name = (filename or "").lower()
    ext = name[name.rfind("."):] if "." in name else ""
    if ext not in ALLOWED_EXT:
        return "Only PDF and DOCX files are supported."
    if size > max_bytes:
        return "File exceeds the 10 MB limit."
    if content_type and content_type not in ALLOWED_MIME:
        # be lenient but log
        logger.info(f"Unexpected content-type {content_type} for {filename}")
    return None
