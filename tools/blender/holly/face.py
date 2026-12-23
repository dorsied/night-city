"""Shapes the CC0 base head into Holly: narrow oval, high cheekbones, small pointed chin,
short upturned nose, large half-lidded eyes and a lopsided smirk."""
import numpy as np

EYE = np.array([0.0329, -0.1215, 1.5344]); EYE_R = 0.012
EYE_SCALE = 1.36
UP = 1.0

# (x, z) on the front of the base face -> displacement (dx, dy, dz) in mm. y < 0 is forward.
MARKS = [
    # centre line
    (0, 1.640, 0, 0, 0), (0, 1.60, 0, 1, 0), (0, 1.565, 0, 0.5, 0), (0, 1.541, 0, 1.5, 0), (0, 1.527, 0, 1.5, 1.5),
    (0, 1.5133, 0, 3.6, 3), (0, 1.5024, 0, 5.0, 4.4), (0, 1.4922, 0, 4.0, 4.0), (0, 1.485, 0, 1.0, 2.8),
    (0, 1.4725, 0, -1.0, 2.4), (0, 1.466, 0, 0.0, 1.8), (0, 1.459, 0, -1.0, 1.8), (0, 1.450, 0, 0.5, -0.5),
    (0, 1.438, 0, -2.0, -1.0), (0, 1.428, 0, -3.0, -3.0),
    # nose wings, narrower
    (0.0165, 1.497, -4.8, 1.5, 3.4), (0.009, 1.502, -1.8, 2.0, 3.6), (0.010, 1.520, -1.5, 1.0, 1.0),
    # mouth corners: smaller mouth, slightly raised
    (0.024, 1.4645, -4.6, -0.5, 1.8), (0.012, 1.473, -1.0, -1.0, 1.2), (0.012, 1.459, -1.5, -1.0, 0.2),
    # chin and jaw: tapered to a point
    (0.014, 1.431, -3.4, -1.0, -1.5), (0.026, 1.434, -8.4, 0.5, 0.8), (0.040, 1.447, -12.0, 1.5, 2.0),
    (0.052, 1.462, -12.0, 1.5, 2.0), (0.060, 1.480, -8.0, 0, 1), (0.035, 1.470, -4.5, 1.5, 0.5),
    # cheekbones: high and forward, hollow below
    (0.052, 1.511, 0.5, -2.0, 2.5), (0.040, 1.503, 0, -2.2, 2.5), (0.045, 1.488, -3.0, 1.5, 1.0),
    # brow and temples
    (0.030, 1.556, 0.5, 1.0, 1.0), (0.050, 1.553, 0.5, 0.5, 2.5), (0.066, 1.560, -2.0, 0, 0), (0.060, 1.60, -1.5, 0, 0),
    (0.045, 1.60, -0.5, 0, 0), (0.014, 1.552, 0, 1.0, -0.5),
    # eye corners: up-swept outer corner
    (0.0215, 1.5325, -0.8, 0, -0.6), (0.0452, 1.5335, 2.4, 0, 2.2),
]
# fixed or side points given as full 3D (x, y, z, dx, dy, dz)
SIDE = [
    (0.072, -0.03, 1.462, -7.5, -2, 4), (0.060, -0.075, 1.450, -11.5, 0, 2.5), (0.05, -0.02, 1.43, -8, 0, 0),
    (0.085, -0.03, 1.51, -5, 0, 1), (0.078, -0.05, 1.56, -1.5, 0, 0), (0.0, 0.055, 1.55, 0, 0, 0), (0.06, 0.03, 1.55, 0, 0, 0),
    (0.03, -0.09, 1.42, -3, -1, 1), (0, -0.10, 1.419, 0, -2, -1.5), (0, -0.0835, 1.40, 0, 1, 0),
    (0.055, -0.03, 1.40, -9, 0, 0), (0.0, 0.04, 1.42, 0, -4, 0), (0.05, 0.02, 1.41, -9, -2, 0),
    (0.09, -0.03, 1.33, 0, 0, 0), (0, -0.09, 1.34, 0, 0, 0), (0, 0.05, 1.34, 0, 0, 0), (0.06, 0.03, 1.35, 0, 0, 0), (0.06, -0.06, 1.35, 0, 0, 0),
]


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def field(front_y):
    """Biharmonic RBF through mirrored landmarks. front_y(x, z) gives the surface depth."""
    P, D = [], []
    pts = [(x, front_y(x, z), z, dx, dy, dz) for x, z, dx, dy, dz in MARKS] + SIDE
    for x, y, z, dx, dy, dz in pts:
        P.append((x, y, z)); D.append((dx, dy, dz))
        if x > 1e-6: P.append((-x, y, z)); D.append((-dx, dy, dz))
    P, D = np.array(P, float), np.array(D, float) / 1000
    n = len(P)
    K = np.linalg.norm(P[:, None] - P[None], axis=2) + np.eye(n) * 1e-5
    Q = np.c_[np.ones(n), P]
    A = np.block([[K, Q], [Q.T, np.zeros((4, 4))]])
    W = np.linalg.solve(A, np.r_[D, np.zeros((4, 3))])
    def f(v):
        out = np.empty_like(v)
        for i in range(0, len(v), 4000):
            q = v[i:i + 4000]
            out[i:i + 4000] = np.linalg.norm(q[:, None] - P[None], axis=2) @ W[:n] + np.c_[np.ones(len(q)), q] @ W[n:]
        return out
    return f


CLOSE = 0.0032


def lower_lip(v):
    """Base vertices below the mouth slit (measured on the unshaped mesh)."""
    return v[:, 2] < 1.4662 - .0016 * (v[:, 0] / .024) ** 2


def shape(v, front_y):
    """v: base vertices. Returns shaped vertices plus the two eye centres and radius."""
    low = lower_lip(v); v = v.copy(); f = field(front_y)
    w = smooth(1.335, 1.375, v[:, 2])[:, None]
    centres = np.array([EYE, EYE * (-1, 1, 1)])
    head = np.where(w[:, 0] > 0)[0]
    v[head] += f(v[head]) * w[head]
    ce = centres + f(centres)
    for s, c in zip((1, -1), ce):
        d = v - c; r = np.linalg.norm(d, axis=1)
        k = 1 - smooth(0.0135, 0.031, r)
        v += d * (k * (EYE_SCALE - 1))[:, None]                     # larger eyes
        # half lids: slide the upper lid down over the ball
        d = v - c; r = np.linalg.norm(d, axis=1)
        up = smooth(0.0, 0.0045, d[:, 2]) * (1 - smooth(0.0165, 0.0255, r)) * (d[:, 1] < 0.004)
        a = 0.265 * up
        y, z = d[:, 1].copy(), d[:, 2].copy()
        v[:, 1] = c[1] + y * np.cos(a) - z * np.sin(a)
        v[:, 2] = c[2] + z * np.cos(a) + y * np.sin(a)
        lo = smooth(0.0, 0.004, -d[:, 2]) * (1 - smooth(0.0165, 0.0255, r)) * (d[:, 1] < 0.004)
        v[:, 2] += 0.0009 * lo
    # close the lips: only the lower lip (found by its upward facing rim) moves
    m = (np.abs(v[:, 0]) < .022) & (v[:, 1] < -.11)
    v[:, 2] += CLOSE * m * np.exp(-((v[:, 2] - 1.4665) / .0050) ** 2) * low
    # smirk: her left mouth corner lifts, with the cheek following
    c = np.array([0.0215, front_y(0.021, 1.4655), 1.4665])
    g = np.exp(-(np.linalg.norm(v - c, axis=1) / 0.0115) ** 2)
    v += g[:, None] * np.array([0.0014, 0.0004, 0.0034])
    c = np.array([-0.0215, c[1], 1.4665])
    g = np.exp(-(np.linalg.norm(v - c, axis=1) / 0.010) ** 2)
    v += g[:, None] * np.array([0, 0.0002, 0.0008])
    return v, ce, EYE_R * EYE_SCALE
