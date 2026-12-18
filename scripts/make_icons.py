"""Draw the integration's brand icons (an own, neutral design; no third-party logos).

    python scripts/make_icons.py

Needs Pillow. Writes icon.png (256 px) and icon@2x.png (512 px) to the brand folder.
"""

from __future__ import annotations

from math import cos, radians, sin
from pathlib import Path

from PIL import Image, ImageDraw

BRAND = Path(__file__).parent.parent / "custom_components" / "xbox_game_pass" / "brand"
TOP = (20, 184, 166)  # teal
BOTTOM = (67, 56, 202)  # indigo
PAD = (255, 255, 255)
DARK = (30, 27, 75)
STAR = (251, 191, 36)  # amber


def draw(size: int) -> Image.Image:
    scale = 4  # draw large, then shrink for smooth edges
    s = size * scale
    gradient = Image.new("RGB", (1, s))
    for y in range(s):
        t = y / (s - 1)
        gradient.putpixel(
            (0, y), tuple(round(a + (b - a) * t) for a, b in zip(TOP, BOTTOM, strict=True))
        )
    background = gradient.resize((s, s))
    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, s - 1, s - 1), radius=s * 0.22, fill=255)
    image = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    image.paste(background, (0, 0), mask)

    d = ImageDraw.Draw(image)
    u = s / 100  # one percent of the icon

    # Game pad: a body with two grips.
    d.rounded_rectangle((18 * u, 38 * u, 82 * u, 66 * u), radius=14 * u, fill=PAD)
    d.ellipse((14 * u, 46 * u, 38 * u, 82 * u), fill=PAD)
    d.ellipse((62 * u, 46 * u, 86 * u, 82 * u), fill=PAD)
    # Cross on the left.
    d.rounded_rectangle((26 * u, 48.5 * u, 40 * u, 53.5 * u), radius=1.5 * u, fill=DARK)
    d.rounded_rectangle((30.5 * u, 44 * u, 35.5 * u, 58 * u), radius=1.5 * u, fill=DARK)
    # Two buttons on the right.
    d.ellipse((60 * u, 43 * u, 67 * u, 50 * u), fill=DARK)
    d.ellipse((67 * u, 51 * u, 74 * u, 58 * u), fill=DARK)

    # A "new" star above the pad.
    cx, cy, outer, inner = 74 * u, 22 * u, 13 * u, 5.5 * u
    points = []
    for i in range(10):
        radius = outer if i % 2 == 0 else inner
        angle = -90 + i * 36
        points.append((cx + radius * cos(radians(angle)), cy + radius * sin(radians(angle))))
    d.polygon(points, fill=STAR)

    return image.resize((size, size), Image.LANCZOS)


def main() -> None:
    BRAND.mkdir(parents=True, exist_ok=True)
    draw(256).save(BRAND / "icon.png")
    draw(512).save(BRAND / "icon@2x.png")
    print(f"icons written to {BRAND}")


if __name__ == "__main__":
    main()
