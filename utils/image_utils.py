"""
Pure image-manipulation functions: canvas centering/scaling, thumbnails.

Per architecture Section 6.13: "Output is centered on a transparent canvas,
aspect ratio preserved, scaled consistently — ensuring all items align
properly inside Outfit Builder." This is what guarantees every clothing
item, regardless of its original photo dimensions, renders at a
predictable size/position later.

No Qt, no file I/O, no database access — operates purely on PIL.Image
objects in memory. This makes these functions trivially testable and
reusable from both the QThread worker and a plain script.
"""

from __future__ import annotations

from PIL import Image

# Fixed canvas size every processed image is centered onto. Not specified
# as an exact pixel value anywhere in the architecture (only "consistent
# scaling" is required) — chosen as a square canvas large enough for
# typical clothing photos without excessive upscaling of small source
# images. Flagged as a default, easy to change in one place if a specific
# size is later prescribed.
PROCESSED_CANVAS_SIZE = (800, 800)
THUMBNAIL_SIZE = (200, 200)


def center_on_transparent_canvas(
    image: Image.Image, canvas_size: tuple[int, int] = PROCESSED_CANVAS_SIZE
) -> Image.Image:
    """
    Scale `image` (preserving aspect ratio) to fit within `canvas_size`,
    then paste it centered onto a fully transparent RGBA canvas of exactly
    `canvas_size`. Guarantees every processed image has identical
    dimensions and centering, regardless of the source photo's shape.
    """
    if image.mode != "RGBA":
        image = image.convert("RGBA")

    canvas_width, canvas_height = canvas_size
    source_width, source_height = image.size

    if source_width == 0 or source_height == 0:
        raise ValueError("Cannot center an image with zero width or height")

    scale_factor = min(canvas_width / source_width, canvas_height / source_height)
    scaled_width = max(1, round(source_width * scale_factor))
    scaled_height = max(1, round(source_height * scale_factor))

    resized = image.resize((scaled_width, scaled_height), Image.LANCZOS)

    canvas = Image.new("RGBA", canvas_size, (0, 0, 0, 0))
    offset_x = (canvas_width - scaled_width) // 2
    offset_y = (canvas_height - scaled_height) // 2
    canvas.paste(resized, (offset_x, offset_y), resized)

    return canvas


def generate_thumbnail(
    image: Image.Image, thumbnail_size: tuple[int, int] = THUMBNAIL_SIZE
) -> Image.Image:
    """
    Generate a thumbnail from the already-centered/scaled processed image,
    per Section 6.13: "Thumbnail generated from the centered/scaled
    result." Preserves transparency (RGBA) and aspect ratio.
    """
    if image.mode != "RGBA":
        image = image.convert("RGBA")

    thumbnail = image.copy()
    thumbnail.thumbnail(thumbnail_size, Image.LANCZOS)
    return thumbnail
