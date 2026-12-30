"""Never trust an upload. We check the REAL file content (not the filename or Content-Type header),
re-encode it (which drops hidden EXIF data such as GPS location) and shrink it."""
import io

from fastapi import HTTPException
from PIL import Image, UnidentifiedImageError

from ..core.config import get_settings

# first bytes ("magic numbers") of the formats we accept
_MAGIC = {b"\xff\xd8\xff": "jpeg", b"\x89PNG\r\n\x1a\n": "png", b"RIFF": "webp"}
MAX_SIDE = 1600          # Gemini does not need more; smaller upload = faster + cheaper


def clean_image(data: bytes) -> bytes:
    if len(data) > get_settings().max_upload_mb * 1024 * 1024:
        raise HTTPException(413, "file_too_large")
    if not any(data.startswith(m) for m in _MAGIC):
        raise HTTPException(415, "unsupported_file_type")
    try:
        Image.MAX_IMAGE_PIXELS = 60_000_000          # blocks "decompression bomb" images
        img = Image.open(io.BytesIO(data))
        img.verify()                                  # structural check
        img = Image.open(io.BytesIO(data)).convert("RGB")   # verify() consumes the file: reopen
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise HTTPException(415, "corrupt_image")
    img.thumbnail((MAX_SIDE, MAX_SIDE))
    out = io.BytesIO()
    img.save(out, "JPEG", quality=85)                 # new file: no EXIF, no embedded payloads
    return out.getvalue()
