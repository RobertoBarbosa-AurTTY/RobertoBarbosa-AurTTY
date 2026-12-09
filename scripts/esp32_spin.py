"""Pack the turntable frames from esp32_render.py into a looping animated WebP.

    blender -b --factory-startup -P scripts/esp32_render.py -- /tmp/spin/f_ 40 60 50
    python scripts/esp32_spin.py /tmp/spin assets/esp32.webp

Every frame is cropped to the same box: the union of all frames' board
pixels plus a margin, so the board fills the image while it spins. The
shadow catcher's shadow is much wider than the board, so the alpha fades
out towards the edges instead of ending in a hard line. WebP keeps the
alpha channel, so the shadow still blends into the page.
"""

import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

src, out = Path(sys.argv[1]), sys.argv[2]
fps = int(sys.argv[3]) if len(sys.argv) > 3 else 24
pad = 28
fade = 22
solid = 60   # alpha above this counts as board, not shadow

frames = [Image.open(p).convert("RGBA") for p in sorted(src.glob("f_*.png"))]
if not frames:
    sys.exit(f"no frames in {src}")

boxes = [f.getchannel("A").point(lambda a: 255 if a > solid else 0).getbbox() for f in frames]
boxes = [b for b in boxes if b]
w, h = frames[0].size
box = (
    max(min(b[0] for b in boxes) - pad, 0),
    max(min(b[1] for b in boxes) - pad, 0),
    min(max(b[2] for b in boxes) + pad, w),
    min(max(b[3] for b in boxes) + pad, h),
)
frames = [f.crop(box) for f in frames]

# Edge fade: white in the middle, ramping to black over `fade` pixels.
cw, ch = frames[0].size
mask = Image.new("L", (cw, ch), 0)
ImageDraw.Draw(mask).rectangle((fade, fade, cw - fade - 1, ch - fade - 1), fill=255)
mask = mask.filter(ImageFilter.GaussianBlur(fade / 2))
for f in frames:
    f.putalpha(ImageChops.multiply(f.getchannel("A"), mask))

frames[0].save(
    out,
    save_all=True,
    append_images=frames[1:],
    duration=round(1000 / fps),
    loop=0,
    quality=82,
    alpha_quality=90,
    method=6,
)
print(f"{len(frames)} frames, {frames[0].size[0]}x{frames[0].size[1]}, {Path(out).stat().st_size // 1024} KiB -> {out}")
