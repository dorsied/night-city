"""What each part is painted with: colour, stroke direction, stroke passes and baked light."""
import numpy as np
import paint as Q


def specs(eye, head_y):
    N = Q.noisy; hat = Q.around(0, head_y); body = Q.around(0, 0)
    green = N("2b6148", "1b4038", 20, .8); leather = N("87502f", "4f2a20", 26)
    # passes: (stroke length, width in metres, coverage, opacity)
    big = [(.045, .015, 4, .95), (.024, .008, 3, .7)]; small = [(.030, .009, 4, .95), (.015, .0045, 3, .7)]
    s = {
        "base_body": (lambda g: Q.skin_base(g, eye), Q.facef, [(.030, .013, 4, .9), (.015, .0062, 3.2, .62), (.0075, .0030, 1.6, .40)], .62),
        "Poncho": (Q.plaid, Q.vert, [(.050, .016, 4, .95), (.026, .008, 3.4, .72)], .85),
        "Fur": (Q.fur_col, Q.vert, [(.026, .009, 4, .95), (.020, .0045, 3.5, .8)], .8),
        "Pants": (Q.pants_col, Q.vert, [(.070, .020, 4, .95), (.036, .010, 3, .7)], .85),
        "Shirt": (green, Q.vert, big, .85), "ShirtCollar": (green, body, [(.035, .011, 4, .95), (.018, .006, 3, .7)], .85),
        "Hair": (Q.hair_col, Q.vert, [(.050, .0085, 4, .95), (.036, .0040, 4, .8)], .55),
        "HatCrown": (N("7d4f39", "553128", 14, .85), hat, [(.050, .015, 4, .95), (.028, .007, 3.2, .7)], .85),
        "HatBrim": (N("7a4c37", "523028", 14, .85), hat, [(.055, .014, 4, .95), (.030, .007, 3.2, .7)], .85),
        "HatBand": (N("d3a566", "a06a3c", 22), hat, [(.030, .007, 4, .95), (.016, .004, 3, .6)], .8),
        "Boot": (N("8c5230", "5a2f22", 22), Q.facef, [(.035, .012, 4, .95), (.018, .006, 3, .7)], .85),
        "Sole": (N("3a2420", "22161a", 20), Q.facef, [(.020, .007, 4, .95)], .7),
        "Grip": (N("6b2f20", "3a1818", 40), Q.vert, [(.020, .005, 4, .95)], .7),
        "Revolver": (N("8d949f", "4c5162", 40), Q.vert, [(.018, .005, 4, .95), (.008, .0025, 3, .6)], .95),
        "Buckles": (N("b9b2a4", "6d6a72", 60), Q.vert, [(.010, .004, 4, .95)], .9),
        "Cartridges": (N("d2a04a", "8b5a26", 80), Q.vert, [(.010, .003, 4, .95)], .9),
        "Lashes": (lambda g: np.broadcast_to(Q.hexc("150f1a"), g["P"].shape) * 1.0, Q.vert, [(.006, .003, 3, 1)], 0),
    }
    for k in ("Belt", "ThighStrap", "Loops"): s[k] = (leather, body, small, .9)
    s["Holster"] = (leather, Q.vert, small, .9)
    return s


def paint_atlas(ob, size, bvh, eye, head_y):
    """Paints one atlas and returns it as an (size, size, 3) float array, bottom row first."""
    S = specs(eye, head_y); hit, G = Q.raster(ob, size, Q.corner(ob)); P = G["P"]
    gx = np.linalg.norm(np.diff(P, axis=1, append=P[:, -1:]), axis=2); gy = np.linalg.norm(np.diff(P, axis=0, append=P[-1:]), axis=2)
    G["area"] = np.clip(gx, 1e-6, .004) * np.clip(gy, 1e-6, .004)
    img = np.zeros((size, size, 3)); ids = np.round(G["I"][..., 0]).astype(int)
    for i, m in enumerate(ob.data.materials):
        name = m.name.removeprefix("p_"); col, flow, passes, lit = S[name]; mask = hit & (ids == i); yy, xx = np.nonzero(mask); skin = name == "base_body"
        if len(yy) == 0: continue
        g = {k: G[k][yy, xx] for k in "PNCAFI"}
        img[yy, xx] = Q.light(col(g), g["N"].astype(float), np.full(len(yy), .8), g["C"][:, 0] * (not skin), lit)
        for j, (l, w, d, o) in enumerate(passes):
            fine = mask & (G["F"][..., 2] > 1.42) if skin and j == 2 else mask                 # finest strokes only on the head
            Q.strokes(img, hit, G, fine, col, flow, l, w, d, o, bvh, lit, seed=i * 10 + j, soft=skin, floor=.38 if name in ("Poncho", "Pants") else 0)
    if "base_body" in [m.name.removeprefix("p_") for m in ob.data.materials]: Q.skin_detail(img, hit, G, eye)
    else: img = Q.mix((img @ [.3, .55, .15])[..., None] * np.ones(3), img, .80)                 # muted, vintage cloth and leather
    return Q.pad(img, hit)
