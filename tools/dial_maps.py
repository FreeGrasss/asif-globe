"""The maps for the story of the dial (test/story.js): how much warmer every piece of the Earth is when the whole Earth is 1.0, 1.1 ... 4.0 degrees warmer than in 1850-1900.
Numbers: the regional means of the climate models that the IPCC published with its atlas (https://github.com/IPCC-WG1/Atlas, CC BY 4.0; Iturbide and others, 2021; 34 models of CMIP6, one run each, scenario SSP5-8.5; 33 to 20 of them reach 3.1 to 4.0). For every model: the first 20 years in which its Earth is that much warmer than its own 1850-1900, as the IPCC does it; then the median of the models.
Checked on 28 December 2026: the periods are those of the IPCC's own table (to a year), the land warms 1.54 times as much as the sea (IPCC: 1.4 to 1.7), the Arctic Ocean 2.9 times as much as the Earth (IPCC: more than twice), and with the same models 2 and 3 degrees look nearly the same under every scenario (median difference of a region 0.06 degrees, the largest 0.34).
Run once: python tools/dial_maps.py <the folder of the atlas>. Writes stories/dial: t<tenths>.webp (red: degrees / 14 * 250, green: 255 on the border between two regions) and dial.json"""
import sys, json, glob, pathlib, numpy as np, pandas as pd
from PIL import Image, ImageDraw
B = pathlib.Path(sys.argv[1]); O = pathlib.Path(__file__).parent.parent / "stories/dial"; O.mkdir(parents=True, exist_ok=True)
DAYS = dict(zip(range(1, 13), [31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]))
def years(m, e):
    a, b = m.rsplit("_", 1); f = B / f"datasets-aggregated-regionally/data/CMIP6/CMIP6_tas_landsea/CMIP6_{a}_{e}_{b}.csv"
    if not f.exists(): return None
    d = pd.read_csv(f, comment="#"); y, w = d.date.str[:4].astype(int), d.date.str[5:7].astype(int).map(DAYS); d = d.drop(columns="date").apply(pd.to_numeric, errors="coerce")
    return d.mul(w, axis=0).groupby(y).sum(min_count=12).div(w.groupby(y).sum(), axis=0)
S = {}
for m in pd.read_csv(B / "warming-levels/CMIP6_Atlas_WarmingLevels.csv", index_col=0).index:
    h, s = years(m, "historical"), years(m, "ssp585")
    if h is None or s is None: continue
    a = pd.concat([h[h.index < 2015], s[(s.index >= 2015) & (s.index <= 2100)]]); r = (a - a.loc[1850:1900].mean()).rolling(20).mean().dropna()
    for g in range(10, 41):
        k = r.index[r.world >= g / 10 - 1e-9]
        if len(k): S[(g, m)] = r.loc[k[0]]
A = pd.DataFrame(S).T; n = A.groupby(level=0).size(); A = A.groupby(level=0).median()
W, H = 1440, 720; code = Image.new("I", (W, H), 0); D = ImageDraw.Draw(code); names = []
for f in json.load(open(B / "reference-regions/IPCC-WGI-reference-regions-v4.geojson"))["features"]:
    q = f["properties"]; k = q.get("Acronym") or q.get("acronym"); names.append(k); g = f["geometry"]; P = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    for p in P: D.polygon([((x + 180) * W / 360, (90 - y) * H / 180) for x, y, *_ in p[0]], fill=len(names))
code = np.array(code); print(len(names), "regions", [k for k in names if k not in A], "pixels without one", int((code == 0).sum()))
for j, i in zip(*np.where(code == 0)):        # a line of pixels between two shapes: the nearest
    for d in range(1, 12):
        w = code[max(0, j - d):j + d + 1, max(0, i - d):i + d + 1]; w = w[w > 0]
        if len(w): code[j, i] = w[0]; break
edge = np.zeros((H, W), bool); edge[:, 1:] |= code[:, 1:] != code[:, :-1]; edge[1:] |= code[1:] != code[:-1]; edge[:, 0] = code[:, 0] != code[:, -1]
for g in A.index:
    lut = np.array([0] + [A.loc[g, k] if k in A else np.nan for k in names]); v = lut[code]; assert not np.isnan(v).any(); a = np.clip(np.round(v / 14 * 250), 0, 250).astype(np.uint8)
    Image.fromarray(np.dstack([a, edge * np.uint8(255), a * 0])).save(O / f"t{g}.webp", lossless=True, method=6)
(O / "dial.json").write_text(json.dumps({"box": [-180, 90, 180, -90], "levels": [[int(g), round(float(A.loc[g, "ARO"]), 1), int(n[g])] for g in A.index], "regions": {k: [round(float(A.loc[g, k]), 2) for g in A.index] for k in names}}, separators=(",", ":")))
print(sum(f.stat().st_size for f in O.iterdir()), "bytes"); print(A.loc[28, ["ARO", "MED", "WCE"]].round(2).to_dict())
