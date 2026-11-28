"""Generate the transparent FRX logo and the square app icon.

The source logo (assets/logo_frx_original.png) has a solid white background.
Some white areas are *inside* the artwork (the penguin belly, highlights), so a
plain chroma key would punch holes in them.  This script removes the white
background components and the white counters/gaps, keeps the penguin belly,
then rebuilds the antialiased black outline as a proper alpha matte.
"""
from __future__ import annotations

import shutil
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
SRC = ASSETS / "logo_frx_original.png"
LOGO_OUT = ASSETS / "logo_frx.png"
ICON_OUT = ASSETS / "icon.png"
PACKAGE_ASSETS = ROOT / "src" / "frx" / "assets"


def _white_components(rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return (background, inner_white) masks.

    background: near-white components connected to the image border.
    inner_white: near-white components not connected to the border, outside the
                 penguin area (letter counters, small gaps, specks).
    """
    h, w, _ = rgb.shape
    mn = rgb.min(axis=2)
    mx = rgb.max(axis=2)
    candidate = (mn >= 246) & ((mx - mn) <= 6)

    seen = np.zeros((h, w), dtype=np.uint8)
    background = np.zeros((h, w), dtype=bool)
    inner = np.zeros((h, w), dtype=bool)

    for y in range(h):
        for x in range(w):
            if not candidate[y, x] or seen[y, x]:
                continue
            q: deque[tuple[int, int]] = deque([(y, x)])
            seen[y, x] = 1
            pixels: list[tuple[int, int]] = []
            touches_border = False
            minx = maxx = x
            miny = maxy = y
            while q:
                cy, cx = q.popleft()
                pixels.append((cy, cx))
                if cy == 0 or cy == h - 1 or cx == 0 or cx == w - 1:
                    touches_border = True
                minx = min(minx, cx)
                maxx = max(maxx, cx)
                miny = min(miny, cy)
                maxy = max(maxy, cy)
                for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                    if 0 <= ny < h and 0 <= nx < w and candidate[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = 1
                        q.append((ny, nx))

            cx = (minx + maxx) / 2
            cy = (miny + maxy) / 2
            keep_penguin = cx < 370 and cy > 220
            if touches_border:
                for py, px in pixels:
                    background[py, px] = True
            elif not keep_penguin:
                for py, px in pixels:
                    inner[py, px] = True

    return background, inner


def make_logo() -> None:
    img = Image.open(SRC).convert("RGB")
    rgb = np.asarray(img, dtype=np.uint8)
    background, inner = _white_components(rgb)

    outer_mask = Image.fromarray((background * 255).astype(np.uint8), "L")
    outer_dilated = np.asarray(outer_mask.filter(ImageFilter.MaxFilter(3))) > 0
    inner_dilated = np.asarray(
        Image.fromarray((inner * 255).astype(np.uint8), "L").filter(ImageFilter.MaxFilter(3))
    ) > 0

    # Alpha: fully transparent background and inner counters.
    alpha = np.where(background | inner, 0, 255).astype(np.uint8)

    # Antialiased black outline: rebuild the edge as black-on-white coverage.
    ring = (outer_dilated | inner_dilated) & ~(background | inner)
    lum = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    alpha[ring] = np.clip(255 - lum, 0, 255).astype(np.uint8)[ring]

    out = img.convert("RGBA")
    arr = np.asarray(out).copy()
    # The ring is the black outline/antialias fringe; make it black so it does
    # not leave a white halo when placed on a dark background.
    arr[ring, 0] = 0
    arr[ring, 1] = 0
    arr[ring, 2] = 0
    arr[:, :, 3] = alpha
    out = Image.fromarray(arr, "RGBA")

    bbox = out.getbbox()
    if bbox:
        pad = 6
        out = out.crop(
            (
                max(0, bbox[0] - pad),
                max(0, bbox[1] - pad),
                min(out.width, bbox[2] + pad),
                min(out.height, bbox[3] + pad),
            )
        )
    out.save(LOGO_OUT, "PNG", optimize=True)
    print(f"logo: {LOGO_OUT} ({out.width}x{out.height})")


def make_icon() -> None:
    size = 512
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))

    # Rounded dark card with a subtle vertical gradient.
    card = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    grad = Image.new("RGBA", (size, size))
    gd = ImageDraw.Draw(grad)
    for y in range(size):
        t = y / (size - 1)
        r = int(9 + (18 - 9) * t)
        g = int(16 + (40 - 16) * t)
        b = int(30 + (72 - 30) * t)
        gd.line([(0, y), (size, y)], fill=(r, g, b, 255))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle((12, 12, size - 13, size - 13), radius=104, fill=255)
    card.paste(grad, (0, 0), mask)

    # Soft blue glow behind the logo.
    glow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((54, 132, size - 54, size - 132), fill=(31, 115, 246, 60))
    glow = glow.filter(ImageFilter.GaussianBlur(42))
    card = Image.alpha_composite(card, glow)

    # Border.
    ImageDraw.Draw(card).rounded_rectangle(
        (12, 12, size - 13, size - 13), radius=104, outline=(31, 115, 246, 230), width=5
    )

    # Logo.
    logo = Image.open(LOGO_OUT).convert("RGBA")
    target_w = 436
    target_h = round(logo.height * target_w / logo.width)
    logo = logo.resize((target_w, target_h), Image.Resampling.LANCZOS)
    x = (size - target_w) // 2
    y = (size - target_h) // 2
    card.alpha_composite(logo, (x, y))

    card.save(ICON_OUT, "PNG", optimize=True)
    print(f"icon: {ICON_OUT} ({size}x{size})")


if __name__ == "__main__":
    ASSETS.mkdir(parents=True, exist_ok=True)
    PACKAGE_ASSETS.mkdir(parents=True, exist_ok=True)
    make_logo()
    make_icon()
    shutil.copy2(LOGO_OUT, PACKAGE_ASSETS / "logo_frx.png")
    shutil.copy2(ICON_OUT, PACKAGE_ASSETS / "icon.png")
    print(f"copied assets to {PACKAGE_ASSETS}")
