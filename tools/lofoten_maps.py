"""The maps for the story of the whirlpool that never goes away, the Lofoten Basin Eddy (test/story.js; Freegrass, 29 December 2026: "Is there a whirlpool in the north Atlantic?"). From the files of lofoten_fetch.py:
  python lofoten_maps.py <folder with the npz files>
Writes stories/lofoten/: d<n> every third day of the last four months of 2026, m<n> the mean of more and more days (1 to a whole year): what comes and goes disappears, y<year> the mean of every year since 1993, s<n> the days of March and April 2023 when it swallowed another one, and cut.webp: the sea from the side.
Red: how much higher the water stands than the sea around it (a Gaussian of 90 km, our own sum; 0 = -25 cm, 250 = +25 cm); green and blue: the current that belongs to that height, east and north (geostrophic; 128 + 127 * metres a second)."""
import json, sys, warnings
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage
warnings.filterwarnings("ignore"); D = Path(sys.argv[1]); O = Path(__file__).resolve().parent.parent / "stories/lofoten"; O.mkdir(parents=True, exist_ok=True); UP = 2
get = lambda n, k, s: (lambda z: (np.where(z[k] == -32768, np.nan, z[k] / s), z["la"].astype(float), z["lo"].astype(float), [str(t)[:10] for t in z["t"]]))(np.load(D / f"{n}.npz"))
Y, la, lo, TY = get("year", "adt", 1000.); S, _, _, TS = get("spring2023", "adt", 1000.); sla, _, _, TM = get("months", "sla", 1e4); q1, *_ = get("mean", "adt", 1e4); q2, *_ = get("mean", "sla", 1e4); MEAN = (q1 - q2)[0]; A = sla + MEAN; YM = np.array([int(t[:4]) for t in TM])
sea = np.isfinite(MEAN) & np.isfinite(Y).all(0)
# finer cells, the same box: smooth curves in place of blocks
n0, m0 = sea.shape; laf = np.linspace(la[0] - .0625, la[-1] + .0625, n0 * UP + 1); laf = (laf[1:] + laf[:-1]) / 2; lof = np.linspace(lo[0] - .0625, lo[-1] + .0625, m0 * UP + 1); lof = (lof[1:] + lof[:-1]) / 2
jj, ii = np.meshgrid((laf - la[0]) / (la[1] - la[0]), (lof - lo[0]) / (lo[1] - lo[0]), indexing="ij")
def fine(f):                                                               # what is missing (land, ice) gets the height of the water beside it
    there = sea & np.isfinite(f); near = ndimage.distance_transform_edt(~there, return_distances=False, return_indices=True); return ndimage.map_coordinates(np.where(there, f, 0)[tuple(near)], [jj, ii], order=3, mode="nearest")

CUT = np.ix_((laf > 63) & (laf < 74.5), (lof > -12) & (lof < 20)); half = lambda q: (q[1] - q[0]) / 2
SEA = ndimage.map_coordinates(sea.astype(float), [jj, ii], order=1, mode="nearest") > .5; KM = 111.195 * (la[1] - la[0]) / UP; C = np.cos(np.radians(laf))[:, None]; f0 = 2 * 7.2921e-5 * np.sin(np.radians(laf))[:, None]


def against(f, km=90):
    """the height against the sea around it. A cell is narrower in the north, so every few rows have their own width; land does not count"""
    g, w = np.where(SEA, f, 0), SEA.astype(float); out = np.zeros(f.shape)
    for j in range(0, f.shape[0], 12):
        c = float(C[min(j + 6, f.shape[0] - 1), 0]); s = (km / KM, km / (KM * c)); a, b = max(0, j - int(4 * s[0]) - 2), min(f.shape[0], j + 12 + int(4 * s[0]) + 2)
        out[j:j + 12] = (ndimage.gaussian_filter(g[a:b], s, mode="nearest") / np.maximum(ndimage.gaussian_filter(w[a:b], s, mode="nearest"), 1e-3))[j - a:j - a + 12]
    return f - out


def write(name, f):
    f = fine(f); h = against(f); e = ndimage.gaussian_filter(f, 1.5); dy, dx = np.gradient(e, KM * 1000), np.gradient(e, axis=1) / (KM * 1000 * C); u, v = -9.81 / f0 * dy[0], 9.81 / f0 * dx
    calm = np.clip(ndimage.distance_transform_edt(SEA) / 9, 0, 1); u, v = u * calm, v * calm                    # right at the coast the satellites see badly
    box = (abs(laf[:, None] - 69.8) < .8) & (abs(lof[None] - 3) < 2.6); k = np.unravel_index(np.argmax(np.where(box, h, -9)), h.shape); by = lambda q: np.clip(np.round((128 + 127 * q) / 4) * 4, 4, 252)      # coarse steps: a quarter of the weight, and nobody sees it
    Image.fromarray(np.dstack([np.clip(np.round((h + .25) / .5 * 125) * 2, 0, 250), by(u), by(v)]).astype(np.uint8)[CUT][::-1]).save(O / f"{name}.webp", lossless=True, method=6)
    return round(float(h[k]) * 100), round(float(laf[k[0]]), 2), round(float(lof[k[1]]), 2), round(float(np.hypot(u, v)[box].max()), 2)


nice = lambda t: f"{int(t[8:])} {('January February March April May June July August September October November December').split()[int(t[5:7]) - 1]} {t[:4]}"
for f in O.glob("*.webp"): f.unlink()
Lo, La = lof[CUT[1][0]], laf[CUT[0][:, 0]]; B = {"box": [round(float(Lo[0] - half(lof)), 4), round(float(La[-1] + half(laf)), 4), round(float(Lo[-1] + half(lof)), 4), round(float(La[0] - half(laf)), 4)], "days": [], "sum": [], "years": [], "spring": []}
K = [k for k, t in enumerate(TY) if t >= "2026-08-30"][::-3][::-1]
for i, k in enumerate(K): B["days"].append([i, nice(TY[k]), f"d{i}", *write(f"d{i}", np.where(np.isfinite(Y[k]), Y[k], MEAN))])
mid = TY.index("2026-06-24"); steps = [1, 3, 7, 14, 25, 40, 60, 90, 130, 185, 260, 365]      # more and more days round the middle of the year
for i, n in enumerate(steps): B["sum"].append([i, "One day, 24 June 2026" if n == 1 else f"The mean of {n} days" if n < 360 else "The mean of a whole year", f"m{i}", *write(f"m{i}", np.nanmean(Y[max(0, mid - n // 2):mid - n // 2 + n], 0))])
for y in range(1993, 2027): B["years"].append([y, f"The mean of {y}" if y < 2026 else "The mean of 2026", f"y{y}", *write(f"y{y}", np.nanmean(A[YM == y], 0) if y < 2026 else np.nanmean(Y[[k for k, t in enumerate(TY) if t[:4] == "2026"]], 0))])
for i, k in enumerate([k for k, t in enumerate(TS) if "2023-03-26" <= t <= "2023-04-19"]): B["spring"].append([i, nice(TS[k]), f"s{i}", *write(f"s{i}", S[k])])
# from the side: along the parallel through its heart, and how fast it turns at every depth
T, V = np.load(D / "glo_thetao_2026-12-20.npz"), np.load(D / "glo_cur_2026-12-20.npz"); de, a, o = T["de"], T["la"], T["lo"]; th = T["thetao"].squeeze(); uo, vo = V["uo"].squeeze(), V["vo"].squeeze(); k8 = int(np.argmin(abs(de - 800))); box = (abs(a[:, None] - 69.8) < 1) & (abs(o[None] - 3) < 3); j, i = np.unravel_index(np.nanargmax(np.where(box, th[k8], np.nan)), th[k8].shape)
Z = np.arange(5, 2205, 20.); sec = np.stack([np.interp(Z, de, np.where(np.isfinite(c), c, np.nan_to_num(c, nan=-1))) for c in th[:, j].T], 1); sec = ndimage.zoom(sec, (1, 3), order=1); Image.fromarray(np.clip(np.round((sec + 2) / 12 * 255), 0, 255).astype(np.uint8)).save(O / "cut.webp", lossless=True, method=6)
kx = 111.195 * np.cos(np.radians(a[j])); r = np.hypot((a[:, None] - a[j]) * 111.195, (o[None] - o[i]) * kx); turn = []
for z in (50, 200, 350, 500, 650, 800, 950, 1100, 1300):
    k = int(np.argmin(abs(de - z))); X, W = (o[None] - o[i]) * kx + 0 * r, (a[:, None] - a[j]) * 111.195 + 0 * r; round_ = (uo[k] * W - vo[k] * X) / np.maximum(r, 1); p = [float(np.nanmean(round_[(r >= q - 3) & (r < q + 3)])) for q in range(3, 61, 3)]; b = int(np.argmax(p)); turn.append([z, 3 + 3 * b, round(p[b], 2)])
B["cut"] = {"day": "20 December 2026", "la": round(float(a[j]), 2), "lo": [round(float(o[0]), 3), round(float(o[-1]), 3)], "at": round(float(o[i]), 2), "deep": 2200, "t": [-2, 10], "turn": turn}      # turn: depth, distance from the heart where it runs fastest (km), metres a second, clockwise
(O / "lofoten.json").write_text(json.dumps(B, separators=(",", ":"))); print(json.dumps(B["cut"])); print(B["sum"]); print(B["years"][::4]); print(B["spring"][::3]); print(sum(f.stat().st_size for f in O.iterdir()) // 1000, "kB", len(list(O.iterdir())), "files")
