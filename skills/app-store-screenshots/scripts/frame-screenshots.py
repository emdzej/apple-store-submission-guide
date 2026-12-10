#!/usr/bin/env python3
"""Frame raw captures for the App Store: a gradient background, a caption (title and subtitle) on top, the capture
below it. Captions and colours come from a JSON file (see examples/captions.json).

    scripts/frame-screenshots.py CAPTIONS.json RAW_DIR OUT_DIR

RAW_DIR/<lang>/<name>.png are the captures (any size). OUT_DIR/<locale>/<prefix>-NN-<name>.png are written at the
size the JSON asks for ("size": [w, h]), or at the capture's own size ("size": "capture", right for simulator
screenshots, which already have an accepted size). Sizes App Store Connect takes, among others:
iPhone 6.9" 1320x2868, iPad 13" 2064x2752, Mac 2880x1800 / 2560x1600 / 1440x900 / 1280x800.

Needs Pillow:  python3 -m venv /tmp/v && /tmp/v/bin/pip install pillow && /tmp/v/bin/python frame-screenshots.py ...
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT = "/System/Library/Fonts/SFNS.ttf"


def font(size, weight):
    f = ImageFont.truetype(FONT, size)
    try:
        f.set_variation_by_name(weight)
    except (OSError, ValueError):
        pass  # not a variable font: the regular weight
    return f


def fit(draw, text, max_w, size, weight):
    while size > 20:
        f = font(size, weight)
        if draw.textlength(text, font=f) <= max_w:
            return f
        size -= 4
    return font(size, weight)


def gradient(w, h, top, bottom):
    col = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / max(h - 1, 1)
        col.putpixel((0, y), tuple(round(a + (b - a) * t) for a, b in zip(top, bottom)))
    return col.resize((w, h))


def frame(src, dst, title, sub, cfg):
    shot = Image.open(src).convert("RGBA")
    w, h = shot.size if cfg.get("size", "capture") == "capture" else cfg["size"]
    canvas = gradient(w, h, cfg.get("top", [40, 46, 84]), cfg.get("bottom", [14, 17, 38])).convert("RGBA")
    draw = ImageDraw.Draw(canvas)
    margin = int(w * cfg.get("margin", 0.06))
    unit = min(w, h)
    tf = fit(draw, title, w - 2 * margin, int(unit * cfg.get("title_scale", 0.07)), "Bold")
    sf = fit(draw, sub, w - 2 * margin, int(unit * cfg.get("subtitle_scale", 0.038)), "Medium")
    y = int(h * cfg.get("caption_top", 0.05))
    draw.text((w / 2, y), title, font=tf, fill=tuple(cfg.get("title_color", [255, 255, 255])), anchor="mt")
    y += tf.size * 1.3
    if sub:
        draw.text((w / 2, y), sub, font=sf, fill=tuple(cfg.get("subtitle_color", [255, 176, 92])), anchor="mt")
    top = int(y + sf.size * 2.0)

    # The capture under the caption. A device screenshot may run off the bottom ("bleed"); a window stays whole.
    bleed = cfg.get("bleed", cfg.get("size", "capture") == "capture")
    box_w, box_h = w - 2 * margin, (h - top + int(h * 0.06)) if bleed else (h - top - int(h * 0.04))
    scale = min(box_w / shot.width, box_h / shot.height, cfg.get("max_upscale", 1.8))
    sw, sh = int(shot.width * scale), int(shot.height * scale)
    small = shot.resize((sw, sh), Image.LANCZOS)
    radius = int(sw * cfg.get("corner", 0.0))
    if radius:
        mask = Image.new("L", small.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, *small.size), radius, fill=255)
        small.putalpha(Image.composite(small.getchannel("A"), mask, mask))
    x = (w - sw) // 2
    glow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).rounded_rectangle((x, top, x + sw, top + sh), max(radius, 30),
                                           fill=tuple(cfg.get("glow", [255, 150, 60, 90])))
    canvas = Image.alpha_composite(canvas, glow.filter(ImageFilter.GaussianBlur(int(unit * 0.03))))
    canvas.alpha_composite(small, (x, top))
    dst.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(dst, "PNG")  # no alpha: App Store Connect rejects transparent screenshots
    print(dst)


def main(argv):
    if len(argv) != 4:
        print(__doc__.strip())
        return 2
    cfg = json.loads(Path(argv[1]).read_text())
    raw, out = Path(argv[2]), Path(argv[3])
    prefix = cfg.get("prefix", "shot")
    for lang, locale in cfg["locales"].items():
        for i, shot in enumerate(cfg["shots"], 1):
            src = raw / lang / f"{shot['file']}.png"
            if not src.exists():
                print(f"missing {src}", file=sys.stderr)
                return 1
            title, sub = shot["captions"][lang]
            frame(src, out / locale / f"{prefix}-{i:02d}-{shot['file']}.png", title, sub, cfg)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
