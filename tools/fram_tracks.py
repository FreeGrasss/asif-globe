"""The roads of two ships that let themselves freeze in, for the story of the Fram (test/story.js). They never change: ran once, 28 December 2026.
Fram 1893-96: Arctic Ocean Drift Tracks (NSIDC G01358, Colony and Thorndike), a place every two days; from 22 September 1893, the day it froze in. Polarstern 2019-20 (MOSAiC): Nicolaus and others 2021, doi 10.1594/PANGAEA.937184, CC BY 4.0, noon of every day until 30 July 2020, when the floe broke.
  python fram_tracks.py <folder with fram.dat and co1.txt>"""
import datetime as dt, json, math, pathlib, sys
D = dt.date; F = pathlib.Path(sys.argv[1]); O = pathlib.Path(__file__).resolve().parent.parent / "stories" / "fram"; fram, pol = [], []; A, B = D(1893, 9, 22), D(2019, 10, 4)
for l in (F / "fram.dat").read_text().splitlines()[1:]:
    d, x, y = map(float, l.split()[:3]); t = D(1800, 1, 1) + dt.timedelta(d - 1)
    if t >= A: fram.append([(t - A).days, round(math.degrees(math.atan2(y, x)), 2), round(90 - math.hypot(x, y) / 110.949, 3)])
for l in (F / "co1.txt").read_text().split("*/")[1].splitlines()[2:]:
    q = l.split("\t")
    if len(q) > 2 and q[0][11:13] == "12" and q[0][:10] <= "2020-07-30": pol.append([(D.fromisoformat(q[0][:10]) - B).days, round(float(q[2]), 2), round(float(q[1]), 3)])
(O / "tracks.json").write_text(json.dumps({"fram": {"name": "Fram", "start": str(A), "p": fram}, "polarstern": {"name": "Polarstern", "start": str(B), "p": pol}}, separators=(",", ":"))); print(len(fram), fram[0], fram[-1], len(pol), pol[0], pol[-1])
