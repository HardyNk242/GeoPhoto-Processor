# -*- coding: utf-8 -*-
"""
make_icon.py - Build app_icon.ico from the source image Inco_cone.png.

The picture is trimmed to its visible content, centered on a square transparent
canvas with a small margin, then exported at every size Windows needs.
"""
from PIL import Image

SOURCE = "Inco_cone.png"
MARGIN = 0.06  # share of the side kept as empty border
SIZES = [16, 24, 32, 48, 64, 128, 256]


def square_master() -> Image.Image:
    img = Image.open(SOURCE).convert("RGBA")
    bbox = img.getbbox()          # crop away the transparent border
    if bbox:
        img = img.crop(bbox)
    w, h = img.size
    side = int(max(w, h) * (1 + 2 * MARGIN))
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    canvas.paste(img, ((side - w) // 2, (side - h) // 2), img)
    return canvas


def main() -> None:
    master = square_master().resize((256, 256), Image.LANCZOS)
    # Pillow generates every requested size from this single base image.
    master.save("app_icon.ico", format="ICO", sizes=[(n, n) for n in SIZES])
    master.save("app_icon_preview.png")
    print("app_icon.ico written from", SOURCE, "-", SIZES)


if __name__ == "__main__":
    main()
