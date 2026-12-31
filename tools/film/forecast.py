"""The Arctic forecast of the day as a film for YouTube (Freegrass, 30 December 2026: "turn the arctic weather forecast into a daily story ... can also go on yt every day"). It took the place of the weather film of daily.py, which stays the maker of the clock, the words and the page.
Since 31 December 2026 a weather forecast like the one on television: first the past day as it was measured, then three days in spans, the ice last (Freegrass).
It is the story "forecastlong" of the globe (arctic.py, test/story.js), filmed one picture at a time, in pieces of a few sentences on several machines.
  python forecast.py plan <arctic.json> <n>             the pieces, as a list for the workflow: ["0-2", "3-5", ...]
  python forecast.py part <arctic.json> <a-b> <out.mp4> [most]
  python forecast.py join <arctic.json> <folder>        the film, the picture for YouTube, title and text in notes.md (the same shape as daily.py, so the page daily/ needs nothing new)
Workflow "The forecast film of the day"."""
import datetime as dt, glob, html, json, os, re, subprocess, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); import story; from story import ARGS, CLOCK, DRESSED, FPS
W, H, S = 1280, 720, 2      # 2560 x 1440: YouTube gives such a film more room, so the thin lines of the wind stay sharp
LOOK = story.LOOK + ".gl-top{font-size:.92em} .st-bar{display:none!important} .st-box.brief{width:860px} .brief .st-x{font-size:2.05rem} .brief .st-c{font-size:1.05rem} .brief .st-src{font-size:.8rem} .brief9 .gl-when{font-size:1.25rem}"      # large, because many people watch on a phone
load = lambda f: json.loads(Path(f).read_text())


# how long a sentence stays in the film: long enough to read the subtitles at an easy pace. When a voice comes, the length has to come from the voice
seconds = lambda q: round(max(q["long"], len(q.get("read") or q["x"]) / 15.5 + 1.5), 1)


def halves(x):
    """a long sentence in two pieces for the subtitles, at the comma or the space nearest to the middle"""
    if len(x) < 88: return [x]
    k = min((m.end() for m in re.finditer(r"[,:]? ", x)), key=lambda e: abs(e - len(x) / 2) - (14 if x[e - 2] in ",:" else 0)); return halves(x[:k].strip()) + halves(x[k:])


def plan(f, n):
    k = len(load(f)["lines"]); n = min(int(n), k); cut = [round(k * i / n) for i in range(n + 1)]; print(json.dumps([f"{a}-{b - 1}" for a, b in zip(cut, cut[1:]) if b > a]))


def part(f, span, out, most=0):
    a, b_ = (int(q) for q in span.split("-")); j = load(f); when = dt.datetime.strptime(j["made"][:10], "%Y-%m-%d")
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=ARGS); g = b.new_context(viewport={"width": W, "height": H}, device_scale_factor=S).new_page(); bad = []; g.on("pageerror", lambda e: bad.append(str(e)[:300])); g.add_init_script(CLOCK + "localStorage.setItem('asif-story-points','off');localStorage.setItem('asif-story-cards','off');window.asifPace=0;")
        for q in ("**/*goatcounter*/**", "**gc.zgo.at/**"): g.route(q, lambda r: r.abort())      # this is not a visitor
        h = {"Access-Control-Allow-Origin": "*"}
        for n9 in ("story.js", "globe.js", "names.js", "deep.js", "fine.js", "globe.css"): g.route(f"**/asif-globe/test/{n9}*", (lambda f9: lambda r: r.fulfill(path=f9, headers=h))(str(HERE.parent.parent / "test" / n9)))
        g.route("**/asif-globe/arctic.json*", lambda r: r.fulfill(path=f, headers=h, content_type="application/json"))      # every machine tells the same story
        if os.environ.get("SERVE"): exec(open(os.environ["SERVE"]).read(), {"g": g})
        for go in range(4):
            try: g.goto(os.environ.get("PAGE", story.PAGE), wait_until="domcontentloaded", timeout=90000); g.wait_for_function("!!window.asifStory", timeout=120000); g.wait_for_function(DRESSED, timeout=30000); g.wait_for_selector("[data-forecast] button", state="attached", timeout=60000); break
            except Exception as e: print("again", repr(e)[:120], flush=True); g.wait_for_timeout(8000 + 5000 * go + 700 * a)
        else: raise SystemExit("the page does not open")
        g.add_style_tag(content=LOOK); g.evaluate("asifStory.open('forecastlong')"); g.wait_for_function("asifStory.lines().length > 0", timeout=60000); k9 = g.evaluate("asifStory.lines().length"); assert k9 == len(j["lines"]), (k9, len(j["lines"]))
        g.evaluate(f"asifStory.lines().forEach((s, i) => {{ s.long = {json.dumps([seconds(q) for q in j['lines']])}[i]; }})"); g.evaluate(f"document.querySelector('.st-name').textContent = 'Arctic weather forecast, {when.day} {when:%B %Y}'"); g.wait_for_timeout(6000)
        # the hours of every sentence are fetched before they are filmed, so nothing arrives halfway
        for i in range(max(0, a - 1), b_ + 1):
            g.evaluate(f"asifStory.tell({i}); asifStory.go(false)"); h0, h1 = g.evaluate(f"asifStory.lines()[{i}].h"); g.wait_for_timeout(1500)
            for u in range(0, 21): g.evaluate(f"asifMap.at({h0 + (h1 - h0) * u / 20})"); g.wait_for_timeout(160)
        g.evaluate(f"asifStory.tell({max(0, a - 1)}); asifStory.go(false)"); g.wait_for_timeout(4000); g.evaluate("filmClock()"); g.wait_for_timeout(1000)
        for _ in range(90): g.evaluate("filmStep(60)"); g.wait_for_timeout(20)
        g.evaluate(f"asifStory.tell({a}); asifStory.go(true)"); g.wait_for_timeout(1500)
        x = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS), out], stdin=subprocess.PIPE); k = 0
        while True:
            g.evaluate(f"filmStep({1000 / FPS})"); at = g.evaluate("asifStory.at()")
            if at[1] < a or at[1] > b_ or not at[2] or (most and k >= most): break
            if g.evaluate("asifMap.landed ? asifMap.landed() : false"): g.evaluate("filmStep(0)")      # the sharp Earth of this place came in just now: once more
            x.stdin.write(g.screenshot(type="jpeg", quality=95)); k += 1
            if k % 60 == 0: print(k, at, flush=True)
        x.stdin.close(); x.wait(); print(f"{span}: {k} pictures, {k / FPS:.0f} s, errors {bad}"); assert not bad and k > 20; b.close()


U = {"T": lambda v: f"{v} °C".replace("-", "−"), "T1": lambda v: f"{v} °C".replace("-", "−"), "dT": lambda v: f"{v} °C", "dT0": lambda v: f"{v} °C", "a": lambda v: f"{int(v)},000 km²" if int(v) < 1000 else f"{int(v) * 1000:,} km²", "km": lambda v: f"{v} km", "v": lambda v: f"{v} km/h", "mm": lambda v: f"{v} mm", "cm": lambda v: f"{v} cm", "hm": lambda v: f"{int(v) * 1000:,} metres", "t": lambda v: f"{v}°".replace("-", "−"), "w": str, "c": str, "l": str}
UNIT = lambda a, b: (lambda u: a[:-len(u)] if u and a.endswith(u) else a)(re.sub(r"^[−\d.,]+", "", b))      # the unit once: between −12 and −6 °C
spans = lambda s: re.sub(r"\{(\w+):(-?[\d.]+)\} (and|to) \{\1:(-?[\d.]+)\}", lambda m: f"{UNIT(U[m[1]](m[2]), U[m[1]](m[4]))} {m[3]} {U[m[1]](m[4])}", s)
plain = lambda s: re.sub(r"\{(\w+):(-?[\d.]+)\}", lambda m: U[m[1]](m[2]), spans(s)).replace("\u00a0", " ")
CARD = """<style>body{margin:0;width:1280px;height:720px;overflow:hidden;font-family:Inter,system-ui,sans-serif;color:#eef5f9;background:radial-gradient(120%% 90%% at 50%% 20%%,#17415f,#0a1b2b 70%%)}main{height:720px;display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center}h1{font-size:64px;letter-spacing:-.03em;margin:0 0 16px}p{font-size:27px;margin:0 0 8px;color:#bcd3e0;line-height:1.45}small{font-size:18px;color:#8fb0c4;line-height:1.6;margin-top:34px;max-width:980px}</style><main>%s</main>"""
COVER = """<style>body{margin:0;width:1280px;height:720px;overflow:hidden;font-family:Inter,system-ui,sans-serif}img{position:absolute;left:0;top:0;width:1280px}i{position:absolute;inset:0;background:linear-gradient(rgba(4,14,24,.0) 40%%,rgba(4,14,24,.92) 88%%)}b{position:absolute;left:48px;white-space:nowrap;text-shadow:0 3px 14px rgba(4,14,24,.9);font-weight:800}</style><img src="data:image/jpeg;base64,%s"><i></i><b style="top:478px;font-size:60px;color:#ffb37e">ARCTIC WEATHER FORECAST</b><b style="top:546px;font-size:112px;letter-spacing:-.02em;color:#fff">%s</b>"""


def join(f, folder):
    import base64
    j = load(f); F = Path(folder); T = lambda s: dt.datetime.strptime(s[:13], "%Y-%m-%dT%H"); A, Z = T(j["made"]), T(j["to"]); d = lambda t: f"{t:%b} {t.day}"; title = f"Arctic Weather Forecast ({d(A)} - {d(Z)}, {Z.year})"; run = dt.datetime.strptime(j["run"][:13], "%Y-%m-%dT%H"); ice = dt.datetime.strptime((j["ice"] or j["run"])[:13], "%Y-%m-%dT%H"); made = dt.datetime.now(dt.timezone.utc)
    P = sorted(F.glob("part_*.mp4"), key=lambda q: int(re.findall(r"part_(\d+)", q.name)[0])); long = lambda q: float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(q)], capture_output=True, text=True).stdout)
    # the picture for YouTube: the storm of the day, or the ice
    best = next((i for i, q in enumerate(j["lines"]) if q["c"] == "The next three days"), 0); piece = next(q for q in P if (lambda a, b: a <= best <= b)(*map(int, re.findall(r"part_(\d+)-(\d+)", q.name)[0]))); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-sseof", "-3", "-i", str(piece), "-frames:v", "1", "-vf", "crop=iw:ih*0.62:0:0,scale=1280:-2,pad=1280:720:0:0", str(F / "back.jpg")], check=True)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=ARGS); g = b.new_context(viewport={"width": 1280, "height": 720}, device_scale_factor=2).new_page()
        g.set_content(CARD % "<h1>Look around yourself</h1><p>Turn the globe, zoom in, and watch the weather and the ice move:<br><b style='color:#fff'>asif-charts.github.io</b></p><p style='margin-top:18px'>New every day. Talk about it on the Arctic Sea Ice Forum.</p><small>Measured: airports and weather stations (METAR, US National Weather Service). Forecast: NOAA GFS, ECMWF, Environment Canada, UK Met Office. Ice: Alfred Wegener Institute (AWI), AMSR2, and JAXA; the forecast of the ice is our own.<br>Map and film: ASIF Charts by FreeGrass, made with the help of AI.</small>"); g.wait_for_timeout(400); g.screenshot(path=str(F / "end.png"))
        g.set_viewport_size({"width": 1280, "height": 720}); g.set_content(COVER % (base64.b64encode((F / "back.jpg").read_bytes()).decode(), html.escape(f"{A.day} {A:%b} – {Z.day} {Z:%b}"))); g.wait_for_timeout(500); g.screenshot(path=str(F / "cover.png")); b.close()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(F / "end.png"), "-vf", "loop=-1:1,trim=duration=7", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS), str(F / "end.mp4")], check=True)
    L = [*P, F / "end.mp4"]; D = [long(q) for q in L]; print([q.name for q in L], D); steps, at, was = [], 0, "[0:v]"
    for i in range(1, len(L)): at += D[i - 1] - .4; steps.append(f"{was}[{i}:v]xfade=transition=fade:duration=0.4:offset={at:.3f}[v{i}]"); was = f"[v{i}]"
    out = F / "out"; out.mkdir(exist_ok=True); name = re.sub(r"[(),]", "", title).replace(" ", "_"); film = out / f"{name}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *sum((["-i", str(q)] for q in L), []), "-filter_complex", ";".join(steps), "-map", was, "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-maxrate", "18M", "-bufsize", "36M", "-g", "60", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-metadata", f"title={title}", "-metadata", "comment=asif-charts.github.io", str(film)], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(F / "cover.png"), "-vf", "scale=1280:720", "-q:v", "3", str(out / f"{name}.jpg")], check=True)
    # the subtitles: the whole sentences, for YouTube (its transcript is made of them, as long as the film has no voice) and for who can't read and look at the same time
    stamp = lambda t: f"{int(t // 3600):02d}:{int(t // 60 % 60):02d}:{int(t % 60):02d},{int(t * 1000 % 1000):03d}"; rows, at = [], 0.
    for q, d9 in zip(P, D):
        a, b9 = map(int, re.findall(r"part_(\d+)-(\d+)", q.name)[0]); L9 = j["lines"][a:b9 + 1]; k9 = d9 / sum(seconds(z) for z in L9); t = at
        for z in L9:
            bits = [y for x in re.split(r"(?<=[.?:]) (?=[A-Z])", plain(z.get("read") or z["x"]).replace("St. Paul", "St.\u00a0Paul")) for y in halves(x)]
            u, all9 = t + .3, sum(len(x) for x in bits); room = seconds(z) * k9 - .7
            for x in bits: rows.append((u, u + room * len(x) / all9, x)); u += room * len(x) / all9
            t += seconds(z) * k9
        at += d9 - .4
    (out / f"{name}.srt").write_text("\n".join(f"{i + 1}\n{stamp(a)} --> {stamp(b - .05)}\n{x}\n" for i, (a, b, x) in enumerate(rows)))
    # the text: what the film tells
    say, was = [], None
    for q in j["lines"]:
        if q["c"] != was: say.append("\n" + q["c"].upper()); was = q["c"]
        say.append(plain(q.get("read") or q["x"]))
    text = f"""The weather of the Arctic: what it did in the past day, and what we expect in the next three days.
{chr(10).join(say)}

HOW IT IS MADE
The past day is measured: {j["stations"]} airports and weather stations around the Arctic. For the coming days we lay {len(j["models"])} weather models side by side ({", ".join(j["models"])}). "Between this and that" is the lowest and the highest of them. The ice is measured by satellite (AMSR2, Alfred Wegener Institute), and the last map of it is of {ice.day} {ice:%B}. Turquoise is the new ice that we expect, orange the ice that will go: that forecast is our own. The sentences are made from the numbers of the day. This is no official forecast: don't use it for travel or safety.

Fly over this map yourself:
https://asif-charts.github.io/earth.html

Talk about it on the Arctic Sea Ice Forum:
https://forum.arctic-sea-ice.net/

Data & attribution
Measured: METAR reports, US National Weather Service · Normal temperatures: NOAA, 1991-2020
Map of the weather: NOAA Global Forecast System (GFS), run of {run.day} {run:%B %Y}, {run:%H} UTC
Other models: ECMWF open data (CC BY 4.0), Environment and Climate Change Canada, UK Met Office (CC BY-SA 4.0)
Ice: Alfred Wegener Institute (AWI), AMSR2 · Motion and forecast of the ice: ASIF Charts
Extent: JAXA · Coastlines: Natural Earth
Map and film: ASIF Charts by FreeGrass, made with the help of AI

#Arctic #WeatherForecast #SeaIce"""
    (out / "notes.md").write_text(f"The forecast film of the day, ready to upload. A page with buttons: https://freegrasss.github.io/asif-globe/daily/\n\nMade {made:%Y-%m-%d %H:%M} UTC from the forecast of {run:%Y-%m-%d %H} UTC\n\n**Title**\n```\n{title}\n```\n**Text**\n```\n{text}\n```\n"); print(title, "\n", text, "\n", round(film.stat().st_size / 1e6, 1), "MB")


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "plan": plan(*sys.argv[2:4])
    elif c == "part": part(sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]) if len(sys.argv) > 5 else 0)
    else: join(*sys.argv[2:4])
