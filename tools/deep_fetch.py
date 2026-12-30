"""Pieces of the sea floor for the 3D dives in the story of the sea floor (test/deep.js; Freegrass, 30 December 2026: "The sea floor story needs a remake. That can be done much better"). By hand, once, in the test lane. NOAA NCEI ETOPO 2022, 15 arc seconds (public domain); the Mariana Trench from GEBCO 2020 (public domain), because ETOPO misses the Challenger Deep there: 10,581 metres at the deepest, GEBCO has 10,952.
Every piece is a square on a map of its own (Lambert azimuthal equal-area round its middle, so nothing is stretched), up = north in the middle, 1024 by 1024. stories/deep/<name>.webp, lossless: red * 256 + green = height in metres + 11,500. deep.json: middle, half the width in km, lowest and highest point; ridge has crack too: the valley in the middle of the ridge, the path from north to south that stays lowest in the highest zone (tools/deep_crack.py)."""
import subprocess, json, base64, io, os, sys, numpy as np, netCDF4
from scipy import ndimage as nd
from PIL import Image
N = 1024; R = 6371.0072; D2 = np.pi / 180
PLACE = {"mariana": (143.9, 12.7, 330), "hawaii": (-157.1, 20.7, 380), "iceland": (-23.5, 62.6, 520), "ridge": (-43.5, 27.5, 400), "zhemchug": (-174.8, 58.2, 230), "pole": (0, 90, 1560)}
out, info = {}, {}
for name, (lo0, la0, half) in PLACE.items():
    if sys.argv[1:] and name not in sys.argv[1:]: continue
    ds, var = ("GEBCO_2020", "elevation") if name == "mariana" else ("ETOPO_2022_v1_15s", "z")
    y, x = np.meshgrid((np.arange(N) + .5) / N * -2 + 1, (np.arange(N) + .5) / N * 2 - 1, indexing="ij"); X, Y = x * half, y * half; rho = np.hypot(X, Y); c = 2 * np.arcsin(np.minimum(1, rho / 2 / R)); s = np.where(rho > 1e-6, np.sin(c) / np.maximum(rho, 1e-6), 1 / R)
    la = np.arcsin(np.clip(np.cos(c) * np.sin(la0 * D2) + Y * s * np.cos(la0 * D2), -1, 1)); lo = lo0 * D2 + np.arctan2(X * s, np.cos(c) * np.cos(la0 * D2) - Y * s * np.sin(la0 * D2))
    if la0 == 90: lo = np.arctan2(X, -Y) - 45 * D2                      # Greenland at the bottom, as on all our maps
    la, lo = la / D2, (lo / D2 + 180) % 360 - 180
    st = 1 if half < 600 else 3; sx = st if la0 != 90 else 12; g = lambda a: float(np.clip(a, -179.99, 179.99)); a0, a1 = max(-89.99, la.min() - .1), min(89.99, la.max() + .1)
    parts = [(max(-179.99, lo.min() - .1), min(179.99, lo.max() + .1))] if lo.max() - lo.min() < 300 or la0 == 90 else [(-179.99, lo[lo < 0].max() + .1), (lo[lo > 0].min() - .1, 179.99)]
    Z, LO = [], []
    for b0, b1 in parts:
        u = f"https://coastwatch.pfeg.noaa.gov/erddap/griddap/{ds}.nc?{var}[({a0:.3f}):{st}:({a1:.3f})][({g(b0):.3f}):{sx}:({g(b1):.3f})]"
        for k in range(4):
            q = subprocess.run(["curl", "-gsSfL", "-m", "900", "-o", "zp.nc", u])
            if q.returncode == 0: break
            print(name, "again", q.returncode, flush=True); subprocess.run(["sleep", "20"])
        d = netCDF4.Dataset("zp.nc"); Z.append(np.asarray(d[var][:], np.float32)); LO.append(np.asarray(d["longitude"][:], float)); LA = np.asarray(d["latitude"][:], float); d.close()
    if len(parts) == 2: LO[0] = LO[0] + 360; Z, LO = [np.concatenate([Z[1], Z[0]], 1)], [np.concatenate([LO[1], LO[0]])]; lo = np.where(lo < 0, lo + 360, lo)
    Z, LO = Z[0], LO[0]; px = 2 * half / N; cell = (LA[1] - LA[0]) * 111.2; sig = max(0, .42 * px / cell); Z = nd.gaussian_filter(Z, sig) if sig > .4 else Z
    if la0 == 90: Z = np.concatenate([Z, Z[:, :2]], 1); LO = np.concatenate([LO, LO[:2] + 360]); lo = np.where(lo < LO[0], lo + 360, lo)
    h = nd.map_coordinates(Z, [(la - LA[0]) / (LA[1] - LA[0]), (lo - LO[0]) / (LO[1] - LO[0])], order=1, mode="nearest"); v = np.clip(np.round(h) + 11500, 0, 65535).astype(int); v = np.where(v < 10500, np.round(v / 2) * 2, v).astype(int)
    im = Image.fromarray(np.dstack([v >> 8, v & 255, np.zeros_like(v)]).astype(np.uint8)); b = io.BytesIO(); im.save(b, "WEBP", lossless=True, quality=100, method=6); out[name] = base64.b64encode(b.getvalue()).decode()
    k = np.unravel_index(h.argmin(), h.shape); m = np.unravel_index(h.argmax(), h.shape); wrap = lambda q: round(float((q + 180) % 360 - 180), 2); info[name] = {"at": [lo0, la0], "half": half, "low": [round(float(h.min())), wrap(lo[k]), round(float(la[k]), 2)], "high": [round(float(h.max())), wrap(lo[m]), round(float(la[m]), 2)]}
    print(name, Z.shape, round(cell, 2), "km a cell", round(px, 2), "km a point", len(b.getvalue()) // 1000, "kB", info[name], flush=True); os.remove("zp.nc")
    hs = nd.gaussian_filter(h, .7); gy, gx = np.gradient(hs, px * 1000); ex = 10; sh = np.clip(.55 + (gx * ex * -.5 + gy * ex * .5) * .8, .1, 1); Image.fromarray((sh * 255).astype(np.uint8)).save(f"look_{name}.jpg", quality=80)
json.dump({"info": info, "files": out}, open("deep.tar.json", "w"))
