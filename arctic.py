#!/usr/bin/env python3
"""The Arctic forecast as a story (Freegrass, 30 December 2026: "turn the arctic weather forecast into a daily story, with a button; watch the forecast", "a short forecast, and a long one").
  python arctic.py            reads the maps in site/ (four weather models, the ice) and the reports of the airports, and writes site/arctic.json: the sentences of the short and the long story, each with its map, its hours, its place and its source; and site/kept.json: what we said and what was measured, to see how much came true
  python arctic.py show       prints them too
Freegrass, 31 December 2026: "A normal forecast starts with what happened the last day for real, and then makes the forecast. This was the weather today, it rained in Antwerp, and it was dry in Brussels. For the coming days we expect between this and that much rain. If we take a range, people will take us more serious. Its a weather forecast, not a prediction market tool." And: "Keep your forecast to 5 days maximum. Focus on the next 3 days."
So: 1. the past day, measured; 2. the next three days, always "between this and that"; 3. day four and five, short and less sure; 4. the ice, two or three sentences.
Every number is worked out here from the same maps that the globe shows, or it was reported by an airport. "Between" is the lowest and the highest of the weather models (NOAA, ECMWF, Canada, UK Met Office), a little wider for the temperature (WIDE). The sentences are fixed, no AI at run time. "words" and "front" in arctic.json are the same sentences for the weather page and the front page of the website. The page (forecast() in test/story.js, asifUnits.fill() on the website) only turns the units: {T:-12} a temperature, {dT:5} a difference, {km:40} a length, {a:60} thousand km² (always metric), {v:90} a speed in km/h, {cm:5} snow.
Rules: say what has been and what is expected; a sentence is only told when its number is worth it (the limits stand beside every part)."""
import datetime as dt, json, math, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
B = Path("site"); H = dt.timedelta(hours=1); now = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
R = math.radians
UT = lambda s: dt.datetime.strptime(s[:13], "%Y-%m-%dT%H")
# where things are: name after "near"/"over", with the word that belongs to it
PLACES = [("near the North Pole", 90, 0), ("north of Svalbard", 83.3, 20), ("north of Greenland", 85.3, -40), ("north of Franz Josef Land", 84.5, 58), ("north of the Laptev Sea", 81.5, 128), ("north of the East Siberian Sea", 79.5, 168), ("north of the Beaufort Sea", 79.5, -142), ("in Fram Strait", 79.3, -2), ("near Svalbard", 78, 17),
          ("over the Greenland Sea", 74.5, -8), ("over the Norwegian Sea", 68, 3), ("over the Barents Sea", 73.7, 38), ("near Novaya Zemlya", 74, 56), ("near Franz Josef Land", 80.7, 55), ("over the Kara Sea", 76.3, 74), ("near Severnaya Zemlya", 79.3, 97), ("over the Laptev Sea", 76, 125), ("near the New Siberian Islands", 75, 143),
          ("over the East Siberian Sea", 73, 162), ("near Wrangel Island", 71.2, -179.5), ("over the Chukchi Sea", 70, -168), ("near the Bering Strait", 66, -169), ("over the Bering Sea", 59, -178), ("over the Beaufort Sea", 72.5, -140), ("near Banks Island", 73, -122), ("in the Canadian Archipelago", 75, -100), ("near Ellesmere Island", 80.5, -78),
          ("in the Lincoln Sea", 83.3, -56), ("over Baffin Bay", 73, -67), ("over Davis Strait", 66, -57), ("over the Labrador Sea", 58, -52), ("over Hudson Bay", 59, -86), ("in Foxe Basin", 67, -78), ("in Denmark Strait", 67, -26), ("near Iceland", 64.5, -18), ("near the southern tip of Greenland", 60, -43), ("on the south-east coast of Greenland", 65, -38),
          ("on the north-east coast of Greenland", 78, -20), ("over the Greenland ice sheet", 73, -40), ("in the west of Greenland", 68, -50), ("on the coast of northern Norway", 69.8, 20), ("over the Gulf of Alaska", 56, -146), ("on the south coast of Alaska", 60.6, -147), ("on the coast of Norway", 62, 6), ("on the coast of Labrador", 57, -62), ("near the Aleutian Islands", 52.5, -172), ("near Kamchatka", 54, 161), ("south of Iceland", 58.5, -20), ("south of Greenland", 55, -42), ("over the North Sea", 57.5, 3), ("over the ocean west of Ireland", 53, -18), ("in the interior of Alaska", 65, -152), ("in Yukon", 64, -137), ("over the Sea of Okhotsk", 55, 150), ("in the north-west of Canada", 65, -118),
          ("over Scandinavia", 65, 17), ("on the Kola Peninsula", 67.5, 35), ("in the north of Russia", 65, 48), ("in the west of Siberia", 65, 74), ("in the middle of Siberia", 66, 98), ("on the Taimyr Peninsula", 74, 100), ("in Yakutia", 66, 130), ("in the east of Siberia", 67, 153), ("in Chukotka", 67, 175)]
# pieces of the sea for the ice: name, middle, box (south, north, west, east; east may go past 180)
SEAS = {"the Beaufort Sea": (73, -140, 70, 77, -155, -125), "the Chukchi Sea": (71, -170, 68, 75, -180, -157), "the East Siberian Sea": (73.5, 163, 70.5, 77, 148, 180), "the Laptev Sea": (76, 126, 73, 80, 108, 143), "the Kara Sea": (76, 74, 71.5, 80, 60, 98), "the north of the Barents Sea": (79.5, 42, 76.5, 82, 25, 62),
        "the ocean north of Svalbard": (83, 20, 81, 85.5, 0, 45), "the ocean north of Greenland": (85, -38, 83.8, 87.5, -65, -10), "Fram Strait": (79.3, -6, 77.5, 81.5, -15, 3), "the ice east of Greenland": (74, -17, 70.5, 77.5, -23, -9), "Baffin Bay": (73, -66, 68, 77, -75, -57), "the middle of the Arctic Ocean": (88, 180, 85.5, 90, -180, 180), "the ocean north of Alaska": (79, -150, 77, 83, -172, -130)}
# what the ice can go towards
GOALS = [("Greenland", 80, -40), ("Svalbard", 78.5, 17), ("Franz Josef Land", 80.7, 55), ("Novaya Zemlya", 74.5, 58), ("Siberia", 73, 100), ("Siberia", 72, 130), ("Siberia", 70.5, 155), ("the Bering Strait", 66, -169), ("Alaska", 70.5, -152), ("Canada", 74, -124), ("Canada", 79, -98), ("Baffin Island", 70, -68), ("the North Pole", 90, 0), ("the Labrador Sea", 58, -55), ("the Atlantic", 66, -10)]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def far(a, b):
    """kilometres between two places (latitude, longitude)"""
    p, q = R(a[0]), R(b[0]); return 6371 * math.acos(max(-1, min(1, math.sin(p) * math.sin(q) + math.cos(p) * math.cos(q) * math.cos(R(a[1] - b[1])))))
def way(a, b):
    """the direction from a to b, degrees from north"""
    p, q, d = R(a[0]), R(b[0]), R(b[1] - a[1]); return math.degrees(math.atan2(math.sin(d) * math.cos(q), math.cos(p) * math.sin(q) - math.sin(p) * math.cos(q) * math.cos(d))) % 360
turn = lambda a, b: abs((a - b + 180) % 360 - 180)
place = lambda la, lo: min(PLACES, key=lambda n: far((la, lo), n[1:]))[0]
def goal(a, deg):
    q = sorted((turn(way(a, g[1:]), deg), g[0]) for g in GOALS if far(a, g[1:]) > 250); return q[0][1] if q[0][0] < 35 else None
def when(t):
    """a time as people say it, in UTC"""
    h = t.hour; part = "night" if h < 5 else "morning" if h < 11 else "afternoon" if h < 17 else "evening"; d = t - 6 * H if h < 5 else t; return f"{DAYS[d.weekday()]} {part}"
day = lambda t: DAYS[t.weekday()]
join = lambda L: L[0] if len(L) == 1 else ", ".join(L[:-1]) + " and " + L[-1]


class Air:
    """the maps of one weather model, as they lie on the globe: one degree, row 0 at 89.5 north, column 0 at 0.5 east"""
    def __init__(s, folder="", name="NOAA"):
        B = globals()["B"] / folder; s.name = name; j = json.loads((B / "weather.json").read_text()); s.j, s.r = j, j["r"]; s.t = [UT(q[0]) for q in j["frames"]]; s.run = UT(j["run"]); rows = 45; s.la = 89.5 - np.arange(rows); s.lo = np.arange(360) + .5
        im = lambda n: np.asarray(Image.open(B / n).convert("RGB"))[:rows].astype(np.float32); F = [q[1] for q in j["frames"]]
        un = lambda a, k: s.r[k][0] + (a / 255) ** s.r[k][2] * (s.r[k][1] - s.r[k][0])
        m = [im(n + ".webp") for n in F]; s.T = np.stack([un(a[..., 0], "t") for a in m]); s.u = np.stack([un(a[..., 1], "u") for a in m]); s.v = np.stack([un(a[..., 2], "u") for a in m]); s.w = np.hypot(s.u, s.v) * 3.6
        s.p = np.stack([(lambda a: 850 + (a[..., 0] * 256 + a[..., 1]) / 256)(im(n + "p.webp")) for n in F]); s.rain = np.stack([un(im(n + "r.webp")[..., 0], "r") for n in F])      # mm an hour
        s.A = np.cos(np.radians(s.la))[:, None] * np.ones(360); s.LA, s.LO = np.meshgrid(s.la, s.lo, indexing="ij"); s.lows = [[(s.t[c[0]], c[2], (c[1] + 540) % 360 - 180, c[3]) for c in q["at"]] for q in j["hl"] if q["k"] == "L"]
    def near(s, la, lo, km):
        return 6371 * np.arccos(np.clip(np.sin(np.radians(la)) * np.sin(np.radians(s.LA)) + np.cos(np.radians(la)) * np.cos(np.radians(s.LA)) * np.cos(np.radians(s.LO - lo)), -1, 1)) < km
    def i(s, t): return int(np.argmin([abs((q - t).total_seconds()) for q in s.t]))


class Ice:
    """the ice of icemove.py: the last map, how far it went (stacks of steps) and where it will go"""
    def __init__(s):
        s.j = json.loads((B / "ice/ice.json").read_text())["move"]["n"]; f = s.j["frame"]; s.n, s.lim, s.cy = f["n"], f["lim"], f["cy"]; c = 2 * s.lim / s.n; a = np.arange(s.n); x, y = -s.lim + c * (a + .5), s.cy + s.lim - c * (a + .5); X, Y = np.meshgrid(x, y)
        from icemove import earth; s.LO, s.LA = earth("n", X, Y); s.X, s.Y = X, Y; s.last = dt.datetime.strptime(s.j["days"][-1], "%Y%m%d") + s.j["hour"] * H
        q = np.asarray(Image.open(B / f"ice/drift/mn{s.j['days'][-1]}.webp").convert("RGB")); s.ice = (q[..., 2] - 1.) / 254 > .6
        s.ahead = s.stack("n_ahead"); s.past = [(d, s.stack("n" + d)) for d in s.j["ways"][-2:]]
        # the way "north" on the flat map, in every place
        up = -(X + 1j * Y) / np.maximum(np.hypot(X, Y), 1); s.north = up
    def stack(s, name):
        a = np.asarray(Image.open(B / f"ice/m/way/{name}.webp").convert("RGB")).astype(int); k = a.shape[0] // s.n; r, u = (a[..., 0] << 4 | a[..., 2] >> 4) / 4 - 512, (a[..., 1] << 4 | a[..., 2] & 15) / 4 - 512; return (r + 1j * u).reshape(k, s.n, s.n)
    def go(s, F, mask):
        """the mean way in a mask: kilometres and degrees from north"""
        z = (F / s.north)[mask & s.ice]; z = z[np.isfinite(z)]
        if len(z) < 6: return None
        # direction and length: the mean of the vectors, turned back to north in the middle of the piece
        m = z.mean(); return abs(m), -math.degrees(math.atan2(m.imag, m.real)) % 360
    def box(s, b):
        la0, la1, w, e = b; lo = (s.LO - w) % 360; return (s.LA > la0) & (s.LA < la1) & (lo <= e - w)
    def spot(s, la, lo, km):
        return 6371 * np.arccos(np.clip(np.sin(np.radians(la)) * np.sin(np.radians(s.LA)) + np.cos(np.radians(la)) * np.cos(np.radians(s.LA)) * np.cos(np.radians(s.LO - lo)), -1, 1)) < km


# ------------------------------------------------ what was really measured: the airports and weather stations (METAR, the last 24 hours, from the US National Weather Service)
STATIONS = {q[0]: (q[1], q[2], float(q[3]), float(q[4]), int(q[5])) for q in (l.split("|") for l in """ENSB|Longyearbyen|on Svalbard|78.25|15.47|1
BGTL|Pituffik|in the north-west of Greenland|76.53|-68.70|1
CWEU|Eureka|on Ellesmere Island|79.98|-85.93|1
CYLT|Alert|on Ellesmere Island|82.50|-62.33|1
CYRB|Resolute|in the Canadian Archipelago|74.72|-94.97|1
PABR|Utqiaġvik|in the north of Alaska|71.29|-156.77|1
PASC|Deadhorse|in the north of Alaska|70.19|-148.48|0
ENTC|Tromsø|in the north of Norway|69.68|18.92|1
UOOO|Norilsk|in the north of Siberia|69.31|87.33|1
BGJN|Ilulissat|in the west of Greenland|69.24|-51.06|1
CYCB|Cambridge Bay|in the north of Canada|69.11|-105.14|1
ULMM|Murmansk|in the north-west of Russia|68.78|32.75|1
BGSF|Kangerlussuaq|in the west of Greenland|67.01|-50.71|0
PAOT|Kotzebue|in the north-west of Alaska|66.88|-162.60|0
USDD|Salekhard|in the west of Siberia|66.59|66.61|1
BIAR|Akureyri|in the north of Iceland|65.66|-18.07|0
BGKK|Kulusuk|in the east of Greenland|65.57|-37.12|1
UHMA|Anadyr|in the far east of Siberia|64.73|177.74|1
PAOM|Nome|in the west of Alaska|64.51|-165.44|1
BGGH|Nuuk|in the south-west of Greenland|64.19|-51.68|1
CYFB|Iqaluit|on Baffin Island|63.76|-68.56|1
UERR|Yakutsk|in the east of Siberia|62.09|129.77|1
BIRK|Reykjavik|in Iceland|64.13|-21.94|1
BGBW|Narsarsuaq|in the south of Greenland|61.16|-45.43|0
ENHF|Hammerfest|in the north of Norway|70.68|23.67|0
ENSS|Vardø|in the north of Norway|70.35|31.04|0
ENKR|Kirkenes|in the north of Norway|69.73|29.89|0
ENHV|Honningsvåg|near the North Cape|71.01|25.98|0
ENBO|Bodø|in Norway|67.27|14.37|0
ENAN|Andenes|in the north of Norway|69.29|16.14|0
ULAA|Arkhangelsk|in the north of Russia|64.60|40.72|1
UHMM|Magadan|on the Sea of Okhotsk|59.91|150.72|1
USRR|Surgut|in the west of Siberia|61.34|73.40|0
PASN|St. Paul|on an island in the Bering Sea|57.17|-170.22|1
PABE|Bethel|in the west of Alaska|60.78|-161.84|0
PAFA|Fairbanks|in Alaska|64.80|-147.87|1
CYEV|Inuvik|in the north-west of Canada|68.30|-133.48|1
CYUB|Tuktoyaktuk|in the north-west of Canada|69.43|-133.03|0
CYIO|Pond Inlet|on Baffin Island|72.69|-77.97|1
CYBB|Kugaaruk|in the north of Canada|68.53|-89.81|0
CYZF|Yellowknife|in the north of Canada|62.46|-114.44|1
CYXY|Whitehorse|in Yukon|60.71|-135.07|0
CYYQ|Churchill|on Hudson Bay|58.74|-94.07|1
CYVP|Kuujjuaq|in the north of Quebec|58.10|-68.42|1
CYRT|Rankin Inlet|on Hudson Bay|62.81|-92.12|0
CYBK|Baker Lake|in the north of Canada|64.30|-96.08|0
CYUX|Sanirajak|in the north of Canada|68.78|-81.24|0
CYTE|Kinngait|on Baffin Island|64.23|-76.53|0
CYZS|Coral Harbour|on Hudson Bay|64.19|-83.36|0
CYVM|Qikiqtarjuaq|on Baffin Island|67.55|-64.03|0
CYPH|Inukjuak|on Hudson Bay|58.47|-78.08|0
CYSY|Sachs Harbour|on Banks Island|71.99|-125.24|0
CYVQ|Norman Wells|in the north-west of Canada|65.28|-126.80|0
CYGT|Igloolik|in the north of Canada|69.36|-81.82|0
EFRO|Rovaniemi|in Finland|66.56|25.83|1
EFIV|Ivalo|in the north of Finland|68.61|27.41|0
ESNQ|Kiruna|in the north of Sweden|67.82|20.34|1
BIEG|Egilsstaðir|in the east of Iceland|65.28|-14.40|0""".splitlines())}
METAR = "https://tgftp.nws.noaa.gov/data/observations/metar/cycles/{:02d}Z.TXT"
FALLS = re.compile(r"^[-+]?(?:MI|PR|BC|SH|TS|FZ)*((?:DZ|RA|SN|SG|PL|GS|GR|IC|UP)+)$")      # not VC (near the airport), BLSN and DRSN (snow that blows up from the ground)


def get(u, t=60):
    return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "ASIF Charts (forum.arctic-sea-ice.net companion site)"}), timeout=t).read()


class Real:
    """the reports of the last 24 hours: per station the temperatures, the hardest wind and the hours with snow or rain"""
    def __init__(s, box=None):
        def one(h):
            try: return (Path(box) / f"{h:02d}.txt").read_bytes().decode("latin1") if box else get(METAR.format(h)).decode("latin1")
            except Exception as e: print("::warning::no reports of hour", h, repr(e)[:90]); return ""
        with ThreadPoolExecutor(6) as p: T = list(p.map(one, range(24)))
        R9 = {c: {} for c in STATIONS}
        for l in "\n".join(T).splitlines():
            q = l.split(); q = q[1:] if q and q[0] in ("METAR", "SPECI") else q
            if len(q) < 4 or q[0] not in R9: continue
            m = re.fullmatch(r"(\d\d)(\d\d)(\d\d)Z", q[1])
            if not m: continue
            for back in range(3):
                d = now.date() - dt.timedelta(days=back)
                if d.day == int(m[1]) and int(m[2]) < 24 and int(m[3]) < 60:
                    t = dt.datetime(d.year, d.month, d.day, int(m[2]), int(m[3]))
                    if now - 24 * H <= t <= now + H: R9[q[0]][t] = q[2:]
                    break
        s.at = {}
        for c, L in R9.items():
            T9, W9, F9 = [], [], {}
            for t, q in sorted(L.items()):
                body = q[:next((i for i, x in enumerate(q) if x in ("RMK", "TEMPO", "BECMG", "NOSIG")), len(q))]
                for x in body:
                    if (m := re.fullmatch(r"(M?)(\d\d)/(?:M?\d\d|//)?", x)): T9.append((t, -int(m[2]) if m[1] else int(m[2]))); break
                for x in body:
                    if (m := re.fullmatch(r"(?:VRB|\d{3})(\d{2,3})(?:G(\d{2,3}))?(KT|MPS)", x)): W9.append((max(int(m[1]), int(m[2] or 0)) * (1.852 if m[3] == "KT" else 3.6), t)); break
                if (m := re.search(r"PK WND \d{3}(\d{2,3})/", " ".join(q))): W9.append((int(m[1]) * 1.852, t))
                kinds = {k for x in body for m in [FALLS.match(x)] if m for k in (("freezing rain",) if "FZ" in x and ("RA" in x or "DZ" in x) else ("snow",) if any(w in m[1] for w in ("SN", "SG", "PL", "GS")) else ("rain",) if "RA" in m[1] or "DZ" in m[1] else ())}
                for k in kinds: F9.setdefault(k, set()).add(t.replace(minute=0))
            # one wrong report is not a storm or a record: a thermometer that jumps 15 degrees and back, a gust far above all others
            T9 = [q for i, q in enumerate(T9) if len(T9) < 3 or min(abs(q[1] - T9[k][1]) for k in (i - 1, i + 1) if 0 <= k < len(T9)) < 12]; W9.sort(reverse=True)
            while len(W9) > 2 and W9[0][0] > 90 and W9[1][0] < .6 * W9[0][0]: W9.pop(0)
            hrs = {t.replace(minute=0) for t, _ in T9}
            if len(hrs) >= 8: s.at[c] = {"T": T9, "mean": float(np.mean([np.mean([v for t, v in T9 if t.replace(minute=0) == h]) for h in hrs])), "wind": W9[0] if W9 else (0, now), "falls": {k: len(v) for k, v in F9.items()}, "hours": len(hrs)}
        print(len(s.at), "of", len(STATIONS), "stations have reported")


def web(name):
    """a small file of the charts site"""
    f = B / Path(name).name
    try: return json.loads(f.read_text() if f.exists() else get("https://asif-charts.github.io/charts/" + name))
    except Exception as e: print("::warning::not there:", name, repr(e)[:120]); return None


MODELS = [("", "NOAA"), ("ecmwf/", "ECMWF"), ("gdps/", "Canada"), ("ukmo/", "UK Met Office")]; WIDE = 1.5      # degrees that the span of the models gets extra on both sides: four models together are always too sure of themselves
num9 = {1: "one", 2: "two", 3: "three", 4: "four"}
five = lambda v: round(v / 5) * 5
def span(L, unit, step=5, least=None):
    """ "between {v:70} and {v:85}" of a list of numbers: down and up to steps of 5, and never two times the same"""
    a, b = math.floor(min(L) / step) * step, math.ceil(max(L) / step) * step; least = least or 2 * step
    while b - a < least: a, b = (a - step, b) if min(L) - a < b - max(L) and a > step else (a, b + step)
    return f"between {{{unit}:{a}}} and {{{unit}:{b}}}"
def warm(lo, hi):
    lo, hi = round(lo), round(hi); return f"between {{T:{lo}}} and {{T:{hi}}}"
def apart(L, km, most, where=lambda q: q):
    """the first ones of a list that do not lie on top of each other"""
    out = []
    for q in L:
        if len(out) < most and all(far(where(q), where(o)) > km for o in out): out.append(q)
    return out


def tell(real=None):
    air = []
    for f, n in MODELS:
        try:
            a = Air(f, n)
            if a.t[-1] >= now + 96 * H and now - a.run < 40 * H: air.append(a)
            else: print("::warning::too old:", n, a.run)
        except Exception as e: print("::warning::not there:", n, repr(e)[:120])
    gfs = air[0]; assert gfs.name == "NOAA", "no maps of NOAA"; assert len(air) > 1, "only one model: no span"
    real = real or Real(); st = web("stations/stations.json") or {"stations": []}; normal = {q["icao"]: q["normal"] for q in st["stations"] if q.get("normal") is not None}; ST = {c: (*STATIONS[c], q) for c, q in real.at.items()}; pos = lambda c: STATIONS[c][2:4]; name = lambda c: STATIONS[c][0]; sits = lambda c: f"{STATIONS[c][0]}, {STATIONS[c][1]}"
    out, facts = [], {}; t0, t3 = now - 24 * H, now + 72 * H; NOAA = f"Map: NOAA GFS, {gfs.run.day} {gfs.run:%b} {gfs.run:%H} UTC"; REAL = "Measured by airports and weather stations (METAR)"; SPAN = f"Between: the lowest and highest of {num9[len(air)]} models ({', '.join(a.name for a in air)}) · {NOAA}"
    lon = lambda v: (v + 540) % 360 - 180; past, ahead, later, last = "The past day", "The next three days", "Day four and five", "And the ice"; HL = {"hl": 1}; TOP = [-45, 90, 1.35]; winter = now.month in (11, 12, 1, 2, 3)
    def say(ch, x, k, a, b, cam, src, short=None, on=None, fly=3, long=None, tags=None):
        """one sentence. short: True (also in the short story) or the words for the short one. tags: names with a number on the map, [longitude, latitude, name, number]"""
        s = {"c": ch, "x": x, "k": k, "h": [a.strftime("%Y-%m-%dT%H:%MZ"), b.strftime("%Y-%m-%dT%H:%MZ")], "cam": [round(q, 1) for q in cam], "src": src, "fly": fly}
        if on: s["on"] = on
        s["long"] = max(long or 0, round(len(x.split()) * .34 + 2.5, 1))      # time enough to read it
        if tags: s["tags"] = tags
        if short: s["short"] = short if isinstance(short, str) else 1
        out.append(s)
    tag = lambda c, v: [round(pos(c)[1], 1), round(pos(c)[0], 1), name(c), v]
    blow = lambda a, la, lo, t, km=800, hrs=6: float(max(a.w[i][a.near(la, lo, km)].max() for i in range(len(a.t)) if abs((a.t[i] - t).total_seconds()) <= hrs * 3600))
    # ------------------------------------------------ 1. the past day, measured
    L = sorted((min((c for c in q if t0 <= c[0] <= now and (c[1] > 60 or c[1] > 50 and c[3] < 965)), key=lambda c: c[3], default=None) or (now, 0, 0, 9999) for q in gfs.lows), key=lambda c: c[3]); L = [c for c in L if c[3] < 992]; L = L[:1] + [c for c in L[1:] if c[1] > 64 and far(c[1:3], L[0][1:3]) > 1500][:1];      # the deepest of all, and the deepest of the real north
    word = lambda v: "storm" if v >= 75 else "low"
    x = "This was the weather of the Arctic in the past day. "
    if L: V = [word(blow(gfs, c[1], c[2], c[0])) for c in L]; x += f"A {V[0]} of {L[0][3]} hPa lay {place(*L[0][1:3])}" + (f", and {'another one' if V[1] == V[0] else 'a ' + V[1]} of {L[1][3]} hPa {place(*L[1][1:3])}" if len(L) > 1 else "") + "."
    else: x += "No deep low anywhere: it was a quiet day."
    say(past, x, "wind", t0, now, TOP, NOAA, True, HL, 2.5, 11)
    G = sorted(ST, key=lambda c: -ST[c][5]["wind"][0]); G3 = apart([c for c in G if ST[c][5]["wind"][0] >= 60], 500, 6, pos); facts["wind"] = [[name(c), round(ST[c][5]["wind"][0])] for c in G[:8]]
    if G3:
        g = G3[0]; v = ST[g][5]["wind"][0]; say(past, f"The strongest wind on land was measured in {sits(g)}: {{v:{round(v)}}}" + ((f". In {sits(G3[1])}, it blew just as hard." if abs(v - ST[G3[1]][5]['wind'][0]) < 1.5 else f". In {sits(G3[1])}, it was {{v:{round(ST[G3[1]][5]['wind'][0])}}}.") if len(G3) > 1 else "."), "wind", t0, now, [lon(pos(g)[1]), min(82, pos(g)[0] + 4), 1.9], REAL + f" · {NOAA}", None, HL, 3.5, 9, [tag(c, f"{{v:{round(ST[c][5]['wind'][0])}}}") for c in G3])
    lowest, highest = {c: min(v for _, v in q["T"]) for c, q in real.at.items()}, {c: max(v for _, v in q["T"]) for c, q in real.at.items()}; cold, mild = min(lowest, key=lowest.get), max(highest, key=highest.get); some = apart([cold, mild, *(c for c in ST if STATIONS[c][4])], 750, 16, pos)
    say(past, f"It was coldest in {sits(cold)}: {{T:{lowest[cold]}}}. The mildest place was {sits(mild)}, with {{T:{highest[mild]}}}.", "temp", t0, now, TOP, REAL + f" · {NOAA}", None, None, 3, 9, [tag(c, f"{{T:{lowest[c] if c == cold else highest[c] if c == mild else round(ST[c][5]['mean'])}}}") for c in some])
    off = {c: real.at[c]["mean"] - normal[c] for c in real.at if c in normal}; facts["off normal"] = {name(c): round(v, 1) for c, v in off.items()}
    if off:
        o = sorted(off, key=lambda c: -abs(off[c])); a = o[0]; b = next((c for c in o if off[c] * off[a] < 0 and abs(off[c]) >= 4), None); w9 = lambda v: "warmer" if v > 0 else "colder"; up = sum(v > 1.5 for v in off.values()); dn = sum(v < -1.5 for v in off.values())
        if abs(off[a]) >= 6: say(past, f"In {sits(a)}, it was {{dT0:{abs(off[a]):.0f}}} {w9(off[a])} than normal for these days." + (f" But in {sits(b)}, it was {{dT0:{abs(off[b]):.0f}}} {w9(off[b])}." if b else f" At {up if off[a] > 0 else dn} of the {len(off)} stations it was {w9(off[a])} than normal."), "temp", t0, now, TOP, REAL + " · Normal: 1991-2020, NOAA", True, None, 3, 10, [tag(c, "normal" if abs(off[c]) < 1.5 else ("+" if off[c] > 0 else "−") + f"{{dT0:{abs(off[c]):.0f}}}") for c in apart(o, 600, 16, pos)])
    F = {k: sorted((c for c in ST if ST[c][5]["falls"].get(k, 0) >= n), key=lambda c: -ST[c][5]["falls"][k]) for k, n in (("snow", 6), ("rain", 2), ("freezing rain", 1))}; dry = [c for c in ST if not ST[c][5]["falls"] and ST[c][5]["hours"] >= 14 and STATIONS[c][4]]; facts["falls"] = {k: [[name(c), ST[c][5]["falls"][k]] for c in v] for k, v in F.items()}; S3 = apart(F["snow"], 900, 3, pos); R3 = apart([c for c in F["rain"] if c not in S3], 700, 2, pos); D3 = apart(dry, 1500, 2, pos)
    p9 = ([f"It snowed for hours in {join([name(c) for c in S3])}."] if S3 else []) + ([f"In {join([name(c) for c in R3])} it rained{', in the middle of winter' if now.month in (12, 1, 2) else ''}."] if R3 else []) + ([f"In {join([name(c) for c in F['freezing rain'][:2]])} the rain froze on the ground."] if F["freezing rain"] else []) + ([f"It stayed dry in {join([name(c) for c in D3])}."] if D3 else [])
    if len(p9) > 1: say(past, " ".join(p9), "rain", t0, now, TOP, REAL + f" · {NOAA}", None, None, 3, 10, [tag(c, "snow") for c in apart(F["snow"], 700, 7, pos)] + [tag(c, "rain") for c in R3] + [tag(c, "freezing rain") for c in F["freezing rain"][:2]] + [tag(c, "dry") for c in D3])
    kept = check(real, facts)
    if (q := facts.get("checked")): say(past, q["say"], "temp", t0, now, TOP, f"Our forecast of {q['made']}, for the temperature of the whole day · {REAL}", None, None, 2, 10, [tag(c, w) for c, w in q["tags"]])
    ti = web("today.json"); J = max((q for q in ti["sources"] if (now.date() - dt.date.fromisoformat(q["date"])).days <= 3), key=lambda q: (q["date"], q["name"] == "JAXA"), default=None) if ti else None
    if J:
        d = dt.date.fromisoformat(J["date"]); v = J["day"]; pl = J["place"]; nth = {1: "the lowest", 2: "the second lowest", 3: "the third lowest"}.get(pl)
        say(past, f"And the ice? On {d.day} {d:%B} there was {J['value']:.2f} million km² of it, {'and that hardly changed since the day before' if abs(v) < 8 else f'{{a:{abs(v)}}} ' + ('more' if v > 0 else 'less') + ' than the day before'}." + (f" That is {nth} for that date since {J['since']}." if nth else ""), "ice", now - 48 * H, now, TOP, f"{J['name']} · Map: AWI (AMSR2)", True, {"air": 0}, 3, 9)
    # ------------------------------------------------ 2. the next three days, every number a span
    def lows(a, b, deep, north=61):
        """the lows of all models between two times, the same low of several models together: [[model, (time, latitude, longitude, hPa), its whole track], ...]"""
        P = [(m, min(z, key=lambda c: c[3]), q) for m, x9 in enumerate(air) for q in x9.lows for z in [[c for c in q if a < c[0] <= b and (c[1] > north or c[1] > 50 and c[3] < 965)]] if z]; P.sort(key=lambda p: p[1][3]); G = []
        for m, c, q in P:
            g = next((g for g in G if any(m2 != m and far(c[1:3], z[1:3]) < 900 and abs((c[0] - z[0]).total_seconds()) < 18 * 3600 or m2 != m and any(far(p[1:3], z[1:3]) < 500 and abs((p[0] - z[0]).total_seconds()) < 7 * 3600 for p in q) for m2, z, _ in g)), None)
            if g is None: G.append([(m, c, q)])
            elif all(m2 != m for m2, _, _ in g): g.append((m, c, q))
        return [g for g in G if g[0][1][3] < deep]
    told = []
    for g in [g for g in lows(now, t3, 993) if len(g) >= min(3, len(air))][:4]:
        if len(told) > 1 or any(far(g[0][1][1:3], o[1:3]) < 1300 for o in told): continue
        c = min((q for m, q, _ in g if m == 0), default=g[0][1], key=lambda q: q[3]); q = next((q for m, _, q in g if m == 0), g[0][2]); was = [z for z in q if now - 15 * H <= z[0] <= now + 2 * H]; P = [z[3] for _, z, _ in g]; W = [blow(air[m], z[1], z[2], z[0]) for m, z, _ in g]; lo, hi = min(P) - 1, max(P) + 1; hi = max(hi, lo + 4); v = span([.95 * min(W), 1.05 * max(W)], "v"); facts.setdefault("lows ahead", []).append([c[0].isoformat(), place(*c[1:3]), P, [round(w) for w in W]]); gale = max(W) >= 75
        if was and (c[0] - now).total_seconds() < 15 * 3600:
            z = was[-1]; e = [max((p for p in q9 if p[0] <= t3), key=lambda p: p[0]) for _, _, q9 in g]; go = max((p for p in q if p[0] <= t3), key=lambda p: p[0]); te = min(p[0] for p in e); pe = [min(q9, key=lambda p: abs((p[0] - te).total_seconds()))[3] for _, _, q9 in g]; moved = place(*go[1:3]) != place(*z[1:3]); w9 = word(max(W))
            x = f"The {w9} {place(*z[1:3])} is past its best." + (f" It moves on {place(*go[1:3]).replace('over ', 'to ', 1).replace('near ', 'towards ', 1)}, with wind {v}." if moved else f" It still brings wind {v}.") + (f" By {when(te)} there is not much left of it." if max(pe) > z[3] + 5 and (te - now).total_seconds() > 18 * 3600 else ""); a9, b9, cam = now, min(t3, te + 6 * H), [lon((z[2] + lon(go[2] - z[2]) / 2)), min(82, (z[1] + go[1]) / 2), 2.1]
        else:
            x = (f"The {word(max(W))} {place(*was[-1][1:3])} gets deeper: from {was[-1][3]} hPa now to between {lo} and {hi} on {when(c[0])}, {place(*c[1:3])}." if was else f"A new {word(max(W))} is on its way. On {when(c[0])} it lies {place(*c[1:3])}, between {lo} and {hi} hPa deep.") + f" Around it: wind {v}" + (", and harder in the gusts." if gale else "."); a9, b9, cam = max(now, c[0] - 36 * H), min(t3, c[0] + 9 * H), [lon(c[2]), min(82, c[1]), 2.1]
        say(ahead, x, "wind", a9, b9, cam, SPAN, len(told) == 0, HL, 3.5, 13); told.append(c)
    ice9 = lambda a: (a.LA > 61) & (a.LA < 83) & (np.abs(a.LO - 360 + 41) < np.where(a.LA > 68, 16, 7)); idx = lambda a: [i for i, t in enumerate(a.t) if now < t <= t3]; top = [np.where((a.LA > 60) & ~ice9(a), a.w[idx(a)].max(0), 0) for a in air]; M9 = np.mean(top, 0); y, x9 = np.unravel_index(M9.argmax(), M9.shape); la, lo = float(gfs.la[y]), lon(float(gfs.lo[x9])); nb = gfs.near(la, lo, 250); W = [float(q[nb].max()) for q in top]; ser = np.mean([np.interp([(gfs.t[i] - now).total_seconds() for i in idx(gfs)], [(t - now).total_seconds() for t in a.t], a.w[:, nb].max(1)) for a in air], 0); tm = gfs.t[idx(gfs)[int(ser.argmax())]]; facts["hardest wind"] = [place(la, lo), tm.isoformat(), [round(w) for w in W]]
    if max(W) > 62 and all(far((la, lo), c[1:3]) > 1200 or abs((tm - c[0]).total_seconds()) > 18 * 3600 for c in told): say(ahead, f"The strongest wind {'of all ' if told else ''}is expected {place(la, lo)} on {when(tm)}: {span([.95 * min(W), 1.05 * max(W)], 'v')}, and harder in the gusts.", "wind", max(now, tm - 24 * H), min(t3, tm + 9 * H), [lo, min(82, la), 2.3], SPAN, not told, HL, 3.5, 9)
    # the temperature at real places: what was measured there in the past day, plus what every model changes from now on
    D = (now + 60 * H).date(); near = lambda a, f, la, lo: f[..., int(np.argmin(np.abs(a.la - la))), int(np.argmin(np.abs((a.lo - lo + 180) % 360 - 180)))]; of = lambda a, d: [i for i, t in enumerate(a.t) if t.date() == d]; I0 = {a.name: [i for i, t in enumerate(a.t) if t0 <= t <= now] for a in air}
    def there(c, d):
        q = [real.at[c]["mean"] + float(near(a, a.T, *pos(c))[of(a, d)].mean() - near(a, a.T, *pos(c))[I0[a.name]].mean()) for a in air]; return min(q) - WIDE, max(q) + WIDE, float(np.mean(q))
    P3 = {c: there(c, D) for c in ST}; kept["said"].append({"made": now.strftime("%Y-%m-%dT%H:%MZ"), "p": {d.isoformat(): {c: [round(v, 1) for v in there(c, d)[:2]] for c in ST} for d in (now.date() + dt.timedelta(days=k) for k in (1, 2, 3))}}); ch = {c: P3[c][2] - real.at[c]["mean"] for c in ST}; facts["changes"] = {name(c): [round(real.at[c]["mean"]), *[round(v) for v in P3[c]]] for c in ST}
    sure = lambda c: (P3[c][0] + WIDE - real.at[c]["mean"]) * (P3[c][1] - WIDE - real.at[c]["mean"]) > 0; dn = [c for c in sorted(ch, key=ch.get) if ch[c] < -5 and sure(c)]; up = [c for c in sorted(ch, key=lambda c: -ch[c]) if ch[c] > 5 and sure(c)]; now9 = lambda c: round(real.at[c]["mean"]); y = []
    for L, w1, w2 in sorted(((dn, "colder", "drops"), (up, "milder", "rises")), key=lambda q: -abs(ch[q[0][0]]) if q[0] else 0):
        if L: c = L[0]; lot = "a lot " if abs(ch[c]) > 11 else ""; y.append((f"It gets {lot}{w1}" if not y else f"{(lot + w1).capitalize()}") + f" in {sits(c)}: from {{T:{now9(c)}}} to {warm(*P3[c][:2])}" + (f" on {day(D)}." if not y else "."))
    if y: say(ahead, " ".join(y), "temp", now, t3, TOP, SPAN, True, None, 3, 12, [tag(c, f"{{T:{round(P3[c][0])}}}|{{T:{round(P3[c][1])}}}") for c in apart([*dn[:1], *up[:1], *(c for c in ST if STATIONS[c][4])], 900, 11, pos)])
    N80 = gfs.la > 80; mean = lambda a, I: float((a.T[I][:, N80] * a.A[N80]).sum() / a.A[N80].sum() / len(I)); a80 = mean(gfs, I0["NOAA"]); b80 = [a80 + mean(a, of(a, D)) - mean(a, I0[a.name]) for a in air]; facts["north of 80"] = [round(a80, 1), [round(v, 1) for v in b80]]
    say(ahead, f"Around the North Pole it was {{T:{a80:.0f}}} in the past day. On {day(D)} we expect {warm(min(b80) - 1, max(b80) + 1)} there" + (", so not much changes." if abs(np.mean(b80) - a80) < 2 else f": it gets {'milder' if np.mean(b80) > a80 else 'colder'}."), "temp", now, t3, [-45, 90, 1.7], SPAN + ". The mean of everything north of 80°", None, None, 3, 9)
    fall = [sum(np.interp(0, [0], [0]) + a.rain[i] * 3 for i in idx(a)) for a in air]; box = lambda c, km: gfs.near(*c, km); big = np.where((gfs.LA > 60) & (gfs.LA < 86), np.mean(fall, 0), 0); y9, x9 = np.unravel_index(big.argmax(), big.shape); la, lo = float(gfs.la[y9]), lon(float(gfs.lo[x9])); nb = box((la, lo), 130); mm = [float(q[nb].mean()) for q in fall]; tw = float(np.mean([a.T[idx(a)][:, nb].mean() for a in air])); at9 = {c: [float(near(gfs, q, *pos(c))) for q in fall] for c in ST}; facts["falls ahead"] = {"most": [place(la, lo), [round(v) for v in mm], round(tw, 1)], **{name(c): [round(v, 1) for v in q] for c, q in at9.items()}}
    wet = sorted((c for c in ST if min(at9[c]) > 2 and STATIONS[c][4]), key=lambda c: -min(at9[c])); drier = [c for c in ST if max(at9[c]) < .5 and STATIONS[c][4]]; W3, D3 = apart(wet, 900, 3, pos), apart(drier, 1200, 2, pos); kind = {c: "snow" if v < -.5 else "rain" if v > 2 else "snow or rain" for c in ST for v in [float(np.mean([(r9 * (T9 - T9b + real.at[c]["mean"])).sum() / max(r9.sum(), 1e-6) for a in air for r9, T9, T9b in [(near(a, a.rain, *pos(c))[idx(a)] + 1e-5, near(a, a.T, *pos(c))[idx(a)], near(a, a.T, *pos(c))[I0[a.name]].mean())]]))]}
    x = f"The most {'snow' if tw < -1 else 'snow and rain' if tw < 3 else 'rain'} falls {place(la, lo)}: {span(mm, 'cm' if tw < -1 else 'mm')} in three days." + (f" Expect {kind[W3[0]] if len({kind[c] for c in W3}) == 1 else 'snow or rain'} in {join([name(c) for c in W3])} too." if W3 else "") + (f" In {join([name(c) for c in D3])} it stays dry." if D3 else "")
    say(ahead, x, "rain", now, t3, TOP, SPAN + (". 1 mm of water is about 1 cm of fresh snow" if tw < -1 or any(kind[c] == "snow" for c in wet) else ""), True, None, 3, 12, [[round(lo, 1), round(la, 1), "", span(mm, "cm" if tw < -1 else "mm").replace("between ", "").replace(" and ", "|")]] + [tag(c, span(at9[c], "cm", 1, 2).replace("between ", "").replace(" and ", "|") if kind[c] == "snow" else kind[c]) for c in apart(wet, 700, 7, pos)] + [tag(c, "dry") for c in D3])
    # ------------------------------------------------ 3. day four and five
    t5 = now + 120 * H; G = [g for g in lows(t3, t5, 985, 56)]; G.sort(key=lambda g: (-len(g), g[0][1][3])); facts["lows later"] = [[len(g), g[0][1][0].isoformat(), place(*g[0][1][1:3]), [z[3] for _, z, _ in g]] for g in G]
    if G:
        g = G[0]; c = g[0][1]; P = [z[3] for _, z, _ in g]; n = len(g); lo, hi = min(P) - 2, max(max(P) + 2, min(P) + 6)
        x = f"After that nobody can be sure. {'All ' + num9[n] if n == len(air) else num9[n].capitalize() + ' of the ' + num9[len(air)]} weather models {'show' if n > 1 else 'shows'} a {'deep ' if min(P) < 970 else ''}low {place(*c[1:3])} around {day(c[0])}, " + (f"somewhere between {lo} and {hi} hPa." if n > 1 else f"of about {five(min(P))} hPa.") + (f" The other{'s do' if len(air) - n > 1 else ' does'} not." if n < len(air) else ""); say(later, x.replace("One of the four weather models shows", "One of the four weather models shows"), "wind", t3, min(t5, c[0] + 12 * H), [lon(c[2]), min(82, c[1] + 4), 1.8], SPAN, None, HL, 3.5, 11)
    else: say(later, f"After that nobody can be sure. But none of the {num9[len(air)]} weather models shows a deep low in the Arctic until {day(t5)}.", "wind", t3, t5, TOP, SPAN, None, HL, 3, 8)
    # ------------------------------------------------ 4. the ice: what that weather does to it
    try:
        ice = Ice(); L0 = ice.last; EST = "Ice: AWI (AMSR2) · Forecast of the ice: ours, from the weather of NOAA GFS"; N = json.loads((B / "ice/m/new.json").read_text()); assert N["day"] == ice.j["days"][-1], "the new ice belongs to another day"; k = min(6, max(1, round((t3 - L0).total_seconds() / 86400))); J = json.loads((Path(__file__).parent / "tools/icemove/newice.json").read_text()); err = J["off_thousand_km2"]["ours"][k - 1] * 1.3; A = N["all"][k] - N["all"][0]; S = {q["name"]: q["ice"][k] - q["ice"][0] for q in N["seas"]}; facts["ice"] = [k, round(A), round(err), {n: round(v) for n, v in S.items()}]
        lo, hi = five((A - err) / 2) * 2, five((A + err) / 2) * 2; more = [TOUR[n] for n in sorted(S, key=lambda n: -S[n]) if n in TOUR and S[n] > 25][:3]; less = [TOUR[n] for n in sorted(S, key=S.get) if n in TOUR and S[n] < -25][:2]; d0 = f"{L0.day} {L0:%B}"
        x = (f"And what does the ice do? By {day(t3)} we expect {{a:{lo}}} to {{a:{hi}}} more of it than on {d0}." if lo > 0 else f"And what does the ice do? By {day(t3)} we expect {{a:{-hi}}} to {{a:{-lo}}} less of it than on {d0}." if hi < 0 else f"And what does the ice do? Not much: by {day(t3)} at most {{a:{max(-lo, hi)}}} more or less than on {d0}.") + (f" Most of the new ice comes in {join(more)}." if more and A > 0 else "") + (f" In {join(less)} some will go." if less else "")
        say(last, x, "ice", L0, t3, TOP, EST + ". Turquoise is new ice that we expect, orange is ice that will go", True, {"air": 0}, 3.5, 13)
        j = min(len(ice.ahead) - 1, int((t3 - L0).total_seconds() / 21600) - 1); W = ice.ahead[j]; fut = {n: g for n, b in SEAS.items() if n != "the middle of the Arctic Ocean" for g in [ice.go(W, ice.box(b[2:]))] if g}; n = max(fut, key=lambda n: fut[n][0]); g = fut[n]; m = SEAS[n]; to = goal(m[:2], g[1]); e = [3, 5, 7, 9.5, 12, 15][k - 1] * 1.3
        if g[0] > 25: say(last, f"The wind pushes the ice along. It goes furthest in {n}: {span([g[0] - e, g[0] + e], 'km')} by {day(t3)}{f', towards {to}' if to else ''}.", "ice", L0, t3, [m[1], m[0], 6], "Ice: AWI (AMSR2) · Way of the ice: ours, from the wind of NOAA GFS. The openings are the last measured ones, carried on", None, None, 4, 11)
        icy9 = ice.last.strftime("%Y-%m-%dT%H:%MZ")
    except Exception as e: print("::warning::no ice in this forecast:", repr(e)[:200]); icy9 = None
    say(last, "That is the forecast. We check ourselves too: in two days you see here how much of it came true.", "wind", now, t3, [-45, 82, 1.2], SPAN, True, HL, 4, 6)
    return {"made": now.strftime("%Y-%m-%dT%H:%MZ"), "run": gfs.run.strftime("%Y-%m-%dT%H:%MZ"), "ice": icy9, "to": t3.strftime("%Y-%m-%dT%H:%MZ"), "stations": len(real.at), "models": [a.name for a in air], "lines": out, "words": [[c, " ".join(q["x"] for q in out if q["c"] == c and q is not out[-1]).replace("And the ice? ", "").replace("And what does the ice do? ", "").replace("This was the weather of the Arctic in the past day. ", "").replace(" million km² of it, and that", " million km² of ice, and that").replace(" million km² of it,", " million km² of ice,").replace(" of it than on ", " ice than on ")] for c in dict.fromkeys(q["c"] for q in out)], "front": " ".join(q["x"] for q in out if q["c"] == ahead and q.get("short")), "facts": facts}, kept


def check(real, facts):
    """What we said and what it became. kept.json remembers the measured temperatures of three days and the spans that we gave: for the day of yesterday it counts how many came out right"""
    try: K = json.loads((B / "kept.json").read_text() if (B / "kept.json").exists() else get("https://freegrasss.github.io/asif-globe/kept.json"))
    except Exception as e: print("no kept.json yet", repr(e)[:90]); K = {"seen": {}, "said": [], "score": {}}
    old = (now - 60 * H).strftime("%Y-%m-%dT%H"); seen = {c: {h: v for h, v in q.items() if h >= old} for c, q in K["seen"].items()}
    for c, q in real.at.items():
        for t, v in q["T"]: seen.setdefault(c, {})[t.strftime("%Y-%m-%dT%H")] = v
    y = (now.date() - dt.timedelta(days=1)).isoformat(); K["seen"] = seen; K["said"] = [q for q in K["said"] if q["made"] >= (now - 100 * H).strftime("%Y-%m-%dT%H")]
    for ahead in (1, 2, 3):
        q = [q for q in K["said"] if y in q["p"] and (dt.date.fromisoformat(y) - dt.date.fromisoformat(q["made"][:10])).days == ahead]
        if not q: continue
        q = q[-1]; R9 = []
        for c, (a, b) in q["p"][y].items():
            v = [x for h, x in seen.get(c, {}).items() if h[:10] == y]
            if len(v) >= 14 and c in STATIONS: R9.append((c, a, b, float(np.mean(v))))
        if len(R9) < 15: continue
        ok = [r for r in R9 if a_ok(r)]; K["score"].setdefault(y, {})[str(ahead)] = [len(ok), len(R9)]; facts.setdefault("score", {})[ahead] = [len(ok), len(R9)]
        if "checked" not in facts or ahead == 2:
            d = dt.datetime.fromisoformat(q["made"][:16]); big = max((r for r in ok if STATIONS[r[0]][4]), key=lambda r: abs(r[3] - np.mean([x[3] for x in R9])), default=None); wrong = max((r for r in R9 if not a_ok(r)), key=lambda r: max(r[1] - r[3], r[3] - r[2]), default=None)
            x = f"Was our last forecast any good? For {len(R9)} places we had said between which temperatures {day(dt.datetime.fromisoformat(y))} would lie. In {len(ok)} of them it did."
            if wrong: x += f" We were furthest off in {STATIONS[wrong[0]][0]}: it was {{T:{wrong[3]:.0f}}}, and we had said {warm(wrong[1], wrong[2])}."
            facts["checked"] = {"made": f"{d.day} {d:%B}", "say": x, "tags": [[c, "right" if a_ok((c, a, b, v)) else f"{{T:{v:.0f}}}"] for c, a, b, v in apart(sorted(R9, key=lambda r: (a_ok(r), -STATIONS[r[0]][4])), 700, 16, lambda r: STATIONS[r[0]][2:4])]}
    K["score"] = dict(sorted(K["score"].items())[-400:]); return K
def a_ok(r): return round(r[1]) <= round(r[3]) <= round(r[2])


TOUR = {"Bering Sea": "the Bering Sea", "Chukchi Sea": "the Chukchi Sea", "Beaufort Sea": "the Beaufort Sea", "Canadian Archipelago": "the Canadian Archipelago", "Hudson Bay": "Hudson Bay", "Gulf of St. Lawrence": "the Gulf of St. Lawrence", "Baffin Bay & Labrador Sea": "Baffin Bay and the Labrador Sea", "Greenland Sea": "the Greenland Sea", "Central Arctic": "the Arctic Ocean", "Barents Sea": "the Barents Sea", "Kara Sea": "the Kara Sea", "Laptev Sea": "the Laptev Sea", "East Siberian Sea": "the East Siberian Sea", "Sea of Okhotsk": "the Sea of Okhotsk"}


if __name__ == "__main__":
    j, kept = tell(); (B / "arctic.json").write_text(json.dumps(j, ensure_ascii=False, separators=(",", ":"))); (B / "kept.json").write_text(json.dumps(kept, ensure_ascii=False, separators=(",", ":")))
    print("arctic.json:", len(j["lines"]), "sentences,", sum(1 for q in j["lines"] if q.get("short")), "in the short story")
    if "show" in sys.argv:
        for q in j["lines"]: print(f"[{q['c']}] {q['k']} {q['h'][0][5:13]}..{q['h'][1][5:13]} {q['cam']}\n   {q['x']}" + (f"\n   SHORT: {q['short']}" if isinstance(q.get("short"), str) else "   (short)" if q.get("short") else "") + (f"\n   TAGS: " + "; ".join(f"{t[2]} {t[3]}" for t in q["tags"]) if q.get("tags") else ""))
        for k, v in j["facts"].items(): print(k, v)
