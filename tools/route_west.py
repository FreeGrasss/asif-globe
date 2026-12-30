"""The two ways of the Northwest Passage for the story "The road over the top" (30 December 2026): puts "west" in stories/route/route.json. Run by hand, after route_maps.py: python tools/route_west.py stories/route
deep = the northern way through Parry Channel and M'Clure Strait, south = the winding way of Amundsen, by Peel Sound and along the coast. The points are ours, by hand; blocked (1) = at least 15% ice there on 11 September 2026 (University of Bremen; the least ice within 12 km, because the coast blurs the maps in the narrow straits)."""
import json, pathlib, sys, numpy as np
from PIL import Image
O = pathlib.Path(sys.argv[1]); DAY = "0911"
DEEP = [[-58, 66], [-61, 69], [-67, 72.2], [-73, 73.8], [-79, 74.2], [-85, 74.2], [-91, 74.3], [-96, 74.35], [-101, 74.35], [-106, 74.35], [-111, 74.4], [-115, 74.45], [-119, 74.7], [-122.5, 74.75], [-126.5, 74.2], [-129.5, 72.8], [-134, 71.6], [-141, 71.1], [-149, 71.6], [-156.6, 71.9], [-162, 71.2], [-166.5, 69.4], [-168.6, 67.4], [-168.9, 65.8]]
SOUTH = [[-93, 74.25], [-96.6, 73.9], [-96.8, 73.0], [-96.6, 72.2], [-97.3, 71.5], [-98.9, 70.6], [-100.4, 69.8], [-101.2, 69.15], [-102.6, 68.6], [-105.4, 68.85], [-108.6, 68.55], [-111.3, 68.1], [-113.8, 68.25], [-115.4, 68.95], [-117.6, 69.55], [-120.6, 70.2], [-124, 70.9], [-128, 70.95], [-133, 70.6], [-138.5, 70.3], [-144, 70.7], [-149, 71.6]]
def xy(lo, la):                                                              # km on the grid of NSIDC: 70 N, 45 W down, Hughes ellipsoid
    a, e = 6378.273, 0.081816153; t = lambda p: np.tan(np.pi / 4 - p / 2) / ((1 - e * np.sin(p)) / (1 + e * np.sin(p))) ** (e / 2); s = np.radians(70); r = a * np.cos(s) / np.sqrt(1 - (e * np.sin(s)) ** 2) * t(np.radians(la)) / t(s); w = np.radians(lo + 45); return r * np.sin(w), -r * np.cos(w)
def paved(W, soft, step=25):
    ball = lambda q: np.array([np.cos(np.radians(q[1])) * np.cos(np.radians(q[0])), np.cos(np.radians(q[1])) * np.sin(np.radians(q[0])), np.sin(np.radians(q[1]))]); out = []
    for a, b in zip(W[:-1], W[1:]):
        p, q = ball(a), ball(b); w = np.arccos(np.clip(p @ q, -1, 1)); n = max(1, int(w * 6371 / step))
        for k in range(n): v = (np.sin((1 - k / n) * w) * p + np.sin(k / n * w) * q) / np.sin(w); out.append([float(np.degrees(np.arctan2(v[1], v[0]))), float(np.degrees(np.arcsin(v[2])))])
    out.append(list(W[-1])); V = np.array([ball(q) for q in out])
    for _ in range(soft): V[1:-1] = (V[:-2] + 2 * V[1:-1] + V[2:]) / 4; V /= np.linalg.norm(V, axis=1)[:, None]
    return [[float(np.degrees(np.arctan2(v[1], v[0]))), float(np.degrees(np.arcsin(v[2])))] for v in V]
ice = np.asarray(Image.open(O / f"r{DAY}.webp").convert("L")).astype(float) / 2.5; out = {}
for name, W in (("deep", DEEP), ("south", SOUTH)):
    P = []
    for lo, la in paved(W, 24 if name == "deep" else 3): x, y = xy(lo, la); i, j = int((5850 - y) / 6.25), int((x + 3850) / 6.25); P.append([round(lo, 2), round(la, 2), int(ice[max(0, i - 2):i + 3, max(0, j - 2):j + 3].min() >= 15)])
    out[name] = P; print(name, len(P), "points,", sum(p[2] for p in P), "with ice", [p[0] for p in P if p[2]][:1], [p[0] for p in P if p[2]][-1:])
s = json.loads((O / "route.json").read_text()); s["west"] = out; (O / "route.json").write_text(json.dumps(s, separators=(",", ":")))
