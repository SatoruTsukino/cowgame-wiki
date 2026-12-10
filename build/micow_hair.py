"""Generate clean flat-faceted low-poly hair meshes for HatsuneMiCow (MiCu2, MiCu3, MiCu9)
and patch meshes.txt + coats.json in-place.
"""
import base64
import gzip
import json
import math
import os
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sweep_tube(pts, radii, sides=6, mirror_x=False):
    """Sweep a faceted tube along 3D centerline points, ending at a sharp tip (last radius = 0)."""
    pts = [np.array(p, dtype=np.float32) for p in pts]
    if mirror_x:
        pts = [np.array([-p[0], p[1], p[2]], dtype=np.float32) for p in pts]
    rings = []
    for i, p in enumerate(pts):
        rx, rz = radii[i]
        if rx == 0 and rz == 0:
            rings.append(None)
            continue
        if i == 0:
            t = pts[1] - pts[0]
        elif i == len(pts) - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        t = t / (np.linalg.norm(t) + 1e-8)
        up = np.array([0.0, 0.0, 1.0], dtype=np.float32)
        if abs(np.dot(t, up)) > 0.9:
            up = np.array([1.0, 0.0, 0.0], dtype=np.float32)
        b1 = np.cross(t, up)
        b1 /= np.linalg.norm(b1) + 1e-8
        b2 = np.cross(t, b1)
        ring = []
        for s in range(sides):
            a = 2.0 * math.pi * s / sides + 0.35
            ring.append(p + b1 * (math.cos(a) * rx) + b2 * (math.sin(a) * rz))
        rings.append(ring)

    tris = []
    # Cap start
    c0 = pts[0]
    r0 = rings[0]
    for s in range(sides):
        s1 = (s + 1) % sides
        tris.append((c0, r0[s1], r0[s]) if not mirror_x else (c0, r0[s], r0[s1]))

    for i in range(len(pts) - 1):
        ra, rb = rings[i], rings[i + 1]
        if rb is None:
            tip = pts[i + 1]
            for s in range(sides):
                s1 = (s + 1) % sides
                tris.append((ra[s], ra[s1], tip) if not mirror_x else (ra[s1], ra[s], tip))
        else:
            for s in range(sides):
                s1 = (s + 1) % sides
                if not mirror_x:
                    tris.append((ra[s], ra[s1], rb[s1]))
                    tris.append((ra[s], rb[s1], rb[s]))
                else:
                    tris.append((ra[s1], ra[s], rb[s1]))
                    tris.append((ra[s], rb[s], rb[s1]))
    return tris


def make_twintail(mirror_x=False):
    main_pts = [
        (-1.42, 2.75, -3.65),
        (-1.95, 3.05, -3.30),
        (-2.45, 2.45, -2.85),
        (-2.65, 1.30, -2.35),
        (-2.60, 0.05, -1.85),
        (-2.40, -1.15, -1.35),
        (-2.15, -2.28, -0.75),
    ]
    main_rad = [(0.20, 0.20), (0.40, 0.44), (0.50, 0.54), (0.48, 0.54), (0.40, 0.46), (0.24, 0.28), (0.0, 0.0)]

    inner_pts = [
        (-1.42, 2.65, -3.60),
        (-1.82, 2.55, -3.15),
        (-2.08, 1.40, -2.55),
        (-2.02, 0.10, -2.05),
        (-1.85, -1.35, -1.55),
    ]
    inner_rad = [(0.16, 0.16), (0.28, 0.30), (0.30, 0.34), (0.22, 0.26), (0.0, 0.0)]

    return sweep_tube(main_pts, main_rad, sides=6, mirror_x=mirror_x) + sweep_tube(inner_pts, inner_rad, sides=5, mirror_x=mirror_x)


def prism_bang(x0, x1, tip_x, tip_y, root_y=2.24, root_z=-5.44, mid_z=-5.56):
    """One 3D faceted bang wedge hanging down from forehead."""
    xm = 0.5 * (x0 + x1)
    ym = 0.55 * root_y + 0.45 * tip_y
    f0 = np.array([x0, root_y, root_z], np.float32)
    f1 = np.array([x1, root_y, root_z], np.float32)
    fm = np.array([xm, ym, mid_z], np.float32)
    b0 = np.array([x0, root_y, root_z + 0.16], np.float32)
    b1 = np.array([x1, root_y, root_z + 0.16], np.float32)
    tip = np.array([tip_x, tip_y, root_z - 0.04], np.float32)
    return [
        (f0, fm, f1),
        (f0, tip, fm),
        (fm, tip, f1),
        (b0, b1, tip),
        (f0, b0, tip),
        (f1, tip, b1),
        (f0, f1, b1),
        (f0, b1, b0),
    ]


def make_fringe():
    tris = []
    # Faceted crown cap over top of head (X: -1.20..1.20, Z: -5.46..-4.15, Y: 2.18..2.46)
    xs = [-1.20, -0.60, 0.0, 0.60, 1.20]
    zs = [-5.46, -5.05, -4.60, -4.15]
    top_y = [
        [2.20, 2.26, 2.28, 2.26, 2.20],
        [2.28, 2.42, 2.46, 2.42, 2.28],
        [2.26, 2.40, 2.44, 2.40, 2.26],
        [2.18, 2.24, 2.26, 2.24, 2.18],
    ]
    bot_y = 2.15
    for r in range(len(zs) - 1):
        for c in range(len(xs) - 1):
            p00 = np.array([xs[c], top_y[r][c], zs[r]], np.float32)
            p10 = np.array([xs[c + 1], top_y[r][c + 1], zs[r]], np.float32)
            p01 = np.array([xs[c], top_y[r + 1][c], zs[r + 1]], np.float32)
            p11 = np.array([xs[c + 1], top_y[r + 1][c + 1], zs[r + 1]], np.float32)
            tris.append((p00, p01, p11))
            tris.append((p00, p11, p10))
    # Back & side skirts of cap
    for c in range(len(xs) - 1):
        p0 = np.array([xs[c], top_y[-1][c], zs[-1]], np.float32)
        p1 = np.array([xs[c + 1], top_y[-1][c + 1], zs[-1]], np.float32)
        b0 = np.array([xs[c], bot_y, zs[-1]], np.float32)
        b1 = np.array([xs[c + 1], bot_y, zs[-1]], np.float32)
        tris.append((p0, b0, b1))
        tris.append((p0, b1, p1))
    for r in range(len(zs) - 1):
        # Left (-X)
        p0 = np.array([xs[0], top_y[r][0], zs[r]], np.float32)
        p1 = np.array([xs[0], top_y[r + 1][0], zs[r + 1]], np.float32)
        b0 = np.array([xs[0], bot_y, zs[r]], np.float32)
        b1 = np.array([xs[0], bot_y, zs[r + 1]], np.float32)
        tris.append((p0, b0, b1))
        tris.append((p0, b1, p1))
        # Right (+X)
        p0 = np.array([xs[-1], top_y[r][-1], zs[r]], np.float32)
        p1 = np.array([xs[-1], top_y[r + 1][-1], zs[r + 1]], np.float32)
        b0 = np.array([xs[-1], bot_y, zs[r]], np.float32)
        b1 = np.array([xs[-1], bot_y, zs[r + 1]], np.float32)
        tris.append((p0, p1, b1))
        tris.append((p0, b1, b0))

    # 5 pointed bangs across forehead
    bangs = [
        (-1.18, -0.76, -1.00, 1.72),
        (-0.80, -0.22, -0.48, 1.66),
        (-0.26, 0.26, 0.02, 1.76),
        (0.22, 0.80, 0.50, 1.68),
        (0.76, 1.18, 1.00, 1.74),
    ]
    for x0, x1, tx, ty in bangs:
        tris.extend(prism_bang(x0, x1, tx, ty))
    return tris


def to_local_pack(tris, cf_pos, sz):
    """Convert world-space triangles to flat-shaded (non-indexed) packed buffers."""
    cx, cy, cz = cf_pos
    sx, sy, szz = sz
    pts = np.array([v for tri in tris for v in tri], dtype=np.float32)
    pts[:, 0] = (pts[:, 0] - cx) / sx
    pts[:, 1] = (pts[:, 1] - cy) / sy
    pts[:, 2] = (pts[:, 2] - cz) / szz
    n = len(pts)
    uv = np.zeros((n, 2), dtype=np.float32)
    idx = np.arange(n, dtype=np.uint16)
    return pts, uv, idx


def main():
    coats_path = os.path.join(ROOT, "coats.json")
    meshes_path = os.path.join(ROOT, "meshes.txt")
    d = json.load(open(coats_path))
    raw = gzip.decompress(base64.b64decode(open(meshes_path).read()))

    replacements = {
        "union:MiCu2|2.423,1.145,1.473": to_local_pack(make_fringe(), (-0.438, 2.286, -4.541), (2.423, 1.145, 1.473)),
        "union:MiCu3|2.013,5.599,3.769": to_local_pack(make_twintail(False), (-1.371, 2.358, -3.846), (2.013, 5.599, 3.769)),
        "union:MiCu9|2.013,5.599,3.769": to_local_pack(make_twintail(True), (1.371, 2.358, -3.846), (2.013, 5.599, 3.769)),
    }

    chunks = []
    off = 0
    def add(b):
        nonlocal off
        o = off
        chunks.append(b)
        off += len(b)
        pad = (4 - len(b) % 4) % 4
        if pad:
            chunks.append(b"\0" * pad)
            off += pad
        return o

    new_mesh = {}
    for mid, m in d["mesh"].items():
        if mid in replacements:
            pos, uv, idx = replacements[mid]
            new_mesh[mid] = {
                "p": add(pos.tobytes()),
                "n": int(len(pos)),
                "u": add(uv.tobytes()),
                "i": add(idx.tobytes()),
                "c": int(len(idx)),
                "w": 2,
            }
            print("replaced", mid, "verts", len(pos), "tris", len(idx) // 3)
        else:
            p_b = raw[m["p"] : m["p"] + m["n"] * 12]
            u_b = raw[m["u"] : m["u"] + m["n"] * 8]
            i_b = raw[m["i"] : m["i"] + m["c"] * m["w"]]
            new_mesh[mid] = {
                "p": add(p_b),
                "n": m["n"],
                "u": add(u_b),
                "i": add(i_b),
                "c": m["c"],
                "w": m["w"],
            }

    d["mesh"] = new_mesh
    json.dump(d, open(coats_path, "w"), separators=(",", ":"))
    gz = gzip.compress(b"".join(chunks), compresslevel=9)
    b64 = base64.b64encode(gz).decode("ascii")
    open(meshes_path, "w").write(b64)
    print("wrote coats.json", os.path.getsize(coats_path), "meshes.txt", os.path.getsize(meshes_path))


if __name__ == "__main__":
    main()
