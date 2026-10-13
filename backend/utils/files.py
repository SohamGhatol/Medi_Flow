import os
import uuid
from werkzeug.utils import secure_filename
from errors import ValidationError

ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".pdf"}
MAX_FILES_PER_ORDER = 5


def _sniff(stream) -> str | None:
    head = stream.read(8)
    stream.seek(0)
    if head.startswith(b"%PDF"):
        return "pdf"
    if head.startswith(b"\x89PNG\r\n\x1a\n") or head.startswith(b"\x89PNG"):
        return "png"
    if head.startswith(b"\xff\xd8\xff") or head.startswith(b"\xff\xd8"):
        return "jpeg"
    return None


def save_upload(file_storage, dest_dir: str) -> str:
    original = secure_filename(file_storage.filename or "")
    ext = os.path.splitext(original)[1].lower()
    if ext not in ALLOWED_EXT:
        raise ValidationError("Unsupported file type", details={"allowed": sorted(ALLOWED_EXT)})

    kind = _sniff(file_storage.stream)
    if kind not in {"pdf", "jpeg", "png"}:
        raise ValidationError("File content does not match its extension or header")

    os.makedirs(dest_dir, exist_ok=True)
    name = f"{uuid.uuid4().hex}{ext}"  # never trust or reuse the client filename
    target_full_path = os.path.join(dest_dir, name)
    file_storage.save(target_full_path)
    return name
