import hashlib
import os
import uuid
from pathlib import Path
from typing import Optional, Tuple

import cv2
import imagehash
import numpy as np
from PIL import Image, ImageOps
from werkzeug.utils import secure_filename

from config import Config


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in Config.ALLOWED_EXTENSIONS


def get_file_extension(filename: str) -> str:
    return filename.rsplit(".", 1)[1].lower() if "." in filename else ""


def compute_sha256(file_path: Path) -> str:
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def compute_phash(file_path: Path) -> Optional[str]:
    ext = get_file_extension(file_path.name)
    try:
        if ext == "pdf":
            import fitz
            doc = fitz.open(str(file_path))
            if len(doc) == 0:
                return None
            page = doc[0]
            pix = page.get_pixmap(dpi=150)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            doc.close()
            return str(imagehash.phash(img))
        else:
            with Image.open(file_path) as img:
                return str(imagehash.phash(img.convert("RGB")))
    except Exception:
        return None


def save_uploaded_file(file_storage) -> Tuple[str, str, Path, str, int, str, Optional[str]]:
    """Save uploaded file safely, validate non-empty, compute hashes."""
    Config.UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
    orig_name = secure_filename(file_storage.filename or "receipt")
    if not orig_name or not allowed_file(orig_name):
        raise ValueError("Unsupported file format. Allowed: JPG, JPEG, PNG, PDF.")

    ext = get_file_extension(orig_name)
    unique_name = f"{uuid.uuid4().hex}_{orig_name}"
    dest_path = Config.UPLOAD_FOLDER / unique_name
    file_storage.save(str(dest_path))

    file_size = dest_path.stat().st_size
    if file_size == 0:
        dest_path.unlink(missing_ok=True)
        raise ValueError("Uploaded file is empty (0 bytes).")

    # Basic integrity check
    if ext in {"jpg", "jpeg", "png"}:
        try:
            with Image.open(dest_path) as img:
                img.verify()
        except Exception as exc:
            raise ValueError(f"Corrupt or unreadable image file: {exc}") from exc
    elif ext == "pdf":
        try:
            import fitz
            doc = fitz.open(str(dest_path))
            if len(doc) == 0:
                doc.close()
                raise ValueError("Uploaded PDF has 0 pages (blank PDF).")
            doc.close()
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError(f"Corrupt or unreadable PDF file: {exc}") from exc

    sha256 = compute_sha256(dest_path)
    phash = compute_phash(dest_path)
    return unique_name, orig_name, dest_path, ext, file_size, sha256, phash


def preprocess_image_for_ocr(image_path: Path) -> np.ndarray:
    """Apply EXIF orientation fix, resize, CLAHE contrast enhancement, and denoising."""
    with Image.open(image_path) as pil_img:
        pil_img = ImageOps.exif_transpose(pil_img)
        rgb = np.array(pil_img.convert("RGB"))

    h, w = rgb.shape[:2]
    if max(h, w) < 1000:
        scale = 1200.0 / max(h, w)
        rgb = cv2.resize(rgb, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    elif max(h, w) > 2600:
        scale = 2400.0 / max(h, w)
        rgb = cv2.resize(rgb, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)

    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)
    denoised = cv2.fastNlMeansDenoising(enhanced, h=10, templateWindowSize=7, searchWindowSize=21)
    return denoised
