"""Where new ice comes, and where ice goes, in the next six days (Freegrass, 31 December 2026: "It's an ice forecast right?... Maybe we keep the size of the measured ice, and we just add new ice to it, that we make ourself").
What this file holds: the grid (25 km, the one of NSIDC) and everything that is known on the day of the forecast, the same for learning (tools/icemove/learn.py) and for every day (newice.py run by the workflow).
Known: the measured ice of the last week (AWI, AMSR2), the wind and the temperature that NOAA's GFS expects, the warmth of the sea (NOAA OISST), and how often there was ice at that place on that date since 2012."""
import datetime as D
import numpy as np
from scipy import ndimage as nd
NY, NX, CELL = 448, 304, 25.0
A9, E9 = 6378.137, .0818191908; TS = lambda f: np.tan(np.pi / 4 - f / 2) / ((1 - E9 * np.sin(f)) / (1 + E9 * np.sin(f))) ** (E9 / 2); T70, M70 = TS(np.radians(70)), np.cos(np.radians(70)) / np.sqrt(1 - (E9 * np.sin(np.radians(70))) ** 2)
J, I = np.indices((NY, NX)).astype(np.float32); PX, PY = -3850 + CELL * (I + .5), 5850 - CELL * (J + .5); _k = np.pi / 2 - 2 * np.arctan(np.hypot(PX, PY) * T70 / (A9 * M70)); _e = E9 ** 2
LA = np.degrees(_k + (_e / 2 + 5 * _e ** 2 / 24 + _e ** 3 / 12) * np.sin(2 * _k) + (7 * _e ** 2 / 48 + 29 * _e ** 3 / 240) * np.sin(4 * _k)); LO = np.degrees(np.arctan2(PX, -PY)) - 45
ROT = np.exp(1j * np.radians(LO + 45)); DRIFT = .02 * 86.4 * np.exp(-1j * np.radians(27))      # the way of the ice: 2% of the wind, 27 degrees to the right, km a day for a wind in m/s
day = lambda s: D.datetime.strptime(s, "%Y%m%d"); near = lambda s, k: (day(s) + D.timedelta(days=k)).strftime("%Y%m%d")
FEAT = ["k", "c0", "c1", "c3", "c7", "s2", "s5", "s10", "dist", "d3", "d7", "cw", "distw", "back", "fdd", "tdd", "tm", "tk", "ws", "off", "sst", "clim", "climd", "climv", "lat", "coast", "sinT", "cosT", "x", "y", "week", "cmax", "cmin", "ownice"]


def flat(a, res):
    """a map in degrees (row 0 = the north, column 0 = the first cell east of Greenwich, middle at half a cell for res .5, at 0 for res 1) on our grid"""
    if res == 1: j, i = 90 - LA, LO % 360
    else: j, i = (90 - LA) / res - .5, (LO % 360) / res - .5
    n = a.shape[-1]; b = np.concatenate([a[..., -2:], a, a[..., :2]], -1); return nd.map_coordinates(b, [np.clip(j, 0, a.shape[0] - 1), i + 2], order=1, mode="nearest")


def fill(a, bad):
    """holes (land) take the value of the nearest sea"""
    q = nd.distance_transform_edt(bad, return_distances=False, return_indices=True); return a[tuple(q)]


class Place:
    """what never changes: the sea, the distance to the coast"""
    def __init__(s, sea):
        s.sea = sea; s.coast = np.minimum(nd.distance_transform_edt(sea) * CELL, 500).astype(np.float32)
    def soft(s, m, sig):
        """the mean of the sea around, land left out"""
        w = nd.gaussian_filter(s.sea.astype(np.float32), sig); return nd.gaussian_filter(np.where(s.sea, m, 0).astype(np.float32), sig) / np.maximum(w, .02)
    def dist(s, c):
        """km to the edge of the ice: plus is open water, minus is inside the ice"""
        ice = (c >= 15) & s.sea; w = (c < 15) & s.sea
        if not ice.any(): return np.full(c.shape, 1500, np.float32)
        return np.clip(np.where(w, nd.distance_transform_edt(~ice), -nd.distance_transform_edt(~w)) * CELL, -600, 1500).astype(np.float32)


def known(P, ice, d0, wx, sst, clim):
    """ice: {day: concentration, 0 to 100}, wx: (6, 3, 52, 360): temperature (°C) and wind (m/s) of the six days, sst: (102, 720), °C, nan on land; clim(day): share of the years with ice. Gives (6, places, FEAT) and which places"""
    c = ice[d0].astype(np.float32); get = lambda k: next((ice[near(d0, -q)].astype(np.float32) for q in (k, k + 1, k - 1, k + 2) if near(d0, -q) in ice), c)
    c1, c3, c7 = get(1), get(3), get(7); m = (c >= 15).astype(np.float32); dist, d3, d7 = P.dist(c), P.dist(c3), P.dist(c7); cl0 = clim(d0); clz = clim(near(d0, 6))
    roi = P.sea & ((np.abs(dist) < 260) | ((np.maximum(cl0, clz) > .02) & (np.minimum(cl0, clz) < .98) & (dist > -400)))
    s2, s5, s10 = P.soft(m, 2), P.soft(m, 5), P.soft(m, 10); T = np.array([flat(wx[j, 0], 1) for j in range(6)], np.float32); w = np.array([flat(wx[j, 1], 1) + 1j * flat(wx[j, 2], 1) for j in range(6)]) * ROT; sea = flat(fill(sst, np.isnan(sst)), .5)
    W9 = [(ice[near(d0, -q)] >= 15) for q in range(1, 11) if near(d0, -q) in ice]; week = np.mean(W9, 0).astype(np.float32) if W9 else m      # the last ten days
    cx, cn = nd.maximum_filter(np.where(P.sea, c, 0), 3), nd.minimum_filter(np.where(P.sea, c, 101), 3); own = np.where(cl0 > .001, m - cl0, m)
    g = nd.gaussian_filter(dist, 1.5); gy, gx = np.gradient(g); grad = gx - 1j * gy; grad /= np.maximum(np.abs(grad), 1e-3)      # the way out of the ice
    cs = P.soft(c, .8); go = np.zeros((NY, NX), complex); r = roi.nonzero(); ang = 2 * np.pi * day(d0).timetuple().tm_yday / 365.25; out = np.empty((6, len(r[0]), len(FEAT)), np.float32); fdd = np.zeros((NY, NX)); tdd = np.zeros((NY, NX)); ts = 0; ws = 0; off = 0
    for k in range(1, 7):
        W = w[k - 1]; go = go + W * DRIFT; j9, i9 = J + go.imag / CELL, I - go.real / CELL; cw, dw = nd.map_coordinates(cs, [j9, i9], order=1, mode="nearest"), nd.map_coordinates(dist, [j9, i9], order=1, mode="nearest")
        fdd = fdd + np.maximum(0, -1.8 - T[k - 1]); tdd = tdd + np.maximum(0, T[k - 1]); ts = ts + T[k - 1]; ws = ws + np.abs(W); off = off + (W * np.conj(grad)).real; ck = clim(near(d0, k))
        for n, v in enumerate((k, c, c1, c3, c7, s2, s5, s10, dist, d3 - dist, d7 - dist, cw, dw, dw - dist, fdd, tdd, ts / k, T[k - 1], ws / k, off / k, sea, ck, ck - cl0, clz - cl0, LA, P.coast, np.sin(ang), np.cos(ang), PX, PY, week, cx, cn, own)): out[k - 1, :, n] = v if np.ndim(v) == 0 else v[r]
    return out, r


class Trees:
    """the learned rules (learn.py), a few hundred small decision trees in one file, read without any other library"""
    def __init__(s, f):
        q = np.load(f); s.f, s.t, s.l, s.r, s.v, s.at, s.base = (q[k] for k in ("feature", "limit", "left", "right", "value", "start", "base"))
    def __call__(s, X):
        """the chance of ice (15% or more), 0 to 1, for rows of FEAT"""
        out = np.full(len(X), float(s.base), np.float64); R = np.arange(len(X))
        for a, b in zip(s.at[:-1], s.at[1:]):
            n = np.full(len(X), a, np.int32); go = R
            while len(go):
                q = n[go]; f = s.f[q]; stay = f >= 0; go = go[stay]
                if not len(go): break
                q = q[stay]; n[go] = a + np.where(X[go, f[stay]] <= s.t[q], s.l[q], s.r[q])
            out += s.v[n]
        return 1 / (1 + np.exp(-out))


# ---------------------------------------------------------------- every day
NAMES = ["", "Central Arctic", "Canadian Archipelago", "Beaufort Sea", "Chukchi Sea", "Bering Sea", "East Siberian Sea", "Laptev Sea", "Kara Sea", "Barents Sea", "Greenland Sea", "Baffin Bay & Labrador Sea", "Gulf of St. Lawrence", "Hudson Bay", "Sea of Okhotsk"]      # the seas of NSIDC (2023), as in clim25.npz
S3 = "https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.{r:%Y%m%d}/{r:%H}/atmos/gfs.t{r:%H}z.pgrb2.1p00.f{s:03d}"
def get(u, a=None, n=None, tries=4):
    import time, urllib.request
    for g in range(tries):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "ASIF Charts", **({"Range": f"bytes={a}-{'' if n is None else a + n - 1}"} if a is not None else {})}), timeout=60).read()
        except Exception as e:
            if "404" in repr(e) or g == tries - 1: raise
            time.sleep(3 * (g + 1))
def grib(x):
    import eccodes as ec
    h = ec.codes_new_from_message(x); v = ec.codes_get_values(h).reshape(181, 360); la = ec.codes_get(h, "latitudeOfFirstGridPointInDegrees"); ec.codes_release(h); return (v if la > 0 else v[::-1])[:52].astype(np.float32)      # 90 to 39 north
def field(r, s):
    """temperature (°C) and wind (m/s) of the GFS run of r, s hours ahead"""
    u = S3.format(r=r, s=s); q = [l.split(":") for l in get(u + ".idx").decode().splitlines()]; w = {("TMP", "2 m above ground"): 0, ("UGRD", "10 m above ground"): 1, ("VGRD", "10 m above ground"): 2}; out = [None] * 3
    for i, l in enumerate(q):
        if (l[3], l[4]) in w: a = int(l[1]); out[w[l[3], l[4]]] = grib(get(u, a, int(q[i + 1][1]) - a if i + 1 < len(q) else None))
    return np.array([out[0] - 273.15, out[1], out[2]])
def weather(d0, now):
    """the six days after the last map: every day the mean of noon and midnight, as in what was learned from. What has been comes from the first hours of the run of that moment"""
    from concurrent.futures import ThreadPoolExecutor
    z = day(d0) + D.timedelta(days=1); r = (now - D.timedelta(hours=3, minutes=30)).replace(minute=0, second=0, microsecond=0); r = r.replace(hour=r.hour // 6 * 6)
    for _ in range(6):      # the newest run that reaches far enough
        try: get(S3.format(r=r, s=max(0, int((z + D.timedelta(hours=144) - r).total_seconds() // 3600))) + ".idx", tries=1); break
        except Exception: r -= D.timedelta(hours=6)
    def one(s): t = z + D.timedelta(hours=s); q = min(r, t.replace(hour=t.hour // 6 * 6)); return field(q, int((t - q).total_seconds() // 3600))
    with ThreadPoolExecutor(6) as ex: F = np.array(list(ex.map(one, range(12, 145, 12))))
    return (F[0::2] + F[1::2]) / 2, r
def warmth(d0):
    """the sea surface of NOAA OISST in half degrees, one to seven days old"""
    import h5py, io, warnings
    for back in range(1, 8):
        t = day(d0) - D.timedelta(days=back - 1)
        for early in ("", "_preliminary"):
            try: x = get(f"https://www.ncei.noaa.gov/data/sea-surface-temperature-optimum-interpolation/v2.1/access/avhrr/{t:%Y%m}/oisst-avhrr-v02r01.{t:%Y%m%d}{early}.nc", tries=2)
            except Exception: continue
            v = h5py.File(io.BytesIO(x))["sst"][0, 0][::-1][:204].astype(float); v[v < -900] = np.nan
            with warnings.catch_warnings(): warnings.simplefilter("ignore"); return np.nanmean(v.reshape(102, 2, 720, 2), (1, 3)) / 100, t
    raise RuntimeError("no warmth of the sea")
def coarse(a):
    """AWI's map (3 km, over 100 is land or nothing) on our grid; 255 where there is hardly any sea"""
    s = lambda z: z.reshape(NY, 8, NX, 8).sum((1, 3)); g = (a <= 100).astype(np.float32); w = s(g); return np.where(w > 5, s(np.where(a <= 100, a, 0).astype(np.float32)) / np.maximum(w, 1), 255)
def usual(c):
    """how often there was ice on a day, since 2012: one map for every five days"""
    def f(d): x = (min(364, day(d).timetuple().tm_yday - 1) - 2) / 5; a = int(np.floor(x)); t = x - a; return (c[a % 73] * (1 - t) + c[(a + 1) % 73] * t) / 100
    return f


def main(now):
    """newice.py, after icemove.py: site/ice/m/new.webp (seven maps under each other, 304 by 448: the last measured day and the six after it; red: the chance of ice, 0 to 250; green: the measured ice of the last day, 0 to 250, as it was, for score.py; blue: 255 on the open sea, 163 along the coasts, 0 on land and lakes) and new.json (per sea: how much ice there is on the last map, our own count, and what we expect)"""
    import json; from pathlib import Path; from PIL import Image; import icemove as M
    H = Path(__file__).parent / "tools/icemove"; q = np.load(H / "clim25.npz"); P = Place(q["sea"]); cl = usual(q["clim"].astype(np.float32)); A, SEAS = q["area"] / 1000., q["seas"]; T = Trees(H / "newice.npz"); from ice import D as BOX; box = BOX / "m"
    L = sorted(p.stem for p in (M.W / "n").glob("2*.tiff"))[-12:]; ice = {}; sst, ts = warmth(L[-1]); warm = flat(fill(sst, np.isnan(sst)), .5) > 3
    for d in L: c = coarse(M.filled("n", d)); c = fill(c, c > 100); ice[d] = np.where(P.sea & ~warm, c, 0).astype(np.float32)      # no ice where the sea is warm
    # the guard: on 31 December 2026 the American side was missing in the last map, and the forecast grew 1.3 million km² of ice back, on the website and in the film. In a day no sea loses 150 thousand km², and the whole Arctic not 400
    if len(L) > 1:
        a9, b9 = (ice[d] >= 15 for d in L[-2:]); lost = {NAMES[n]: round(float((A * (a9 & ~b9))[P.sea & (SEAS == n)].sum() - (A * (b9 & ~a9))[P.sea & (SEAS == n)].sum())) for n in range(1, 15)}; print("from", L[-2], "to", L[-1], "thousand km² less:", lost, "together", sum(lost.values()))
        if max(lost.values()) > 150 or abs(sum(lost.values())) > 400: raise SystemExit(f"::warning::the last map of the ice ({L[-1]}) can't be right: no new forecast")
    d0 = L[-1]; wx, run = weather(d0, now); X, r = known(P, ice, d0, wx, sst, cl); c0 = ice[d0]; F = np.repeat(((c0 >= 15) & P.sea)[None].astype(np.float32), 7, 0)
    for k in range(6): F[k + 1][r] = T(X[k])
    # what the page draws. On land the value of the nearest sea, so that nothing changes along the coasts. Lakes don't count, and neither does a speck of ice of a few cells in a fjord
    lab, n9 = nd.label(P.sea, np.ones((3, 3))); size = np.bincount(lab.ravel()); size[0] = 0; ocean = (size > 2500)[lab]; j9 = nd.distance_transform_edt(~ocean, return_distances=False, return_indices=True); on = lambda a: a[tuple(j9)]
    coast = nd.gaussian_filter((nd.distance_transform_edt(~ocean) < 2.9).astype(float), .7) * np.where(nd.distance_transform_edt(ocean) > 2.3, 1, .64); l9, _ = nd.label((c0 >= 15) & ocean); z9 = np.bincount(l9.ravel())
    out = np.zeros((7 * NY, NX, 3), np.uint8); out[..., 0] = np.concatenate([np.round(on(np.where((l9 > 0) & (z9[l9] < 8), 0, F[0]) if k == 0 else q) * 250) for k, q in enumerate(F)]); out[..., 1] = np.tile(np.round(on(np.minimum(c0, 100)) * 2.5).astype(np.uint8), (7, 1)); out[..., 2] = np.tile(np.round(coast * 255), (7, 1)).astype(np.uint8); box.mkdir(parents=True, exist_ok=True); Image.fromarray(out).save(box / "new.webp", lossless=True, method=6)
    u0 = cl(d0); seas = []
    for n in range(1, 15):
        m = P.sea & (SEAS == n); y = lambda q: round(float((A * q)[m].sum()), 1); W = m & (c0 < 85); Tm = np.array([flat(wx[k, 0], 1) for k in range(6)]); w = np.array([(flat(wx[k, 1], 1) + 1j * flat(wx[k, 2], 1)) for k in range(6)]); edge = m & (np.abs(P.dist(c0)) < 200); e = edge if edge.sum() > 20 else m
        seas.append({"n": n, "name": NAMES[n], "ice": [y(F[k]) for k in range(7)], "usual": [round(float((A * (cl(near(d0, k)) - u0))[m].sum()), 1) for k in range(7)], "new": y((F[5] >= .5) & (F[0] < .5)), "gone": y((F[5] < .5) & (F[0] >= .5)), "T": round(float(Tm[:5][:, e].mean()), 1), "wind": [round(float(w[:5][:, e].mean().real), 1), round(float(w[:5][:, e].mean().imag), 1)], "blow": round(float(np.abs(w[:5][:, e]).mean()), 1)})
        # where the most changes: the middle of the new and of the lost ice, for the camera
        for key, q in (("at", np.abs(F[5] - F[0])),):
            g = np.where(m, nd.gaussian_filter(np.where(m, q, 0), 3), 0); j, i = np.unravel_index(g.argmax(), g.shape); seas[-1][key] = [round(float((LO[j, i] + 180) % 360 - 180), 1), round(float(LA[j, i]), 1)]
    J9 = {"day": d0, "hour": 18, "run": f"{run:%Y-%m-%dT%H}:00Z", "sst": f"{ts:%Y-%m-%d}", "grid": [NX, NY, -3850, 5850, 7600, 11200], "days": 7, "seas": seas, "all": [round(sum(s["ice"][k] for s in seas), 1) for k in range(7)], "usual": [round(sum(s["usual"][k] for s in seas), 1) for k in range(7)]}
    (box / "new.json").write_text(json.dumps(J9, separators=(",", ":"))); print("new ice from", d0, "GFS", run, "sea", ts, "all", J9["all"], "usual", J9["usual"], (box / "new.webp").stat().st_size, "bytes")
    for s in seas: print(f"{s['name']:28}", s["ice"][0], "->", s["ice"][5], f"{s['ice'][5] - s['ice'][0]:+.0f}", "usual", f"{s['usual'][5]:+.0f}", "new", s["new"], "gone", s["gone"], "T", s["T"], "wind", s["wind"], s["at"])


if __name__ == "__main__": main(D.datetime.now(D.timezone.utc).replace(tzinfo=None))
