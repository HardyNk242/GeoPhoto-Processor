# -*- coding: utf-8 -*-
"""Generate app_icon.ico (dark-blue rounded tile + white globe)."""
from PIL import Image, ImageDraw

HEADER = (22, 41, 74)   # dark blue
WHITE = (255, 255, 255)


def draw(size: int) -> Image.Image:
    s = size * 4  # supersample for smooth edges
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    r = int(s * 0.18)
    d.rounded_rectangle([0, 0, s - 1, s - 1], radius=r, fill=HEADER)

    cx = cy = s // 2
    rad = int(s * 0.34)
    w = max(2, s // 48)
    box = [cx - rad, cy - rad, cx + rad, cy + rad]
    d.ellipse(box, outline=WHITE, width=w)
    # equator + meridian
    d.line([cx - rad, cy, cx + rad, cy], fill=WHITE, width=w)
    d.line([cx, cy - rad, cx, cy + rad], fill=WHITE, width=w)
    # vertical ellipse (longitude)
    d.ellipse([cx - rad // 2, cy - rad, cx + rad // 2, cy + rad], outline=WHITE, width=w)
    # two latitude arcs
    off = int(rad * 0.55)
    d.arc([cx - rad, cy - off, cx + rad, cy + off], 0, 360, fill=WHITE, width=max(1, w - 1))
    return img.resize((size, size), Image.LANCZOS)


sizes = [16, 24, 32, 48, 64, 128, 256]
imgs = [draw(n) for n in sizes]
imgs[0].save("app_icon.ico", format="ICO",
             sizes=[(n, n) for n in sizes], append_images=imgs[1:])
# also a PNG preview
draw(256).save("app_icon_preview.png")
print("app_icon.ico written:", sizes)
