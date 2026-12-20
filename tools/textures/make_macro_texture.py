"""Generates assets/textures/ground/macro.png, the large-scale variation map the
ground shader (assets/shaders/ground.gdshader) samples once per 64 m to break
up texture tiling: R = brightness drift, G = puddle mask, B = dirt.

    python3 tools/textures/make_macro_texture.py

Periodic FFT noise, so the map tiles.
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
    spec = np.exp(-(FR * scale) ** 2) * (FR + 1e-6) ** (-rough * 0.5)
    spec[0, 0] = 0
    w = np.fft.ifft2(np.fft.fft2(rng.standard_normal((N, N))) * spec).real
    w -= w.min()
    return w / w.max()


if __name__ == "__main__":
    m = np.stack([noise(220), noise(90), noise(140)], -1)
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray((m * 255).astype(np.uint8), "RGB").resize((512, 512), Image.BILINEAR).save(os.path.join(OUT, "macro.png"))
    print("wrote macro.png")
