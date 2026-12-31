"""The maps for the story "The sea is turning sour" (test/story.js): how acid the water is at the surface, the mean of every year since 1985.
Copernicus Marine, MULTIOBS_GLO_BGC_CARBON_SURFACE_MYNRT_015_008 (Chau, Gehlen and others 2022 and 2024): measurements of ships (SOCAT), filled in with satellites and a neural network, a quarter of a degree. Free to use with "Generated using E.U. Copernicus Marine Service Information".
In two steps, every year when a year is added: tools/acid_fetch.py in the test branch of asif-hycom (the login is in the secrets there), then this one with the folder it gave: python tools/acid_maps.py <folder>
Writes stories/acid/: a<year>.webp, half a degree (red: (pH - 7.9) / 0.3 * 250; blue: 255 where there is nothing, near the poles and on land) and acid.json: per year the mean pH of the sea and how much more acid it is than in 1985, in percent (from the pH, 10^(pH 1985 - pH), our own sum).
The Baltic, the Black Sea and the Sea of Azov are left out (our choice): the alkalinity is worked out from the salt with a rule for the ocean, and that gives a pH below 8 for the Black Sea, where people measure about 8.3.
Checked on 31 December 2026: 8.108 in 1985 and 8.042 in 2024; Copernicus itself says 8.11 and 8.04"""
import sys, json, pathlib, numpy as np
from scipy import ndimage as nd
from PIL import Image
D = pathlib.Path(sys.argv[1]); O = pathlib.Path("stories/acid"); O.mkdir(parents=True, exist_ok=True); LOW, HIGH = 7.9, 8.2
f = next(D.glob("*_my_*_ph.npz")); d = np.load(f); la, Y = d["lat"], d["years"]; P = np.where(d["v"] == -32768, np.nan, (d["v"].astype("i4") + 65536) / 1e4)      # 8.1 times 10,000 is more than the number can hold (32,767), it went round once: put back
if la[0] < la[-1]: P = P[:, ::-1]
J = json.loads(next(D.glob("*_my_*.json")).read_text()); k = 1 + 2 * J["vars"].index("ph"); m = {}
for r in J["rows"]: m.setdefault(int(r[0][:4]), []).append(r[k])
LA, LO = np.meshgrid(90 - (np.arange(720) + .5) / 4, (np.arange(1440) + .5) / 4 - 180, indexing="ij"); INNER = (LA > 40.9) & (LA < 47.6) & (LO > 27) & (LO < 42) | (LA > 53) & (LA < 66.2) & (LO > 9.6) & (LO < 31) & ~((LA > 56.3) & (LO < 12.6))
m = {y: float(np.mean(v)) for y, v in m.items() if len(v) == 12}; first = min(m); out = []
for i, y in enumerate(Y.tolist()):
    if y not in m: continue
    v = P[i].copy(); v[INNER] = np.nan; no = np.isnan(v); j = nd.distance_transform_edt(np.hstack([no, no, no]), return_distances=False, return_indices=True); w = np.hstack([v, v, v])[tuple(j)][:, 1440:2880]; far = nd.distance_transform_edt(np.hstack([no, no, no]))[:, 1440:2880]; far[INNER] = 9      # the land gets the water beside it, so that no gap is left along the coast
    w = nd.gaussian_filter(np.where(no, w, v), 1.2, mode=("nearest", "wrap")); w = np.where(no, w, v).reshape(360, 2, 720, 2).mean((1, 3)); far = far.reshape(360, 2, 720, 2).mean((1, 3))      # the globe cuts it off at the coast (sea9 in globe.js); further than a degree and a half from the sea there is nothing, so that lakes stay empty
    gone = np.clip((far - 2) / 4, 0, 1) * 255; q = np.clip((w - LOW) / (HIGH - LOW) * 250, 0, 250).round()
    Image.fromarray(np.dstack([q, gone * 0, gone]).astype(np.uint8)).save(O / f"a{y}.webp", lossless=True, method=6); out.append([y, str(y), f"a{y}", round((10 ** (m[first] - m[y]) - 1) * 100, 1), round(m[y], 3)])
(O / "acid.json").write_text(json.dumps({"box": [-180, 90, 180, -90], "years": out}, separators=(",", ":"))); print(out[0], out[-1], round(sum(p.stat().st_size for p in O.glob("*")) / 1e6, 2), "MB")
