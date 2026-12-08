#!/usr/bin/env python3
"""Draw the profile's cosmic artwork: header banner, ringed planet and divider.

Everything is procedural (value noise + domain warping), so the images can be
regenerated with a different seed or size at any time:

    python3 scripts/cosmic_banner.py --seed 7 -o assets
"""

import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter


# ---------------------------------------------------------------- noise ----

def value_noise(shape, scale, rng, stretch=1.0):
    """Smooth value noise: random lattice upsampled with bicubic resize.

    `stretch` > 1 elongates features horizontally."""
    h, w = shape
    gh, gw = max(2, int(h / scale) + 2), max(2, int(w / (scale * stretch)) + 2)
    grid = rng.random((gh, gw)).astype(np.float32)
    img = Image.fromarray(grid).resize((w, h), Image.BICUBIC)
    return np.asarray(img, dtype=np.float32)


def fbm(shape, scale, rng, octaves=5, stretch=1.0):
    out = np.zeros(shape, np.float32)
    amp, total = 1.0, 0.0
    for _ in range(octaves):
        out += amp * value_noise(shape, scale, rng, stretch)
        total += amp
        amp *= 0.5
        scale /= 2.0
    return out / total


def warp(field, dx, dy):
    """Sample `field` at (x + dx, y + dy) with bilinear interpolation."""
    h, w = field.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    x = np.clip(xx + dx, 0, w - 1.001)
    y = np.clip(yy + dy, 0, h - 1.001)
    x0, y0 = x.astype(int), y.astype(int)
    fx, fy = x - x0, y - y0
    a = field[y0, x0] * (1 - fx) + field[y0, x0 + 1] * fx
    b = field[y0 + 1, x0] * (1 - fx) + field[y0 + 1, x0 + 1] * fx
    return a * (1 - fy) + b * fy


# -------------------------------------------------------------- palette ----

# Thermal / spectral stops: deep blue -> cyan -> white -> yellow -> orange -> red -> magenta
STOPS = np.array([
    [0.00, 0.05, 0.10, 0.45],
    [0.16, 0.10, 0.55, 1.00],
    [0.30, 0.45, 0.95, 1.00],
    [0.42, 0.95, 0.98, 1.00],
    [0.54, 1.00, 0.92, 0.35],
    [0.68, 1.00, 0.55, 0.08],
    [0.82, 0.95, 0.15, 0.12],
    [0.92, 0.75, 0.10, 0.45],
    [1.00, 0.05, 0.10, 0.45],
], np.float32)


def spectral(t):
    t = np.mod(t, 1.0)
    out = np.empty(t.shape + (3,), np.float32)
    for c in range(3):
        out[..., c] = np.interp(t, STOPS[:, 0], STOPS[:, c + 1])
    return out


# ----------------------------------------------------------------- bits ----

def starfield(shape, rng, density=0.0012):
    h, w = shape
    img = np.zeros((h, w, 3), np.float32)
    n = int(h * w * density)
    ys, xs = rng.integers(0, h, n), rng.integers(0, w, n)
    bright = rng.random(n) ** 3
    tint = 0.8 + 0.2 * rng.random((n, 3))
    img[ys, xs] = bright[:, None] * tint
    # a few larger, glowing stars
    big = np.zeros((h, w), np.float32)
    m = max(4, n // 120)
    big[rng.integers(0, h, m), rng.integers(0, w, m)] = 1.0
    glow = np.asarray(Image.fromarray((big * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.2)), np.float32)
    img += (glow / max(glow.max(), 1e-6))[..., None] * 0.9
    return img


def flare(shape, cx, cy, size):
    h, w = shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx, dy = (xx - cx) / size, (yy - cy) / size
    r = np.sqrt(dx * dx + dy * dy)
    core = np.exp(-r * r * 18)
    halo = 0.35 / (1 + r * r * 40)
    spikes = 0.6 * np.exp(-np.abs(dy) * 120) * np.exp(-np.abs(dx) * 1.8)
    return np.clip(core + halo + spikes, 0, 1.5)


def tone(img):
    img = 1 - np.exp(-img * 1.9)          # soft filmic roll-off
    return (np.clip(img, 0, 1) * 255).astype(np.uint8)


# --------------------------------------------------------------- banner ----

def banner(w, h, rng):
    shape = (h, w)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = xx / w, yy / h

    # Stream centre line: a gentle S-curve rising towards the flare.
    fx = 0.80
    centre = 0.55 - 0.12 * u + 0.08 * np.sin(u * 4.4 + 0.4)
    fy = 0.55 - 0.12 * fx + 0.08 * np.sin(fx * 4.4 + 0.4)

    # Horizontally stretched, domain-warped noise -> long liquid filaments.
    q1 = fbm(shape, h * 0.7, rng, stretch=3.0) - 0.5
    q2 = fbm(shape, h * 0.5, rng, stretch=2.5) - 0.5
    d = v - centre + q1 * 0.45
    flow = d * 7.0 + q2 * 2.2
    fine = fbm(shape, h * 0.18, rng, stretch=2.0) - 0.5
    flow = warp(flow + fine * 1.2, q2 * w * 0.06, q1 * h * 0.25)

    # Ribbon envelope with a turbulent edge; it narrows into the flare.
    width = (0.24 - 0.11 * np.clip((u - 0.45) / 0.4, 0, 1)) * (1 + q2 * 0.8)
    env = np.exp(-(np.abs(d) / np.maximum(width, 0.05)) ** 2 * 1.6)
    env *= np.clip((1.0 - (u - fx) * 7.0), 0, 1)  # fades past the flare
    # Break the ribbon into separate strands with dark gaps.
    gaps = fbm(shape, h * 0.35, rng, stretch=4.0)
    env *= np.clip((gaps - 0.22) * 3.0, 0.15, 1)

    # Colour bands across the stream; thin dark seams between them.
    t = flow * 0.55 + 0.42
    col = spectral(t)
    seam = np.abs(np.sin(flow * np.pi * 1.6))
    col *= (0.25 + 0.75 * np.clip(seam * 2.2, 0, 1))[..., None]
    # Hot white/yellow core near the stream centre.
    core = np.exp(-(d / 0.035) ** 2) * env
    col += core[..., None] * np.array([1.0, 0.9, 0.6]) * 0.6

    img = col * env[..., None] * 1.1

    # A faint second wisp lower left.
    q3 = fbm(shape, h * 0.5, rng, stretch=3.0) - 0.5
    d2 = v - (0.88 - 0.20 * u) + q3 * 0.25
    wisp = np.exp(-(d2 / 0.05) ** 2) * np.clip(0.55 - u, 0, 1) * 1.6
    img += spectral(d2 * 6 + 0.6) * wisp[..., None] * 0.8

    img += starfield(shape, rng) * (1 - np.clip(env, 0, 1)[..., None] * 0.9)
    img += flare(shape, w * fx, h * fy, h * 0.45)[..., None] * np.array([1.0, 0.97, 0.92])

    vig = 1 - 0.5 * (((u - 0.5) * 1.5) ** 2 + ((v - 0.5) * 1.8) ** 2)
    img *= np.clip(vig, 0.3, 1)[..., None]

    return Image.fromarray(tone(img))


# --------------------------------------------------------------- planet ----

def planet(size, rng):
    s = size
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    x, y = (xx - s / 2) / (s / 2), (yy - s / 2) / (s / 2)

    # Tilt everything so the ring runs bottom-right to top-left.
    a = np.deg2rad(-38)
    xr = x * np.cos(a) - y * np.sin(a)
    yr = x * np.sin(a) + y * np.cos(a)

    R = 0.36
    r2 = xr * xr + yr * yr
    inside = r2 < R * R
    zs = np.sqrt(np.clip(R * R - r2, 0, None)) / R
    light = np.clip(0.25 + 0.75 * (-xr * 0.5 - yr * 0.6 + zs * 0.7) / R * 0.9, 0, 1)
    bands = fbm((s, s), s * 0.15, rng)
    body = spectral(0.30 + yr * 0.6 + bands * 0.25) * 0.55 + 0.45
    body = body * light[..., None]
    body *= (zs ** 0.25)[..., None]

    # Ring: ellipse in the tilted frame, squashed vertically.
    ry = yr / 0.22
    rr = np.sqrt(xr * xr + ry * ry)
    inner, outer = 0.55, 1.0
    t = (rr - inner) / (outer - inner)
    on_ring = (t > 0) & (t < 1)
    ring = spectral(0.15 + t * 0.85) * (0.75 + 0.25 * np.cos(t * 60))[..., None]
    ring_alpha = np.where(on_ring, np.sin(np.clip(t, 0, 1) * np.pi) ** 0.6, 0) * 0.95

    # The planet hides the back half of the ring (above in tilted frame).
    behind = inside & (yr < 0)
    ring_alpha = np.where(behind, 0, ring_alpha)

    rgba = np.zeros((s, s, 4), np.float32)
    rgba[..., :3] = np.where(inside[..., None], body, 0)
    rgba[..., 3] = inside.astype(np.float32)
    a_ = ring_alpha[..., None]
    rgba[..., :3] = rgba[..., :3] * (1 - a_) + ring * a_
    rgba[..., 3] = np.maximum(rgba[..., 3], ring_alpha)

    img = Image.fromarray((np.clip(rgba, 0, 1) * 255).astype(np.uint8), "RGBA")
    return img.filter(ImageFilter.GaussianBlur(0.6))


# -------------------------------------------------------------- divider ----

def divider(w, h, rng):
    u = np.linspace(0, 1, w, dtype=np.float32)
    n = value_noise((1, w), 18, rng)[0]
    t = u * 3.0 + n * 0.6
    col = spectral(t)
    col *= (0.6 + 0.4 * np.cos(u * 2 * np.pi * 40 + n * 6))[:, None]
    col = np.repeat(col[None], h, axis=0)
    # sliced, slanted ends like the reference
    yy, xx = np.mgrid[0:h, 0:w]
    alpha = ((xx + (h - yy)) > 0) & ((xx - yy) < w - h)
    rgba = np.dstack([col, alpha.astype(np.float32)])
    return Image.fromarray((np.clip(rgba, 0, 1) * 255).astype(np.uint8), "RGBA")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("-o", "--out", default="assets", type=Path)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--width", type=int, default=1600)
    ap.add_argument("--height", type=int, default=540)
    args = ap.parse_args()

    rng = np.random.default_rng(args.seed)
    args.out.mkdir(parents=True, exist_ok=True)
    banner(args.width, args.height, rng).save(args.out / "banner.png", optimize=True)
    planet(520, rng).save(args.out / "planet.png", optimize=True)
    divider(1600, 18, rng).save(args.out / "divider.png", optimize=True)
    print(f"wrote banner.png, planet.png, divider.png to {args.out}/")


if __name__ == "__main__":
    main()
