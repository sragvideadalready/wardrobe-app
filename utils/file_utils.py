"""
File path construction and saving helpers for the image pipeline.

Writes into the fixed image directories already established in
config/settings.py (Milestone 1): IMAGES_ORIGINAL_DIR, IMAGES_PROCESSED_DIR,
IMAGES_THUMBNAILS_DIR. Per architecture Section 6.13: the original image
is stored permanently and never overwritten.

No Qt, no database access — pure filesystem + PIL operations. Returns
absolute path strings, which is what gets stored in clothing_items'
original_image_path / processed_image_path / thumbnail_path columns
(by a future caller — Milestone 9 wires this to the repository, not here).
"""

from __future__ import annotations

import shutil
import uuid
from pathlib import Path

from PIL import Image

from config.settings import (
    IMAGES_ORIGINAL_DIR,
    IMAGES_PROCESSED_DIR,
    IMAGES_THUMBNAILS_DIR,
)


def _unique_filename(extension: str) -> str:
    """
    Generate a unique filename so concurrently-imported items never
    collide, regardless of their original filename.
    """
    return f"{uuid.uuid4().hex}{extension}"


def save_original(source_path: str | Path) -> Path:
    """
    Copy the user-selected source image into IMAGES_ORIGINAL_DIR under a
    unique filename, preserving its original file extension. The source
    file itself is never modified; this is a copy, not a move — per
    "never overwrite the original image," the saved copy here becomes the
    permanent original and is itself never overwritten by any later step.
    """
    source_path = Path(source_path)
    if not source_path.exists():
        raise FileNotFoundError(f"Source image not found: {source_path}")

    IMAGES_ORIGINAL_DIR.mkdir(parents=True, exist_ok=True)
    destination = IMAGES_ORIGINAL_DIR / _unique_filename(source_path.suffix or ".png")
    shutil.copy2(source_path, destination)
    return destination


def save_processed(image: Image.Image) -> Path:
    """
    Save a processed (background-removed, centered) image as a PNG into
    IMAGES_PROCESSED_DIR, always with a unique filename. Always saved as
    PNG regardless of source format, since transparency must be preserved.
    """
    IMAGES_PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    destination = IMAGES_PROCESSED_DIR / _unique_filename(".png")
    image.save(destination, format="PNG")
    return destination


def save_thumbnail(image: Image.Image) -> Path:
    """Save a thumbnail image as a PNG into IMAGES_THUMBNAILS_DIR."""
    IMAGES_THUMBNAILS_DIR.mkdir(parents=True, exist_ok=True)
    destination = IMAGES_THUMBNAILS_DIR / _unique_filename(".png")
    image.save(destination, format="PNG")
    return destination
