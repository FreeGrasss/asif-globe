"""Does the picture of a story work as a film? One click stops it, one click lets it go on, a double click makes it large and it plays on, dragging stops it, and after that one click goes on and flies back (Freegrass, 30 December 2026).
python3 tools/tests/clicks.py: uses serve() of lines.py; every line has to say "ok"."""
import os, re
from playwright.sync_api import sync_playwright as P
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "lines.py")).read(); exec(src[:src.index("HOOK = ")].replace("other = open(sys.argv[1]).read() if len(sys.argv) > 1 else None", "other = None"))
with P() as p:
    b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"], **({} if os.environ.get("GITHUB_ACTIONS") else {"executable_path": "/usr/bin/google-chrome"}))
    g = b.new_page(viewport={"width": 1000, "height": 720}); err = []; g.on("pageerror", lambda e: err.append(str(e)[:300])); g.add_init_script("localStorage.setItem('asif-units','metric');localStorage.setItem('asif-full-hint','x');window.asifPace=2"); g.route("**/*", serve)
    g.goto("https://asif-charts.github.io/earth.html"); g.wait_for_function("window.asifMap && window.asifStory", timeout=90000); g.wait_for_timeout(8000); g.evaluate("document.querySelector('.gl-stage').scrollIntoView({block:'center'})"); g.evaluate("asifStory.open('barents')"); g.wait_for_timeout(2500)
    at = lambda x, y: (lambda q: (q["x"] + q["width"] * x, q["y"] + q["height"] * y))(g.locator(".gl-stage").bounding_box())
    def say(what, plays, full): g.wait_for_timeout(700); r = g.evaluate("[asifStory.at()[2], !!document.fullscreenElement]"); print("ok " if r == [plays, full] else "WRONG", what, r, flush=True)
    say("open", True, False); g.mouse.dblclick(*at(.3, .3), delay=30); say("double click", True, True); g.mouse.click(*at(.3, .3)); say("click", False, True); g.mouse.click(*at(.3, .3)); say("click", True, True)
    g.mouse.move(*at(.3, .3)); g.mouse.down(); [(g.mouse.move(*at(.3 + k / 50, .3)), g.wait_for_timeout(30)) for k in range(10)]; g.mouse.up(); say("drag", False, True); g.mouse.click(*at(.6, .3)); say("click", True, True)
    g.mouse.click(*at(.5, .88)); say("click on the text", False, True); g.mouse.click(*at(.5, .88)); say("click on the text", True, True); g.mouse.dblclick(*at(.5, .88), delay=30); say("double click on the text", True, False); g.wait_for_timeout(1500); say("a moment later", True, False); print("errors", err); b.close()
