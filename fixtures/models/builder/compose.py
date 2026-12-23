# Puts three snapshots side by side with a caption under each: python3 -I compose.py OUT.png TITLE a.png "caption" b.png "caption" ...
# The snapshots come from `solidcraft-cli snapshot ... --no-grid` (see README.md, "How the files were made").
import sys
from PIL import Image, ImageDraw, ImageFont


def crop(im, margin=24):
    """Crop to what differs from the background gradient (each row's colour at the left edge)."""
    px = im.load()
    w, h = im.size
    xs, ys = [], []
    for y in range(h):
        bg = px[0, y]
        for x in range(0, w, 2):
            p = px[x, y]
            if sum(abs(p[i] - bg[i]) for i in range(3)) > 40:
                xs.append(x); ys.append(y)
    return im.crop((max(min(xs) - margin, 0), max(min(ys) - margin, 0), min(max(xs) + margin, w), min(max(ys) + margin, h)))


def font(size):
    for f in ("/System/Library/Fonts/Supplemental/Arial.ttf", "/Library/Fonts/Arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


out, title, rest = sys.argv[1], sys.argv[2], sys.argv[3:]
pairs = list(zip(rest[0::2], rest[1::2]))
H = 420
ims = []
for path, cap in pairs:
    im = crop(Image.open(path).convert("RGB"))
    im = im.resize((round(im.width * H / im.height), H), Image.LANCZOS)
    ims.append((im, cap))
pad, top, bottom = 16, 56, 44
W = sum(im.width for im, _ in ims) + pad * (len(ims) + 1)
canvas = Image.new("RGB", (W, top + H + bottom), (236, 239, 243))
d = ImageDraw.Draw(canvas)
d.text((pad, 16), title, fill=(30, 34, 40), font=font(24))
x = pad
for im, cap in ims:
    canvas.paste(im, (x, top))
    d.text((x + 6, top + H + 12), cap, fill=(40, 45, 55), font=font(18))
    x += im.width + pad
canvas.save(out)
