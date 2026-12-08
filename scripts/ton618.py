#!/usr/bin/env python3
"""Ray-trace a Schwarzschild black hole in the style of TON 618.

Every pixel shoots a light ray backwards from the camera. Rays bend under
the Schwarzschild metric (photon orbit equation in Cartesian form,
a = -3/2 h^2 x / r^5 with r_s = 1), so the lensed far side of the accretion
disk, the photon ring and the distorted star field all come out of the
physics rather than being painted in.

The disk is a thin Shakura-Sunyaev disk from the ISCO (3 r_s) outwards,
coloured as a black body, with relativistic Doppler beaming and
gravitational redshift.

    python3 scripts/ton618.py -o assets/ton618.png --size 520
"""

import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

R_IN, R_OUT = 3.0, 13.0          # disk: ISCO to outer edge, in r_s
CAM_DIST = 28.0
CAM_ELEV = np.deg2rad(7.0)       # camera height above the disk plane
ROLL = np.deg2rad(-9.0)          # tilt the frame a little
HALF_FOV = 0.62                  # tan of half the field of view
T_PEAK = 4800.0                  # peak disk temperature, K
ESCAPE_R = 60.0


# ------------------------------------------------------------ textures ----

def value_noise(shape, cells, rng):
    gy, gx = cells
    grid = rng.random((gy + 3, gx + 3)).astype(np.float32)
    grid[:, -3:] = grid[:, :3]                         # wrap around in phi
    img = Image.fromarray(grid).resize((shape[1] + shape[1] * 3 // gx, shape[0]), Image.BICUBIC)
    return np.asarray(img, np.float32)[:, : shape[1]]


def disk_texture(rng, nr=512, nphi=2048):
    """Density in (radius, angle): long sheared filaments plus clumps."""
    tex = np.zeros((nr, nphi), np.float32)
    amp = 1.0
    for cy, cx in [(6, 8), (14, 24), (40, 64), (110, 160), (260, 420)]:
        tex += amp * value_noise((nr, nphi), (cy, cx), rng)
        amp *= 0.55
    tex = (tex - tex.min()) / (tex.max() - tex.min())
    # Shear the pattern so filaments wind into spirals (differential rotation).
    rr = np.linspace(0, 1, nr)[:, None]
    shift = (rr * nphi * 0.35).astype(int)
    idx = (np.arange(nphi)[None, :] + shift) % nphi
    tex = np.take_along_axis(tex, idx, axis=1)
    rings = 0.85 + 0.15 * np.sin(np.linspace(0, 1, nr)[:, None] * 140 + tex * 1.5)
    return np.clip((tex * 1.35 - 0.1), 0.12, 1) * rings


def sky_texture(rng, h=1024, w=2048):
    sky = np.zeros((h, w, 3), np.float32)
    n = 9000
    ys, xs = rng.integers(0, h, n), rng.integers(0, w, n)
    b = rng.random(n) ** 6 * 2.0
    temp = rng.uniform(3500, 12000, n)
    sky[ys, xs] = blackbody(temp) * b[:, None]
    glow = np.asarray(Image.fromarray((np.clip(sky, 0, 1) * 255).astype(np.uint8))
                      .filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255
    sky = sky + glow * 1.5
    # faint galactic band
    yy = np.linspace(-1, 1, h)[:, None]
    xx = np.linspace(0, 2 * np.pi, w)[None, :]
    band = np.exp(-((yy - 0.25 * np.sin(xx)) / 0.12) ** 2)
    neb = value_noise((h, w), (12, 24), rng)
    sky += (band * neb * 0.05)[..., None] * np.array([0.7, 0.75, 1.0], np.float32)
    return sky


# ------------------------------------------------------------- physics ----

def blackbody(T):
    """Approximate sRGB colour of a black body (Tanner Helland fit), 0..1."""
    t = np.clip(T, 1000, 40000) / 100.0
    r = np.where(t <= 66, 255, 329.698727446 * np.power(np.maximum(t - 60, 1e-6), -0.1332047592))
    g = np.where(t <= 66, 99.4708025861 * np.log(t) - 161.1195681661,
                 288.1221695283 * np.power(np.maximum(t - 60, 1e-6), -0.0755148492))
    b = np.where(t >= 66, 255, np.where(t <= 19, 0,
                 138.5177312231 * np.log(np.maximum(t - 10, 1e-6)) - 305.0447927307))
    return np.clip(np.stack([r, g, b], -1) / 255.0, 0, 1).astype(np.float32)


def disk_temperature(r):
    x = R_IN / r
    prof = x ** 0.75 * np.clip(1 - np.sqrt(x), 0, None) ** 0.25
    return T_PEAK * prof / 0.488   # 0.488 = max of the profile


def render(size, rng, supersample=2):
    n = size * supersample
    tex = disk_texture(rng)
    sky = sky_texture(rng)

    # Camera basis.
    pos = np.array([0.0, np.sin(CAM_ELEV), -np.cos(CAM_ELEV)]) * CAM_DIST
    fwd = -pos / np.linalg.norm(pos)
    right = np.cross(np.array([0.0, 1.0, 0.0]), fwd)
    right /= np.linalg.norm(right)
    up = np.cross(fwd, right)
    right, up = (np.cos(ROLL) * right + np.sin(ROLL) * up,
                 -np.sin(ROLL) * right + np.cos(ROLL) * up)

    s = (np.arange(n) + 0.5) / n * 2 - 1
    sx, sy = np.meshgrid(s * HALF_FOV, -s * HALF_FOV)
    d = fwd[None] + sx.reshape(-1, 1) * right[None] + sy.reshape(-1, 1) * up[None]
    d /= np.linalg.norm(d, axis=1, keepdims=True)

    N = d.shape[0]
    x = np.repeat(pos[None], N, axis=0)
    v = d.copy()
    h2 = np.sum(np.cross(x, v) ** 2, axis=1)

    color = np.zeros((N, 3))
    alpha = np.zeros(N)
    captured = np.zeros(N, bool)
    active = np.arange(N)

    for _ in range(3000):
        if active.size == 0:
            break
        xa, va, h2a = x[active], v[active], h2[active]
        r = np.linalg.norm(xa, axis=1)
        dt = np.clip(0.06 * (r - 0.9), 0.01, 1.5)[:, None]

        # Velocity Verlet on a = -1.5 h^2 x / r^5.
        acc = -1.5 * h2a[:, None] * xa / r[:, None] ** 5
        xn = xa + va * dt + 0.5 * acc * dt * dt
        rn = np.linalg.norm(xn, axis=1)
        accn = -1.5 * h2a[:, None] * xn / rn[:, None] ** 5
        vn = va + 0.5 * (acc + accn) * dt

        # Disk-plane crossing (y changes sign).
        cross = np.sign(xa[:, 1]) != np.sign(xn[:, 1])
        if cross.any():
            ci = np.nonzero(cross)[0]
            f = xa[ci, 1] / (xa[ci, 1] - xn[ci, 1])
            p = xa[ci] + (xn[ci] - xa[ci]) * f[:, None]
            rp = np.hypot(p[:, 0], p[:, 2])
            ok = (rp > R_IN) & (rp < R_OUT)
            ci, p, rp = ci[ok], p[ok], rp[ok]
            if ci.size:
                gidx = active[ci]
                phi = np.arctan2(p[:, 2], p[:, 0])
                ti = np.clip(((rp - R_IN) / (R_OUT - R_IN)) * (tex.shape[0] - 1), 0, tex.shape[0] - 1).astype(int)
                tj = (((phi / (2 * np.pi)) % 1.0) * (tex.shape[1] - 1)).astype(int)
                dens = tex[ti, tj]

                # Keplerian orbit (counter-clockwise seen from above).
                beta = np.sqrt(0.5 / (rp - 1.0))
                vel = np.stack([-np.sin(phi), np.zeros_like(phi), np.cos(phi)], 1) * beta[:, None]
                gamma = 1 / np.sqrt(1 - beta ** 2)
                dirn = vn[ci] / np.linalg.norm(vn[ci], axis=1, keepdims=True)
                # Ray runs camera -> disk; the photon travels the other way.
                doppler = 1 / (gamma * (1 + np.sum(vel * dirn, axis=1)))
                grav = np.sqrt(1 - 1 / rp)
                g = doppler * grav

                T = disk_temperature(rp) * g
                edge = np.clip((R_OUT - rp) / 3.0, 0, 1) * np.clip((rp - R_IN) / 0.4, 0, 1)
                inten = (disk_temperature(rp) / T_PEAK) ** 2.2 * g ** 3.5 * dens * edge
                c = blackbody(T) * inten[:, None] * 4.5
                a = np.clip(dens * edge * 1.3, 0, 0.97)
                color[gidx] += (1 - alpha[gidx])[:, None] * c * 1.0
                alpha[gidx] += (1 - alpha[gidx]) * a

        x[active], v[active] = xn, vn

        fell = rn < 1.0
        gone = (rn > ESCAPE_R) & (np.sum(xn * vn, axis=1) > 0)
        captured[active[fell]] = True
        active = active[~(fell | gone)]

    # Background: lensed sky in the final ray direction.
    vd = v / np.linalg.norm(v, axis=1, keepdims=True)
    th = np.arccos(np.clip(vd[:, 1], -1, 1)) / np.pi
    ph = (np.arctan2(vd[:, 2], vd[:, 0]) / (2 * np.pi)) % 1.0
    bg = sky[(th * (sky.shape[0] - 1)).astype(int), (ph * (sky.shape[1] - 1)).astype(int)]
    bg[captured] = 0
    color += (1 - alpha)[:, None] * bg

    img = color.reshape(n, n, 3).astype(np.float32)

    # Bloom from the bright inner disk.
    bright = np.clip(img - 0.6, 0, None)
    b8 = (np.clip(bright / 3, 0, 1) * 255).astype(np.uint8)
    bloom = 0
    for rad in (n * 0.006, n * 0.02, n * 0.05):
        bloom = bloom + np.asarray(Image.fromarray(b8).filter(ImageFilter.GaussianBlur(rad)), np.float32) / 255 * 3
    img = img + bloom * 0.35

    img = 1 - np.exp(-img * 1.6)                         # filmic tone map
    lum = img.mean(axis=-1, keepdims=True)
    img = lum + (img - lum) * 1.35                       # a touch more saturation
    img = np.power(np.clip(img, 0, 1), 1 / 1.1)

    # Round soft edge so it blends into the README's dark card.
    yy, xx = np.mgrid[0:n, 0:n]
    rr = np.hypot(xx - n / 2 + 0.5, yy - n / 2 + 0.5) / (n / 2)
    a = np.clip((1.0 - rr) / 0.18, 0, 1)
    rgba = np.dstack([img, a])
    out = Image.fromarray((rgba * 255).astype(np.uint8), "RGBA")
    return out.resize((size, size), Image.LANCZOS)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-o", "--out", default="assets/ton618.png", type=Path)
    ap.add_argument("--size", type=int, default=520)
    ap.add_argument("--supersample", type=int, default=2)
    ap.add_argument("--seed", type=int, default=618)
    args = ap.parse_args()
    rng = np.random.default_rng(args.seed)
    render(args.size, rng, args.supersample).save(args.out, optimize=True)
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
