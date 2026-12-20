"""Generates the tileable ground textures used by assets/shaders/ground.gdshader.

    python3 tools/textures/make_ground_textures.py

Writes assets/textures/ground/<kind>_albedo.png (RGB = detail around mid grey,
A = roughness) and <kind>_normal.png (OpenGL-style tangent normal) for
asphalt, paving, concrete, grass and roof. The district colour comes from the
original Blender material at runtime (scripts/city/city_look.gd), so these
textures are near-neutral and only carry detail: grain, cracks, joints, wear.
Everything is periodic (FFT noise, wrapped joints), so the textures tile.
"""
import os
import numpy as np
from PIL import Image

N = 1024
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "textures", "ground")
rng = np.random.default_rng(7)
fy, fx = np.meshgrid(np.fft.fftfreq(N), np.fft.fftfreq(N), indexing="ij")
FR = np.sqrt(fx * fx + fy * fy)


def noise(scale, rough=1.0):
    """Periodic band-limited noise in 0..1. scale = feature size in pixels."""
    f0 = 1.0 / scale
    spec = np.exp(-(FR / f0) ** 2) * (FR + 1e-6) ** (-rough * 0.5)
    spec[0, 0] = 0
    w = np.fft.ifft2(np.fft.fft2(rng.standard_normal((N, N))) * spec).real
    w -= w.min(); w /= w.max()
    return w


def norm(a):
    a = a - a.min()
    return a / max(a.max(), 1e-6)


def cells(n_pts, jitter=1.0):
    """Periodic Voronoi: (F1 distance, F2-F1 edge distance, cell id), via a grid of points."""
    g = int(np.sqrt(n_pts))
    pts = (np.stack(np.meshgrid(np.arange(g), np.arange(g), indexing="ij"), -1).reshape(-1, 2) + 0.5
           + (rng.random((g * g, 2)) - 0.5) * jitter) * (N / g)
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    f1 = np.full((N, N), 1e9, np.float32); f2 = f1.copy(); cid = np.zeros((N, N), np.int32)
    for i, (py, px) in enumerate(pts):
        dy = np.abs(yy - py); dy = np.minimum(dy, N - dy)
        dx = np.abs(xx - px); dx = np.minimum(dx, N - dx)
        d = np.sqrt(dx * dx + dy * dy)
        m1 = d < f1
        f2 = np.where(m1, f1, np.minimum(f2, d)); cid = np.where(m1, i, cid); f1 = np.where(m1, d, f1)
    return f1, f2 - f1, cid


def normal_from_height(h, strength):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength
    n = np.stack([-dx, dy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return (n * 0.5 + 0.5)


def save(kind, albedo, rough, height, strength):
    os.makedirs(OUT, exist_ok=True)
    a = np.clip(albedo, 0, 1); r = np.clip(rough, 0, 1)
    rgba = np.concatenate([a, r[..., None]], -1)
    Image.fromarray((rgba * 255).astype(np.uint8), "RGBA").save(os.path.join(OUT, f"{kind}_albedo.png"))
    nm = normal_from_height(height, strength)
    Image.fromarray((nm * 255).astype(np.uint8), "RGB").save(os.path.join(OUT, f"{kind}_normal.png"))
    print("wrote", kind)


def grey(v, tint=(1.0, 1.0, 1.0)):
    return v[..., None] * np.array(tint)[None, None, :]


def asphalt():
    # Texture covers 4 m: fine aggregate, darker tar patches, a few cracks, oil stains.
    grain = norm(noise(1.5, 0.2)); stones = (rng.random((N, N)) > 0.93) * rng.random((N, N))
    patch = norm(noise(180)); stain = np.clip((norm(noise(70)) - 0.72) * 4, 0, 1)
    _, edge, _ = cells(36, 0.9)
    crack = np.clip(1 - edge / 1.6, 0, 1) * (norm(noise(120)) > 0.62)
    v = 0.5 + (grain - 0.5) * 0.22 + stones * 0.18 - (patch - 0.5) * 0.18 - stain * 0.16 - crack * 0.3
    rough = 0.86 - stain * 0.35 + (grain - 0.5) * 0.08 - crack * 0.1
    h = grain * 0.6 + stones * 0.8 - crack * 2.0
    save("asphalt", grey(v), rough, h, 2.0)


def paving():
    # 4 m = 8 x 8 slabs of 50 cm with mortar joints, per-slab tone, chipped edges.
    t = 8; s = N // t
    yy, xx = np.mgrid[0:N, 0:N]
    row = yy // s
    xo = (xx + (row % 2) * (s // 2)) % N           # running bond
    col = xo // s
    jx = np.minimum(xo % s, s - xo % s); jy = np.minimum(yy % s, s - yy % s)
    j = np.minimum(jx, jy).astype(np.float32)
    chip = norm(noise(6)) * 4.0
    joint = np.clip(1 - (j - chip * 0.4) / 4.0, 0, 1)
    tone = rng.random((t + 1, t + 1))[row % t, col % t] - 0.5
    grain = norm(noise(2, 0.3)); wear = norm(noise(150))
    v = 0.55 + tone * 0.14 + (grain - 0.5) * 0.12 - joint * 0.32 - (wear - 0.5) * 0.12
    rough = 0.78 + (grain - 0.5) * 0.1 + joint * 0.15
    h = (1 - joint) * 1.0 + grain * 0.25 + tone * 0.2
    save("paving", grey(v), rough, h, 3.0)


def concrete():
    # 6 m: big cast slabs (expansion joints every 3 m), trowel streaks, stains.
    yy, xx = np.mgrid[0:N, 0:N]; s = N // 2
    j = np.minimum(np.minimum(xx % s, s - xx % s), np.minimum(yy % s, s - yy % s)).astype(np.float32)
    joint = np.clip(1 - j / 3.0, 0, 1)
    streak = norm(noise(30)) * 0.5 + norm(np.roll(noise(60), 0, 1)) * 0.5
    blot = norm(noise(90)); dots = (rng.random((N, N)) > 0.985) * 0.5
    v = 0.55 + (streak - 0.5) * 0.12 - (blot - 0.5) * 0.16 - joint * 0.3 - dots * 0.15
    rough = 0.82 - np.clip(blot - 0.7, 0, 1) * 0.6
    h = streak * 0.3 - joint * 1.2 + norm(noise(1.5)) * 0.3
    save("concrete", grey(v), rough, h, 2.0)


def grass():
    # 3 m: blade noise, clumps, worn dirt spots, keeps a green tint in the detail.
    blades = norm(noise(1.2, 0.1)); clump = norm(noise(40)); bare = np.clip((norm(noise(120)) - 0.7) * 3, 0, 1)
    g = 0.45 + (blades - 0.5) * 0.4 + (clump - 0.5) * 0.25
    col = grey(g, (0.92, 1.05, 0.9)) * (1 - bare[..., None]) + grey(0.5 + (blades - 0.5) * 0.2, (1.1, 0.95, 0.8)) * bare[..., None]
    save("grass", col, 0.95 - bare * 0.05, blades + clump * 0.5, 2.5)


def roof():
    # 4 m: gravel on bitumen with membrane seams.
    yy, _ = np.mgrid[0:N, 0:N]; s = N // 4
    seam = np.clip(1 - np.minimum(yy % s, s - yy % s) / 2.5, 0, 1)
    grav = norm(noise(2.5, 0.2)); pud = norm(noise(100))
    v = 0.5 + (grav - 0.5) * 0.35 - seam * 0.2 - (pud - 0.5) * 0.1
    save("roof", grey(v), 0.9 - seam * 0.2, grav - seam * 0.5, 2.5)


def macro():
    # Large-scale variation (one tile = 64 m): R = brightness, G = puddle mask, B = dirt.
    m = np.stack([norm(noise(220)), norm(noise(90)), norm(noise(140))], -1)
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray((m * 255).astype(np.uint8), "RGB").resize((512, 512), Image.BILINEAR).save(os.path.join(OUT, "macro.png"))
    print("wrote macro")


if __name__ == "__main__":
    for f in (asphalt, paving, concrete, grass, roof, macro):
        f()
