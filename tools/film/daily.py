"""The weather film of the day (Freegrass, 29 December 2026: "I'm still making my daily weather videos with my old scripts. Can you make them automatically every day now with the new graphics?").
The globe itself draws it: temperature and wind at the surface, two days back and five days ahead, the Arctic in the middle and Greenland down. One film of three rounds, a picture, a title and a text: ready to upload.
  python daily.py due                    is a new film needed? Prints "yes" or "no" and why (two a day: one after 05:00 UTC, one after 17:00 UTC)
  python daily.py late                   has GitHub forgotten the maps of the globe? Prints "yes" or "no"
  python daily.py make <folder>          film, picture and words in <folder>. Uses the maps in site/ when `python globe.py weather` has just made them, else those of the website
  python daily.py stills <folder> [h,h]  only a few pictures, to look at (hours from now)
Workflow "The weather film of the day". The page with the button is daily/index.html."""
import base64, datetime as dt, json, math, os, re, subprocess, sys, time, urllib.request
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent.parent; SITE = ROOT / "site"; FROM = "https://freegrasss.github.io/asif-globe/"; PAGE = "https://asif-charts.github.io/weather.html"; REPO = "FreeGrasss/asif-globe"; TAG = "weather"
W, H, FPS, SPEED, ROUNDS = 2560, 1440, 30, 6, 3      # SPEED: hours of weather in a second, the same as on the globe
VIEW = [-45, 91.9, 2.964]; MARKS = "air-hl-ice"; START, REST = .7, 1.3      # seconds that the clock stands still at the beginning and at the end; the wind goes on
# VIEW is that of Freegrass's own videos (30 December 2026: "zoomed out way too much... I'd like it to be the same"): earth.nullschool.net, orthographic=-45.05,89.62,1003 in a window of 1280 by 720, of which he kept the upper 640 and put a black edge above and below.
# So the Earth has a radius of 1003 / 1280 of the width, and the North Pole stands 787 pixels from the top of 1440. A latitude above 90 looks past the Pole, with Greenland still down.
now = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


def seen(lo, la, view=VIEW):
    """is this place in the picture, clear of the bars at the top and the bottom? The words may only speak of what the film shows"""
    r = math.radians; a, b, L, B = r(view[0]), r(view[1]), r(lo), r(la); p = (math.cos(B) * math.cos(L), math.cos(B) * math.sin(L), math.sin(B)); R = min(W, H) * .47 * view[2]; u = max(11, min(H / 34, W / 27))
    x, y, z = (sum(q * w for q, w in zip(p, e)) for e in ((-math.sin(a), math.cos(a), 0), (-math.sin(b) * math.cos(a), -math.sin(b) * math.sin(a), math.cos(b)), (math.cos(b) * math.cos(a), math.cos(b) * math.sin(a), math.sin(b))))
    return z > 0 and abs(x) * R < W / 2 - 1.5 * u and y * R < H / 2 - 2.4 * u and -y * R < H / 2 - 3.6 * u


def web(url, t=60):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "ASIF Charts, film of the day"}), timeout=t).read()


def release():
    """the release as GitHub tells it to everybody, or nothing when there is none yet"""
    q = urllib.request.Request(f"https://api.github.com/repos/{REPO}/releases/tags/{TAG}", headers={"User-Agent": "ASIF Charts"} | ({"Authorization": f"Bearer {os.environ['GH_TOKEN']}"} if os.environ.get("GH_TOKEN") else {}))
    try: return json.loads(urllib.request.urlopen(q, timeout=60).read())
    except Exception as e: print("no release:", repr(e)[:120], file=sys.stderr); return None


def due():
    """half days: the film that was made after 05:00 UTC serves until 17:00, the one after that until 05:00 the next day"""
    half = now.replace(hour=17 if now.hour >= 17 else 5, minute=0, second=0, microsecond=0) - dt.timedelta(days=now.hour < 5) + dt.timedelta(hours=12 * (now.hour < 5)); r = release(); made = re.search(r"Made (\d{4}-\d\d-\d\d \d\d:\d\d) UTC", (r or {}).get("body") or "")
    last = dt.datetime.strptime(made[1], "%Y-%m-%d %H:%M") if made else None; yes = not last or last < half or not any(a["name"].endswith(".mp4") for a in r["assets"])
    # On 31 December 2026 the film started ten seconds before the new maps were made, and showed the forecast of six hours earlier. So it waits for the run of 00 or 12 UTC, two and a half hours at most
    if yes:
        try: have = dt.datetime.strptime(json.loads(web(f"{FROM}arctic.json?f={time.time()}"))["run"][:16], "%Y-%m-%dT%H:%M")
        except Exception as e: have = None; print("arctic.json:", repr(e)[:120], file=sys.stderr)
        if (have is None or have < half - dt.timedelta(hours=5)) and now < half + dt.timedelta(hours=2, minutes=30): yes = False; print("waits for the maps of", half - dt.timedelta(hours=5), "| the website has", have, file=sys.stderr)
    print("yes" if yes else "no"); print("half day", half, "| last film", last, file=sys.stderr)


def late():
    """has GitHub forgotten to start "The globe"? NOAA's run of 00, 06, 12 and 18 UTC is complete some five hours later. "yes": the website still has an older one, no run is on its way, and nothing was tried in the last two hours"""
    q = now - dt.timedelta(hours=4, minutes=50); want = q.replace(hour=q.hour // 6 * 6, minute=0, second=0, microsecond=0); have = dt.datetime.strptime(json.loads(web(f"{FROM}weather.json?f={time.time()}"))["run"][:16], "%Y-%m-%dT%H:%M")
    a = urllib.request.Request(f"https://api.github.com/repos/{REPO}/actions/workflows/globe.yml/runs?per_page=10", headers={"User-Agent": "ASIF Charts"} | ({"Authorization": f"Bearer {os.environ['GH_TOKEN']}"} if os.environ.get("GH_TOKEN") else {})); R = json.loads(urllib.request.urlopen(a, timeout=60).read())["workflow_runs"]
    busy = [x["id"] for x in R if x["status"] != "completed" or now - dt.datetime.strptime(x["created_at"], "%Y-%m-%dT%H:%M:%SZ") < dt.timedelta(hours=2)]; print("yes" if have < want and not busy else "no"); print("the website has the run of", have, "| there should be", want, "| on its way or just done", busy, file=sys.stderr)


# what is added to every picture: the days on a line, and where we are; white is what has been, orange is forecast
OVER = """(c, h, a, z, now, T) => { const x = c.getContext("2d"), W = c.width, H = c.height, u = Math.max(11, Math.min(H / 34, W / 27)), F = (w, s) => { x.font = `${w} ${s}px Inter, system-ui, sans-serif`; }, y = u * .84;
  x.save(); x.textBaseline = "middle"; F(700, u * 1.05); const x0 = u * .7 + x.measureText(T).width + u * 1.5; F(600, u * .92); const x1 = W - u * .7 - x.measureText("Wed 30 Dec, 20:00 UTC").width - u * 1.7, at = q => x0 + (x1 - x0) * (q - a) / (z - a), t0 = asifFilmDay.t0, day = 24;
  x.lineCap = "round"; x.lineWidth = u * .15; const line = (p, q, col) => { x.strokeStyle = col; x.beginPath(); x.moveTo(at(p), y); x.lineTo(at(q), y); x.stroke(); }; line(a, z, "rgba(255,255,255,.26)"); line(a, Math.min(h, now), "#fff"); if (h > now) line(now, h, "#ff8a4c");
  const first = Math.ceil(((t0 / 36e5) + a) / day) * day - t0 / 36e5; x.textAlign = "center"; for (let d = first - day; d < z; d += day) { const p = Math.max(a, d), q = Math.min(z, d + day), here = h >= p && h < q || h === z && q === z; if (d > a) { x.fillStyle = "rgba(255,255,255,.5)"; x.fillRect(at(d) - u * .025, y - u * .22, u * .05, u * .44); } if (q - p < 9) continue; const n = new Date(t0 + (d + 12) * 36e5); x.fillStyle = here ? "#fff" : "rgba(255,255,255,.62)"; F(here ? 700 : 500, u * .52); x.fillText(n.toLocaleDateString("en-GB", { weekday: "short", timeZone: "UTC" }) + " " + n.getUTCDate(), (at(p) + at(q)) / 2, y + u * .66); }
  x.fillStyle = "#ff8a4c"; x.beginPath(); x.moveTo(at(now), y - u * .16); x.lineTo(at(now) - u * .2, y - u * .5); x.lineTo(at(now) + u * .2, y - u * .5); x.fill(); x.fillStyle = "#fff"; x.strokeStyle = "rgba(5,15,26,.85)"; x.lineWidth = u * .08; x.beginPath(); x.arc(at(h), y, u * .24, 0, 7); x.fill(); x.stroke(); x.restore(); }"""


def page(p, size, marks=MARKS, view=VIEW):
    """the weather map of the website, on a page that nobody sees, with the code of this repository and the maps that were just made"""
    # what is changed in it for the film: always the fine maps, a line round the ice that YouTube does not lose, the title, and a few handles
    js = (ROOT / "test/globe.js").read_text() if (ROOT / "test/globe.js").exists() else web(f"{FROM}test/globe.js?f={time.time()}").decode()
    for a, b in (("SHARP = 1.8", "SHARP = .1"), ("clamp(e * .6, 0., 1.)", "clamp((e - 1.4) * .6, 0., 1.)"), ('n: "Temperature", u: "°C", src: GFS, set: "", ch: 0, r: "t"', 'n: "Arctic weather", u: "°C", src: GFS, set: "", ch: 0, r: "t"'),
                 ("window.asifMap = { here,", "window.asifFilmDay = { t0: W0.t0 }; window.asifMap = { whole, aim: b => { zoom = b[2]; face(b); if (PR.box) pan = [0, 0]; }, hour: h => { t = h; }, stop: () => { busy = true; }, load, ends: () => [from, to], tracks: () => WM.hl.map(q => [q.k, q.at.map(c => [WM.at[c[0]], (c[1] + 540) % 360 - 180, c[2], c[3]])]), run: () => WM.run, here,")):
        assert js.count(a) == 1, a; js = js.replace(a, b)
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--force-color-profile=srgb"]); g = b.new_page(viewport={"width": 1400, "height": 900}); bad = []; g.on("pageerror", lambda e: bad.append(str(e)[:300])); g.set_default_timeout(400000)
    g.add_init_script("localStorage.setItem('asif-units','metric');localStorage.setItem('asif-story-cards','off');localStorage.setItem('asif-story-points','off');window.asifPace=0")
    for q in ("**/*goatcounter*/**", "**gc.zgo.at/**"): g.route(q, lambda r: r.abort())      # this is not a visitor
    def mine(r):
        n = r.request.url.split("/asif-globe/")[1].split("?")[0]; f = SITE / n
        if n == "test/globe.js": return r.fulfill(body=js, content_type="text/javascript", headers={"Access-Control-Allow-Origin": "*"})
        if (SITE / "weather.json").exists() and re.fullmatch(r"(h/)?\d{10}[a-z]?\.webp|ice\.webp|weather\.json", n) and f.exists(): return r.fulfill(path=str(f), headers={"Access-Control-Allow-Origin": "*"})
        r.continue_()
    g.route("**/asif-globe/**", mine)
    for go in range(4):
        try: g.goto(f"{PAGE}#temp/{view[0]},{view[1]},{view[2]},0,O/all/{marks}", wait_until="domcontentloaded", timeout=90000); g.wait_for_function("!!window.asifMap", timeout=120000); break
        except Exception as e: print("again", repr(e)[:120], flush=True); g.wait_for_timeout(10000)
    else: raise SystemExit("the page does not open")
    g.evaluate("document.querySelector('#moving').scrollIntoView()"); g.wait_for_timeout(3000); g.evaluate("asifMap.set({ radar: 0, atlas: 0, names: 0, play: false })"); g.evaluate("asifMap.load()"); a, z = g.evaluate("asifMap.ends()"); mid = g.evaluate("asifMap.now()")
    g.evaluate(f"asifMap.stop(); window.S = asifMap.whole([{size[0]}, {size[1]}], {size[0] / 1000}); window.O = {OVER}; window.P = (h, v, m, out) => {{ asifMap.aim(v); asifMap.hour(h); const c = S(m)[0]; if (!out) return 0; O(c, h, {a}, {z}, {mid}, 'Arctic weather'); return c.toDataURL('image/jpeg', .95).split(',')[1]; }}; 0")
    print("hours", a, z, "now", mid, "run", g.evaluate("asifMap.run()"), g.evaluate("JSON.stringify(asifMap.marks())"), flush=True); return b, g, a, z, mid, bad


def stills(folder, hours=(2, 40, 90)):
    from playwright.sync_api import sync_playwright
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True); looks = {"edge": (MARKS, VIEW), "wide": (MARKS, [-45, 82, 1.58]), "veil": ("air-hl-veil", VIEW), "iso": ("air-hl-ice-iso", VIEW)}
    with sync_playwright() as p:
        for name in (os.environ.get("LOOK") or "edge").split(","):
            m, v = looks[name]; t0 = time.time(); b, g, a, z, mid, bad = page(p, (W, H), m, v); print(name, "ready after", round(time.time() - t0), "s", flush=True)
            for i, h in enumerate(hours):
                for k in range(30): g.evaluate("([h, v]) => P(h, v, 2)", [max(a, mid + h - 6 + k * .2), v])
                t1 = time.time(); q = g.evaluate("([h, v]) => P(h, v, 1, 1)", [mid + h, v]); (folder / f"{name}_{i}.jpg").write_bytes(base64.b64decode(q)); print(name, h, "a picture takes", round(time.time() - t1, 2), "s", flush=True)
            print("errors", bad); b.close()


NAMES = [("near the North Pole", 90, 0), ("north of Svalbard", 84, 20), ("north of Greenland", 85.5, -40), ("north of Franz Josef Land", 85, 60), ("north of the Laptev Sea", 82, 130), ("north of the East Siberian Sea", 80, 170), ("north of the Beaufort Sea", 80, -145),
         ("in Fram Strait", 79.5, -2), ("near Svalbard", 78, 17), ("over the Greenland Sea", 75, -8), ("over the Norwegian Sea", 68, 3), ("over the Barents Sea", 74, 38), ("near Novaya Zemlya", 74, 56), ("near Franz Josef Land", 80.7, 55), ("over the Kara Sea", 76, 75),
         ("near Severnaya Zemlya", 79.5, 97), ("over the Laptev Sea", 76, 125), ("near the New Siberian Islands", 75, 143), ("over the East Siberian Sea", 73, 162), ("near Wrangel Island", 71.2, -179.5), ("over the Chukchi Sea", 70, -168), ("near the Bering Strait", 66, -169),
         ("over the Bering Sea", 59, -178), ("over the Beaufort Sea", 72.5, -140), ("near Banks Island", 73, -122), ("in the Canadian Archipelago", 75, -100), ("near Ellesmere Island", 80.5, -78), ("in the Lincoln Sea", 83.3, -56), ("over Baffin Bay", 73, -67), ("over Davis Strait", 66, -57),
         ("over the Labrador Sea", 58, -52), ("over Hudson Bay", 59, -86), ("in Foxe Basin", 67, -78), ("in Denmark Strait", 67, -26), ("near Iceland", 64.5, -18), ("near the southern tip of Greenland", 60, -43), ("on the south-east coast of Greenland", 65, -38),
         ("on the north-east coast of Greenland", 78, -19), ("over Greenland", 73, -40), ("in west Greenland", 68, -51), ("on the coast of northern Norway", 69.5, 19), ("on the west coast of Norway", 62, 6), ("over the Gulf of Alaska", 56, -146), ("near the Aleutian Islands", 52, -175),
         ("in south-east Alaska", 58, -135), ("on the south coast of Alaska", 60.5, -147), ("in the interior of Alaska", 64, -152), ("in western Alaska", 62, -161), ("in Yukon", 63, -136), ("over the Sea of Okhotsk", 54, 150), ("over Kamchatka", 56, 160), ("in the north-west of Canada", 63, -118),
         ("west of Hudson Bay", 62, -100), ("over the Canadian prairies", 53, -108), ("in Quebec", 54, -73), ("over Labrador", 55, -62), ("near Newfoundland", 49, -54), ("over the North Pacific", 50, -160), ("over the North Pacific", 50, 172), ("over the North Pacific", 50, -142),
         ("off the coast of British Columbia", 51, -131), ("over the North Atlantic", 52, -30), ("over the North Atlantic", 57, -22), ("west of Ireland", 54, -14), ("over the British Isles", 54, -3), ("over the North Sea", 57, 3), ("over the Baltic Sea", 58, 20), ("over Scandinavia", 64, 16), ("over Finland", 64, 27),
         ("over western Europe", 50, 4), ("over central Europe", 50, 16), ("over Ukraine", 50, 32), ("over the west of Russia", 56, 40), ("on the Kola Peninsula", 67.5, 35), ("over the Ural Mountains", 62, 60), ("over the west of Siberia", 62, 75), ("over Kazakhstan", 51, 68), ("over the middle of Siberia", 63, 98),
         ("near Lake Baikal", 54, 108), ("over Mongolia", 49, 102), ("on the Taimyr Peninsula", 74, 100), ("on the coast of the Laptev Sea", 71, 128), ("over Yakutia", 64, 130), ("in the east of Siberia", 66, 155), ("in the far east of Russia", 52, 132)]


def place(la, lo):
    r = math.radians; return min(NAMES, key=lambda n: math.sin(r(n[1] - la) / 2) ** 2 + math.cos(r(la)) * math.cos(r(n[1])) * math.sin(r(n[2] - lo) / 2) ** 2)[0]


def words(a, z, mid, run, t0, tracks):
    """Title and text. The sentences are fixed; the numbers are those of the highs and lows in the film itself. tracks: [kind, [[hour, longitude, latitude, hPa], ...]]"""
    T = lambda h: t0 + dt.timedelta(hours=h); d = lambda t: f"{t:%b} {t.day}"; A, Z = T(a), T(z); title = f"Arctic Weather Forecast ({d(A)} - {d(Z)}, {Z.year})"
    when = lambda h: f"{'on' if h <= mid else 'expected on'} {T(h):%A} {T(h).day} {T(h):%B} around {T(h):%H} UTC"; say = []; best = lambda kind, south, sign: min((c for k, q in tracks if k == kind for c in q if c[2] >= south and seen(c[1], c[2])), key=lambda c: sign * c[3], default=None)
    low, top, high = best("L", 40, 1), best("L", 70, 1), best("H", 40, -1)
    if low: say.append(f"The deepest low in this film: {low[3]} hPa {place(low[2], low[1])}, {when(low[0])}.")
    if top and top != low: say.append(f"The deepest one north of 70°N: {top[3]} hPa {place(top[2], top[1])}, {when(top[0])}.")
    if high: say.append(f"The highest pressure in it: {high[3]} hPa {place(high[2], high[1])}, {when(high[0])}.")
    text = f"""A high-resolution tracking of the latest Arctic weather patterns across the polar region: two days back and five days ahead.

{" ".join(say)}

Map settings: wind + temperature at the surface.
- The white lines are the wind. Where it blows harder they are thicker and brighter.
- L and H are the centres of low and high pressure. The number is the pressure at its deepest or highest, in hPa.
- The pink line is the edge of the sea ice.
- On the line at the top, white is what has been and orange is the forecast.
The sequence is looped three times for easier observation and detailed analysis.

Fly over this map yourself, for any place on Earth:
https://asif-charts.github.io/weather.html

Talk about it on the Arctic Sea Ice Forum:
https://forum.arctic-sea-ice.net/

Data & attribution
Weather and ice edge: NOAA Global Forecast System (GFS), run of {run.day} {run:%B %Y}, {run:%H} UTC
Coastlines: Natural Earth
Map and film: ASIF Charts by FreeGrass, made with the help of AI

#Arctic #Weather #SeaIce"""
    return title, text


# the small picture for YouTube: a piece of the film without its bars, and the dates in letters that can be read on a phone
COVER = """(c, A, B) => { const k = document.createElement("canvas"), x = k.getContext("2d"); k.width = 1280; k.height = 720; const u = Math.max(11, Math.min(c.height / 34, c.width / 27)), top = u * 2.15, h = c.height - u * 4.7, w = h * 16 / 9; x.drawImage(c, (c.width - w) / 2, top, w, h, 0, 0, 1280, 720); const g = x.createLinearGradient(0, 330, 0, 720); g.addColorStop(0, "rgba(4,14,24,0)"); g.addColorStop(1, "rgba(4,14,24,.9)"); x.fillStyle = g; x.fillRect(0, 330, 1280, 390);
  x.lineJoin = "round"; x.textBaseline = "alphabetic"; const say = (s, y, f, col) => { x.font = f; x.lineWidth = 12; x.strokeStyle = "rgba(4,14,24,.75)"; x.strokeText(s, 48, y); x.fillStyle = col; x.fillText(s, 48, y); }; say("ARCTIC WEATHER", 560, "800 62px Inter, system-ui, sans-serif", "#ffb37e"); say(`${A} – ${B}`, 672, "800 116px Inter, system-ui, sans-serif", "#fff"); return k.toDataURL("image/jpeg", .9).split(",")[1]; }"""


def make(folder):
    from playwright.sync_api import sync_playwright
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True); t9 = time.time()
    with sync_playwright() as p:
        b, g, a, z, mid, bad = page(p, (W, H)); v = VIEW; run = dt.datetime.fromisoformat(g.evaluate("asifMap.run()").replace("Z", "")[:16]); t0 = dt.datetime.fromtimestamp(g.evaluate("asifFilmDay.t0") / 1000, dt.timezone.utc).replace(tzinfo=None); tracks = g.evaluate("asifMap.tracks()")
        if z - a < 150 or (now - run).total_seconds() > 30 * 3600: raise SystemExit(f"these maps are not good enough for a film: {z - a} hours, run {run}")
        n = round((z - a) / SPEED * FPS); hours = [a] * round(START * FPS) + [a + (z - a) * k / n for k in range(1, n + 1)] + [z] * round(REST * FPS); step = "([h, v, m, o]) => P(h, v, m, o)"
        lows = [c for k, q in tracks if k == "L" for c in q if seen(c[1], c[2]) and mid <= c[0] <= z - 6]; shot = min(lows, key=lambda c: c[3])[0] + 2 if lows else mid + 24; title, text = words(a, z, mid, run, t0, tracks)
        for k in range(60): g.evaluate(step, [a, v, 2, 0])
        round1 = folder / "round.mp4"; f = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(FPS), "-i", "-", "-vf", "scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-maxrate", "26M", "-bufsize", "52M", "-g", "60", "-bf", "2", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", str(round1)], stdin=subprocess.PIPE); cover = None
        most = int(os.environ.get("MOST") or 0)                                                        # a short piece, for a test
        for k, h in enumerate(hours[:most] if most else hours):
            f.stdin.write(base64.b64decode(g.evaluate(step, [h, v, 1, 1])))
            if cover is None and h >= shot: cover = g.evaluate(f"([A, B]) => ({COVER})(S(1)[0], A, B)", [f"{(t0 + dt.timedelta(hours=a)).day} {t0 + dt.timedelta(hours=a):%b}", f"{(t0 + dt.timedelta(hours=z)).day} {t0 + dt.timedelta(hours=z):%b}"])
            if k % 60 == 0: print(k, "of", len(hours), round(time.time() - t9), "s", flush=True)
        f.stdin.close(); f.wait(); b.close()
    if f.returncode or bad: raise SystemExit(f"not good: ffmpeg {f.returncode}, errors {bad}")
    name = re.sub(r"[(),]", "", title).replace(" ", "_"); (folder / "list.txt").write_text(f"file '{round1.name}'\n" * ROUNDS); film = folder / f"{name}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(folder / "list.txt"), "-c", "copy", "-movflags", "+faststart", "-metadata", f"title={title}", "-metadata", "comment=asif-charts.github.io", str(film)], check=True); round1.unlink(); (folder / "list.txt").unlink()
    if cover: (folder / f"{name}.jpg").write_bytes(base64.b64decode(cover))
    (folder / "notes.md").write_text(f"The weather film of the day, ready to upload. A page with buttons: {FROM}daily/\n\nMade {now:%Y-%m-%d %H:%M} UTC from the forecast of {run:%Y-%m-%d %H} UTC\n\n**Title**\n```\n{title}\n```\n**Text**\n```\n{text}\n```\n")
    print(title, "\n", text, "\n", round(film.stat().st_size / 1e6, 1), "MB after", round(time.time() - t9), "s")


def card(release, folder):
    """film.json for the page daily/: what is in the release now"""
    r = json.loads(Path(release).read_text()); body = r["body"].replace("\r", ""); f = sorted((a for a in r["assets"] if a["name"].endswith(".mp4") and not a["name"].endswith("_small.mp4") and a["state"] == "uploaded"), key=lambda a: a["created_at"])[-1]; box = lambda n: (re.findall(rf"\*\*{n}\*\*\n```\n(.*?)\n```", body, re.S) or [""])[0]; made = re.search(r"Made (\d{4}-\d\d-\d\d) (\d\d:\d\d) UTC", body)
    pic, sub = (next((a["browser_download_url"] for a in r["assets"] if a["name"] == f["name"].replace(".mp4", e)), None) for e in (".jpg", ".srt")); s = next((a for a in r["assets"] if a["name"] == f["name"].replace(".mp4", "_small.mp4") and a["state"] == "uploaded"), None); O = Path(folder); O.mkdir(parents=True, exist_ok=True)
    (O / "film.json").write_text(json.dumps({"made": f"{made[1]}T{made[2]}:00Z" if made else f["created_at"], "title": box("Title"), "text": box("Text"), "film": f["browser_download_url"], "picture": pic, "subtitles": sub, "size": f["size"]} | ({"small": s["browser_download_url"], "small_size": s["size"]} if s else {}), ensure_ascii=False, indent=1)); print(f["name"], f["size"])


if __name__ == "__main__":
    if sys.argv[1] == "card": card(*sys.argv[2:4])
    elif sys.argv[1] == "due": due()
    elif sys.argv[1] == "late": late()
    elif sys.argv[1] == "make": make(sys.argv[2])
    elif sys.argv[1] == "stills": stills(sys.argv[2], [float(q) for q in sys.argv[3].split(",")] if len(sys.argv) > 3 else (2, 40, 90))
