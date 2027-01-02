"""The sun, a number a year, for the story "It's the sun" (test/story.js): how much power reaches the Earth on a square metre that faces the sun. NOAA climate data record NNLTSI v3 (since 1610, worked out from sunspots and bright spots) and the measured series in it (satellites, since 1978). Run in the test lane, every spring. Writes sun/sun.json: years [year, power], seen [year, measured]"""
import re, json, pathlib, io, requests, numpy as np, pandas as pd, xarray as xr
O = pathlib.Path("sun"); O.mkdir(exist_ok=True); B = "https://noaa-cdr-total-solar-irradiance-pds.s3.amazonaws.com/data/"; ls = lambda d: re.findall(r"<Key>data/" + d + r"([^<]+\.(?:nc|txt))</Key>", requests.get(B[:-5] + "?list-type=2&prefix=data/" + d, timeout=60).text)      # NOAA's own copy for programs: the robots.txt of www.ncei.noaa.gov asks robots to stay out of /data
f = sorted(q for q in ls("yearly/"))[-1]; pathlib.Path("t.nc").write_bytes(requests.get(B + "yearly/" + f, timeout=120).content); d = xr.open_dataset("t.nc"); Y = [[int(str(t)[:4]), round(float(v), 3)] for t, v in zip(d.time.values, d.TSI.values)]
t = requests.get(B + "ancillary-data/" + sorted(q for q in ls("ancillary-data/") if "observed" in q)[-1], timeout=120).text; R = [l.split(",") for l in t.splitlines() if re.match(r"\d{4}-\d\d", l)]
S = {}
for r in R:
    y = int(r[0][:4]); v = next((float(q) for q in r[1:] if 1350 < float(q) < 1370), None)
    if v: S.setdefault(y, []).append(v)
m = [[y, round(float(np.mean(v)), 3)] for y, v in sorted(S.items()) if len(v) > 250]; m += [q for q in Y if q[0] > m[-1][0]]      # the newest year from the yearly record of NOAA, until the measured series has it whole
(O / "sun.json").write_text(json.dumps({"years": [q for q in Y if q[0] >= 1880], "seen": m}, separators=(",", ":"))); print(m)
