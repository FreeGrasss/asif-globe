"""The maps for the story "Power from the sky" (test/story.js): how much of the electricity of every country comes from the sun and the wind, every year since 2000.
Numbers: Ember, in the energy data of Our World in Data (https://github.com/owid/energy-data, CC BY 4.0). A country without a number for the newest year keeps its last one, at most three years old. Shapes: Natural Earth 1:50m, public domain; Crimea is counted with Ukraine, as the United Nations do.
Run every spring, when the year before is in: python tools/power_maps.py owid-energy-data.csv ne_50m_admin_0_countries.geojson. Writes stories/power: p<year>.webp (red: percent / 75 * 250, green: 255 on a border, blue: 255 where there is no number) and power.json"""
import sys, json, pathlib, numpy as np, pandas as pd
from PIL import Image, ImageDraw
from scipy import ndimage as nd
O = pathlib.Path(__file__).parent.parent / "stories/power"; O.mkdir(parents=True, exist_ok=True)
d = pd.read_csv(sys.argv[1], low_memory=False); d = d[d.year >= 1997]; W, H = 2160, 1080
A = d[d.iso_code.notna() & d.electricity_generation.notna()]; A = A.assign(sw=A.solar_share_elec.fillna(0) + A.wind_share_elec.fillna(0)); A.loc[A.solar_share_elec.isna() & A.wind_share_elec.isna(), "sw"] = np.nan
P = A.pivot_table(index="year", columns="iso_code", values="sw").ffill(limit=3); P = P.rename(columns={"OWID_KOS": "XKX"}); Y1 = int(P.index.max())
code = Image.new("I", (W, H), 0); D = ImageDraw.Draw(code); names = []
for f in sorted(json.load(open(sys.argv[2]))["features"], key=lambda f: -f["properties"]["POP_EST"]):
    q = f["properties"]; k = q["ISO_A3_EH"] if q["ISO_A3_EH"] != "-99" else {"Kosovo": "XKX"}.get(q["NAME"], q["ADM0_A3"]); names.append(k); g = f["geometry"]
    for p in g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]:
        D.polygon([((x + 180) * W / 360, (90 - y) * H / 180) for x, y, *_ in p[0]], fill=len(names))
        for hole in p[1:]: D.polygon([((x + 180) * W / 360, (90 - y) * H / 180) for x, y, *_ in hole], fill=0)
for f in json.load(open(sys.argv[2]))["features"]:      # small countries inside a hole (Lesotho) once more
    q = f["properties"]; k = q["ISO_A3_EH"] if q["ISO_A3_EH"] != "-99" else {"Kosovo": "XKX"}.get(q["NAME"], q["ADM0_A3"]); g = f["geometry"]
    if k in ("LSO", "SMR", "VAT"):
        for p in g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]: D.polygon([((x + 180) * W / 360, (90 - y) * H / 180) for x, y, *_ in p[0]], fill=names.index(k) + 1)
code = np.array(code); la, lo = 90 - (np.arange(H) + .5) * 180 / H, (np.arange(W) + .5) * 360 / W - 180
cr = (code == names.index("RUS") + 1) & (la[:, None] > 44.3) & (la[:, None] < 46.25) & (lo[None] > 32.4) & (lo[None] < 36.62); code[cr] = names.index("UKR") + 1
dist, (jj, ii) = nd.distance_transform_edt(code == 0, return_indices=True); land = code > 0; full = code[jj, ii]
edge = np.zeros((H, W), bool); edge[:, 1:] |= (code[:, 1:] != code[:, :-1]) & land[:, 1:] & land[:, :-1]; edge[1:] |= (code[1:] != code[:-1]) & land[1:] & land[:-1]
print("no numbers:", [k for k in names if k not in P or np.isnan(P[k].iloc[-1])]); w = d[d.country == "World"].set_index("year"); out = []
for y in range(2000, Y1 + 1):
    lut = np.array([np.nan] + [P[k].get(y, np.nan) if k in P else np.nan for k in names]); v = lut[full]; no = np.isnan(v)
    Image.fromarray(np.dstack([np.clip(np.round(np.nan_to_num(v) / 75 * 250), 0, 250).astype(np.uint8), edge * np.uint8(255), no * np.uint8(255)])).save(O / f"p{y}.webp", lossless=True, method=6)
    out.append([y, str(y), f"p{y}", round(float(w.solar_share_elec[y] + w.wind_share_elec[y]), 1)])
key = {k: [round(float(v), 1) for v in P[k].loc[2000:]] for k in ("DNK", "URY", "CHL", "LTU", "DEU", "CHN", "IND", "USA", "BEL", "AUS", "KEN", "PAK", "ESP")}
(O / "power.json").write_text(json.dumps({"box": [-180, 90, 180, -90], "years": out, "fossil": [round(float(v), 1) for v in w.fossil_share_elec.loc[2000:Y1]], "is": key, "all": {k: round(float(P[k].loc[Y1]), 1) for k in names if k in P and not np.isnan(P[k].loc[Y1])}}, separators=(",", ":")))
print(out[0], out[-1], sum(f.stat().st_size for f in O.iterdir()), "bytes", P.loc[Y1].drop([c for c in P if c.startswith("OWID")]).nlargest(8).to_dict())
