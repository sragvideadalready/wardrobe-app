"""
outfit_composer.py -- pure PIL image composition for the Outfit Builder.

Per architecture Section 6.2 and Milestone 15 requirements:
- Fixed layout: Top (upper-centre), Handbag (upper-right, beside Top),
  Bottom (middle-centre), Shoes (lower-centre, single image centred).
- All clothing images use processed_image_path (transparent RGBA PNGs).
- Three export backgrounds: Transparent, White, Soft Pink (#FFC4C4).
- NEVER uses original images or placeholder images.

No Qt, no database. Returns PIL.Image objects only.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image

# Canvas size
CANVAS_W = 900
CANVAS_H = 1100

# Region: (centre_x, centre_y, max_width, max_height)
_REGIONS = {
    "top":     (320,  210, 380, 380),
    "handbag": (690,  210, 200, 200),
    "bottom":  (450,  580, 400, 380),
    "shoes":   (450,  900, 340, 260),
}

BACKGROUND_TRANSPARENT = "transparent"
BACKGROUND_WHITE = "white"
BACKGROUND_SOFT_PINK = "soft_pink"
VALID_BACKGROUNDS = (BACKGROUND_TRANSPARENT, BACKGROUND_WHITE, BACKGROUND_SOFT_PINK)

_BG_COLOURS = {
    BACKGROUND_TRANSPARENT: None,
    BACKGROUND_WHITE: (255, 255, 255, 255),
    BACKGROUND_SOFT_PINK: (255, 196, 196, 255),
}


def _load_processed_image(item) -> "Image.Image | None":
    if item is None:
        return None
    path = item.processed_image_path
    if not path or not Path(path).exists():
        return None
    try:
        return Image.open(path).convert("RGBA")
    except Exception:
        return None


def _place_image(canvas, source, cx, cy, max_w, max_h) -> None:
    scale = min(max_w / source.width, max_h / source.height, 1.0)
    new_w = max(1, round(source.width * scale))
    new_h = max(1, round(source.height * scale))
    scaled = source.resize((new_w, new_h), Image.LANCZOS)
    paste_x = cx - new_w // 2
    paste_y = cy - new_h // 2
    canvas.paste(scaled, (paste_x, paste_y), scaled)


def compose_outfit(
    top_item=None,
    bottom_item=None,
    shoes_item=None,
    handbag_item=None,
    background: str = BACKGROUND_TRANSPARENT,
) -> "Image.Image":
    """
    Compose a fixed-layout outfit preview image (CANVAS_W x CANVAS_H RGBA).
    Slots with no processed image are left blank; layout is always fixed.
    """
    if background not in VALID_BACKGROUNDS:
        raise ValueError(f"Unknown background: {background!r}")

    bg_colour = _BG_COLOURS[background]
    canvas = Image.new("RGBA", (CANVAS_W, CANVAS_H),
                       (0, 0, 0, 0) if bg_colour is None else bg_colour)

    for slot_key, item in [
        ("top", top_item),
        ("handbag", handbag_item),
        ("bottom", bottom_item),
        ("shoes", shoes_item),
    ]:
        img = _load_processed_image(item)
        if img is not None:
            cx, cy, max_w, max_h = _REGIONS[slot_key]
            _place_image(canvas, img, cx, cy, max_w, max_h)

    return canvas


def save_composition(image: "Image.Image", output_path: "str | Path") -> None:
    """Save a composed outfit image as PNG."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    image.save(str(output_path), format="PNG")
