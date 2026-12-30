"""The usual edge of the ice in March in the seas between Greenland and Novaya Zemlya, for the story of the Barents Sea (barents() in test/story.js, EDGE9): the first ten years (1979 to 1988) and the last ten.
The usual edge is the median, as NSIDC draws it: ice of 15% or more in half of the years. Made from stories/march (march_maps.py), so run it after that, every April, and put the two lines it prints into story.js.
    python tools/march_edge.py <index25.npz of the website, data/masks>"""
import json, sys, numpy as np, contourpy
from PIL import Image
from scipy import ndimage
last = json.load(open("stories/march/march.json"))["years"][-1][0]; sea = np.load(sys.argv[1])["sea"]; ice = lambda y: np.asarray(Image.open(f"stories/march/m{y}.webp").convert("RGB"))[..., 0] / 2.5 >= 15
def ll(c, r):      # column and row of NSIDC's 25 km grid (centres) to longitude and latitude: polar stereographic, Hughes ellipsoid
    x, y = -3850e3 + 25e3 * (c + .5), 5850e3 - 25e3 * (r + .5); a, e = 6378273., .081816153; s = np.radians(70); t = np.tan(np.pi / 4 - s / 2) / ((1 - e * np.sin(s)) / (1 + e * np.sin(s))) ** (e / 2); m = np.cos(s) / np.sqrt(1 - (e * np.sin(s)) ** 2)
    q = np.hypot(x, y) * t / (a * m); k = np.pi / 2 - 2 * np.arctan(q); E = e * e; la = k + (E / 2 + 5 * E ** 2 / 24 + E ** 3 / 12) * np.sin(2 * k) + (7 * E ** 2 / 48 + 29 * E ** 3 / 240) * np.sin(4 * k) + 7 * E ** 3 / 120 * np.sin(6 * k); return (np.degrees(np.arctan2(x, -y)) - 45 + 540) % 360 - 180, np.degrees(la)
out = {}
for name, years in (("then", range(1979, 1989)), ("now", range(last - 9, last + 1))):
    part = np.mean([ice(y) for y in years], 0); part = ndimage.gaussian_filter(part.astype(float), .9); L = []
    for l in contourpy.contour_generator(z=part).lines(.5):
        lo, la = ll(l[:, 0], l[:, 1]); wet = ndimage.map_coordinates(sea.astype(float), [l[:, 1], l[:, 0]], order=1) > .6; ok = wet & (lo > -14) & (lo < 62) & (la > 67.5); run = []
        for i in range(len(l) + 1):
            if i < len(l) and ok[i]: run.append((float(lo[i]), float(la[i])))
            else:
                if len(run) > 14: L.append([[round(float(np.mean([p[0] for p in run[max(0, j - 2):j + 3]])), 1), round(float(np.mean([p[1] for p in run[max(0, j - 2):j + 3]])), 2)] for j in [*range(0, len(run) - 1, 3), len(run) - 1]])
                run = []
    out[name] = L; print(name, list(years)[0], list(years)[-1], [len(q) for q in L]); print(json.dumps(L, separators=(",", ":")))
