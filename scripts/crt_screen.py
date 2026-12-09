"""Draw the phosphor-green terminal shown on the CRT in crt_render.py.

    python scripts/crt_screen.py /tmp/crt_screen.png [font.ttf]

The image is the emission texture of the CRT screen: text with a soft
phosphor bloom, horizontal scanlines and darker corners.
"""

import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/crt_screen.png"
FONT = sys.argv[2] if len(sys.argv) > 2 else "/usr/share/fonts/TTF/TerminessNerdFontMono-Bold.ttf"
W, H = 1280, 960

PROMPT = "aurtty:~$ "
LINES = [
    (PROMPT, "whoami"),
    ("", "roberto, backend dev"),
    (PROMPT, "uptime"),
    ("", "up 24/7, load: coffee"),
    (PROMPT, ""),
]

GREEN = (90, 255, 140)
DIM = (40, 170, 90)

font = ImageFont.truetype(FONT, 96)
text = Image.new("RGB", (W, H), (0, 0, 0))
d = ImageDraw.Draw(text)
x0, y, step = 100, 150, 140
for prompt, rest in LINES:
    d.text((x0, y), prompt, font=font, fill=DIM)
    x = x0 + d.textlength(prompt, font=font)
    d.text((x, y), rest, font=font, fill=GREEN)
    y += step
# block cursor after the last prompt
cw = d.textlength("M", font=font)
d.rectangle((x, y - step + 16, x + cw, y - step + 100), fill=GREEN)

# Phosphor bloom: two blurred copies added on top of the sharp text.
glow = ImageChops.add(text.filter(ImageFilter.GaussianBlur(4)), text.filter(ImageFilter.GaussianBlur(16)))
glow = Image.eval(glow, lambda v: int(v * 0.45))
img = ImageChops.add(Image.eval(text, lambda v: int(v * 0.85)), glow)

# Faint green base so the "off" phosphor still reads as glass, not black.
img = ImageChops.add(img, Image.new("RGB", (W, H), (4, 14, 8)))

# Scanlines.
lines = Image.new("L", (W, H), 255)
ld = ImageDraw.Draw(lines)
for yy in range(0, H, 4):
    ld.line((0, yy, W, yy), fill=150)
img = Image.composite(img, Image.new("RGB", (W, H)), lines)

# Vignette: darker corners, like the edge of a curved tube.
vig = Image.new("L", (W, H), 0)
ImageDraw.Draw(vig).rounded_rectangle((60, 50, W - 60, H - 50), radius=140, fill=255)
vig = vig.filter(ImageFilter.GaussianBlur(70))
img = Image.composite(img, Image.new("RGB", (W, H)), vig)

img.save(OUT)
print("wrote", OUT)
