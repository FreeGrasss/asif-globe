"""How much ice leaves the Arctic through Fram Strait? (night of 31 December 2026; Freegrass, 17:20 the day before: "I didn't see fram export yet"). By hand, every May: a winter more.
  python tools/fram_export.py <folder>     writes stories/out/out.json, for the story "The way out" (wayout() in test/story.js)
In the folder: 2012/ ... with n<day>.webp and w<day>.webp out of the tars of our release ice-history (tools/icemove/history.py), and sar/2014.npz ... with the drift that radar saw (below).
1. The line: 79 degrees north from 18 W to 9 E, where Smedsrud and others counted too. A day's export = the ice on every piece of the line, times how far it went to the south that day.
2. Our own ways are measured from the pattern of the ice (AWI AMSR2, 3 km). Beside radar (Sentinel-1, DTU, Copernicus Marine SEAICE_GLO_PHY_L4_MY_011_020, 10 km, since October 2014) on 443 winter days on which radar saw
   more than 60% of the line they carry 0.88 of the ice; winter by winter between 0.73 and 0.96. So ours are divided by 0.88, and on days that radar saw the line well, radar counts.
3. A month is the mean of its measured days times its days (190 to 212 of the 212 days of a winter are measured), a winter is October to April. In summer the pattern can't be followed.
How sure: about 12% for one winter. Beside the radar count of Smedsrud and others (2017, doi 10.1594/PANGAEA.868944, October 2012 to December 2014, 17 winter months): correlation 0.86, together 0.92 of theirs. Two other
lines, at 80 and 81 degrees, put the same winter lowest (2017/18). No official institute gives this number: always say that it is our own count, and give or take about 12%.
The radar files come from the test branch of asif-hycom, where the login is: dX_mean and dY_mean between 30 W and 30 E, 77 to 84 N, every fifth column, as int16 in twentieths of a km. Careful: those ways are told on a map with
0 degrees straight down, not 45 W, so they are turned by 45 degrees (found by laying them beside our own)."""
import datetime as D, json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as nd
B = Path(sys.argv[1]); SHARE, MONTHS, DAYS = .88, (10, 11, 12, 1, 2, 3, 4), {10: 31, 11: 30, 12: 31, 1: 31, 2: 28.25, 3: 31, 4: 30}
A, E = 6378.273, .081816153; T = lambda f: np.tan(np.pi / 4 - f / 2) / ((1 - E * np.sin(f)) / (1 + E * np.sin(f))) ** (E / 2); m = lambda f: np.cos(f) / np.sqrt(1 - (E * np.sin(f)) ** 2); f70 = np.radians(70)
n = 270; lo = np.linspace(-18, 9, n); f = np.radians(79.); r = A * m(f70) * T(f) / T(f70); k = r / (A * m(f)); g = np.radians(lo + 45); x, y = r * np.sin(g), -r * np.cos(g); nx, ny = x / r, y / r; dl = 6371 * np.cos(f) * np.radians(27) / n
pick = lambda a, row, col: nd.map_coordinates(a, [row, col], order=1, mode="nearest")


def way(p): a = np.asarray(Image.open(p).convert("RGB")).astype(int); u, v = (a[..., 0] << 4 | a[..., 2] >> 4) / 4 - 512, (a[..., 1] << 4 | a[..., 2] & 15) / 4 - 512; q = (5400 - y) / 50 - .5, (x + 4500) / 50 - .5; return (pick(u, *q) * nx + pick(v, *q) * ny) / k
def ice(p):      # on the maps openings of up to 25% are drawn up to 1.45 times as strong: back to what was measured
    o = 100 - np.asarray(Image.open(p).convert("L")).astype(np.float32) / 2.5; o = np.where(o < 25, (1.45 - np.sqrt(np.maximum(1.45 ** 2 - 4 * .45 / 25 * np.minimum(o, 25), 0))) / (2 * .45 / 25), o); q = np.clip(pick(100 - o, (5850 - y) / 6.25 - .5, (x + 3850) / 6.25 - .5), 0, 100) / 100; q[q < .15] = 0; return q


def main():
    radar = {}
    for p in sorted((B / "sar").glob("2*.npz")) + [B / "sar" / "nrt.npz"]:
        z = np.load(p); la, l0 = z["lat"], z["lon"]; j, i = np.full(n, int(round((79 - la[0]) / .1))), np.clip(np.round((lo - l0[0]) / .5).astype(int), 0, len(l0) - 1); q = [np.where(z[c][:, j, i] == -32768, np.nan, z[c][:, j, i] / 20.) for c in ("dx", "dy")]; w = (q[0] + 1j * q[1]) * np.exp(1j * np.pi / 4); v = (w.real * nx + w.imag * ny) / k
        for t, s in zip(z["time"], v): radar.setdefault((D.datetime(1970, 1, 1) + D.timedelta(hours=int(t) - 24)).strftime("%Y%m%d"), s)
    day, P, Q = {}, [], []
    for p in sorted(B.glob("20*/w*.webp")):
        d = p.stem[1:]
        if int(d[4:6]) not in MONTHS: continue
        q, v, s = ice(p.with_name(f"n{d}.webp")), way(p), radar.get(d); P.append(v * q); Q.append(q); day[d] = (q * v).sum() * dl / SHARE
        if s is not None and (ok := np.isfinite(s)).sum() > 5 and q[ok].sum() > .6 * q.sum(): day[d] = (q * np.interp(np.arange(n), np.flatnonzero(ok), s[ok])).sum() * dl
    W = {}
    for d, v in day.items(): Y, M = int(d[:4]), int(d[4:6]); W.setdefault(Y if M >= 9 else Y - 1, {}).setdefault(M, []).append(v)
    winters = [[y, int(round(sum(np.mean(q[M]) * DAYS[M] for M in MONTHS) / 5000) * 5)] for y, q in sorted(W.items()) if len(q) == 7]; v = np.array(list(day.values())); P, Q = np.array(P), np.array(Q); speed = P.sum(0) / np.maximum(Q.sum(0), 1e-6) / SHARE; L = np.arange(-17, 4.1, 1.5); at = lambda a, l: float(np.interp(l, lo, nd.uniform_filter1d(a, 9)))
    out = {"winters": winters, "mean": int(round(np.mean([q[1] for q in winters]) / 5) * 5), "day": int(round(v.mean() / 100) * 100), "back": round(float((v < 0).mean()), 3), "wide": int(round((Q.sum(1) * dl).mean() / 10) * 10), "speed": [[round(float(l), 1), round(at(speed, l), 1), round(at(Q.mean(0), l), 2)] for l in L], "source": "Our own count: AWI AMSR2 sea ice concentration, and the drift of Sentinel-1 radar (DTU, Copernicus Marine) since October 2014"}
    Path("stories/out/out.json").write_text(json.dumps(out)); print(json.dumps(out, indent=None))
if __name__ == "__main__": main()
