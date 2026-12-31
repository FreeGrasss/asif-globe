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
# coasts where the ice can be pushed away from the land: name, a place in the ice before it, the way out to sea (degrees from north, clockwise)
COASTS = [("Along the north-east of Greenland", 80.3, -12, 90), ("Along the Laptev coast", 74.5, 124, 0), ("North of the New Siberian Islands", 77, 142, 0), ("Along the coast of Alaska", 71.3, -155, 340), ("Near Point Hope in Alaska", 68.8, -167.5, 270), ("West of Banks Island", 73, -127, 270), ("North of Franz Josef Land", 82.2, 55, 0), ("On the Kara side of Novaya Zemlya", 75.3, 65, 110), ("East of Severnaya Zemlya", 79.5, 108, 90), ("North of Svalbard", 81.2, 18, 0), ("Along the coast of the East Siberian Sea", 71.2, 160, 0), ("North of Wrangel Island", 72.2, -179, 0)]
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


# ------------------------------------------------ the words for the voice
NUM = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(); TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
def spell(n):
    n = int(n)
    if n < 0: return "minus " + spell(-n)
    if n < 20: return NUM[n]
    if n < 100: return TENS[n // 10] + ("-" + NUM[n % 10] if n % 10 else "")
    if n < 1000: return NUM[n // 100] + " hundred" + (" and " + spell(n % 100) if n % 100 else "")
    if n < 1000000: return spell(n // 1000) + " thousand" + (" " + spell(n % 1000) if n % 1000 else "")
    return spell(n // 1000000) + " million" + (" " + spell(n % 1000000) if n % 1000000 else "")
# names as they sound, for a voice that reads English
SOUND = {"Utqiaġvik": "Oot-kee-ahg-vik", "Pituffik": "Pit-too-fik", "Iqaluit": "Ee-kal-oo-it", "Kuujjuaq": "Koo-joo-ak", "Kinngait": "Kin-gite", "Qikiqtarjuaq": "Kick-ick-tar-joo-ak", "Sanirajak": "Sanny-rye-ak", "Inukjuak": "In-uk-joo-ak", "Igloolik": "Ig-loo-lik", "Kugaaruk": "Koo-gah-rook", "Tuktoyaktuk": "Tuk-toy-ak-tuk", "Kangerlussuaq": "Kanger-loo-soo-ak", "Ilulissat": "Ee-loo-lee-sat", "Narsarsuaq": "Nar-sar-soo-ak", "Kulusuk": "Koo-loo-sook", "Nuuk": "Nook", "Egilsstaðir": "Ay-yil-stah-thir", "Akureyri": "Ah-koo-ray-ree", "Tromsø": "Trom-suh", "Bodø": "Boo-duh", "Vardø": "Var-duh", "Honningsvåg": "Honnings-vawg", "Longyearbyen": "Long-year-bin", "Anadyr": "Ana-deer", "Salekhard": "Salla-hard", "Arkhangelsk": "Ar-kan-gelsk", "Norilsk": "Nor-ilsk", "Surgut": "Soor-goot", "Magadan": "Mah-gah-dan", "Rovaniemi": "Ro-van-ee-emmy", "Ivalo": "Ee-va-lo", "Kiruna": "Keer-oo-na", "Severnaya Zemlya": "Severnaya Zem-lya", "Novaya Zemlya": "Novaya Zem-lya", "Chukchi": "Chook-chee", "Chukotka": "Choo-kot-ka", "Taimyr": "Tie-meer", "Yakutia": "Ya-koo-tia", "Okhotsk": "Oh-kotsk", "Ellesmere": "Ellz-meer", "St.\u00a0Paul": "Saint Paul", "Aleutian": "A-loo-shun"}
UNITS9 = {"T": lambda n: "degree" if abs(n) == 1 else "degrees", "dT0": lambda n: "degree" if n == 1 else "degrees", "v": lambda n: "kilometres an hour", "km": lambda n: "kilometres", "cm": lambda n: "centimetres of snow", "mm": lambda n: "millimetres", "a": lambda n: "square kilometres"}
def speak(x):
    """a sentence as somebody says it: numbers and units in words, the unit once, no hectopascals, the names as they sound"""
    x = re.sub(r" of \d{3,4} hPa", "", x); x = re.sub(r"between (\d{3,4}) and (\d{3,4}) hPa( deep)?", r"between \1 and \2 on the barometer", x); w = lambda k, v: spell(int(v) * (1000 if k == "a" else 1))
    x = re.sub(r"\{(\w+):(-?\d+)\} (and|to) \{\1:(-?\d+)\}", lambda m: f"{w(m[1], m[2])} {m[3]} {w(m[1], m[4])} {UNITS9[m[1]](int(m[4]))}", x); x = re.sub(r"\{(\w+):(-?\d+)\}", lambda m: f"{w(m[1], m[2])} {UNITS9[m[1]](int(m[2]))}", x)
    x = re.sub(r"(\d+)\.(\d+) million km²", lambda m: f"{spell(m[1])} point {' '.join(NUM[int(c)] for c in m[2])} million square kilometres", x); x = re.sub(r"\b(19|20)(\d\d)\b", lambda m: (NUM[int(m[1])] if m[1] == "19" else "twenty") + " " + spell(m[2]) if m[2] > "09" else m[0], x); nth = lambda d: {1: "first", 2: "second", 3: "third", 5: "fifth", 8: "eighth", 9: "ninth", 12: "twelfth", 20: "twentieth", 21: "twenty-first", 22: "twenty-second", 23: "twenty-third", 30: "thirtieth", 31: "thirty-first"}.get(d) or (spell(d) + "th" if d < 20 else "twenty-" + {4: "fourth", 5: "fifth", 6: "sixth", 7: "seventh", 8: "eighth", 9: "ninth"}[d % 10])
    x = re.sub(r"\b(\d{1,2}) (January|February|March|April|May|June|July|August|September|October|November|December)\b", lambda m: f"the {nth(int(m[1]))} of {m[2]}", x); x = re.sub(r"\b\d+\b", lambda m: spell(m[0]), x)
    for a, b in SOUND.items(): x = x.replace(a, b)
    return x.replace("\u00a0", " ")


def tell(real=None):
    """the forecast in beats: one place at a time, few words on the screen (x), the whole sentence for who reads it (read) and for the voice (talk). Freegrass, 31 December 2026, 14:46: "Now I have to read and look at the pictures. We people can't do both... Flying to the place you talk about... Can we present the text in a different way so we read less and see more?... Isn't there a way to make the weather tell the story of the ice?... why not zoom in close in some places? Let people see the ice grow where it will grow" """
    air = []
    for f, n in MODELS:
        try:
            a = Air(f, n)
            if a.t[-1] >= now + 96 * H and now - a.run < 40 * H: air.append(a)
            else: print("::warning::too old:", n, a.run)
        except Exception as e: print("::warning::not there:", n, repr(e)[:120])
    gfs = air[0]; assert gfs.name == "NOAA", "no maps of NOAA"; assert len(air) > 1, "only one model: no span"; SHORT9 = [a.name.replace(" Met Office", "") for a in air]
    real = real or Real(); st = web("stations/stations.json") or {"stations": []}; normal = {q["icao"]: q["normal"] for q in st["stations"] if q.get("normal") is not None}; ST = {c: (*STATIONS[c], q) for c, q in real.at.items()}; pos = lambda c: STATIONS[c][2:4]; name = lambda c: STATIONS[c][0]; sits = lambda c: f"{STATIONS[c][0]}, {STATIONS[c][1]}"
    out, facts = [], {}; t0, t3 = now - 24 * H, now + 72 * H; NOAA = f"Map: NOAA GFS, {gfs.run.day} {gfs.run:%b} {gfs.run:%H} UTC"; REAL = "Measured by airports and weather stations (METAR)"; SPAN = f"The lowest and highest of {num9[len(air)]} models ({', '.join(a.name for a in air)}) · {NOAA}"
    lon = lambda v: (v + 540) % 360 - 180; past, ahead, later, last = "The past day", "The next three days", "Day four and five", "What it does to the ice"; HL = {"hl": 1}; TOP = [-45, 90, 1.35]; cap = lambda s: s[0].upper() + s[1:]
    def say(ch, x, read, k, a, b, cam, src, short=None, on=None, fly=3, tags=None, tracks=None, talk=None, push=None, names=None):
        """one beat. x: the few words on the screen; read: the whole sentence; talk: what the voice says, when that differs. tags: names with a number on the map: [longitude, latitude, name, number, small line, 1 = large]. tracks: the way of a low in every model"""
        if len(cam) < 4 and cam[2] >= 3: cam = [*cam, 0]      # close by: north up; the whole Arctic: Greenland down
        s = {"c": ch, "x": x, "read": read, "talk": speak(talk or read), "k": k, "h": [a.strftime("%Y-%m-%dT%H:%MZ"), b.strftime("%Y-%m-%dT%H:%MZ")], "cam": [round(q, 1) for q in cam], "src": src, "fly": fly, "long": round(max(fly + 3.4, len(x.split()) * .36 + fly + 1.6, 6.5), 1)}
        if on: s["on"] = on
        if tags: s["tags"] = tags
        if tracks: s["tracks"] = tracks
        if push is None and cam[2] > 2: push = .018      # a little closer all the time
        if push: s["push"] = push
        if names: s["names"] = names
        if short: s["short"] = 1
        out.append(s)
    tag = lambda c, v, sub="", big=0: [round(pos(c)[1], 1), round(pos(c)[0], 1), name(c), v, sub, big]; at = lambda c, z=5: [lon(pos(c)[1]), max(min(pos(c)[0], 84), 50), z]
    each = lambda u, L: " · ".join(f"{n} {{{u}:{round(v)}}}" for n, v in sorted(zip(SHORT9, L), key=lambda q: q[1]))      # which model says what: a small line under the number (Freegrass: "can you mention the model with the prediction?")
    blow = lambda a, la, lo, t, km=800, hrs=6: float(max(a.w[i][a.near(la, lo, km)].max() for i in range(len(a.t)) if abs((a.t[i] - t).total_seconds()) <= hrs * 3600)); word = lambda v: "storm" if v >= 75 else "low"; Z = lambda t: t.strftime("%Y-%m-%dT%H:%MZ")
    # ------------------------------------------------ 1. the past day, measured
    L = sorted((min((c for c in q if t0 <= c[0] <= now and (c[1] > 60 or c[1] > 50 and c[3] < 965)), key=lambda c: c[3], default=None) or (now, 0, 0, 9999) for q in gfs.lows), key=lambda c: c[3]); L = [c for c in L if c[3] < 992]; L = L[:1] + [c for c in L[1:] if c[1] > 64 and far(c[1:3], L[0][1:3]) > 1500][:1]      # the deepest of all, and the deepest of the real north
    say(past, "The Arctic, the past day", "This was the weather of the Arctic in the past day.", "wind", t0, t0 + 10 * H, TOP, NOAA, True, HL, 2)
    if L:
        c = L[0]; w = word(blow(gfs, c[1], c[2], c[0])); say(past, f"A {w} {place(*c[1:3])}", f"A {'heavy ' if c[3] < 965 else ''}{w} of {c[3]} hPa lay {place(*c[1:3])}" + (f", and a {word(blow(gfs, *L[1][1:3], L[1][0]))} of {L[1][3]} hPa {place(*L[1][1:3])}." if len(L) > 1 else "."), "wind", t0 + 6 * H, now, [lon(c[2]), c[1], 2.6], NOAA, True, HL, 3.2)
    else: say(past, "No deep low anywhere", "There was no deep low anywhere: it was a quiet day.", "wind", t0 + 6 * H, now, TOP, NOAA, True, HL, 2)
    G = sorted(ST, key=lambda c: -ST[c][5]["wind"][0]); G3 = apart([c for c in G if ST[c][5]["wind"][0] >= 60], 500, 6, pos); facts["wind"] = [[name(c), round(ST[c][5]["wind"][0])] for c in G[:8]]; W9 = lambda c: f"{{v:{round(ST[c][5]['wind'][0])}}}"
    if G3: g = G3[0]; say(past, "The strongest wind on land", f"The strongest wind on land was measured in {sits(g)}: {W9(g)}.", "wind", t0, now, at(g, 4.6), REAL + f" · {NOAA}", None, HL, 3, [tag(g, W9(g), "", 1), *(tag(c, W9(c)) for c in G3[1:])])
    lowest, highest = {c: min(v for _, v in q["T"]) for c, q in real.at.items()}, {c: max(v for _, v in q["T"]) for c, q in real.at.items()}; cold, mild = min(lowest, key=lowest.get), max(highest, key=highest.get); mean9 = lambda c: f"{{T:{round(ST[c][5]['mean'])}}}"; towns = [c for c in ST if STATIONS[c][4]]
    say(past, "The coldest place", f"It was coldest in {sits(cold)}: {{T:{lowest[cold]}}}.", "temp", t0, now, at(cold, 4.6), REAL + f" · {NOAA}", True, None, 3, [tag(cold, f"{{T:{lowest[cold]}}}", "", 1), *(tag(c, mean9(c)) for c in apart([cold, *towns], 700, 16, pos)[1:])])
    say(past, "The mildest place", f"The mildest place was {sits(mild)}, with {{T:{highest[mild]}}}.", "temp", t0, now, at(mild, 4.6), REAL + f" · {NOAA}", None, None, 3.4, [tag(mild, f"{{T:{highest[mild]}}}", "", 1), *(tag(c, mean9(c)) for c in apart([mild, *towns], 700, 16, pos)[1:])])
    off = {c: real.at[c]["mean"] - normal[c] for c in real.at if c in normal}; facts["off normal"] = {name(c): round(v, 1) for c, v in off.items()}
    if off:
        o = sorted(off, key=lambda c: -abs(off[c])); a = o[0]; b = next((c for c in o if off[c] * off[a] < 0 and abs(off[c]) >= 4), None); w9 = lambda v: "warmer" if v > 0 else "colder"; up = sum(v > 1.5 for v in off.values()); dn = sum(v < -1.5 for v in off.values())
        if abs(off[a]) >= 6: say(past, "Warmer and colder than normal" if b else f"{cap(w9(off[a]))} than normal", f"In {sits(a)}, it was {{dT0:{abs(off[a]):.0f}}} {w9(off[a])} than normal for these days." + (f" But in {sits(b)}, it was {{dT0:{abs(off[b]):.0f}}} {w9(off[b])}." if b else f" At {up if off[a] > 0 else dn} of the {len(off)} stations it was {w9(off[a])} than normal."), "temp", t0, now, TOP, REAL + " · Normal: 1991-2020, NOAA", True, None, 3, [tag(c, "normal" if abs(off[c]) < 1.5 else ("+" if off[c] > 0 else "−") + f"{{dT0:{abs(off[c]):.0f}}}") for c in apart(o, 600, 16, pos)])
    F = {k: sorted((c for c in ST if ST[c][5]["falls"].get(k, 0) >= n), key=lambda c: -ST[c][5]["falls"][k]) for k, n in (("snow", 6), ("rain", 2), ("freezing rain", 1))}; dry = [c for c in ST if not ST[c][5]["falls"] and ST[c][5]["hours"] >= 14 and STATIONS[c][4]]; facts["falls"] = {k: [[name(c), ST[c][5]["falls"][k]] for c in v] for k, v in F.items()}; S3 = apart(F["snow"], 900, 3, pos); R3 = apart([c for c in F["rain"] if c not in S3], 700, 2, pos); D3 = apart(dry, 1500, 2, pos)
    p9 = ([f"It snowed for hours in {join([name(c) for c in S3])}."] if S3 else []) + ([f"In {join([name(c) for c in R3])} it rained{', in the middle of winter' if now.month in (12, 1, 2) else ''}."] if R3 else []) + ([f"In {join([name(c) for c in F['freezing rain'][:2]])} the rain froze on the ground."] if F["freezing rain"] else []) + ([f"It stayed dry in {join([name(c) for c in D3])}."] if D3 else [])
    if len(p9) > 1: say(past, "Where it snowed, and where it stayed dry" if S3 and D3 else "Snow and rain", " ".join(p9), "rain", t0, now, TOP, REAL + f" · {NOAA}", None, None, 2, [tag(c, "snow") for c in apart(F["snow"], 700, 7, pos)] + [tag(c, "rain") for c in R3] + [tag(c, "freezing rain") for c in F["freezing rain"][:2]] + [tag(c, "dry") for c in D3])
    kept = check(real, facts)
    if (q := facts.get("checked")): say(past, q["x"], q["say"], "temp", t0, now, TOP, f"Our forecast of {q['made']}, for the temperature of the whole day · {REAL}", True, None, 2, [tag(c, w) for c, w in q["tags"]])
    # ------------------------------------------------ 2. the next three days, every number a span
    def lows(a, b, deep, north=61):
        """the lows of all models between two times, the same low of several models together: [[model, (time, latitude, longitude, hPa), its whole track], ...]"""
        P = [(m, min(z, key=lambda c: c[3]), q) for m, x9 in enumerate(air) for q in x9.lows for z in [[c for c in q if a < c[0] <= b and (c[1] > north or c[1] > 50 and c[3] < 965)]] if z]; P.sort(key=lambda p: p[1][3]); G = []
        for m, c, q in P:
            g = next((g for g in G if any(m2 != m and far(c[1:3], z[1:3]) < 900 and abs((c[0] - z[0]).total_seconds()) < 18 * 3600 or m2 != m and any(far(p[1:3], z[1:3]) < 500 and abs((p[0] - z[0]).total_seconds()) < 7 * 3600 for p in q) for m2, z, _ in g)), None)
            if g is None: G.append([(m, c, q)])
            elif all(m2 != m for m2, _, _ in g): g.append((m, c, q))
        return [g for g in G if g[0][1][3] < deep]
    def roads(g, a, b): return [{"n": SHORT9[m], "at": [[Z(p[0]), round(p[2], 1), round(p[1], 1)] for p in q if a <= p[0] <= b]} for m, _, q in sorted(g, key=lambda q: q[0])]
    told = []
    for g in [g for g in lows(now, t3, 993) if len(g) >= min(3, len(air))][:4]:
        if len(told) > 1 or any(far(g[0][1][1:3], o[1:3]) < 1300 for o in told): continue
        c = min((q for m, q, _ in g if m == 0), default=g[0][1], key=lambda q: q[3]); q = next((q for m, _, q in g if m == 0), g[0][2]); was = [z for z in q if now - 15 * H <= z[0] <= now + 2 * H]; P = [z[3] for _, z, _ in g]; W = [blow(air[m], z[1], z[2], z[0]) for m, z, _ in g]; lo, hi = min(P) - 1, max(P) + 1; hi = max(hi, lo + 4); v = span([.95 * min(W), 1.05 * max(W)], "v"); facts.setdefault("lows ahead", []).append([c[0].isoformat(), place(*c[1:3]), P, [round(w) for w in W]]); gale = max(W) >= 75; w9 = word(max(W)); wm = " · ".join(f"{SHORT9[m]} {{w:{round(w)}}}" for (m, _, _), w in sorted(zip(g, W), key=lambda q: q[1])); vv = v.replace("between ", "").replace(" and ", "|"); there = lambda z, t: [round(z[2], 1), round(z[1], 1), "wind around it", t, wm, 1]
        if not gale and told: continue      # a second one only when it is a real storm
        if was and (c[0] - now).total_seconds() < 15 * 3600:
            z = was[-1]; e = [max((p for p in q9 if p[0] <= t3), key=lambda p: p[0]) for _, _, q9 in g]; go = max((p for p in q if p[0] <= t3), key=lambda p: p[0]); te = min(p[0] for p in e); pe = [min(q9, key=lambda p: abs((p[0] - te).total_seconds()))[3] for _, _, q9 in g]; moved = place(*go[1:3]) != place(*z[1:3]); b9 = min(t3, te + 6 * H)
            say(ahead, f"The {w9} moves on {place(*go[1:3]).replace('over ', 'to ', 1).replace('near ', 'towards ', 1)}" if moved else f"The {w9} {place(*z[1:3])}", f"The {w9} {place(*z[1:3])} is past its best." + (f" It moves on {place(*go[1:3]).replace('over ', 'to ', 1).replace('near ', 'towards ', 1)}, with wind {v}." if moved else f" It still brings wind {v}.") + (f" By {when(te)} there is not much left of it." if max(pe) > z[3] + 5 and (te - now).total_seconds() > 18 * 3600 else ""), "wind", now, b9, [lon((z[2] + lon(go[2] - z[2]) / 2)), min(82, (z[1] + go[1]) / 2), 3.1], SPAN, len(told) == 0, HL, 3.2, [there(z, vv)], roads(g, now - 3 * H, b9))
        else:
            b9 = min(t3, c[0] + 9 * H); say(ahead, f"{'The ' + w9 + ' gets deeper' if was else 'A new ' + w9 + ' on ' + when(c[0])}", (f"The {w9} {place(*was[-1][1:3])} gets deeper: from {was[-1][3]} hPa now to between {lo} and {hi} on {when(c[0])}, {place(*c[1:3])}." if was else f"A new {w9} is on its way. On {when(c[0])} it lies {place(*c[1:3])}, between {lo} and {hi} hPa deep.") + f" Around it: wind {v}" + (", and harder in the gusts." if gale else "."), "wind", max(now, c[0] - 36 * H), b9, [lon(c[2]), min(82, c[1]), 3], SPAN, len(told) == 0, HL, 3.2, [there(c, vv)], roads(g, max(now, c[0] - 36 * H), b9), talk=(f"The {w9} {place(*was[-1][1:3])} gets deeper, and lies {place(*c[1:3])} on {when(c[0])}." if was else f"A new {w9} is on its way. On {when(c[0])} it lies {place(*c[1:3])}.") + f" It brings wind {v}" + (", and harder in the gusts." if gale else "."))
        told.append(c)
    ice9 = lambda a: (a.LA > 61) & (a.LA < 83) & (np.abs(a.LO - 360 + 41) < np.where(a.LA > 68, 16, 7)); idx = lambda a: [i for i, t in enumerate(a.t) if now < t <= t3]; top = [np.where((a.LA > 60) & ~ice9(a), a.w[idx(a)].max(0), 0) for a in air]; M9 = np.mean(top, 0); y, x9 = np.unravel_index(M9.argmax(), M9.shape); la, lo = float(gfs.la[y]), lon(float(gfs.lo[x9])); nb = gfs.near(la, lo, 250); W = [float(q[nb].max()) for q in top]; ser = np.mean([np.interp([(gfs.t[i] - now).total_seconds() for i in idx(gfs)], [(t - now).total_seconds() for t in a.t], a.w[:, nb].max(1)) for a in air], 0); tm = gfs.t[idx(gfs)[int(ser.argmax())]]; facts["hardest wind"] = [place(la, lo), tm.isoformat(), [round(w) for w in W]]
    if max(W) > 62 and all(far((la, lo), c[1:3]) > 1200 or abs((tm - c[0]).total_seconds()) > 18 * 3600 for c in told): v = span([.95 * min(W), 1.05 * max(W)], "v"); say(ahead, f"Strong wind on {when(tm)}", f"The strongest wind {'of all ' if told else ''}is expected {place(la, lo)} on {when(tm)}: {v}, and harder in the gusts.", "wind", max(now, tm - 24 * H), min(t3, tm + 9 * H), [lo, min(82, la), 3.4], SPAN, not told, HL, 3.2, [[round(lo, 1), round(la, 1), "wind", v.replace("between ", "").replace(" and ", "|"), each("w", W), 1]])
    # the temperature at real places: what was measured there in the past day, plus what every model changes from now on
    D = (now + 60 * H).date(); near = lambda a, f, la, lo: f[..., int(np.argmin(np.abs(a.la - la))), int(np.argmin(np.abs((a.lo - lo + 180) % 360 - 180)))]; of = lambda a, d: [i for i, t in enumerate(a.t) if t.date() == d]; I0 = {a.name: [i for i, t in enumerate(a.t) if t0 <= t <= now] for a in air}
    def there(c, d):
        q = [real.at[c]["mean"] + float(near(a, a.T, *pos(c))[of(a, d)].mean() - near(a, a.T, *pos(c))[I0[a.name]].mean()) for a in air]; return min(q) - WIDE, max(q) + WIDE, float(np.mean(q)), q
    P3 = {c: there(c, D) for c in ST}; kept["said"].append({"made": Z(now), "p": {d.isoformat(): {c: [round(v, 1) for v in there(c, d)[:2]] for c in ST} for d in (now.date() + dt.timedelta(days=k) for k in (1, 2, 3))}}); ch = {c: P3[c][2] - real.at[c]["mean"] for c in ST}; facts["changes"] = {name(c): [round(real.at[c]["mean"]), *[round(v) for v in P3[c][:3]]] for c in ST}
    sure = lambda c: (P3[c][0] + WIDE - real.at[c]["mean"]) * (P3[c][1] - WIDE - real.at[c]["mean"]) > 0; dn = [c for c in sorted(ch, key=ch.get) if ch[c] < -5 and sure(c)]; up = [c for c in sorted(ch, key=lambda c: -ch[c]) if ch[c] > 5 and sure(c)]; now9 = lambda c: round(real.at[c]["mean"]); two = lambda c: f"{{T:{round(P3[c][0])}}}|{{T:{round(P3[c][1])}}}"; n9 = 0
    for L, w1 in sorted(((dn, "colder"), (up, "milder")), key=lambda q: -abs(ch[q[0][0]]) if q[0] else 0):
        if L: c = L[0]; lot = abs(ch[c]) > 11; say(ahead, f"{'Much ' + w1 if lot else cap(w1)} on {day(D)}. Now it is {{T:{now9(c)}}}", (f"It gets {'a lot ' if lot else ''}{w1} in {sits(c)}" if not n9 else f"In {sits(c)}, it gets {'a lot ' if lot else ''}{w1}") + f": from {{T:{now9(c)}}} to {warm(*P3[c][:2])} on {day(D)}.", "temp", now, t3, at(c, 4.4), SPAN, n9 == 0, None, 3.2, [tag(c, two(c), each("t", P3[c][3]), 1), *(tag(q, two(q)) for q in apart([c, *towns], 900, 14, pos)[1:])]); n9 += 1
    N80 = gfs.la > 80; mean = lambda a, I: float((a.T[I][:, N80] * a.A[N80]).sum() / a.A[N80].sum() / len(I)); a80 = mean(gfs, I0["NOAA"]); b80 = [a80 + mean(a, of(a, D)) - mean(a, I0[a.name]) for a in air]; facts["north of 80"] = [round(a80, 1), [round(v, 1) for v in b80]]
    if abs(np.mean(b80) - a80) >= 2: say(ahead, f"The North Pole gets {'milder' if np.mean(b80) > a80 else 'colder'}", f"Around the North Pole it gets {'milder' if np.mean(b80) > a80 else 'colder'}: from {{T:{a80:.0f}}} to {warm(min(b80) - 1, max(b80) + 1)} on {day(D)}.", "temp", now, t3, [-45, 90, 2.4], SPAN + ". The mean of everything north of 80°", None, None, 3, [[0, 90, "North Pole", f"{{T:{round(min(b80) - 1)}}}|{{T:{round(max(b80) + 1)}}}", each("t", b80), 1]])
    fall = [sum(a.rain[i] * 3 for i in idx(a)) for a in air]; box = lambda c, km: gfs.near(*c, km); big = np.where((gfs.LA > 60) & (gfs.LA < 86), np.mean(fall, 0), 0); y9, x9 = np.unravel_index(big.argmax(), big.shape); la, lo = float(gfs.la[y9]), lon(float(gfs.lo[x9])); nb = box((la, lo), 130); mm = [float(q[nb].mean()) for q in fall]; tw = float(np.mean([a.T[idx(a)][:, nb].mean() for a in air])); at9 = {c: [float(near(gfs, q, *pos(c))) for q in fall] for c in ST}; facts["falls ahead"] = {"most": [place(la, lo), [round(v) for v in mm], round(tw, 1)], **{name(c): [round(v, 1) for v in q] for c, q in at9.items()}}
    wet = sorted((c for c in ST if min(at9[c]) > 2 and STATIONS[c][4]), key=lambda c: -min(at9[c])); drier = [c for c in ST if max(at9[c]) < .5 and STATIONS[c][4]]; W3, D3 = apart(wet, 900, 3, pos), apart(drier, 1200, 2, pos); kind = {c: "snow" if v < -.5 else "rain" if v > 2 else "snow or rain" for c in ST for v in [float(np.mean([(r9 * (T9 - T9b + real.at[c]["mean"])).sum() / max(r9.sum(), 1e-6) for a in air for r9, T9, T9b in [(near(a, a.rain, *pos(c))[idx(a)] + 1e-5, near(a, a.T, *pos(c))[idx(a)], near(a, a.T, *pos(c))[I0[a.name]].mean())]]))]}
    k9 = "snow" if tw < -1 else "snow and rain" if tw < 3 else "rain"; u9 = "cm" if tw < -1 else "mm"; v = span(mm, u9); say(ahead, f"The most {k9} {place(la, lo)}", f"The most {k9} falls {place(la, lo)}: {v} in three days.", "rain", now, t3, [lo, min(84, la), 3.8], SPAN + (". 1 mm of water is about 1 cm of fresh snow" if u9 == "cm" else ""), None, None, 3.2, [[round(lo, 1), round(la, 1), k9, v.replace("between ", "").replace(" and ", "|"), each("c" if u9 == "cm" else "l", mm), 1]])
    if W3 or D3: say(ahead, "Snow, rain, or dry", " ".join(([f"Expect {kind[W3[0]] if len({kind[c] for c in W3}) == 1 else 'snow or rain'} in {join([name(c) for c in W3])}{' too' if W3 else ''}."] if W3 else []) + ([f"In {join([name(c) for c in D3])} it stays dry."] if D3 else [])), "rain", now, t3, TOP, SPAN, True, None, 3, [tag(c, span(at9[c], "cm", 1, 2).replace("between ", "").replace(" and ", "|") if kind[c] == "snow" else kind[c]) for c in apart(wet, 700, 7, pos)] + [tag(c, "dry") for c in D3])
    # ------------------------------------------------ 3. day four and five
    t5 = now + 120 * H; G = [g for g in lows(t3, t5, 985, 56)]; G.sort(key=lambda g: (-len(g), g[0][1][3])); facts["lows later"] = [[len(g), g[0][1][0].isoformat(), place(*g[0][1][1:3]), [z[3] for _, z, _ in g]] for g in G]
    if G:
        g = G[0]; c = g[0][1]; P = [z[3] for _, z, _ in g]; n = len(g); lo, hi = min(P) - 2, max(max(P) + 2, min(P) + 6); who = f"{'all ' + num9[n] if n == len(air) else num9[n] + ' of the ' + num9[len(air)]} weather models {'show' if n > 1 else 'shows'} a {'deep ' if min(P) < 970 else ''}low {place(*c[1:3])} around {day(c[0])}"; rest = (f" The other{'s do' if len(air) - n > 1 else ' does'} not." if n < len(air) else "")
        say(later, f"{day(c[0])}, less sure: a low {place(*c[1:3])}", f"After that nobody can be sure. {cap(who)}, " + (f"somewhere between {lo} and {hi} hPa." if n > 1 else f"of about {five(min(P))} hPa.") + rest, "wind", t3, min(t5, c[0] + 12 * H), [lon(c[2]), min(82, c[1] + 4), 2.6], SPAN, None, HL, 3.2, [[round(lon(c[2]), 1), round(c[1], 1), "maybe a new low", f"{n} of {len(air)} models", " · ".join(sorted(SHORT9[m] for m, _, _ in g)), 1]], roads(g, t3, min(t5, c[0] + 12 * H)), talk=f"After that, nobody can be sure. But {who}.{rest}")
    else: say(later, "Day four and five: no deep low in sight", f"After that nobody can be sure. But none of the {num9[len(air)]} weather models shows a deep low in the Arctic until {day(t5)}.", "wind", t3, t5, TOP, SPAN, None, HL, 3)
    # ------------------------------------------------ 4. the ice: the weather tells what it is going to do
    try:
        ice = Ice(); L0 = ice.last; AWI = "Ice: AWI (AMSR2)"; EST = f"{AWI} · Forecast of the ice: ours. Turquoise is new ice that we expect, orange is ice that will go"; MOVE = f"{AWI} · Way of the ice: ours, from the wind of NOAA GFS"; N = json.loads((B / "ice/m/new.json").read_text()); assert N["day"] == ice.j["days"][-1], "the new ice belongs to another day"; k = min(6, max(1, round((t3 - L0).total_seconds() / 86400))); J = json.loads((Path(__file__).parent / "tools/icemove/newice.json").read_text()); err = J["off_thousand_km2"]["ours"][k - 1] * 1.3; A = N["all"][k] - N["all"][0]; Q = {q["name"]: q for q in N["seas"]}; S = {n: q["ice"][k] - q["ice"][0] for n, q in Q.items()}; facts["ice"] = [k, round(A), round(err), {n: round(v) for n, v in S.items()}]; bed = {"air": 0}; d0 = f"{L0.day} {L0:%B}"
        ti = web("today.json"); JX = max((q for q in ti["sources"] if (now.date() - dt.date.fromisoformat(q["date"])).days <= 3), key=lambda q: (q["date"], q["name"] == "JAXA"), default=None) if ti else None
        if JX:
            d = dt.date.fromisoformat(JX["date"]); v = JX["day"]; nth = {1: "the lowest", 2: "the second lowest", 3: "the third lowest"}.get(JX["place"]); same = f"{d.day} {d:%B}"
            say(last, f"{JX['value']:.2f} million km² of ice" + (f": {nth} for {same}" if nth else f" on {same}"), f"And what does all this do to the ice? On {same} there was {JX['value']:.2f} million km² of it." + (f" That is {nth} for that date since {JX['since']}." if nth else ""), "ice", now - 48 * H, now, TOP, f"{JX['name']} · Map: AWI (AMSR2)", True, bed, 3)
        most = [n for n in sorted(S, key=lambda n: -S[n]) if n in TOUR and S[n] >= 30 and n != "Central Arctic"][:3]; j = min(len(ice.ahead) - 1, int((t3 - L0).total_seconds() / 21600) - 1); W = ice.ahead[j]; cold9 = lambda q: q["T"] < -4
        sea = Sea(); facts["water"] = {}
        # where in a sea the most new ice comes: there the camera goes. Only in the heart of the sea (HEART): the borders of NSIDC give the Hudson Strait to Hudson Bay, and nobody would call that Hudson Bay
        g9 = np.asarray(Image.open(B / "ice/m/new.webp").convert("RGB")).astype(float); nx, ny, gx, gy = N["grid"][:4]; wet9 = g9[:ny, :, 2] > 0; g9 = np.where(wet9, g9[..., 0].reshape(-1, ny, nx) / 250, 0); from icemove import earth; from scipy.ndimage import gaussian_filter; GX, GY = np.meshgrid(gx + 25 * (np.arange(nx) + .5), gy - 25 * (np.arange(ny) + .5)); GO, GA = earth("n", GX, GY); last9 = g9[min(k, len(g9) - 1)]; up9, down9 = gaussian_filter(np.maximum(0, last9 - g9[0]), 3), gaussian_filter(np.maximum(0, g9[0] - last9), 3)
        def most_new(n, up9=up9):
            a, b, w, e = HEART[n]; m = (GA > a) & (GA < b) & ((GO - w) % 360 < e - w); q = np.where(m & wet9, up9, 0); j, i = np.unravel_index(q.argmax(), q.shape); return (round(lon(float(GO[j, i])), 1), round(float(GA[j, i]), 1)) if q[j, i] > .12 else tuple(Q[n]["at"])
        def weather9(o, a):
            """the coming three days at that place: the temperature (mean of the models), how hard the wind blows (m/s) and where it comes from (NOAA)"""
            m = gfs.near(a, o, 130); u, v = (float(z[idx(gfs)][:, m].mean()) for z in (gfs.u, gfs.v)); return float(np.mean([z.T[idx(z)][:, z.near(a, o, 130)].mean() for z in air])), math.hypot(u, v), blows(u, v)
        for i9, n in enumerate(most):
            nm, cam = TOUR[n], CAMS[n]; q = Q[n]; d = S[n]; e = max(12, .22 * d); lo, hi = max(5, five(d - e)), five(d + e); usual = q["usual"][k]; o9, a9 = most_new(n); T, w, frm = weather9(o9, a9); T = round(T); facts.setdefault("at the new ice", {})[n] = [o9, a9, T, round(w, 1), frm, round(q["T"], 1)]; wt = sea.at(a9, o9, 260, now, t3); facts["water"][n] = [round(v, 1) for v in wt] if wt else None; cold = bool(wt) and wt[0] < -1.1; lot = usual > 0 and d > 1.8 * usual and d - usual > 20; few = usual > 0 and d < .6 * usual and usual - d > 12
            aw = f"wind from the {frm}" if w > 3 else "hardly any wind"; sub = " · ".join(([f"water {{T1:{wt[0]:.1f}}}"] if wt else []) + ([aw] if w > 3 else [])); more = " That is a lot more than usual for these days." if lot else " For these days that is less than usual." if few else ""
            if i9 < 2: say(last, f"{cap(nm)}: the air and the water are cold enough" if cold else f"{cap(nm)}: {'freezing cold' if T < -10 else 'cold enough to freeze'}", f"{'Look at ' + nm + '. It is' if not i9 else 'Then ' + nm + ', where it is'} {{T:{T}}}" + (" there" if not i9 else "") + f", with {aw}" + (", and the water is as cold as sea water can get." if cold and wt[0] < -1.45 else ", and the water is almost cold enough to freeze." if cold else ", and the water is close to freezing." if wt and wt[0] < .3 else "."), "temp", now, now + 36 * H, [o9, a9, cam[2], 0], f"{NOAA} · Air: the mean of {num9[len(air)]} models, three days" + (" · Water: NOAA RTOFS" if wt else ""), i9 == 0, {"veil": 1}, 3.4, [[o9, a9, nm.replace("the ", "", 1), f"{{T:{T}}}", sub, 1]])
            say(last, f"{'' if i9 < 2 else cap(nm) + ': '}{{a:{lo}}} to {{a:{hi}}} new ice", (f"So the sea freezes over. By {day(t3)} we expect {{a:{lo}}} to {{a:{hi}}} more ice here." if i9 == 0 else f"Here too the ice grows: {{a:{lo}}} to {{a:{hi}}} by {day(t3)}." if i9 == 1 else f"And {nm}, at {{T:{T}}}: {{a:{lo}}} to {{a:{hi}}} more.") + (more if i9 < 2 else ""), "ice", L0, t3, [o9, a9, cam[2] * 1.75, 0], EST, i9 == 0, bed, 2.6 if i9 < 2 else 3.6, push=.05, names=nm)
        # where the air is cold enough, but the sea is not (Freegrass, 31 December 2026: "don't forget water temps and currents!... If the water is too warm, the ice won't form")
        W0 = []
        for n, la, lo in WARM:
            w = sea.at(la, lo, 120, now, t3); nr = ice.spot(la, lo, 110)
            if not w or w[0] < .8 or (nr & ice.ice).sum() > .1 * nr.sum() or not (ice.spot(la, lo, 420) & ice.ice).any(): continue
            Ta = float(np.mean([a.T[idx(a)][:, a.near(la, lo, 150)].mean() for a in air]))
            if Ta > -3.5: continue
            v = math.hypot(*w[1:]); up = sea.at(la - w[2] / v * 1.5, lo - w[1] / v * 1.5 / math.cos(R(la)), 120, now, t3) if v > 3 else None; W0.append((min(w[0], 4) * min(-Ta, 14), n, la, lo, w, Ta, blows(*w[1:]) if up and up[0] > w[0] + .15 else None))
        W0.sort(key=lambda q: -q[0]); facts["warm water"] = [[q[1], *[round(v, 1) for v in q[4]], round(q[5], 1), q[6]] for q in W0]
        if W0: _, n, la, lo, w, Ta, up = W0[0]; say(last, "Here the water is too warm for ice", f"{n} it is cold too: {{T:{Ta:.0f}}}. But the water is {{T:{w[0]:.0f}}}" + (f", and the current brings more of it from the {up}" if up else "") + ". So no ice there.", "sst", now, t3, [lo, la, 5.4, 0], "Water and currents: NOAA RTOFS · Air: NOAA GFS", True, {"ice": 1, "veil": 1}, 3.4, [[lo, la, "the water", f"{{T:{w[0]:.0f}}}", f"the air {{t:{Ta:.0f}}}", 1]])
        # the ice factory: a coast where the wind pushes the ice away from the land
        offs = []
        for n, la, lo, deg in COASTS:
            nr = ice.spot(la, lo, 160); full = float((nr & ice.ice).sum() / nr.sum()); gg = ice.go(W, nr) if full > .42 else None
            if gg: offs.append((gg[0] * math.cos(R(gg[1] - deg)), n, la, lo))
        offs.sort(reverse=True); facts["from the coast"] = [[round(o[0]), o[1]] for o in offs]; er = [3, 5, 7, 9.5, 12, 15][k - 1]
        if offs and offs[0][0] > 22:
            o = offs[0]; Tc = float(gfs.T[gfs.i(now):gfs.i(t3) + 1][:, gfs.near(o[2], o[3], 200)].mean()); facts["cold at the coast"] = round(Tc, 1); lo9, hi9 = max(5, five(o[0] - er)), five(o[0] + er)
            say(last, "The wind pushes the ice away from the land", f"{o[1]} the wind pushes the ice away from the land: {{km:{lo9}}} to {{km:{hi9}}} by {day(t3)}.", "ice", L0, t3, [lon(o[3]), o[2], 9], MOVE, True, {"air": 1}, 3.4, [[lon(o[3]), o[2], "the ice moves", f"{{km:{lo9}}}|{{km:{hi9}}}", "", 1]])
            if Tc < -8: say(last, "The open water freezes again: an ice factory", f"Behind it the sea lies open. But it is {{T:{Tc:.0f}}} there, so it freezes over again, and the wind pushes that new ice away too. An ice factory.", "ice", L0 + 24 * H, t3, [lon(o[3]), o[2], 13], MOVE + ". The openings are the last measured ones, carried on", True, {"air": 0}, 2.6, push=.05)      # without the lines of the wind, so the opening can be seen
        less = [n for n in sorted(S, key=S.get) if n in TOUR and S[n] <= -25][:1]
        for n in less: nm, cam, q = TOUR[n], CAMS[n], Q[n]; d = -S[n]; e = max(12, .22 * d); o9, a9 = most_new(n, down9); T, w, frm = weather9(o9, a9); lo, hi = max(5, five(d - e)), five(d + e); say(last, f"{cap(nm)}: {{a:{lo}}} to {{a:{hi}}} less ice", f"In {nm} the ice loses. It is {{T:{T:.0f}}} there, with wind from the {frm}: {{a:{lo}}} to {{a:{hi}}} will go by {day(t3)}.", "ice", L0, t3, [o9, a9, cam[2] * 1.4, 0], EST, None, bed, 3, push=.04, names=nm)
        if not (offs and offs[0][0] > 22):
            fut = {n: g for n, b in SEAS.items() if n != "the middle of the Arctic Ocean" for g in [ice.go(W, ice.box(b[2:]))] if g}; n = max(fut, key=lambda n: fut[n][0]); g = fut[n]; m = SEAS[n]; to = goal(m[:2], g[1]); lo9, hi9 = max(5, five(g[0] - er * 1.3)), five(g[0] + er * 1.3)
            if g[0] > 20: say(last, "The wind pushes the ice along", f"The wind pushes the ice along. It goes furthest in {n}: {{km:{lo9}}} to {{km:{hi9}}} by {day(t3)}{f', towards {to}' if to else ''}.", "ice", L0, t3, [m[1], m[0], 7.5], MOVE, None, {"air": 1}, 3, [[m[1], m[0], "the ice moves", f"{{km:{lo9}}}|{{km:{hi9}}}", "", 1]])
        lo, hi = five((A - err) / 2) * 2, five((A + err) / 2) * 2
        x, r = (f"{{a:{lo}}} to {{a:{hi}}} more ice by {day(t3)}", f"All seas together: {{a:{lo}}} to {{a:{hi}}} more ice by {day(t3)} than on {d0}.") if lo > 0 else (f"{{a:{-hi}}} to {{a:{-lo}}} less ice by {day(t3)}", f"All seas together: {{a:{-hi}}} to {{a:{-lo}}} less ice by {day(t3)} than on {d0}.") if hi < 0 else ("The amount of ice hardly changes", f"All seas together it hardly changes: at most {{a:{max(-lo, hi)}}} more or less by {day(t3)} than on {d0}.")
        say(last, x, r, "ice", L0, t3, TOP, EST, True, bed, 3); icy9 = Z(ice.last)
    except Exception as e: print("::warning::no ice in this forecast:", repr(e)[:200]); icy9 = None
    say(last, "In two days we show how much came true", "That is the forecast. We check ourselves too: in two days you see here how much of it came true.", "wind", now, t3, [-45, 82, 1.2], SPAN, True, HL, 3)
    words = [[c, " ".join(q["read"] for q in out if q["c"] == c and q is not out[-1]).replace("And what does all this do to the ice? ", "").replace("This was the weather of the Arctic in the past day. ", "").replace(" million km² of it.", " million km² of ice.").replace("Look at ", "In ").replace(": it is {T", " it is {T")] for c in dict.fromkeys(q["c"] for q in out)]
    return {"made": Z(now), "run": Z(gfs.run), "ice": icy9, "to": Z(t3), "stations": len(real.at), "models": [a.name for a in air], "lines": out, "words": words, "front": " ".join(q["read"] for q in out if q["c"] == ahead and q.get("short")), "facts": facts}, kept


class Sea:
    """the sea of the globe: NOAA's ocean model RTOFS, a map a day of a quarter of a degree: the current (m/s) and how warm the water is (globe.py, sea)"""
    def __init__(s):
        j = json.loads((B / "sea/sea.json").read_text()); s.t = [UT(d[0]) for d in j["currents"]]; m, p = j["r"]["cur"][1:]; lo, hi, q = j["r"]["sst"]; a = np.stack([np.asarray(Image.open(B / f"sea/{d[1]}c.webp").convert("RGB")) for d in j["currents"]]).astype(float)
        un = lambda v: np.sign(v - 128) * m * (np.abs(v - 128) / 127) ** p; s.wet = a[0, ..., 0] > 0; s.U, s.V, s.W = un(a[..., 0]), un(a[..., 1]), lo + (hi - lo) * (a[..., 2] / 255) ** q; s.LA = (90 - (np.arange(720) + .5) / 4)[:, None] * np.ones(1440); s.LO = ((np.arange(1440) + .5) / 4)[None] * np.ones((720, 1)); s.A = np.cos(np.radians(s.LA))
    def at(s, la, lo, km, a, b):
        """how warm the water is round a place, and which way it goes: kilometres a day to the east and to the north, the mean of some days"""
        m = s.wet & (Air.near(s, la, lo, km)); I = [i for i, t in enumerate(s.t) if a - 18 * H <= t <= b + 12 * H]
        if m.sum() < 4 or not I: return None
        w = s.A[m] / s.A[m].sum(); return float((s.W[I][:, m] * w).sum(1).mean()), *(float((q[I][:, m] * w).sum(1).mean()) * 86.4 for q in (s.U, s.V))


# where warm water comes close to the ice in winter: how we say it, latitude, longitude
WARM = [("West of Svalbard", 78.3, 8), ("South-east of Svalbard", 75.3, 28), ("North of Norway", 73.2, 25), ("West of Novaya Zemlya", 74, 48), ("In the middle of the Bering Sea", 58, -174), ("In the Labrador Sea", 57.5, -54), ("Between Greenland and Iceland", 67.3, -22.5), ("Between Greenland and Canada", 64, -56), ("In the south of the Sea of Okhotsk", 50, 150), ("In the Greenland Sea", 74, 0)]


def blows(u, v):
    """where a wind comes from, in words"""
    return ["north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west"][round((math.degrees(math.atan2(-u, -v)) % 360) / 45) % 8]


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
            facts["checked"] = {"made": f"{d.day} {d:%B}", "x": f"Were we right? In {len(ok)} of {len(R9)} places", "say": x, "tags": [[c, "right" if a_ok((c, a, b, v)) else f"{{T:{v:.0f}}}"] for c, a, b, v in apart(sorted(R9, key=lambda r: (a_ok(r), -STATIONS[r[0]][4])), 700, 16, lambda r: STATIONS[r[0]][2:4])]}
    K["score"] = dict(sorted(K["score"].items())[-400:]); return K
def a_ok(r): return round(r[1]) <= round(r[3]) <= round(r[2])


HEART = {"Bering Sea": (54, 65.6, -195, -158), "Chukchi Sea": (66.5, 75, -180, -157), "Beaufort Sea": (69.5, 75, -155, -125), "Canadian Archipelago": (67, 80, -125, -80), "Hudson Bay": (51, 64, -95, -77.3), "Gulf of St. Lawrence": (45.5, 51.5, -68, -57), "Baffin Bay & Labrador Sea": (52, 78, -70, -48), "Greenland Sea": (69.5, 82, -22, 10), "Barents Sea": (70, 81, 17, 60), "Kara Sea": (70, 81, 60, 95), "Laptev Sea": (70, 80, 105, 140), "East Siberian Sea": (69, 77, 142, 180), "Sea of Okhotsk": (44, 61.5, 136, 162)}      # latitude from and to, longitude from and to
CAMS = {"Bering Sea": [-175, 60.5, 6.2, 0], "Chukchi Sea": [-170, 69.5, 7, 0], "Beaufort Sea": [-140, 72, 7, 0], "Canadian Archipelago": [-97, 74, 5, 0], "Hudson Bay": [-81, 60.5, 5.6, 0], "Gulf of St. Lawrence": [-61.5, 48, 9, 0], "Baffin Bay & Labrador Sea": [-59, 63.5, 4.4, 0], "Greenland Sea": [-14, 72, 4.6, 0], "Central Arctic": [32, 82, 4.4, 0], "Barents Sea": [42, 76.5, 5.4, 0], "Kara Sea": [69, 74.5, 6, 0], "Laptev Sea": [126, 75.5, 6.5, 0], "East Siberian Sea": [162, 72.5, 6.5, 0], "Sea of Okhotsk": [148, 55.5, 5.4, 0]}      # where the camera stands for a sea: longitude, latitude, zoom, 0 = north up
TOUR = {"Bering Sea": "the Bering Sea", "Chukchi Sea": "the Chukchi Sea", "Beaufort Sea": "the Beaufort Sea", "Canadian Archipelago": "the Canadian Archipelago", "Hudson Bay": "Hudson Bay", "Gulf of St. Lawrence": "the Gulf of St. Lawrence", "Baffin Bay & Labrador Sea": "Baffin Bay and the Labrador Sea", "Greenland Sea": "the Greenland Sea", "Central Arctic": "the Arctic Ocean", "Barents Sea": "the Barents Sea", "Kara Sea": "the Kara Sea", "Laptev Sea": "the Laptev Sea", "East Siberian Sea": "the East Siberian Sea", "Sea of Okhotsk": "the Sea of Okhotsk"}


if __name__ == "__main__":
    j, kept = tell(); (B / "arctic.json").write_text(json.dumps(j, ensure_ascii=False, separators=(",", ":"))); (B / "kept.json").write_text(json.dumps(kept, ensure_ascii=False, separators=(",", ":")))
    print("arctic.json:", len(j["lines"]), "sentences,", sum(1 for q in j["lines"] if q.get("short")), "in the short story")
    if "show" in sys.argv:
        for q in j["lines"]: print(f"[{q['c']}] {q['k']} {q['h'][0][5:13]}..{q['h'][1][5:13]} {q['cam']}\n   {q['x']}" + (f"\n   SHORT: {q['short']}" if isinstance(q.get("short"), str) else "   (short)" if q.get("short") else "") + (f"\n   TAGS: " + "; ".join(f"{t[2]} {t[3]}" for t in q["tags"]) if q.get("tags") else ""))
        for k, v in j["facts"].items(): print(k, v)
