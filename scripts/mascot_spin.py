#!/usr/bin/env python3
"""
Turntable of the pixel mascot: the 16x10 drawing extruded into boxes, spinning on a
transparent background with a soft floor shadow, like a Blender product render.

Usage: python scripts/mascot_spin.py assets/mascot.webp [frames=120] [width=490] [height=409]
       python scripts/mascot_spin.py --png frame.png --phase 0.1
       JOBS=6 sets the worker processes (each one needs ~1 GB of RAM)
Requires: numpy, pillow
"""
import math
import os
import sys

import numpy as np
from PIL import Image

# ---- model (units = one pixel of the drawing). y up, z toward the viewer at yaw 0.
# Drawing columns 0..15 -> x -8..8, rows 0..9 -> y 10..0.
BODY_Z = (-3.0, 3.0)
ARM_Z = (-2.0, 2.0)
LEG_Z = (-1.0, 1.0)
EYE_DEPTH = 1.0


def col(c):
    return c - 8.0


def row(r):
    return 10.0 - r          # top edge of drawing row r


BOXES = []                   # (min xyz, max xyz)


def box(c0, c1, r0, r1, z):
    """Columns c0..c1-1, rows r0..r1-1 of the drawing, depth range z."""
    BOXES.append(((col(c0), row(r1), z[0]), (col(c1), row(r0), z[1])))


# body, with the eye holes cut into the front (+z) slab
zf = BODY_Z[1] - EYE_DEPTH
box(2, 14, 0, 8, (BODY_Z[0], zf))            # back part, full
box(2, 14, 0, 2, (zf, BODY_Z[1]))            # front slab, above the eyes
box(2, 14, 4, 8, (zf, BODY_Z[1]))            # front slab, below the eyes
box(2, 4, 2, 4, (zf, BODY_Z[1]))             # left of the left eye
box(5, 11, 2, 4, (zf, BODY_Z[1]))            # between the eyes
box(12, 14, 2, 4, (zf, BODY_Z[1]))           # right of the right eye
box(0, 2, 4, 6, ARM_Z)                       # arms
box(14, 16, 4, 6, ARM_Z)
for c in (3, 5, 10, 12):                     # legs
    box(c, c + 1, 8, 10, LEG_Z)
EYES = [((col(4), row(4)), (col(5), row(2))), ((col(11), row(4)), (col(12), row(2)))]

BMIN = np.array([b[0] for b in BOXES])
BMAX = np.array([b[1] for b in BOXES])

ORANGE = np.array([0.67, 0.17, 0.088])        # linear albedo, ~#D97757 in sRGB after shading
EYE = np.array([0.02, 0.02, 0.02])
FLOOR = np.array([0.92, 0.92, 0.92])
KEY = np.array([-0.55, 0.80, 0.45])          # key light from the upper left front
KEY /= np.linalg.norm(KEY)
KEY_SOFT = 0.22                              # light radius (soft shadows)


def hit_boxes(o, d, tmax=None):
    """o, d: (N,3). Returns t (N,), box index (N,), normal (N,3); t=inf when missed."""
    n = o.shape[0]
    inv = 1.0 / np.where(np.abs(d) < 1e-9, 1e-9, d)
    t1 = (BMIN[None] - o[:, None]) * inv[:, None]          # (N,B,3)
    t2 = (BMAX[None] - o[:, None]) * inv[:, None]
    tn = np.minimum(t1, t2)
    tf = np.maximum(t1, t2)
    tnear = tn.max(axis=2)
    tfar = tf.min(axis=2)
    ok = (tnear <= tfar) & (tfar > 1e-4)
    tnear = np.where(tnear > 1e-4, tnear, np.inf)
    tnear = np.where(ok, tnear, np.inf)
    if tmax is not None:
        tnear = np.where(tnear < tmax[:, None], tnear, np.inf)
    bi = tnear.argmin(axis=1)
    t = tnear[np.arange(n), bi]
    ax = tn[np.arange(n), bi].argmax(axis=1)
    nrm = np.zeros((n, 3))
    sgn = -np.sign(d[np.arange(n), ax])
    nrm[np.arange(n), ax] = sgn
    return t, bi, nrm


def rot_y(v, a):
    c, s = math.cos(a), math.sin(a)
    x, y, z = v[..., 0], v[..., 1], v[..., 2]
    return np.stack([c * x + s * z, y, -s * x + c * z], axis=-1)


def occluded(p, ldir, rng, samples):
    """Fraction of light visible from p toward a soft directional light."""
    vis = np.zeros(p.shape[0])
    for _ in range(samples):
        j = ldir + rng.normal(0, KEY_SOFT, size=(p.shape[0], 3))
        j /= np.linalg.norm(j, axis=1, keepdims=True)
        t, _, _ = hit_boxes(p, j)
        vis += np.isinf(t)
    return vis / samples


def ambient(p, nrm, rng, samples):
    """Cosine-weighted hemisphere occlusion around the normal (ambient occlusion)."""
    vis = np.zeros(p.shape[0])
    for _ in range(samples):
        r = rng.normal(size=(p.shape[0], 3))
        r /= np.linalg.norm(r, axis=1, keepdims=True)
        d = nrm + r
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        t, _, _ = hit_boxes(p, d, tmax=np.full(p.shape[0], 12.0))
        vis += np.isinf(t)
    return vis / samples


def render(phase, W, H, ss=2, seed=0):
    rng = np.random.default_rng(seed)
    w, h = W * ss, H * ss
    yaw = -2 * math.pi * phase
    # camera: 3/4 from above, like the reference
    elev, dist, fov = math.radians(18), 40.0, math.radians(30)
    target = np.array([0.0, 4.2, 0.0])
    cam = target + dist * np.array([0.0, math.sin(elev), math.cos(elev)])
    fwd = (target - cam) / np.linalg.norm(target - cam)
    right = np.cross(fwd, [0, 1, 0])
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    ys, xs = np.mgrid[0:h, 0:w]
    sx = (xs + 0.5) / w * 2 - 1
    sy = 1 - (ys + 0.5) / h * 2
    k = math.tan(fov / 2)
    d = fwd[None, None] + sx[..., None] * k * (w / h) * right + sy[..., None] * k * up
    d = (d / np.linalg.norm(d, axis=-1, keepdims=True)).reshape(-1, 3)
    o = np.broadcast_to(cam, d.shape).copy()
    # spin the model = spin the rays the other way
    om, dm = rot_y(o, -yaw), rot_y(d, -yaw)
    keym = rot_y(KEY, -yaw)

    t, bi, nrm = hit_boxes(om, dm)
    tfloor = np.where(dm[:, 1] < 0, -om[:, 1] / np.where(dm[:, 1] < 0, dm[:, 1], -1), np.inf)
    hit_obj = np.isfinite(t) & (t < tfloor)
    hit_floor = ~hit_obj & np.isfinite(tfloor)

    img = np.zeros((d.shape[0], 3))                      # transparent background
    alpha = np.zeros(d.shape[0])

    # object
    idx = np.where(hit_obj)[0]
    if idx.size:
        p = om[idx] + dm[idx] * t[idx, None]
        n = nrm[idx]
        alb = np.tile(ORANGE, (idx.size, 1))
        # eye holes: back wall of the hole and its sides are dark
        for (x0, y0), (x1, y1) in EYES:
            inside = (p[:, 0] > x0 - 1e-3) & (p[:, 0] < x1 + 1e-3) & (p[:, 1] > y0 - 1e-3) & \
                     (p[:, 1] < y1 + 1e-3) & (p[:, 2] > BODY_Z[1] - EYE_DEPTH - 1e-3) & (p[:, 2] < BODY_Z[1] - 1e-3)
            alb[inside] = EYE
        po = p + n * 1e-3
        lam = np.clip((n * keym).sum(1), 0, 1)
        sh = occluded(po, keym, rng, 12)
        ao = ambient(po, n, rng, 12)
        sky = 0.55 + 0.45 * n[:, 1]                       # brighter from above
        light = 1.05 * lam * sh + 0.55 * sky * ao + 0.06
        col = alb * light[:, None]
        img[idx] = col
        alpha[idx] = 1.0

    # floor: invisible, only its shadow is kept (black with alpha)
    idx = np.where(hit_floor)[0]
    if idx.size:
        p = om[idx] + dm[idx] * tfloor[idx, None]
        n = np.tile([0.0, 1.0, 0.0], (idx.size, 1))
        po = p + n * 1e-3
        sh = occluded(po, keym, rng, 12)
        ao = ambient(po, n, rng, 12)
        shade = (0.55 + 0.45 * sh) * (0.35 + 0.65 * ao)
        alpha[idx] = np.clip((1 - shade) * 0.85, 0, 1)

    # downsample with premultiplied alpha, so the edges don't get a dark or white fringe
    pre = (img * alpha[:, None]).reshape(H, ss, W, ss, 3).mean(axis=(1, 3))
    alpha = alpha.reshape(H, ss, W, ss).mean(axis=(1, 3))
    img = pre / np.maximum(alpha, 1e-6)[..., None]
    # filmic-ish: soft shoulder then sRGB
    img = img / (1 + 0.15 * img) * 1.15
    img = np.clip(img, 0, 1) ** (1 / 2.2)
    rgba = np.concatenate([img, alpha[..., None]], axis=-1)
    return Image.fromarray((rgba * 255 + 0.5).astype(np.uint8), "RGBA")


def _frame(a):
    return render(*a, seed=0)


def main():
    args = sys.argv[1:]
    if "--png" in args:
        i = args.index("--png")
        ph = float(args[args.index("--phase") + 1]) if "--phase" in args else 0.1
        render(ph, 490, 409).save(args[i + 1])
        return
    out = args[0]
    n = int(args[1]) if len(args) > 1 else 120
    W = int(args[2]) if len(args) > 2 else 490
    H = int(args[3]) if len(args) > 3 else 409
    from multiprocessing import Pool
    with Pool(int(os.environ.get("JOBS", "6"))) as pool:
        frames = []
        for k, f in enumerate(pool.imap(_frame, [(k / n, W, H) for k in range(n)])):
            frames.append(f)
            print(f"\r{k + 1}/{n}", end="", file=sys.stderr, flush=True)
    print(file=sys.stderr)
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=40, loop=0, quality=90, alpha_quality=60, method=4)


if __name__ == "__main__":
    main()
