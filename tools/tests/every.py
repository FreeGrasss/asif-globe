"""Tells every sentence of every story, once, and says where something goes wrong. In the night of 30 December 2026 one sentence missed the word that says which series of a map it wants, and the story stopped there: the other tests had not told it.
python3 tools/tests/every.py [phone] [story story ...]: uses serve() of lines.py. "errors" has to be []."""
import os, sys
from playwright.sync_api import sync_playwright as P
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "lines.py")).read(); exec(src[:src.index("HOOK = ")].replace("other = open(sys.argv[1]).read() if len(sys.argv) > 1 else None", "other = None"))
A = sys.argv[1:]; phone = "phone" in A; K = [a for a in A if a != "phone"]
with P() as p:
    b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"], **({} if os.environ.get("GITHUB_ACTIONS") else {"executable_path": "/usr/bin/google-chrome"}))
    g = b.new_context(**({"viewport": {"width": 390, "height": 844}, "has_touch": True, "is_mobile": True} if phone else {"viewport": {"width": 1000, "height": 720}})).new_page(); err = []; at = ["the page"]
    g.on("pageerror", lambda e: err.append(f"{at[0]}: {str(e)[:160]}")); g.on("console", lambda m: m.type == "error" and "Failed to load" not in m.text and err.append(f"{at[0]}: {m.text[:160]}"))
    g.add_init_script("localStorage.setItem('asif-units','us');localStorage.setItem('asif-full-hint','x');window.asifPace=3"); g.route("**/*", serve); g.goto("https://asif-charts.github.io/earth.html"); g.wait_for_timeout(1500); g.evaluate("document.querySelector('#moving').scrollIntoView({block:'center'})"); g.wait_for_function("window.asifMap && window.asifStory", timeout=90000); g.wait_for_timeout(7000)
    n = 0
    for q in K or g.evaluate("asifStory.list().map(s => s.key)") + ["tour"]:
        at[0] = q; g.evaluate(f"asifStory.open('{q}')"); g.wait_for_timeout(1500); m = g.evaluate("asifStory.lines().length"); n += m
        if not m: err.append(q + ": no lines")
        for k in range(m):
            at[0] = f"{q}, sentence {k + 1}"
            try: g.evaluate(f"asifStory.tell({k});asifStory.go(true);1"); g.wait_for_timeout(260)
            except Exception as e: err.append(f"{at[0]}: {str(e)[:160]}")
        print(q, m, flush=True)
    print(n, "sentences, errors", err); b.close()
