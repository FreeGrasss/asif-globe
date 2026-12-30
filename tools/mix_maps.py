"""Where every country gets its electricity from, for the map "Electricity" of the globe (Freegrass, 30 December 2026: "Countries like norway get a lot from hydro. France is nuclear, and so how do we show the mix of renewables but also each individual renewable?").
Numbers: Ember, in the energy data of Our World in Data (https://github.com/owid/energy-data, CC BY 4.0). A country without a number for the newest year keeps its last one, at most three years old. Shapes: Natural Earth 1:50m, public domain; Crimea is counted with Ukraine, as the United Nations do.
Run every spring, together with power_maps.py: python tools/mix_maps.py owid-energy-data.csv ne_50m_admin_0_countries.geojson. Writes stories/power: land.webp (red: the number of the country, 0 never, the sea holds the nearest country) and mix.json.
mix.json: "first" the first year, "keys" the sources, "c" for every number of land.webp [name, the newest year with a number, TWh of every year, for every source its share in tenths of a percent, year after year]; "world" the same for the whole Earth. test/mix.js colours the map in the page."""
import sys, json, pathlib, numpy as np, pandas as pd
from PIL import Image, ImageDraw
from scipy import ndimage as nd
O = pathlib.Path(__file__).parent.parent / "stories/power"; W, H = 4096, 2048; Y0 = 2000
KEYS = {"water": "hydro", "wind": "wind", "sun": "solar", "nuclear": "nuclear", "bio": "other_renewables", "gas": "gas", "coal": "coal", "oil": "oil"}
d = pd.read_csv(sys.argv[1], low_memory=False); d = d[d.year >= 1997]; Y1 = int(d[d.country == "World"].dropna(subset=["electricity_generation"]).year.max()); Y = range(Y0, Y1 + 1); cols = [f"{v}_share_elec" for v in KEYS.values()]
def row(q, name):
    q = q.set_index("year"); ok = q.electricity_generation.notna() & q[cols].notna().any(axis=1); q = q[ok]
    if not len(q) or q.index.max() < Y1 - 3: return None
    q[cols] = q[cols].fillna(0); q = q[["electricity_generation", *cols]].reindex(range(1997, Y1 + 1)); last = int(q.electricity_generation.last_valid_index()); q = q.ffill(limit=3).loc[Y0:]
    f = lambda v, k: [None if np.isnan(x) else round(float(x) * k) if k > 1 else round(float(x), 1 if x < 100 else None) for x in v]; tot = q[cols].sum(axis=1); bad = [int(y) for y, t in tot.items() if t > 0 and abs(t - 100) > 2]
    if bad: print(name, "shares don't add up in", bad[:6])
    return [name, last, [int(x) if x is not None and x == int(x) else x for x in f(q.electricity_generation, 1)], [f(q[c], 10) for c in cols]]
F = json.load(open(sys.argv[2]))["features"]; iso = lambda q: q["ISO_A3_EH"] if q["ISO_A3_EH"] != "-99" else {"Kosovo": "XKX"}.get(q["NAME"], q["ADM0_A3"]); d["iso_code"] = d.iso_code.replace({"OWID_KOS": "XKX"})
code = Image.new("I", (W, H), 0); D = ImageDraw.Draw(code); names, C = [], []
for f in sorted(F, key=lambda f: -f["properties"]["POP_EST"]):
    q = f["properties"]; k = iso(q); names.append(k); C.append(row(d[d.iso_code == k], q["NAME_LONG"]) or [q["NAME_LONG"]]); g = f["geometry"]
    for p in g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]:
        D.polygon([((x + 180) * W / 360, (90 - y) * H / 180) for x, y, *_ in p[0]], fill=len(names))
        for hole in p[1:]: D.polygon([((x + 180) * W / 360, (90 - y) * H / 180) for x, y, *_ in hole], fill=0)
for f in F:      # small countries inside a hole (Lesotho) once more
    k = iso(f["properties"]); g = f["geometry"]
    if k in ("LSO", "SMR", "VAT"):
        for p in g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]: D.polygon([((x + 180) * W / 360, (90 - y) * H / 180) for x, y, *_ in p[0]], fill=names.index(k) + 1)
code = np.array(code); la, lo = 90 - (np.arange(H) + .5) * 180 / H, (np.arange(W) + .5) * 360 / W - 180
cr = (code == names.index("RUS") + 1) & (la[:, None] > 44.3) & (la[:, None] < 46.25) & (lo[None] > 32.4) & (lo[None] < 36.62); code[cr] = names.index("UKR") + 1
jj, ii = nd.distance_transform_edt(code == 0, return_distances=False, return_indices=True); code = code[jj, ii]; assert 0 < code.min() and code.max() < 256
Image.fromarray(np.dstack([code.astype(np.uint8)] + [np.zeros((H, W), np.uint8)] * 2)).save(O / "land.webp", lossless=True, method=6)
(O / "mix.json").write_text(json.dumps({"first": Y0, "keys": list(KEYS), "world": row(d[d.country == "World"], "The whole world"), "c": C}, separators=(",", ":"), ensure_ascii=False))
print(Y1, len(names), "countries,", sum(len(c) > 1 for c in C), "with numbers; without:", ", ".join(c[0] for c in C if len(c) < 2)); print((O / "land.webp").stat().st_size, (O / "mix.json").stat().st_size, "bytes")
