"""Do the moving lines on the globe stay whole when the map moves? Every row of the lines that goes to the graphics card is kept here too, and in every picture the longest piece of every line is measured. "jumps" has to be 0 everywhere.
python3 tools/tests/lines.py [another globe.js]: needs the files of the website beside it (see serve()); on GitHub it reads the live ones.
30 December 2026: lines that were born while the camera moved ran right across the picture (Freegrass, twice in one night). I had only looked at a globe that stood still."""
import os, sys, urllib.parse
from playwright.sync_api import sync_playwright as P

HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LOCAL = {"asif-globe": [HERE + "/", "/tmp/G/live/", "/tmp/G/asif-globe/", "/tmp/G/live/asif-globe/"], "asif-hycom": ["/tmp/G/asif-hycom/", "/tmp/G/live/asif-hycom/"], "asif-earth": ["/tmp/R/"]}
other = open(sys.argv[1]).read() if len(sys.argv) > 1 else None


def serve(r):
    u = r.request.url.split("?")[0].split("#")[0]
    h = {"Access-Control-Allow-Origin": "*"}
    if other and u.endswith("test/globe.js"):
        return r.fulfill(body=other, content_type="text/javascript", headers=h)
    if "freegrasss.github.io" in u:
        n, f = u.split("github.io/")[1].split("/", 1)
        c = [d + f for d in LOCAL.get(n, [])]
    elif "asif-charts.github.io" in u:
        c = ["/home/claude/asif-charts.github.io/" + urllib.parse.unquote(u.split("github.io/")[1])]
    else:
        return r.abort()
    for f in c:
        if os.path.isfile(f):
            return r.fulfill(path=f, headers=h)
    return r.continue_() if os.environ.get("GITHUB_ACTIONS") else r.fulfill(status=404, headers=h)


HOOK = """(() => { const G = WebGL2RenderingContext.prototype, sub = G.texSubImage2D, draw = G.drawArraysInstanced, rows = new Map(); let F = 0, R = 0, now = -1; window.JUMPS = [];
  G.texSubImage2D = function (...a) { if (a.length === 9 && a[7] === this.FLOAT && a[8] instanceof Float32Array && a[4] > 64) { F = a[4]; R = a[5]; now = a[3] / R; rows.set(now, a[8].slice()); } return sub.apply(this, a); };
  G.drawArraysInstanced = function (m, f, c, n) { if (now >= 0 && n > 5000 && rows.size > 4) { const z = window.asifMap?.here()[2] || 1, most = .055 / z ** .7, L = 28, many = Math.min(F * R, Math.round(n / (L - 1))); let far = 0, bad = 0, all = 0; const A0 = rows.get(now); for (let k = 0; k < many; k++) { const old = Math.min(L - 1, Math.floor(A0[4 * k + 3])); for (let j = 0; j < old; j++) { const A = rows.get((now - j + L) % L), B = rows.get((now - j - 1 + L) % L); if (!A || !B) break; const d = Math.hypot(A[4 * k] - B[4 * k], A[4 * k + 1] - B[4 * k + 1], A[4 * k + 2] - B[4 * k + 2]); all++; if (d > far) far = d; if (d > most) bad++; } } JUMPS.push([far, bad, all]); } return draw.apply(this, [m, f, c, n]); }; })();"""

with P() as p:
    b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"], **({} if os.environ.get("GITHUB_ACTIONS") else {"executable_path": "/usr/bin/google-chrome"}))
    g = b.new_page(viewport={"width": 1000, "height": 720}); err = []
    g.on("pageerror", lambda e: err.append(str(e)[:300]))
    g.add_init_script("localStorage.setItem('asif-units','metric');localStorage.setItem('asif-full-hint','x');window.asifPace=2;" + HOOK)
    g.route("**/*", serve)
    g.goto("https://asif-charts.github.io/earth.html"); g.wait_for_function("window.asifMap && window.asifStory", timeout=90000); g.wait_for_timeout(9000)
    g.evaluate("document.querySelector('.gl-stage').scrollIntoView({block:'center'})")

    def worst(name):
        q = g.evaluate("JUMPS.splice(0)")
        print(f"{name}: {len(q)} pictures, longest piece {max([x[0] for x in q] or [0]):.4f}, jumps {sum(x[1] for x in q)} of {sum(x[2] for x in q)}", flush=True)

    for kind in ("temp", "cur", "ice"):
        g.evaluate(f"asifMap.choose('{kind}');asifMap.set({{play:true,air:1}});asifMap.slow([10,70,1.2,0],.3)"); g.wait_for_timeout(6000); g.evaluate("JUMPS.splice(0)")
        g.wait_for_timeout(3000); worst(kind + ", quiet")
        g.evaluate("asifMap.slow([10,75,4,0],2)"); g.wait_for_timeout(3500); worst(kind + ", closer")
        g.evaluate("asifMap.slow([-40,60,1.1,0],2.5)"); g.wait_for_timeout(4000); worst(kind + ", away")
        s = g.locator(".gl-stage").bounding_box(); x, y = s["x"] + s["width"] / 2, s["y"] + s["height"] / 2; g.mouse.move(x, y); g.mouse.down()
        for i in range(10):
            g.mouse.move(x - 18 * i, y - 9 * i); g.wait_for_timeout(60)
        g.mouse.up(); g.wait_for_timeout(500)
        for i in range(6):
            g.mouse.wheel(0, -200 if i < 3 else 400); g.wait_for_timeout(200)
        g.wait_for_timeout(700); worst(kind + ", dragged and with the wheel")
    for key in (sys.argv[2:] or ["barents"]):
        g.evaluate(f"asifStory.open('{key}')"); g.wait_for_timeout(5000); n = g.evaluate("asifStory.lines().length"); g.evaluate("JUMPS.splice(0)")
        for i in range(n):
            g.evaluate(f"asifStory.tell({i})"); g.wait_for_timeout(3200)
        worst(f"the story {key}, {n} sentences"); g.evaluate("asifStory.close()"); g.wait_for_timeout(1500)
    print("errors", err); b.close()
