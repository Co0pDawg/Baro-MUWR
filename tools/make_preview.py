"""Draw the 512x512 Workshop preview from the mod's own item sprites.

Usage: python tools/make_preview.py [output.png]   (needs Pillow)

It follows the original More Unique Weapons preview: the weapons scattered over a dark
wall with a red light strip. A title band and a quality star mark it as the retooled build.
"""

import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parent.parent
SIZE = 512
BAND_TOP = 396
FONT = "C:/Windows/Fonts/bahnschrift.ttf"

# identifier, centre x, centre y, scale, degrees counter-clockwise
LAYOUT = (
    ("frogssteadyhmg", 162, 52, 1.05, -8),
    ("frogsheavynucleargun", 368, 46, 0.92, 9),
    ("frogsniperrifle", 130, 112, 1.05, 4),
    ("frogsmilitaryassaultrifle", 342, 108, 1.0, -6),
    ("frogsshockriotshield", 476, 172, 1.05, -10),
    ("frogsbullpupassaultrifle", 108, 172, 0.95, -5),
    ("frogstasershotgun", 270, 170, 0.92, 7),
    ("frogsderringer", 404, 162, 1.3, 14),
    ("frogssmallboreunique", 86, 236, 0.85, 8),
    ("frogshusksprayer", 226, 232, 0.82, -7),
    ("frogssnubnosehandcannon", 362, 226, 1.0, -10),
    ("frogshadessmg", 420, 282, 0.82, 8),
    ("frogsparalyzantsprayer", 56, 298, 0.88, 12),
    ("frogsincendiumflamer", 168, 292, 0.85, -9),
    ("frogssingleactionrevolver", 302, 284, 1.15, 6),
    ("frogskatana", 196, 352, 1.3, 13),
    ("frogsbuzzsaw", 360, 344, 0.9, -12),
    ("frogspyschoknife", 62, 364, 1.25, -18),
    ("frogsliquiddeath", 462, 346, 0.95, -20),
)


def load_sprites() -> dict[str, Image.Image]:
    """Crop each item's world sprite out of the mod's texture sheets."""
    sheets: dict[str, Image.Image] = {}
    sprites: dict[str, Image.Image] = {}
    for item in ET.parse(REPO / "src" / "frogweps.xml").getroot():
        ident = item.attrib.get("identifier")
        sprite = item.find("Sprite")
        if ident is None or sprite is None:
            continue
        attrs = {key.lower(): value for key, value in sprite.attrib.items()}
        texture = attrs.get("texture", "")
        if not texture.startswith("%ModDir%/"):
            continue
        path = REPO / "assets" / texture.removeprefix("%ModDir%/")
        if texture not in sheets:
            sheets[texture] = Image.open(path).convert("RGBA")
        x, y, width, height = (int(v) for v in attrs["sourcerect"].split(","))
        sprites[ident] = sheets[texture].crop((x, y, x + width, y + height))
    return sprites


def draw_background() -> Image.Image:
    img = Image.new("RGBA", (SIZE, SIZE), (8, 9, 12, 255))
    d = ImageDraw.Draw(img)
    for y in range(SIZE):
        shade = int(22 * (1 - y / SIZE))
        d.line([(0, y), (SIZE, y)], fill=(8 + shade, 9 + shade, 12 + shade, 255))
    # the red light strip along the top of the wall
    d.rectangle([0, 66, SIZE, 92], fill=(44, 34, 34, 255))
    for x in range(0, SIZE, 58):
        d.rectangle([x + 6, 74, x + 46, 83], fill=(150, 34, 36, 255))
    d.line([(0, 66), (SIZE, 66)], fill=(96, 84, 76, 255), width=3)
    d.line([(0, 92), (SIZE, 92)], fill=(96, 84, 76, 255), width=3)
    return img


def draw_star(d: ImageDraw.ImageDraw, cx: int, cy: int, radius: int) -> None:
    """The quality star a retooled weapon gets."""
    points = []
    for i in range(10):
        r = radius if i % 2 == 0 else radius * 0.45
        angle = math.pi / 5 * i - math.pi / 2
        points.append((cx + r * math.cos(angle), cy + r * math.sin(angle)))
    d.polygon(points, fill=(232, 176, 74, 255), outline=(70, 42, 8, 255), width=2)


def draw_title(img: Image.Image) -> None:
    d = ImageDraw.Draw(img)
    d.rectangle([0, BAND_TOP, SIZE, SIZE], fill=(12, 16, 20, 255))
    d.line([(0, BAND_TOP), (SIZE, BAND_TOP)], fill=(232, 176, 74, 255), width=3)
    lines = (
        ("MORE UNIQUE WEAPONS", 40, 420, (236, 230, 214)),
        ("RETOOLED", 40, 462, (232, 176, 74)),
        ("H&H UPDATED", 19, 494, (150, 176, 184)),
    )
    for text, size, centre_y, colour in lines:
        font = ImageFont.truetype(FONT, size)
        d.text((SIZE / 2, centre_y), text, font=font, fill=colour, anchor="mm")
    draw_star(d, 112, 462, 17)
    draw_star(d, SIZE - 112, 462, 17)


def main(out: Path) -> None:
    sprites = load_sprites()
    img = draw_background()
    for ident, cx, cy, scale, angle in LAYOUT:
        sprite = sprites[ident]
        sprite = sprite.resize(
            (round(sprite.width * scale), round(sprite.height * scale)),
            Image.Resampling.LANCZOS,
        )
        sprite = sprite.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
        img.alpha_composite(sprite, (cx - sprite.width // 2, cy - sprite.height // 2))
    draw_title(img)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(out, optimize=True)
    print(out, img.size, out.stat().st_size, "bytes")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / "docs" / "workshop" / "preview.png")
