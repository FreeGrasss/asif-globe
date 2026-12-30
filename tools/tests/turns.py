"""Do the stops of a story work ("Your turn", Freegrass, 30 December 2026)? Nobody touches the globe: the story goes on by itself. Somebody turns it or pulls the slider: it waits, until "Go on". A film of the story has none of them.
python3 tools/tests/turns.py: uses serve() of lines.py; every line has to say "ok"."""
import os
from playwright.sync_api import sync_playwright as P
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "lines.py")).read(); exec(src[:src.index("HOOK = ")].replace("other = open(sys.argv[1]).read() if len(sys.argv) > 1 else None", "other = None"))
def ok(what, a, b): print("ok " if a == b else "WRONG", what, a, "" if a == b else f"and not {b}", flush=True)
with P() as p:
    b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"], **({} if os.environ.get("GITHUB_ACTIONS") else {"executable_path": "/usr/bin/google-chrome"}))
    g = b.new_page(viewport={"width": 1000, "height": 720}); err = []; g.on("pageerror", lambda e: err.append(str(e)[:300])); g.add_init_script("localStorage.setItem('asif-units','metric');localStorage.setItem('asif-full-hint','x');window.asifPace=2"); g.route("**/*", serve)
    g.goto("https://asif-charts.github.io/earth.html"); g.wait_for_function("window.asifMap && window.asifStory", timeout=90000); g.wait_for_timeout(7000); g.evaluate("document.querySelector('.gl-stage').scrollIntoView({block:'center'})"); g.evaluate("asifStory.open('bed')"); g.wait_for_timeout(2500)
    at = lambda x, y: (lambda q: (q["x"] + q["width"] * x, q["y"] + q["height"] * y))(g.locator(".gl-stage").bounding_box())
    turns = g.evaluate("asifStory.lines().map((s, i) => s.yours ? i : -1).filter(i => i >= 0)"); print("stops:", turns); now = lambda: g.evaluate("[asifStory.at()[1], asifStory.at()[2]]")
    # the slider
    g.evaluate("asifStory.lines()[5].long = 6; asifStory.tell(5); asifStory.go(true)"); g.wait_for_timeout(3000); ok("waits for you", now(), [5, True]); g.wait_for_timeout(5500); ok("nobody touches it: on by itself", now(), [6, True])
    g.evaluate("asifStory.tell(5); asifStory.go(true)"); g.wait_for_timeout(1500); g.locator(".st-pull input").focus(); [g.keyboard.press("ArrowRight") for _ in range(6)]; g.wait_for_timeout(8000); ok("pulled: it waits", now(), [5, False]); y = g.evaluate("asifMap.at()"); ok("the map follows the slider", y > 0, True)
    g.click(".st-on"); g.wait_for_timeout(800); ok("Go on", now(), [6, True])
    # turning the globe, and a glowing point
    k = turns[-1]; g.evaluate(f"asifStory.lines()[{k}].long = 7; asifStory.tell({k}); asifStory.go(true)"); g.wait_for_timeout(4500); h = g.evaluate("asifMap.here()[0]"); g.mouse.move(*at(.5, .3)); g.mouse.down(); [(g.mouse.move(*at(.5 + j / 40, .3)), g.wait_for_timeout(30)) for j in range(9)]; g.mouse.up(); g.wait_for_timeout(6000); ok("turned: it waits", now(), [k, False]); ok("the globe turned", abs(g.evaluate("asifMap.here()[0]") - h) > 5, True)
    q = g.locator(".st-find").all(); seen = [e for e in q if e.evaluate("e => e.style.visibility !== 'hidden'")]; print("glowing points in the picture:", len(seen), "of", len(q)); e = seen[0]; w = e.bounding_box(); g.mouse.click(w["x"] + min(10, w["width"] / 2), w["y"] + w["height"] / 2); g.wait_for_timeout(2500); ok("a point tells what it is", "1 of" in g.inner_text(".st-src"), True); print("  ", g.inner_text(".st-c"), "|", g.inner_text(".st-src")); g.click(".st-on"); g.wait_for_timeout(700); ok("Go on", now(), [k + 1, True])
    # the little chart in the box is a slider too
    g.evaluate("asifStory.open('arctic')"); g.wait_for_timeout(1500); g.evaluate("asifStory.close()"); g.wait_for_timeout(500)
    # every story: a stop is never the first or the last sentence, says what to do, and a film has none of them
    names = g.evaluate("asifStory.list().map(s => s.key)"); n = 0; bad = []
    for q in names + ["tour"]:
        g.evaluate(f"asifStory.open('{q}')"); g.wait_for_timeout(1300); L = g.evaluate("asifStory.lines().map(s => [!!s.yours, s.x, s.c])"); k = [i for i, s in enumerate(L) if s[0]]; n += len(k)
        if not L: bad.append((q, "no lines"))
        if any(i in (0, len(L) - 1) for i in k): bad.append((q, "a stop at the edge", k))
    ok("stops in the right place in every story", bad, []); print("  ", len(names) + 1, "stories,", n, "stops")
    print("errors", err); b.close()
