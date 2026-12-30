"""The Northern Sea Route in 2026, for the globe (test/story.js, "The road over the top"; Freegrass, 30 December 2026: "we forgot the sea routes"). Run once in the test lane, writes route/:
 r<mmdd>.webp   the ice, every second day from 15 July to 31 October 2026: University of Bremen, AMSR2, 3.125 km, made 6.25 km, the same grid and scale as the maps of ice.py
 route.json     days [n, date, file, is there open water from end to end (1 or 0), length in km, 1 = round the north of Severnaya Zemlya, km of ice on the way through the strait, km of ice on the way round the islands]; roads: for every day the shortest road from the Barents Sea to the Bering Strait, 120 points [longitude, latitude, blocked], through water of at least 20 metres deep (NOAA ETOPO 2022) with less than 15% ice; when there is none, the road with the least ice, and where the ice blocks it
The road is ours, worked out from the map of that day; it is not the track of a ship."""
import datetime as dt, json, re, sys, time, pathlib, requests, numpy as np, netCDF4 as nc
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from PIL import Image
from scipy import ndimage
from skimage.graph import MCP_Geometric
O = pathlib.Path("route"); O.mkdir(exist_ok=True); S = requests.Session(); lock = Lock(); BREMEN = "https://data.seaice.uni-bremen.de/amsr2/asi_daygrid_swath/n3125/netcdf/2026/"
full = lambda a, bad: a[tuple(ndimage.distance_transform_edt(bad, return_distances=False, return_indices=True))]
def calm(z, hole):
    """The hole at the Pole (about 97 km wide on each side with AMSR2), smoothly from the ice around it: the nearest points gave a star there (30 December 2026)."""
    i, j = np.where(hole)
    if len(i):
        s = np.s_[i.min() - 2:i.max() + 3, j.min() - 2:j.max() + 3]; a, h = z[s].copy(), hole[s]; a[h] = a[ndimage.binary_dilation(h, iterations=2) & ~h].mean()
        for _ in range(3000): a[h] = ((np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)) / 4)[h]
        z[s] = a
    return z
def lonlat(X, Y):
    a, e = 6378.273, 0.081816153; r = np.hypot(X, Y); s = np.radians(70); t9 = np.tan(np.pi / 4 - s / 2) / ((1 - e * np.sin(s)) / (1 + e * np.sin(s))) ** (e / 2); m = np.cos(s) / np.sqrt(1 - e * e * np.sin(s) ** 2); chi = np.pi / 2 - 2 * np.arctan(r * t9 / (a * m))
    return (np.degrees(np.arctan2(X, -Y)) - 45 + 180) % 360 - 180, np.degrees(chi + (e ** 2 / 2 + 5 * e ** 4 / 24 + e ** 6 / 12) * np.sin(2 * chi) + (7 * e ** 4 / 48 + 29 * e ** 6 / 240) * np.sin(4 * chi) + (7 * e ** 6 / 120) * np.sin(6 * chi))
def fetch(u, tries=4):
    for n in range(tries):
        try: r = S.get(u, timeout=180); r.raise_for_status(); return r.content
        except Exception as e:
            if n == tries - 1: raise
            time.sleep(5 + 5 * n)
L = {m[1]: m[0] for m in re.finditer(r"asi-AMSR2-n3125-(\d{8})-v[\d.]+\.nc", fetch(BREMEN).decode("utf8", "ignore"))}
D = [dt.date(2026, 7, 15) + dt.timedelta(k) for k in range(0, 110, 2)]; D = [d for d in D if f"{d:%Y%m%d}" in L]; print(len(D), "days", D[0], D[-1], flush=True)
def one(d):
    raw = fetch(BREMEN + L[f"{d:%Y%m%d}"])
    with lock: x = nc.Dataset("x", memory=raw); z = np.ma.filled(x["z"][:].astype(np.float32), np.nan); X, Y = np.array(x["x"][:]) / 1000, np.array(x["y"][:]) / 1000; x.close()
    if Y[1] > Y[0]: z, Y = z[::-1], Y[::-1]
    return d, z, X, Y
with ThreadPoolExecutor(3) as ex: G = list(ex.map(one, D))
X, Y = G[0][2], G[0][3]; land = np.mean([~np.isfinite(g[1]) for g in G], 0) > .6; print("grid", G[0][1].shape, X[0], Y[0], "land and the Pole", land.mean(), flush=True)
half = lambda a, f=np.mean: f(a.reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2), (1, 3)); X6, Y6 = X.reshape(-1, 2).mean(1), Y.reshape(-1, 2).mean(1); LO, LA = lonlat(*np.meshgrid(X6, Y6)); E9 = LO % 360
# how deep: our own map of the sea floor (stories/floor/f8.webp, from NOAA ETOPO 2022; grey 1 to 101 = 0 to 200 metres, 0 = land)
f8 = np.asarray(Image.open(sys.argv[1]).convert("L")).astype(np.float32); H = -2 * (ndimage.map_coordinates(f8, [np.clip((90 - LA) / 180 * f8.shape[0] - .5, 0, f8.shape[0] - 1), ((LO + 180) % 360) / 360 * f8.shape[1] - .5], order=1, mode="nearest") - 1); print("depth", f8.shape, float(H.min()), flush=True)
region = (E9 > 38) & (E9 < 193.5) & (LA > 65.4) & (LA < 83.2)
sea = region & (H < -20) & (half(land.astype(np.float32)) < .5)
def cell(lo, la): return np.unravel_index(np.argmin(np.where(sea, (np.radians(((E9 - lo) + 180) % 360 - 180) * np.cos(np.radians(LA))) ** 2 + np.radians(LA - la) ** 2, 9e9)), LA.shape)
A, B = cell(40, 71.5), cell(190.6, 66.1); print("from", LO[A], LA[A], "to", LO[B], LA[B], flush=True)
# two ways past Severnaya Zemlya: through the strait of Vilkitsky (78 N), as most ships go, or round the north of the islands
NORTH = (E9 > 84) & (E9 < 112) & (LA > 79.6); STRAIT = (E9 > 99) & (E9 < 104.5) & (LA < 78.6); near = ndimage.distance_transform_edt(sea); N9 = 120
def road(ice, no, old):
    pull = 0 if old is None else .35 * np.minimum(1, old / 16); cost = np.where(sea & ~no, 1 + 6 / np.maximum(1, near) ** 1.5 + pull + np.where(ice >= 15, 60 + ice, 0), -1)      # a ship keeps off the coast a little, and off the ice; and the road stays near that of the day before when nothing changed
    m = MCP_Geometric(cost, fully_connected=True); m.find_costs([A], [B]); P = np.array(m.traceback(B)); on = np.ones(LA.shape, bool); on[P[:, 0], P[:, 1]] = False; hit = ice[P[:, 0], P[:, 1]] >= 15
    lo, la = np.radians(LO[P[:, 0], P[:, 1]]), np.radians(LA[P[:, 0], P[:, 1]]); V = np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], 1); V = np.stack([ndimage.uniform_filter1d(ndimage.uniform_filter1d(V[:, i], 11, mode="nearest"), 11, mode="nearest") for i in range(3)], 1); V /= np.linalg.norm(V, axis=1)[:, None]
    d = np.r_[0, np.cumsum(6371 * np.arccos(np.clip((V[1:] * V[:-1]).sum(1), -1, 1)))]; q = np.linspace(0, d[-1], N9); W = np.stack([np.interp(q, d, V[:, i]) for i in range(3)], 1); j = np.round(np.interp(q, d, np.arange(len(d)))).astype(int); w = max(2, len(P) // N9)
    return ndimage.distance_transform_edt(on), [[round(float(np.degrees(np.arctan2(v[1], v[0]))), 2), round(float(np.degrees(np.arcsin(v[2] / np.linalg.norm(v)))), 2), int(hit[max(0, k - w):k + w + 1].any())] for v, k in zip(W, j)], int(hit.sum() * 6.25), int(round(d[-1]))
days, roads, olds = [], [], {}
for k, (d, z, _, _) in enumerate(G):
    bad = ~np.isfinite(z); f = calm(full(z, bad), bad & (np.hypot(*np.meshgrid(X, Y)) < 130)); f[f < 15] *= np.clip((f[f < 15] - 5) / 10, 0, 1); z6 = half(f); Image.fromarray(np.clip(np.round(z6 * 2.5), 0, 250).astype(np.uint8)).convert("RGB").save(O / f"r{d:%m%d}.webp", quality=82, method=6)
    ice = np.where(half(bad.astype(np.float32)) > .5, 0, z6); R = {}
    for n, no in (("strait", NORTH), ("north", STRAIT)): olds[n], *R[n] = road(ice, no, olds.get(n))
    s, o = R["strait"], R["north"]; use = "strait" if s[1] == 0 or (o[1] and s[1] <= o[1]) else "north"; r = R[use]; roads.append(r[0]); days.append([k, f"{d.day} {d:%B} 2026", f"r{d:%m%d}", int(r[1] == 0), r[2], use == "north" and 1 or 0, s[1], o[1]])
    print(d, "strait:", s[1] or "OPEN", s[2], "| round the islands:", o[1] or "OPEN", o[2], "| used:", use, flush=True)
(O / "route.json").write_text(json.dumps({"days": days, "roads": roads}, separators=(",", ":"))); print(sum(f.stat().st_size for f in O.iterdir()))
