"""The Northern Sea Route: on which days is there open water from end to end? (Freegrass, 30 December 2026: "we forgot the sea routes".) First part: every day of June to December since 1979, NSIDC Sea Ice Index (G02135 v4, daily concentration, 25 km).
Open = a ship can go from the Barents Sea to the Bering Strait through cells with less than 15% ice, along the Russian side (45 E to 168 W, south of 83 N). Writes route/days.json. Run once in the test lane; every December only the new year."""
import io, json, pathlib, datetime, sys, time, requests, numpy as np, tifffile
from concurrent.futures import ThreadPoolExecutor
from scipy import ndimage
O = pathlib.Path("route"); O.mkdir(exist_ok=True); S = requests.Session(); M = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(); N = "https://noaadata.apps.nsidc.org/NOAA/G02135/north/daily/"
# the grid: polar stereographic, 70 N, 45 W up, Hughes ellipsoid
def lonlat():
    a, e = 6378.273, 0.081816153; X, Y = np.meshgrid(-3850 + 25 * (np.arange(304) + .5), 5850 - 25 * (np.arange(448) + .5)); r = np.hypot(X, Y); t9 = lambda p: np.tan(np.pi / 4 - p / 2) / ((1 - e * np.sin(p)) / (1 + e * np.sin(p))) ** (e / 2); s = np.radians(70); m = np.cos(s) / np.sqrt(1 - e * e * np.sin(s) ** 2); t = r * t9(s) / (a * m); chi = np.pi / 2 - 2 * np.arctan(t)
    la = chi + (e ** 2 / 2 + 5 * e ** 4 / 24 + e ** 6 / 12) * np.sin(2 * chi) + (7 * e ** 4 / 48 + 29 * e ** 6 / 240) * np.sin(4 * chi) + (7 * e ** 6 / 120) * np.sin(6 * chi); return np.degrees(np.arctan2(X, -Y)) - 45, np.degrees(la)
LO, LA = lonlat(); LO = (LO + 180) % 360 - 180; E9 = LO % 360
RUS = (E9 > 45) & (E9 < 192) & (LA < 83) & (LA > 64.5) & ~((E9 < 60) & (LA < 68)); START = RUS & (E9 > 45) & (E9 < 52) & (LA > 70) & (LA < 76); END = RUS & (E9 > 188) & (E9 < 191.5) & (LA > 65.8) & (LA < 68.5)
# the other side: the northern (deep) road of the Northwest Passage, Baffin Bay to the Beaufort Sea by M'Clure Strait or Prince of Wales Strait
CAN = (E9 > 190) & (E9 < 300) & (LA > 69) & (LA < 77.5) & ~((E9 > 262) & (LA < 73.2)) ; CS = CAN & (E9 > 283) & (E9 < 290) & (LA > 72.5) & (LA < 75.5); CE = CAN & (E9 > 205) & (E9 < 215) & (LA > 70.5) & (LA < 72)
def get(d):
    for n in range(4):
        try:
            r = S.get(f"{N}geotiff/{d.year}/{d.month:02d}_{M[d.month - 1]}/N_{d:%Y%m%d}_concentration_v4.0.tif", timeout=60)
            if r.status_code == 404: return None
            r.raise_for_status(); time.sleep(.15); return tifffile.imread(io.BytesIO(r.content)).astype(np.float32)
        except Exception as e:
            if n == 3: print(d, repr(e)[:160], flush=True)
            time.sleep(10 + 20 * n)
    return None
def way(z, box, a, b, lim):
    ok = box & (z < lim * 10); lab, n = ndimage.label(ok, np.ones((3, 3))); A = set(np.unique(lab[a & ok])) - {0}; B = set(np.unique(lab[b & ok])) - {0}; return bool(A & B)
if __name__ == "__main__":
    # slowly, one file at a time and every second day: NSIDC's server had enough of four at a time (30 December 2026)
    y0, y1 = int(sys.argv[1]), int(sys.argv[2]); out = {}; stop = time.time() + float(sys.argv[3]) * 60
    for y in range(y1, y0 - 1, -1):
        row = []
        for k in range(0, 140, 2):
            d = datetime.date(y, 7, 1) + datetime.timedelta(k); z = get(d)
            if z is None and y < 1988: d += datetime.timedelta(1); z = get(d)
            if z is None or (z > 2545).mean() > .3: continue
            row.append([int(d.strftime("%j")), int(way(z, RUS, START, END, 15)), int(way(z, RUS, START, END, 30)), int(way(z, CAN, CS, CE, 15)), int(way(z, CAN, CS, CE, 30))])
        out[y] = row; a = np.array(row) if row else np.zeros((0, 5), int); n = len(a); day = lambda q: datetime.date(y, 1, 1) + datetime.timedelta(int(q) - 1); f = lambda c: (int(a[:, c].sum() * 2), f"{day(a[a[:, c] > 0, 0].min()):%d %b} to {day(a[a[:, c] > 0, 0].max()):%d %b}" if n and a[:, c].any() else "")
        print(y, n, "maps | north-east 15%:", *f(1), "| 30%:", *f(2), "| north-west 15%:", *f(3), "| 30%:", *f(4), flush=True); (O / "days.json").write_text(json.dumps(out, separators=(",", ":")))
        if time.time() > stop: print("time is up"); break
