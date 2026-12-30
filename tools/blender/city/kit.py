"""Facade kit: real geometry for building walls (pear 2026-12-20).

The city used to paint windows onto flat boxes with tiny pixel textures
(stretched, blurry, windows in odd places, shop fronts as bright squares).
The kit turns those boxes into walls with real openings:

  - punched windows on a regular bay x storey grid, recessed into the wall
    (reveals), with a projecting sill and a glass pane at the back;
  - ribbon windows (offices) as recessed glazing bands split by mullions;
  - string courses (bands) as projecting ledges at storey lines;
  - a recessed front door with a canopy on the street side of houses;
  - shop fronts: piers, large recessed shop windows, a glass door and a
    sign fascia above;
  - UVs in metres everywhere (1 UV unit = 1 m), so world-scale textures
    never stretch.

How districts use it: nothing to change. core.fac_mat() / core.shop_pool()
register a Spec for the materials they make, and core.MB.box() sends any
box whose side material has a Spec here (if it is a plain box: no inset).
Custom facades can opt in with register(material, Spec(...)).

Materials made here are named for the Godot side
(scripts/city/city_look.gd matches the prefixes):
  K_Wall_<set>_<hex>   wall, <set> = plaster | brick | concrete_panels | concrete_wall
  K_Trim_<hex>         sills, bands, canopies, door surrounds
  K_Glass              window glass; vertex colour = per-window room seed
                       (R: room tint, G: light on/off, B: blinds)
  K_ShopGlass_<hex>    shop window glass, lit in the shop colour
  K_Door               door leaves
  K_Sign_<hex>         shop sign board (dark, in the shop colour)
  K_SignText_<hex>     glowing letters; UVs point into the sign atlas
                       (tools/textures/make_sign_atlas.py), cells per Spec.signs

Randomness uses its own generator seeded from the wall position, so turning
the kit on does not reshuffle any district layout.
"""
import math
import zlib
from dataclasses import dataclass, replace

import numpy as np

MAT = None          # core.mat, set by core
SIGNS = {"old": 0, "japan": 8, "china": 16, "furry": 24}   # first of 8 atlas cells
SPECS = {}          # bpy material -> Spec
_MATS = {}


@dataclass
class Spec:
    wall: tuple                        # sRGB 0..255
    glass: tuple = (40, 44, 56)
    bay: float = 3.0                   # target bay width, metres (fitted per wall)
    storey: float = 3.2                # target storey height, metres
    win: tuple = (0.3, 0.28, 0.7, 0.8)  # window (x0, y0, x1, y1) as fractions of a bay x storey cell, y from the bottom
    ribbon: bool = False               # glazing band per storey split by mullions
    arch: bool = False                 # arched window heads (chamfered)
    band: tuple = None                 # string course colour, or None
    balcony: tuple = None              # balcony slab colour, or None
    wall_set: str = "plaster"          # Godot texture set for the wall
    shop: bool = False                 # shop front instead of a house wall
    shop_light: tuple = (255, 206, 140)
    signs: str = "old"                 # which shop names (SIGNS)
    door: bool = True                  # front door on the street side at ground level
    lit: float = 0.3                   # share of windows with the light on
    bays: int = 0                      # if set, bay = box us / bays (texture tile layout)
    floors: int = 0                    # if set, storey = box vs / floors


def register(m, spec):
    SPECS[m] = spec
    return m


def hexc(c):
    return "%02x%02x%02x" % tuple(int(v) for v in c[:3])


def _m(name, **kw):
    if name not in _MATS:
        _MATS[name] = MAT(name, **kw)
    return _MATS[name]


def wall_mat(spec):
    return _m(f"K_Wall_{spec.wall_set}_{hexc(spec.wall)}", color=spec.wall, rough=0.85)


def trim_mat(c):
    return _m(f"K_Trim_{hexc(c)}", color=c, rough=0.7)


def glass_mat():
    return _m("K_Glass", color=(40, 44, 56), rough=0.08)


def shop_glass_mat(c):
    return _m(f"K_ShopGlass_{hexc(c)}", color=c, emit_color=c, emit=0.6, rough=0.08)


def door_mat():
    return _m("K_Door", color=(52, 40, 36), rough=0.6)


def sign_mat(c):
    """Unlit sign board: a deep shade of the shop colour."""
    c = tuple(int(16 + v * 0.13) for v in c[:3])
    return _m(f"K_Sign_{hexc(c)}", color=c, rough=0.5)


def sign_text_mat(c):
    return _m(f"K_SignText_{hexc(c)}", color=c, emit_color=c, emit=1.6, rough=0.4)


def lighter(c, t=0.18):
    return tuple(int(v + (255 - v) * t) for v in c[:3])


def darker(c, t=0.25):
    return tuple(int(v * (1 - t)) for v in c[:3])


def _rng(*xs):
    key = ",".join("%.2f" % x for x in xs).encode()
    return np.random.default_rng(zlib.crc32(key))


# --- geometry helpers ---------------------------------------------------------------
class Wall:
    """Local frame of one wall face: u along the wall, n outward, z up."""

    def __init__(self, b, p0, p1, z0):
        self.b = b
        self.p0 = np.array(p0[:2], float)
        d = np.array(p1[:2], float) - self.p0
        self.L = float(np.linalg.norm(d))
        self.u = d / max(self.L, 1e-6)
        self.n = np.array([self.u[1], -self.u[0]])       # outward for CCW footprints
        self.z0 = z0

    def P(self, s, z, depth=0.0):
        """Point at s metres along, height z (absolute), depth metres outward (+) / inward (-)."""
        q = self.p0 + self.u * s + self.n * depth
        return (float(q[0]), float(q[1]), float(z))

    def quad(self, s0, s1, z0, z1, m, depth=0.0, col=None, uv01=False):
        """Wall-parallel rectangle facing outward."""
        pts = [self.P(s0, z0, depth), self.P(s1, z0, depth), self.P(s1, z1, depth), self.P(s0, z1, depth)]
        uvs = [(0, 0), (1, 0), (1, 1), (0, 1)] if uv01 else [(s0, z0), (s1, z0), (s1, z1), (s0, z1)]
        self.b.face(pts, uvs, m, col)

    def reveal(self, s0, s1, z0, z1, depth, m):
        """The four inner faces of an opening (s0..s1, z0..z1), depth metres deep."""
        P = self.P
        # bottom (faces up), top (faces down), left (faces +u), right (faces -u)
        self.b.face([P(s0, z0, 0), P(s0, z0, -depth), P(s1, z0, -depth), P(s1, z0, 0)],
                    [(s0, 0), (s0, depth), (s1, depth), (s1, 0)], m)
        self.b.face([P(s1, z1, 0), P(s1, z1, -depth), P(s0, z1, -depth), P(s0, z1, 0)],
                    [(s1, 0), (s1, depth), (s0, depth), (s0, 0)], m)
        self.b.face([P(s0, z1, 0), P(s0, z1, -depth), P(s0, z0, -depth), P(s0, z0, 0)],
                    [(z1, 0), (z1, depth), (z0, depth), (z0, 0)], m)
        self.b.face([P(s1, z0, 0), P(s1, z0, -depth), P(s1, z1, -depth), P(s1, z1, 0)],
                    [(z0, 0), (z0, depth), (z1, depth), (z1, 0)], m)

    def ledge(self, s0, s1, z, h, out, m, full=False):
        """Projecting ledge (sill, band, canopy): front and top; underside and
        end caps only when full (canopies, balconies seen from below)."""
        P = self.P
        self.b.face([P(s0, z, out), P(s1, z, out), P(s1, z + h, out), P(s0, z + h, out)],
                    [(s0, z), (s1, z), (s1, z + h), (s0, z + h)], m)
        self.b.face([P(s0, z + h, out), P(s1, z + h, out), P(s1, z + h, 0), P(s0, z + h, 0)],
                    [(s0, 0), (s1, 0), (s1, out), (s0, out)], m)
        if not full:
            return
        self.b.face([P(s0, z, 0), P(s1, z, 0), P(s1, z, out), P(s0, z, out)],
                    [(s0, 0), (s1, 0), (s1, out), (s0, out)], m)
        for s, sgn in ((s0, -1), (s1, 1)):   # end caps
            pts = [P(s, z, 0), P(s, z, out), P(s, z + h, out), P(s, z + h, 0)]
            self.b.face(pts if sgn > 0 else pts[::-1], [(0, z), (out, z), (out, z + h), (0, z + h)], m)


def _window_cols(L, bay, margin):
    n = int(max(0, math.floor((L - 2 * margin) / bay + 0.35)))
    if n == 0:
        return 0, 0.0, 0.0
    bw = (L - 2 * margin) / n
    return n, bw, margin


def bay_lines(side, L, us=None):
    """Positions (metres along a wall of length L) of the lines between the
    window bays that kit.box will cut for material `side`, so columns,
    pilasters and downpipes can sit between windows instead of over them.
    Empty if the material has no kit Spec or the wall gets no windows."""
    spec = SPECS.get(side)
    if spec is None or spec.shop:
        return []
    bay = max(1.6, us / spec.bays) if (spec.bays and us) else spec.bay
    n, bw, mg = _window_cols(L, bay, 0.6 if L > 6 else 0.35)
    return [mg + k * bw for k in range(n + 1)] if n else []


def bay_gap(side, L, us=None):
    """Wall width left between two neighbouring windows (metres)."""
    spec = SPECS.get(side)
    lines = bay_lines(side, L, us)
    if len(lines) < 2:
        return 0.0
    bw = lines[1] - lines[0]
    return bw * (1.0 - (spec.win[2] - spec.win[0]))


# --- house wall -----------------------------------------------------------------------
def house_wall(w, z0, h, spec, front):
    """One wall face with windows; `front` = street side (gets the door)."""
    b = w.b
    wm, tm = wall_mat(spec), trim_mat(spec.band or lighter(spec.wall))
    gm = glass_mat()
    if w.L < 2.2 or h < 2.0:
        w.quad(0, w.L, z0, z0 + h, wm)
        return
    nf = max(1, int(math.floor(h / spec.storey + 0.3)))
    fh = h / nf
    n, bw, mg = _window_cols(w.L, spec.bay, 0.6 if w.L > 6 else 0.35)
    if n == 0:
        w.quad(0, w.L, z0, z0 + h, wm)
        return
    x0, y0, x1, y1 = spec.win
    if spec.ribbon:
        x0, x1 = 0.03, 0.97
    depth = 0.16 if spec.ribbon else 0.22
    door_col = n // 2 if (front and spec.door and z0 < 0.5 and fh >= 2.6) else -1
    rng = _rng(w.p0[0], w.p0[1], z0)
    for f in range(nf):
        fz = z0 + f * fh
        openings = []
        for k in range(n):
            s0, s1 = mg + (k + x0) * bw, mg + (k + x1) * bw
            if f == 0 and k == door_col:
                dw = min(1.4, bw * 0.6)
                openings.append(("door", mg + (k + 0.5) * bw - dw / 2, mg + (k + 0.5) * bw + dw / 2, fz, fz + min(2.4, fh * 0.82)))
            else:
                openings.append(("win", s0, s1, fz + y0 * fh, fz + y1 * fh))
        # wall around the openings of this storey: below, above, between
        lo = min(o[3] for o in openings)
        hi = max(o[4] for o in openings)
        if lo > fz + 1e-3:
            w.quad(0, w.L, fz, lo, wm)
        if hi < fz + fh - 1e-3:
            w.quad(0, w.L, hi, fz + fh, wm)
        edges = [0.0] + [v for o in openings for v in (o[1], o[2])] + [w.L]
        for i in range(0, len(edges), 2):
            if edges[i + 1] - edges[i] > 1e-3:
                w.quad(edges[i], edges[i + 1], lo, hi, wm)
        for kind, s0, s1, a0, a1 in openings:
            # fill wall between this opening's height and the storey band span
            if a0 > lo + 1e-3:
                w.quad(s0, s1, lo, a0, wm)
            if a1 < hi - 1e-3:
                w.quad(s0, s1, a1, hi, wm)
            if kind == "door":
                w.reveal(s0, s1, a0, a1, 0.35, tm)
                w.quad(s0, s1, a0, a1, door_mat(), depth=-0.35)
                w.ledge(s0 - 0.35, s1 + 0.35, a1 + 0.15, 0.12, 0.7, tm, full=True)      # canopy
                continue
            w.reveal(s0, s1, a0, a1, depth, wm)
            r = rng.random(3)
            lit = 1.0 if r[1] < spec.lit else 0.0
            w.quad(s0, s1, a0, a1, gm, depth=-depth, col=(float(r[0]), lit, float(r[2]), 1.0), uv01=True)
            if not spec.ribbon:
                w.ledge(s0 - 0.08, s1 + 0.08, a0 - 0.08, 0.08, 0.09, tm)    # sill
                if spec.arch:
                    w.ledge(s0 - 0.1, s1 + 0.1, a1, 0.18, 0.06, tm)         # head / keystone band
        if spec.band and f > 0:
            w.ledge(0, w.L, fz - 0.12, 0.24, 0.1, tm)
        if spec.balcony and f > 0 and not spec.ribbon:
            for kind, s0, s1, a0, a1 in openings:
                if kind == "win":
                    bm = trim_mat(spec.balcony)
                    w.ledge(s0 - 0.3, s1 + 0.3, fz - 0.05, 0.12, 0.9, bm, full=True)
                    w.ledge(s0 - 0.3, s1 + 0.3, fz + 0.07, 0.9, 0.04, bm)   # parapet (thin)
                    w.quad(s0 - 0.3, s1 + 0.3, fz + 0.07, fz + 0.97, bm, depth=0.9)


# --- shop front --------------------------------------------------------------------------
def shop_wall(w, z0, h, spec, front):
    b = w.b
    body = Spec(wall=spec.wall, wall_set="plaster", storey=max(h, 2.6), bay=3.4,
                win=(0.24, 0.3, 0.76, 0.76), door=False, lit=0.35)
    wm, tm = wall_mat(body), trim_mat((60, 58, 64))
    if not front:
        house_wall(w, z0, h, body, False)      # side and back walls: plain stone with windows
        return
    if w.L < 3.0:
        w.quad(0, w.L, z0, z0 + h, wm)
        return
    sign_h = min(0.9, h * 0.22)
    top = z0 + h - sign_h - 0.15
    bot = z0 + 0.45
    n = max(1, int(round(w.L / 4.2)))
    pier = 0.45
    bw = (w.L - pier) / n
    rng = _rng(w.p0[0], w.p0[1], z0, 7)
    door_k = int(rng.integers(n))
    light = spec.shop_light
    gm = shop_glass_mat(light)
    w.quad(0, w.L, z0 + h - 0.15, z0 + h, wm)
    for k in range(n):
        s0, s1 = pier + k * bw, pier + (k + 1) * bw - pier
        w.quad(s0 - pier, s0, z0, top, wm)                                 # pier
        if k == door_k:
            dw = min(1.6, (s1 - s0) * 0.45)
            ds0 = (s0 + s1) / 2 - dw / 2
            # shop window left and right of the door, door down to the ground
            for a, c in ((s0, ds0), (ds0 + dw, s1)):
                if c - a > 0.2:
                    w.quad(a, c, z0, bot, wm)
                    w.reveal(a, c, bot, top, 0.3, tm)
                    w.quad(a, c, bot, top, gm, depth=-0.3, col=(float(rng.random()), 1.0, 0.0, 1.0), uv01=True)
            w.reveal(ds0, ds0 + dw, z0, top, 0.45, tm)
            w.quad(ds0, ds0 + dw, z0, top, gm, depth=-0.45, col=(float(rng.random()), 1.0, 0.0, 1.0), uv01=True)
        else:
            w.quad(s0, s1, z0, bot, wm)                                    # stall riser
            w.reveal(s0, s1, bot, top, 0.3, tm)
            w.quad(s0, s1, bot, top, gm, depth=-0.3, col=(float(rng.random()), 1.0, float(rng.random()) * 0.5, 1.0), uv01=True)
    w.quad(w.L - pier, w.L, z0, top, wm)
    # sign board across the front, slightly proud, with a glowing shop name
    # every few windows
    w.quad(0, w.L, top, z0 + h - 0.15, wm)
    w.ledge(0.2, w.L - 0.2, top + 0.05, sign_h, 0.12, sign_mat(light), full=True)
    th = sign_h * 0.92
    tw = th * 4.0                               # atlas cells are 4:1
    nt = max(1, int(w.L // 9.0))
    first = int(rng.integers(8))
    for k in range(nt):
        sc = w.L * (k + 0.5) / nt
        t = min(tw, w.L / nt - 0.6)
        zc, hh = top + 0.05 + sign_h / 2, t / 8.0
        cell = SIGNS[spec.signs] + (first + k * 3) % 8
        u0, v1 = (cell % 2) / 2.0, 1.0 - (cell // 2) / 16.0
        b.face([w.P(sc - t / 2, zc - hh, 0.14), w.P(sc + t / 2, zc - hh, 0.14),
                w.P(sc + t / 2, zc + hh, 0.14), w.P(sc - t / 2, zc + hh, 0.14)],
               [(u0, v1 - 1 / 16), (u0 + 0.5, v1 - 1 / 16), (u0 + 0.5, v1), (u0, v1)], sign_text_mat(light))


# --- entry point from MB.box ---------------------------------------------------------------
def box(b, x, y, z0, w, d, h, ang, side, top, us, vs, tile_top, front_side=0):
    """Replacement for MB.box when `side` has a Spec. front_side = index of
    the street-facing side (box side 0 = local -y, which the districts use
    as the street front)."""
    spec = SPECS[side]
    if spec.bays and us:
        spec = replace(spec, bay=max(1.6, us / spec.bays))
    if spec.floors and vs:
        spec = replace(spec, storey=max(2.6, vs / spec.floors))
    ca, sa = math.cos(ang), math.sin(ang)
    loc = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    B = [(x + lx * ca - ly * sa, y + lx * sa + ly * ca) for lx, ly in loc]
    for i in range(4):
        wall = Wall(b, B[i], B[(i + 1) % 4], z0)
        (shop_wall if spec.shop else house_wall)(wall, z0, h, spec, i == front_side)
    if top is not False:
        T = [(px, py, z0 + h) for px, py in B]
        b.face(T, [(a / tile_top, c / tile_top) for a, c in loc], top or wall_mat(spec))
