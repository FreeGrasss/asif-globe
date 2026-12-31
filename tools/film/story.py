"""The stories of the globe (test/story.js) as films to download (Freegrass, 27 December 2026: "when a story ends, people should see a button; download this story").
The page is not filmed while it plays: its clock is moved one picture at a time, so the film is smooth however slow the machine is (the same way as tools/film/elnino.py in asif-charts.github.io).
  python story.py part <story> <chapter> <out.mp4> [most]     one chapter, from the live website
  python story.py join <story> <folder> <out.mp4>             title, chapters and the end
Workflow "Films of the stories". The words that only make sense on the website have a version for the film ("film" beside "x" in story.js).
The stops ("Your turn", yours: 1) are left out (window.asifFilm): Freegrass, 30 December 2026: "we still need a good standard story without interactivity"."""
import glob, os, subprocess, sys, datetime
from playwright.sync_api import sync_playwright
W, H, S, FPS = 1280, 720, 1.5, 30      # 1920 x 1080, with letters that can be read at the back of a classroom
PAGE = os.environ.get("PAGE", "https://asif-charts.github.io/earth.html")
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--force-color-profile=srgb"]
CLOCK = """localStorage.setItem('asif-units', 'metric'); localStorage.setItem('asif-full-hint', '[".gl-stage",".hy-stage",".rd-stage"]'); window.asifFilm = 1; window.filmClock = () => { let now = performance.now(), wait = []; const own = new WeakMap(); window.requestAnimationFrame = f => wait.push(f);
  window.filmStep = ms => { now += ms; const q = wait; wait = []; q.forEach(f => f(now)); for (const a of document.getAnimations()) { a.pause(); const t = (own.has(a) ? own.get(a) : 0) + ms; own.set(a, t); a.currentTime = Math.min(t, a.effect.getComputedTiming().endTime); } }; };"""
LOOK = """#moving{transform:none!important} .gl-ahead{display:none!important} .st-x{font-size:1.32rem!important} .gl-stage{position:fixed!important;inset:0!important;width:100vw!important;height:100vh!important;max-height:none!important;border-radius:0!important;z-index:9999!important} .gl-stage,.gl-stage *{font-family:Inter,system-ui,sans-serif!important}
 .st-bar,.st-top button,.st-next,.gl-compass,.gl-say,.full-hint,.to-top,.back-top,#top,.us-ask,.gl-split i,.st-spot{display:none!important} .st-box{bottom:1.4rem!important} .st-src{padding-bottom:.35rem}"""
TITLES = {"tour": ("Our tiny blue dot", "A tour of the globe: what you can do with it", "The ice: University of Bremen, NSIDC, US Navy HYCOM. The radar: contains modified Copernicus Sentinel data. The icebergs: Danish Meteorological Institute, generated using E.U. Copernicus Marine Service Information. The weather and the sea: NOAA. The warming: NASA GISTEMP. Larsen B: NASA MODIS."),
          "route": ("The road over the top", "The Northern Sea Route, and the summer of 2026", "The ships: Centre for High North Logistics, Norway, December 2026; Suez Canal Authority; Government of Russia. The ice: University of Bremen, AMSR2; NSIDC Sea Ice Index. The road and the days are our own count. The companies: Lloyd’s List, 2026. The fuel: International Maritime Organization. Smith and Stephenson, 2013."),
          "whirl": ("The whirlpool that never goes away", "West of the Lofoten islands of Norway", "The height of the sea: satellites, Copernicus Marine. Inside: their ocean model. Bosse, Fer, Lilly and Søiland, 2019. Damerell, Bosse and Fer, 2025. Raj and others, 2016. Gjevik, Moe and Ommundsen, 1997. Generated using E.U. Copernicus Marine Service Information."),
          "tides": ("The sea in two thousand years", "What the IPCC says about the long run, on the map", "The rise: IPCC, Sixth Assessment Report, part 1, summary, 2021. The height of the land: NOAA ETOPO 2022, without dikes. The people: Climate Central, 2021, doi 10.1088/1748-9326/ac2e6b."),
          "robots": ("The robots that dive", "Thousands of robots measure the sea. This is what they found under El Niño", "The robots: Argo, collected and made freely available by the International Argo Program and the national programs that contribute to it, doi 10.17882/42182; the averages are our own. After a story of Scripps Institution of Oceanography, December 2026. The sea from above: NOAA OISST."),
          "kelp": ("The forest under the sea", "The kelp of San Diego, seen from space since 1986", "The pictures: Landsat, USGS and NASA; the yellow is our own count. The sea: NOAA OISST. The forest now: Scripps Institution of Oceanography and CalMatters, December 2026. Chile: Sernapesca, December 2026."),
          "summer": ("The summer of 2012", "The least ice ever measured, and the great storm of August", "The ice: NSIDC Sea Ice Index. The pictures of the storm: NASA, MODIS on Terra. Its wind and pressure: Copernicus Climate Change Service, ERA5. Simmonds and Rudeva, 2012; Zhang and others, 2013."),
          "sun": ("It’s the sun, isn’t it?", "A good question, answered with two lines", "The sun: NOAA Climate Data Record. The Earth: NASA GISTEMP. The air high up: Santer and others, 2023. The Arctic: Rantanen and others, 2022. The balance: Forster and others, 2026. After the answers of Skeptical Science."),
          "ozone": ("The hole that is closing", "What happened when the whole world agreed", "The maps and the area: NASA Ozone Watch. 2026: NOAA and NASA. WMO and UNEP, Scientific Assessment of Ozone Depletion, 2026. Farman, Gardiner and Shanklin, 1985."),
          "out": ("The way out", "How much ice leaves the Arctic through Fram Strait", "Our own count at 79 degrees north, October to April, give or take 12%: ice maps of AWI and the University of Bremen (AMSR2), and radar of Copernicus Marine. Beside it: Smedsrud and others, 2017. The age of the ice: NSIDC. Generated using E.U. Copernicus Marine Service Information."),
          "acid": ("The sea is turning sour", "How acid the sea is, every year since 1985", "The pH: Copernicus Marine (Chau, Gehlen and others), from measurements of ships. The percentage is our own sum. Global Carbon Budget 2025. Jiang and others, 2023. Qi and others, 2022. Bednaršek and others, 2012. Barton and others, 2012 and 2015. Findlay and others, 2025. The ice: NSIDC. Generated using E.U. Copernicus Marine Service Information."),
          "coral": ("When the sea gets too warm", "The corals, since 1986", "The heat: NOAA Coral Reef Watch, with our own count per region. The reefs: Global Coral Reef Monitoring Network, 2026. The forecast: Climate Risk Lab, December 2026. The sea floor: NOAA ETOPO 2022."),
          "rise": ("The sea isn’t flat", "Why it rises faster in one place than in another", "The sea: NOAA Laboratory for Satellite Altimetry and CoastWatch; NASA Sea Level Change Team. Greenland: NASA JPL. The speed: Hamlington and others, 2024. IPCC, 2021."),
          "arctic": ("The story of the Arctic", "What happened to the ice since 1979, and why", "The ice: NSIDC and the University of Bremen. The age of the ice: NSIDC. The warming: NASA GISTEMP."),
          "panama": ("The cold water that didn’t come", "Panama, 2025", "The sea: NOAA Coral Reef Watch. The wind: NOAA GFS. The wind and the fish of 2025: O’Dea, Sellers and others, PNAS, 2025 and 2026."),
          "methane": ("The gas you can’t see", "Methane, and why Antarctica knows its story best", "The map: NASA GEOS-CF. The ice core: EPICA Dome C, Loulergue and others, 2008. The air of now: NOAA."),
          "antarctic": ("The ice that turned", "The sea ice around Antarctica since 1979", "The ice: NSIDC Sea Ice Index and the University of Bremen. The water: Spira and others, 2026. The penguins: Fretwell and others, 2023. The coast: Massom and others, 2018."),
          "cold": ("The place that stayed cold", "South of Greenland, since 1880", "The warming: NASA GISTEMP. The currents: NOAA RTOFS. The stream: RAPID; Rahmstorf and Caesar, 2026; Drijfhout and Sanchez-Franks, 2026. IPCC, 2021."),
          "fram": ("The ship that let itself freeze in", "The Fram, 1893, and the Polarstern, 2019", "The roads: NSIDC, Arctic Ocean Drift Tracks; Nicolaus and others, 2021. The speed: Sinnhuber, 2026, a preprint. The young ice: Krumpen and others, 2019."),
          "without": ("The world without us", "How we know that it is people", "The maps: CMIP6, twelve climate models. Measured: Forster and others, 2026. The sun: NASA. The air high up: Santer and others, 2023. The volcanoes: US Geological Survey. IPCC, 2021."),
          "dial": ("The dial", "The report of the IPCC, told by one number", "The maps: Atlas of the IPCC, 2021. The report: IPCC, 2021. The Earth now: Forster and others, 2026. The policies: United Nations, Emissions Gap Report, 2025 and 2026. The past: NASA GISTEMP."),
          "power": ("Power from the sky", "Electricity from the sun and the wind, since 2000", "The countries: Ember, by way of Our World in Data. The prices: IRENA, 2026. The solutions: IPCC, 2022. The policies: United Nations, Emissions Gap Report, 2025 and 2026."),
          "bed": ("The land under the sea", "A dive to the tallest mountain, the deepest trench and the floor of the Arctic", "The floor: NOAA ETOPO 2022 and GEBCO 2020, heights drawn larger. The ice age: Farmer and others, 2023; Hijma and others, 2025. The ridges: NOAA Ocean Exploration. Mauna Kea: USGS. The Challenger Deep: Greenaway and others, 2021. The Fram Strait: Smedsrud and others, 2017. How much is measured: Seabed 2030. IPCC, 2021."),
          "aral": ("The corner that stayed", "The Aral Sea, every summer since 2000", "The pictures: NASA, MODIS. The story: NASA Earth Observatory. The fish and the water: Government of Kazakhstan, 2026."),
          "larsen": ("Thirty-five days", "The ice shelf that broke in 2002", "The pictures: NASA, MODIS. The break-up: NSIDC and NASA Earth Observatory. The glaciers: Rignot and others, 2004; Ochwat and others, 2025."),
          "greenland": ("The island that gets lighter", "Greenland, weighed by satellites since 2002", "The ice: NASA JPL, GRACE and GRACE-FO. 2017 to 2019: Sasgen and others, 2020. The seas: IPCC, 2021."),
          "bering": ("The door to the Pacific", "The Bering Strait, 85 kilometres that count", "The ice: NSIDC Sea Ice Index. The water: Woodgate and others. The peat: Jones and others, 2020. The crabs: Szuwalski and others, 2023."),
          "barents": ("The Atlantic comes in", "The Barents Sea, and what Atlantification is", "The ice: NSIDC Sea Ice Index. Årthun, 2012. Carmack, Fossheim, 2015. Polyakov, 2017 and 2020. Muilwijk, 2023.")}
CARD = """<style>body{margin:0;width:1920px;height:1080px;display:flex;flex-direction:column;justify-content:center;align-items:center;background:radial-gradient(120%% 90%% at 50%% 20%%,#17415f,#0a1b2b 70%%);color:#eef5f9;font-family:Inter,system-ui,sans-serif;text-align:center}
 h1{font-size:112px;letter-spacing:-.03em;margin:0 0 26px;font-weight:700;max-width:1700px;line-height:1.08}p{font-size:42px;margin:0 0 14px;color:#bcd3e0;max-width:1500px;line-height:1.45}small{font-size:30px;color:#8fb0c4;line-height:1.6;margin-top:54px;max-width:1500px}</style>%s"""


# every style sheet has arrived. On 30 December 2026 one of twenty machines did not get style.css, and filmed a chapter of the sea routes as a bare page
DRESSED = "(() => { const L = [...document.querySelectorAll('link[rel=stylesheet]')]; return L.length > 1 && L.every(l => l.sheet) && getComputedStyle(document.querySelector('.gl-stage')).position !== 'static'; })()"


def part(story, n, out, most=0):
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=ARGS); g = b.new_context(viewport={"width": W, "height": H}, device_scale_factor=S).new_page(); bad = []; g.on("pageerror", lambda e: bad.append(str(e))); g.add_init_script(CLOCK)
        g.route("**/*goatcounter*/**", lambda r: r.abort()); g.route("**gc.zgo.at/**", lambda r: r.abort())      # this is not a visitor
        here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "test")                # the words and the code of this repository, also when the website does not have them yet
        for n9 in ("story.js", "globe.js", "names.js", "globe.css", "deep.js", "fine.js", "mix.js"): g.route(f"**/asif-globe/test/{n9}*", (lambda f9: lambda r: r.fulfill(path=f9, headers={"Access-Control-Allow-Origin": "*"}))(os.path.join(here, n9)))
        if os.environ.get("SERVE"): exec(open(os.environ["SERVE"]).read(), {"g": g})
        
        for go in range(4):                                                                            # twenty machines ask at the same moment, so one of them sometimes has to wait
            try: g.goto(PAGE, wait_until="domcontentloaded", timeout=90000); g.wait_for_function("!!window.asifStory", timeout=120000); g.wait_for_function(DRESSED, timeout=30000); break
            except Exception as e:
                print("again", repr(e)[:90], flush=True); g.wait_for_timeout(8000 + 5000 * go + 1500 * n)
        else: raise SystemExit("the page does not open")
        g.add_style_tag(content=LOOK); g.evaluate("() => { const f = asifMap.set; asifMap.set9 = f; asifMap.set = o => f({ ...o, city: 0 }); }")      # no names of towns while it warms up: Chrome kept them on the picture (Kathmandu in Colombia, 28 December 2026)
        g.evaluate("k => { asifStory.open(k); }", story); g.wait_for_function("asifStory.lines().length > 0", timeout=60000)
        g.wait_for_timeout(25000 if not os.environ.get("SERVE") else 6000)                               # all the years are fetched
        L = [q["n"] for q in g.evaluate("asifStory.lines().map(s => ({ n: s.n }))")]; first = L.index(n); assert n <= max(L); g.evaluate(f"asifStory.tell({max(0, first - 1)}); asifStory.go(false)"); g.wait_for_timeout(4000); g.evaluate("filmClock()"); g.wait_for_timeout(1200)      # first quiet with the real clock, so that nothing of an earlier view is left
        g.evaluate("() => { asifMap.after = (c, t) => { const x = t.getContext('2d'); x.fillStyle = 'rgba(5,15,26,.02)'; x.fillRect(0, 0, 2, 2); }; }")      # a layer that is only wiped is not shown anew by Chrome: the names of an earlier view stayed on the map
        g.evaluate(f"asifStory.tell({max(0, first - 1)}); asifStory.go(false)")
        for _ in range(90): g.evaluate("filmStep(60)"); g.wait_for_timeout(30)                         # the camera comes from the chapter before
        g.evaluate(f"asifMap.set = asifMap.set9; asifStory.tell({first}); asifStory.go(true)"); g.wait_for_timeout(2500)
        f = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-r", str(FPS), out], stdin=subprocess.PIPE); k = 0
        while True:
            g.evaluate(f"filmStep({1000 / FPS})"); at = g.evaluate("asifStory.at()")
            if at[0] != n or not at[2] or (most and k >= most): break
            if g.evaluate("asifMap.landed ? asifMap.landed() : false"): g.evaluate("filmStep(0)")      # the sharp Earth of this place came in just now: once more
            f.stdin.write(g.screenshot(type="jpeg", quality=94)); k += 1
            if k % 150 == 0: print(k, at, flush=True)
        if n == max(L):                                                                                # the last sentence stays a moment
            q = g.screenshot(type="jpeg", quality=94); [f.stdin.write(q) for _ in range(30)]
        f.stdin.close(); f.wait(); print(f"{story} {n}: {k} pictures, {k / FPS:.0f} s, errors {bad}"); assert not bad and k > 20; b.close()


def join(story, folder, out):
    t, sub, src = TITLES[story]; day = f"{datetime.date.today():%B %Y}"
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=ARGS); g = b.new_page(viewport={"width": 1920, "height": 1080})
        for name, text, s in (("00title", f"<h1>{t}</h1><p>{sub}</p><p style='margin-top:46px;color:#fff'>A film by FreeGrass</p><small style='margin-top:20px'>asif-charts.github.io · {day}</small>", 4.5), ("99end", f"<h1>Thank you for watching</h1><p>More stories, and the newest maps:<br>asif-charts.github.io/stories.html</p><small>{src}<br>Teachers can show this film as often as they like.<br>Made with the help of AI, for the Arctic Sea Ice Forum.</small>", 8)):
            g.set_content(CARD % text); g.wait_for_timeout(500); g.screenshot(path=f"{folder}/{name}.png"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{folder}/{name}.png", "-vf", f"loop=-1:1,trim=duration={s}", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-r", str(FPS), f"{folder}/{name}.mp4"], check=True)
        b.close()
    parts = sorted(glob.glob(f"{folder}/*.mp4")); length = [float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", x], capture_output=True, text=True).stdout) for x in parts]; print(parts, length)
    steps, at, was = [], 0, "[0:v]"
    for i in range(1, len(parts)): at += length[i - 1] - .5; steps.append(f"{was}[{i}:v]xfade=transition=fade:duration=0.5:offset={at:.3f}[v{i}]"); was = f"[v{i}]"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *sum((["-i", x] for x in parts), []), "-filter_complex", ";".join(steps), "-map", was, "-c:v", "libx264", "-preset", "slow", "-crf", "23", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-metadata", f"title={t}", "-metadata", "comment=asif-charts.github.io", out], check=True)


if __name__ == "__main__":
    if sys.argv[1] == "part": part(sys.argv[2], int(sys.argv[3]), sys.argv[4], int(sys.argv[5]) if len(sys.argv) > 5 else 0)
    else: join(*sys.argv[2:5])
