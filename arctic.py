#!/usr/bin/env python3
"""The Arctic forecast as a story (Freegrass, 30 December 2026: "turn the arctic weather forecast into a daily story, with a button; watch the forecast", "a short forecast, and a long one").
  python arctic.py            reads the maps in site/ (weather, sea, ice/m) and writes site/arctic.json: the sentences of the short and the long story, each with its map, its hours, its place and its source
  python arctic.py show       prints them too
Every number is worked out here from the same maps that the globe shows. The sentences are fixed, no AI at run time. The page (forecast() in test/story.js) only turns the units: {T:-12} a temperature, {km:40} a length, {a:60} thousand km² (always metric), {v:90} a speed in km/h, {cm:5} snow, {m:} nothing else.
Rules: say what has been and what is expected; the leads after the last map are the last ones that were measured, carried on, and the story says so; a sentence is only told when its number is worth it (the limits stand beside every part)."""
import datetime as dt, json, math, sys, urllib.request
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
          ("on the north-east coast of Greenland", 78, -20), ("over the Greenland ice sheet", 73, -40), ("in the west of Greenland", 68, -50), ("on the coast of northern Norway", 69.8, 20), ("over the Gulf of Alaska", 56, -146), ("in the interior of Alaska", 65, -152), ("in Yukon", 64, -137), ("over the Sea of Okhotsk", 55, 150), ("in the north-west of Canada", 65, -118),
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
    """NOAA's maps of the weather, as they lie on the globe: one degree, row 0 at 89.5 north, column 0 at 0.5 east"""
    def __init__(s):
        j = json.loads((B / "weather.json").read_text()); s.j, s.r = j, j["r"]; s.t = [UT(q[0]) for q in j["frames"]]; s.run = UT(j["run"]); rows = 45; s.la = 89.5 - np.arange(rows); s.lo = np.arange(360) + .5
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


def extent():
    """the number of the day, with its place in the row (the same file as the page "Lows & highs")"""
    try:
        f = B / "records.json"; j = json.loads(f.read_text() if f.exists() else urllib.request.urlopen(urllib.request.Request("https://asif-charts.github.io/charts/records/records.json", headers={"User-Agent": "ASIF Charts"}), timeout=60).read())
        L = [q for r in j["regions"] if r["key"] == "arctic" for q in r["series"] if q["key"].endswith("extent")]; L.sort(key=lambda q: q["last_date"], reverse=True); q = next((x for x in L if x["key"].startswith("JAXA") and x["last_date"] == L[0]["last_date"]), L[0]); d = dt.date.fromisoformat(q["last_date"])
        if (now.date() - d).days > 3: return None
        r, n = q["last_rank"], q["years"] + 1; nth = lambda v: str(v) + ("th" if 10 < v % 100 < 14 else {1: "st", 2: "nd", 3: "rd"}.get(v % 10, "th")); return f"On {d.day} {d:%B} there was {q['last_value']:.2f} million km² of ice, {'the least' if r == 1 else f'the {nth(r)} lowest' if r <= n / 2 else f'number {r} from below, of {n} years,'} for that date since {q['first_year']}.", q["key"].replace(" extent", "")
    except Exception as e: print("::warning::no extent", repr(e)[:150]); return None


# the seas of NSIDC (2023), as people call them, and where the camera stands for them (longitude, latitude, zoom, north up)
SIZE = {"Central Arctic": 4585, "Canadian Archipelago": 829, "Beaufort Sea": 683, "Chukchi Sea": 756, "Bering Sea": 2296, "East Siberian Sea": 717, "Laptev Sea": 499, "Kara Sea": 900, "Barents Sea": 1542, "Greenland Sea": 2571, "Baffin Bay & Labrador Sea": 2707, "Gulf of St. Lawrence": 680, "Hudson Bay": 1253, "Sea of Okhotsk": 1595}      # thousand km², from clim25.npz
TOUR = {"Bering Sea": ("the Bering Sea", [-175, 60.5, 6.2, 0]), "Chukchi Sea": ("the Chukchi Sea", [-170, 69.5, 7, 0]), "Beaufort Sea": ("the Beaufort Sea", [-140, 72, 7, 0]), "Canadian Archipelago": ("the Canadian Archipelago", [-97, 74, 5, 0]), "Hudson Bay": ("Hudson Bay", [-81, 60.5, 5.6, 0]),
        "Gulf of St. Lawrence": ("the Gulf of St. Lawrence", [-61.5, 48, 9, 0]), "Baffin Bay & Labrador Sea": ("Baffin Bay and the Labrador Sea", [-59, 63.5, 4.4, 0]), "Greenland Sea": ("the sea east of Greenland", [-14, 72, 4.6, 0]), "Central Arctic": ("the Arctic Ocean itself", [32, 82, 4.4, 0]), "Barents Sea": ("the Barents Sea", [42, 76.5, 5.4, 0]),
        "Kara Sea": ("the Kara Sea", [69, 74.5, 6, 0]), "Laptev Sea": ("the Laptev Sea", [126, 75.5, 6.5, 0]), "East Siberian Sea": ("the East Siberian Sea", [162, 72.5, 6.5, 0]), "Sea of Okhotsk": ("the Sea of Okhotsk", [148, 55.5, 5.4, 0])}
def blows(u, v):
    """where a wind comes from, in words"""
    return ["north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west"][round((math.degrees(math.atan2(-u, -v)) % 360) / 45) % 8]
ten = lambda v: round(v / 10) * 10 if v >= 45 else round(v / 5) * 5      # thousand km2, as somebody would say it


def tell():
    """An ice forecast (Freegrass, 31 December 2026: "It's an ice forecast right? We're not the weather service. We only use the weather to predict the ice. So lets go around the arctic and cover the important seas, those that will gain most ice, or lose it"). First the trip round the seas (newice.py), then the ice that moves, and only that weather that does something to the ice"""
    air, ice = Air(), Ice(); L0 = ice.last; t5 = L0 + 120 * H; tz = min(air.t[-1], t5); GFS = f"NOAA GFS, run of {air.run.day} {air.run:%B}, {air.run:%H} UTC"; AWI = "Ice: AWI (AMSR2)"; EST = f"{AWI} · Forecast of the ice: ours, from the weather of NOAA GFS"; MOVE = f"{AWI} · Way of the ice: ours, from the wind of NOAA GFS"
    N = json.loads((B / "ice/m/new.json").read_text()); assert N["day"] == ice.j["days"][-1], "the new ice belongs to another day"
    out, facts = [], {}
    def say(ch, x, k, a, b, cam, src, short=None, on=None, fly=3, long=None):
        """one sentence. short: True (also in the short story) or the words for the short one"""
        s = {"c": ch, "x": x, "k": k, "h": [a.strftime("%Y-%m-%dT%H:%MZ"), b.strftime("%Y-%m-%dT%H:%MZ")], "cam": [round(q, 1) for q in cam], "src": src, "fly": fly}
        if on: s["on"] = on
        if long: s["long"] = long
        if short: s["short"] = short if isinstance(short, str) else 1
        out.append(s)
    HL = {"hl": 1}; TOP = [-45, 90, 1.35]; first, trip, moves, weather, end = "The last map", "Round the Arctic", "The ice moves", "What the weather does", "In five days"; lon = lambda v: (v + 540) % 360 - 180; until = day(t5); d0 = f"{L0.day} {L0:%B}"
    # ------------------------------------------------ what was measured
    e = extent(); x0 = f"This is the ice of the Arctic on {d0}, the last day that it was measured."
    say(first, x0 + (" " + e[0].replace(f"On {d0} there was", "That day there was") if e and f"On {d0} " in e[0] else ""), "ice", L0 - 6 * H, L0, TOP, f"{AWI}" + (f" · {e[1]}" if e else ""), x0, {"air": 0}, 2.5)
    say(first, f"Now we go five days ahead, to {until}. The measured ice stays white. New ice that we expect is turquoise, ice that will go is orange, and the yellow line is the edge of {d0}.", "ice", L0, tz, [-45, 88, 1.8], EST, f"Now five days ahead. Turquoise is new ice that we expect, orange is ice that will go, and the yellow line is the edge of {d0}.", {"air": 0}, 3, 11)
    # ------------------------------------------------ the trip: only the seas where something happens, from the Bering Sea eastward round the Pole
    S = {q["name"]: q for q in N["seas"]}; ch = {n: S[n]["ice"][5] - S[n]["ice"][0] for n in TOUR}; us = {n: S[n]["usual"][5] for n in TOUR}; facts["change"] = {n: [round(ch[n]), round(us[n])] for n in TOUR}
    big = sorted((n for n in TOUR if abs(ch[n]) >= 14), key=lambda n: -abs(ch[n])); lose = [n for n in big if ch[n] < 0][:1]; big = [n for i, n in enumerate(big) if i < 7 or n in lose]; three = big[:3]; used = {"wind": 0, "rate": 0}; most = max(big, key=lambda n: ch[n], default=None); least = min(big, key=lambda n: ch[n], default=None); told = 0
    for n in [n for n in TOUR if n in big]:
        name, cam = TOUR[n]; q = S[n]; d, u, T = ch[n], us[n], q["T"]; w = math.hypot(*q["wind"]); frm = blows(*q["wind"]); cap = name[0].upper() + name[1:]; many = name.startswith("Baffin"); a = f"{{a:{ten(abs(d))}}}"; melt = now.month in (4, 5, 6, 7, 8)
        if d > 0:
            x = f"{cap} {'get' if many else 'gets'} the most new ice: about {a} more by {until}." if n == most and d >= 40 else f"In {name} we expect about {a} more ice by {until}."
            why = ((f" The wind comes from the {frm} and pushes the ice out" + (f", and at {{T:{T:.0f}}} the open water behind it freezes over." if T < -6 else f". It is {{T:{T:.0f}}} there.") if not used["wind"] else f" Here too the wind comes from the {frm}" + (f", and it is {{T:{T:.0f}}}." if used["wind"] == 1 else f", at {{T:{T:.0f}}}.")) if w > 3 and frm in ("north", "north-east", "north-west") else f" It is cold enough: {{T:{T:.0f}}} along the edge of the ice." if T < -6 else f" It is only just cold enough: {{T:{T:.0f}}} along the edge, and the sea freezes at about {{T:-2}}." if T < -2 else "")
        else:
            x = f"{cap} {'lose' if many else 'loses'} the most: about {a} of ice by {until}." if n == least and d <= -25 else f"In {name} we expect about {a} of ice to go by {until}."
            why = f" It is {{T:{T:.0f}}} there" + (f", with wind from the {frm}." if w > 3 else ".") if not melt or T > 0 else (f" The wind comes from the {frm}." if w > 3 else "")
        rate = "" if melt and d < 0 and abs(u) < 5 else (" That is a lot more than usual for these days." if not used["rate"] else " Also a lot more than usual." if used["rate"] == 1 else " More than usual as well.") if u > 0 and d > 1.8 * u and d - u > 20 else " For these days that is less than usual." if u > 0 and 0 < d < .6 * u and u - d > 12 else " Normally the ice grows there in these days." if d < 0 and u > 5 else " Normally the ice shrinks there in these days." if d > 0 and u < -8 else " It melts faster than usual." if d < 0 and u < 0 and d < 1.5 * u and u - d > 20 else ""
        used["wind"] += "wind comes from" in why; used["rate"] += "ore than usual" in rate
        say(trip, x + why + rate, "ice", L0, tz, cam, EST, x + (rate.replace(" Also a", " That is a") if n == three[0] else "") if n in three else None, None, 4 if told else 5, 11); told += 1
    even = [n for n in TOUR if n not in big and abs(ch[n]) < 14 and S[n]["ice"][0] < .95 * SIZE[n] and min(S[n]["new"], S[n]["gone"]) >= 15][:1]      # as much comes as goes: that is not a sea that is full (31 December 2026: it said so of the Labrador Sea)
    for n in even: say(trip, f"In {TOUR[n][0]} about as much new ice comes as old ice goes: some {{a:{ten((S[n]['new'] + S[n]['gone']) / 2)}}} each." + (" In other years it grows there in these days." if us[n] > 20 else ""), "ice", L0, tz, TOUR[n][1], EST, None, None, 5, 11)
    quiet = [TOUR[n][0] for n in TOUR if abs(ch[n]) < 6 and S[n]["ice"][0] >= .95 * SIZE[n]]
    if quiet and now.month in (12, 1, 2, 3): say(trip, f"In {join(quiet)} hardly anything changes: {'they are' if len(quiet) > 1 else 'it is'} full. The ice there can only get thicker now.", "ice", L0, tz, [-170, 82, 2.4], EST, None, {"air": 0}, 4)
    A5, U5 = N["all"][5] - N["all"][0], N["usual"][5]; facts["all"] = [round(A5), round(U5)]
    if abs(A5) >= 40: say(trip, f"All seas together: about {{a:{ten(abs(A5))}}} {'more' if A5 > 0 else 'less'} ice by {until}. " + (f"In an ordinary year since 2012 it was about {{a:{ten(abs(U5))}}}." if A5 * U5 > 0 and abs(U5) > 40 else ""), "ice", L0, tz, TOP, EST, True, {"air": 0}, 4, 9)
    # ------------------------------------------------ the ice that moves with the wind
    j = min(len(ice.ahead) - 1, int((tz - L0).total_seconds() / 21600) - 1); W = ice.ahead[j]; fut = {n: ice.go(W, ice.box(b[2:])) for n, b in SEAS.items()}; fut = {n: g for n, g in fut.items() if g}; facts["will go"] = {n: [round(q) for q in g] for n, g in fut.items()}
    big9 = max((n for n in fut if n != "Fram Strait"), key=lambda n: fut[n][0]); g = fut[big9]; m = SEAS[big9]; to = goal(m[:2], g[1])
    if g[0] > 20: say(moves, f"And the ice that is there keeps moving. In {big9} it goes furthest: about {{km:{round(g[0] / 5) * 5}}} by {until}{f', towards {to}' if to else ''}. The openings you see are the last measured ones, carried on. New ones will come, and nobody knows where.", "ice", L0, tz, [m[1], m[0], 7], MOVE, None, None, 4, 12)
    if "Fram Strait" in fut:
        g = fut["Fram Strait"]; s = -g[0] * math.cos(R(g[1])); a = abs(s)
        say(moves, f"Fram Strait is the door to the Atlantic. {f'By {until} the ice goes about {{km:{round(a / 5) * 5}}} south there. What passes will melt' if s > 12 else f'The wind holds the door almost shut: by {until} the ice hardly goes south there' if s > -12 else f'Now the wind blows the other way, and pushes the ice about {{km:{round(a / 5) * 5}}} back north'}.", "ice", L0, tz, [-6, 79.3, 9], MOVE, None, None, 4, 10)
    off = []
    for n, la, lo, deg in COASTS:
        near = ice.spot(la, lo, 160); full = float((near & ice.ice).sum() / near.sum()); gg = ice.go(W, near) if full > .42 else None      # there has to be ice on that coast
        if gg: off.append((gg[0] * math.cos(R(gg[1] - deg)), n, la, lo))
    off.sort(reverse=True); facts["from the coast"] = [[round(o[0]), o[1]] for o in off]
    if off and off[0][0] > 25:
        o = off[0]; Tc = float(air.T[air.i(now):][:, air.near(o[2], o[3], 200)].mean()); facts["cold at the coast"] = round(Tc, 1); say(moves, f"{o[1]} the wind pushes the ice away from the land, about {{km:{round(o[0] / 5) * 5}}}. Behind it open water can come. {'In this cold it freezes over again within days: that is how a lot of new ice is made.' if Tc < -12 else 'It is not cold enough there to close it quickly.' if Tc < -2 else 'With the sun of the season it can stay open.'}", "ice", L0, tz, [lon(o[3]), o[2], 11], MOVE, None, None, 4, 11)
    # ------------------------------------------------ the weather that does something to the ice: the deepest low that comes near it, and the warmth
    storm = lambda c: float(air.w[max(0, air.i(c[0]) - 1):air.i(c[0]) + 2][:, air.near(c[1], c[2], 900)].max()); nxt = []
    for q in air.lows:
        z = [c for c in q if now < c[0] <= tz and c[1] > 56]
        for c in z:
            i, j2 = (max(0, min(len(ice.ahead) - 1, int(((c[0] + s * 24 * H) - ice.last).total_seconds() / 21600) - 1)) for s in (-1, 1)); mask = ice.spot(c[1], c[2], 900) & ice.ice
            if j2 > i and mask.sum() > 40: v = np.abs(ice.ahead[j2] - ice.ahead[i]); nxt.append((float(np.percentile(v[mask], 90)), c, i, j2, mask))
    nxt.sort(key=lambda n: -n[0]); facts["push"] = [[round(n[0]), n[1][3], place(n[1][1], n[1][2])] for n in nxt[:3]]
    if nxt and nxt[0][0] > 22 and nxt[0][1][3] < 995:
        p9, c, i, j2, mask = nxt[0]; v = storm(c); z = np.abs(ice.ahead[j2] - ice.ahead[i]); top = np.where(mask, z, 0); y9, x9 = np.unravel_index(top.argmax(), top.shape); la, lo = float(ice.LA[y9, x9]), float(ice.LO[y9, x9]); gg = ice.go(ice.ahead[j2] - ice.ahead[i], ice.spot(la, lo, 220)); to = gg and goal((la, lo), gg[1]); hrs = (j2 - i) * 6
        x = f"On {when(c[0])} a low of {c[3]} hPa is expected {place(c[1], c[2])}, with wind up to {{v:{round(v / 5) * 5}}}."
        say(weather, x, "wind", max(L0, c[0] - 30 * H), min(tz, c[0] + 6 * H), [lon(c[2]), min(c[1], 82), 2.3], GFS, None, {**HL, "veil": 1}, 3.5, 8)
        if gg: say(weather, f"The ice feels that. {place(la, lo)[0].upper() + place(la, lo)[1:]} the wind pushes it about {{km:{round(gg[0] / 5) * 5}}} in {'two days' if 40 < hrs < 56 else f'{hrs} hours'}{f', towards {to}' if to else ''}.", "ice", max(L0, c[0] - 24 * H), min(tz, c[0] + 24 * H), [lon(lo), la, 8], MOVE, None, HL, 4, 10)
    k0 = air.i(now); k5 = air.i(tz); N80 = air.la > 80; mean = lambda k: float((air.T[k][N80] * air.A[N80]).sum() / air.A[N80].sum()); m24 = lambda k: float(np.mean([mean(q) for q in range(max(0, k - 4), min(len(air.t), k + 5))])); a80, b80 = m24(k0), m24(k5 - 4); facts["north of 80"] = [round(a80, 1), round(b80, 1)]; d = b80 - a80
    f = air.T[k0:k5 + 1]; box = lambda la0, la1, w, e: (air.LA > la0) & (air.LA < la1) & ((air.LO - w) % 360 <= e - w); pole = (air.LA > 81.5) & ~box(80, 83.7, -95, -20); f2 = np.where(pole, f, -99); q = np.unravel_index(f2.argmax(), f2.shape); warm = float(f2.max()); la, lo = float(air.la[q[1]]), lon(float(air.lo[q[2]])); facts["mildest over the ice"] = [round(warm, 1), la, lo]
    grow = "The colder it is, the faster the ice gets thicker." if b80 < -12 else "At this temperature the ice hardly gets thicker." if b80 > -4 else ""
    if now.month not in (6, 7, 8): say(weather, f"North of 80 degrees it is {{T:{a80:.0f}}} now, on average. By {until} {'it is about the same' if abs(d) < 1.5 else f'that becomes {{T:{b80:.0f}}}'}. {grow}".strip(), "temp", now, tz, [-45, 90, 1.5], GFS, None, None, 4, 9)
    if warm > -8 and now.month not in (6, 7, 8): say(weather, f"Mild air comes in over the ice {place(la, lo)}. It reaches {{T:{warm:.0f}}} there on {when(air.t[k0 + q[0]])}{', in the middle of the polar night' if now.month in (11, 12, 1) else ''}.", "temp", max(now, air.t[k0 + q[0]] - 36 * H), min(tz, air.t[k0 + q[0]] + 6 * H), [lo, min(la, 84), 2.3], GFS, None, HL, 3.5, 9)
    # ------------------------------------------------ the end
    say(end, f"So this is how the ice may look on {until}. We tried this forecast on 241 days that it had never seen: {{judge}} The ocean always has the last word.", "ice", tz - 24 * H, tz, TOP, EST, f"This is how the ice may look on {until}. The first days of a forecast are better than the last ones.", {"air": 0}, 4, 12)
    J = json.loads((Path(__file__).parent / "tools/icemove/newice.json").read_text()); out[-1]["x"] = out[-1]["x"].replace("{judge}", J["say"])
    return {"made": now.strftime("%Y-%m-%dT%H:%MZ"), "run": air.run.strftime("%Y-%m-%dT%H:%MZ"), "ice": ice.last.strftime("%Y-%m-%dT%H:%MZ"), "lines": out, "facts": facts}


if __name__ == "__main__":
    j = tell(); (B / "arctic.json").write_text(json.dumps(j, ensure_ascii=False, separators=(",", ":")))
    print("arctic.json:", len(j["lines"]), "sentences,", sum(1 for q in j["lines"] if q.get("short")), "in the short story")
    if "show" in sys.argv:
        for q in j["lines"]: print(f"[{q['c']}] {q['k']} {q['h'][0][5:13]}..{q['h'][1][5:13]} {q['cam']}\n   {q['x']}" + (f"\n   SHORT: {q['short']}" if isinstance(q.get("short"), str) else "   (short)" if q.get("short") else ""))
        for k, v in j["facts"].items(): print(k, v)
