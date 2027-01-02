"""shots.py jobs.json : pictures of the globe with my own files over the live ones. jobs: [{"name","size","page","units","steps":[...]}]
steps: "wait ms", "shot", "click x y", "dbl x y", "tap x y", "drag x0 y0 x1 y1", "wheel x y d", "press <css>", "page" (whole window), or JavaScript"""
import json, os, sys, urllib.parse
from playwright.sync_api import sync_playwright as P
GH = bool(os.environ.get("GITHUB_ACTIONS")); HERE = os.path.dirname(os.path.abspath(__file__))
if GH: ROOT = {n: [f"{HERE}/pack/{n}/"] for n in ("asif-globe", "asif-hycom", "asif-earth", "site")}
else: ROOT = {"asif-globe": ["/home/claude/asif-globe/", "/tmp/G/live/", "/tmp/G/asif-globe/", "/tmp/G/live/asif-globe/", "/tmp/G/site/", "/tmp/T/"], "asif-hycom": ["/tmp/G/asif-hycom/", "/tmp/G/live/asif-hycom/"], "asif-earth": ["/tmp/R/"], "asif-gifs": ["/tmp/R/gifs/"], "site": ["/home/claude/asif-charts.github.io/"]}
SIZE = {"phone": (390, 844), "pc": (1366, 768), "wide": (1920, 1080), "small": (1000, 720)}; miss = set(); N9 = 0
def serve(r):
    u = r.request.url.split("?")[0].split("#")[0]; h = {"Access-Control-Allow-Origin": "*"}
    if "asif-globe/past/" in u: print("OLD PLACE ASKED", u[-40:]); return r.fulfill(status=404)
    if "asif-past/" in u: global N9; N9 += 1; return r.continue_()
    if "freegrasss.github.io/" in u: n, f = u.split("github.io/")[1].split("/", 1)
    elif "asif-charts.github.io/" in u: n, f = "site", u.split("github.io/")[1] or "index.html"
    else: return r.continue_() if GH and "goatcounter" not in u and "zgo.at" not in u else r.abort()
    f = urllib.parse.unquote(f); f = f + "index.html" if f.endswith("/") else f
    for d in ROOT.get(n, []):
        if os.path.isfile(d + f): return r.fulfill(path=d + f, headers=h)
    if GH: return r.continue_()
    miss.add(u[-60:]); r.fulfill(status=404, headers=h)
jobs = json.load(open(sys.argv[1])); only = sys.argv[2:]
with P() as p:
    b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"], **({} if GH else {"executable_path": "/usr/bin/google-chrome"}))
    for J in jobs:
        if only and J["name"] not in only: continue
        size = J.get("size", "pc"); w, h = SIZE[size]; c = b.new_context(viewport={"width": w, "height": h}, **({"has_touch": True, "is_mobile": True, "device_scale_factor": 2} if size == "phone" else {})); g = c.new_page(); err = []
        g.on("pageerror", lambda e: err.append("ERR " + str(e)[:200] + " @ " + str(getattr(e, "stack", ""))[:500])); g.on("console", lambda m: m.type == "error" and "Failed to load" not in m.text and err.append("CON " + m.text[:300]))
        g.add_init_script(f"localStorage.setItem('asif-units','{J.get('units', 'metric')}');localStorage.setItem('asif-full-hint','x');window.asifPace={J.get('pace', 0)};" + J.get("init", "")); g.route("**/*", serve); g.goto("https://asif-charts.github.io/" + J.get("page", "earth.html")); g.wait_for_timeout(1500)
        if J.get("page", "earth.html").startswith(("earth", "weather")):
            g.evaluate("document.querySelector('#moving').scrollIntoView({block:'center'})")
            try: g.wait_for_function("window.asifMap && window.asifStory", timeout=90000)
            except Exception: print(J["name"], "no map", err); continue
            g.wait_for_timeout(J.get("warm", 7000)); g.evaluate("document.querySelector('.gl-stage').scrollIntoView({block:'center'})")
        n = 0; at = lambda x, y: (lambda q: (q["x"] + q["width"] * float(x), q["y"] + q["height"] * float(y)))(g.locator(J.get("stage", ".gl-stage")).bounding_box())
        for s in J["steps"]:
            v = s.split(" ")
            try:
                if v[0] == "wait" and len(v) == 2: g.wait_for_timeout(int(v[1]))
                elif s == "shot": g.locator(J.get("stage", ".gl-stage")).screenshot(path=f"{J['name']}_{n}.png", timeout=90000); n += 1
                elif s == "page": g.screenshot(path=f"{J['name']}_{n}.png"); n += 1
                elif s == "whole": g.screenshot(path=f"{J['name']}_{n}.png", full_page=True); n += 1
                elif v[0] == "story":      # every sentence of a story, once
                    g.evaluate(f"asifStory.open('{v[1]}')"); g.wait_for_timeout(2500); L = g.evaluate("asifStory.lines().map(s => [!!s.yours, s.long || Math.max(5, (s.x || '').split(' ').length / 2.6)])")
                    for k9, (y9, l9) in enumerate(L):
                        if y9: continue
                        g.evaluate(f"asifStory.tell({k9});asifStory.go(true);1"); g.wait_for_timeout(int(min(l9 * .8, 9) * 1000)); g.locator(J.get("stage", ".gl-stage")).screenshot(path=f"{J['name']}_{n}.jpg", type="jpeg", quality=80); n += 1
                elif v[0] in ("stills", "stills9"):      # every sentence at its last hour, when the camera has arrived
                    g.evaluate(f"asifStory.open('{v[1]}')"); g.wait_for_timeout(3000); L = g.evaluate("asifStory.lines().map(s => s.h || null)"); pick = [int(q) for q in v[2].split(",")] if len(v) > 2 else range(len(L))
                    for k9 in pick:
                        g.evaluate(f"asifStory.tell({k9});asifStory.go(false);1"); g.wait_for_timeout(18000 if v[0] == 'stills9' else 5500)
                        if L[k9]: g.evaluate(f"asifMap.at({L[k9][1]});1")
                        g.wait_for_timeout(3500); g.locator(J.get("stage", ".gl-stage")).screenshot(path=f"{J['name']}_{n}.jpg", type="jpeg", quality=84, timeout=90000); n += 1
                elif v[0] == "click" and len(v) == 3: g.mouse.click(*at(v[1], v[2])); g.wait_for_timeout(600)
                elif v[0] == "dbl": g.mouse.dblclick(*at(v[1], v[2]), delay=30); g.wait_for_timeout(600)
                elif v[0] == "tap": g.touchscreen.tap(*at(v[1], v[2])); g.wait_for_timeout(600)
                elif v[0] == "wheel": g.mouse.move(*at(v[1], v[2])); g.mouse.wheel(0, float(v[3])); g.wait_for_timeout(300)
                elif v[0] == "press": g.locator(s[6:]).first.click(timeout=5000); g.wait_for_timeout(400)
                elif v[0] == "drag":
                    (x0, y0), (x1, y1) = at(v[1], v[2]), at(v[3], v[4]); g.mouse.move(x0, y0); g.mouse.down()
                    for k in range(11): g.mouse.move(x0 + (x1 - x0) * k / 10, y0 + (y1 - y0) * k / 10); g.wait_for_timeout(30)
                    g.mouse.up(); g.wait_for_timeout(200)
                else:
                    q = g.evaluate(s)
                    if q not in (None, 1): print(J["name"], str(q)[:6000], flush=True)
            except Exception as e: print(J["name"], "FAILED", s[:80], str(e)[:300], flush=True)
        try:
            q = g.evaluate("window.g64 || ''")
            if q.startswith("GIF64"): import base64; open(J["name"] + ".gif", "wb").write(base64.b64decode(q[5:]))
        except Exception as e: print(e)
        print(J["name"], "done", n, "pictures", err[:5], flush=True); c.close()
    if miss: print("missing", len(miss), sorted(miss)[:6])
print("asked at the new place:", N9)
