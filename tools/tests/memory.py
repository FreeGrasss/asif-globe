"""Does the globe keep memory that it no longer needs (Freegrass, 30 December 2026, about his older computer: "Something is taking up memory I think")? Opens and closes stories, three rounds, and counts after a clean-up.
python3 tools/tests/memory.py cold rise antarctic bed whirl: uses serve() of lines.py. From the second round on the numbers may go up and down, but not grow. With "map" in place of the stories: the Map of the Arctic, left alone for a minute.
30 December 2026: heap 5 to 6 MB, 45 textures, 5 canvases, round after round the same; the Map of the Arctic 2.4 MB, 5 textures."""
import os, sys
from playwright.sync_api import sync_playwright as P
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "lines.py")).read(); exec(src[:src.index("HOOK = ")].replace("other = open(sys.argv[1]).read() if len(sys.argv) > 1 else None", "other = None"))
COUNT = """localStorage.setItem('asif-units','metric');localStorage.setItem('asif-full-hint','x');window.asifPace=3;window.T9={textures:0,buffers:0};
 for(const [m,d,k] of [['createTexture','deleteTexture','textures'],['createBuffer','deleteBuffer','buffers']]){const Q=WebGL2RenderingContext.prototype,a=Q[m],q=Q[d];Q[m]=function(...x){T9[k]++;return a.apply(this,x)};Q[d]=function(...x){if(x[0])T9[k]--;return q.apply(this,x)}}
 const ce=document.createElement.bind(document),C9=[];document.createElement=(n,...x)=>{const e=ce(n,...x);if(n==='canvas')C9.push(new WeakRef(e));return e};window.pix9=()=>{let n=0,s=0;for(const r of C9){const e=r.deref();if(e){n++;s+=e.width*e.height*4}}return `${n} canvases, ${Math.round(s/1e6)} MB`};"""
K = sys.argv[1:] or ["cold", "rise", "antarctic", "bed", "whirl"]
with P() as p:
    b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"], **({} if os.environ.get("GITHUB_ACTIONS") else {"executable_path": "/usr/bin/google-chrome"}))
    c = b.new_context(viewport={"width": 1000, "height": 720}); g = c.new_page(); err = []; g.on("pageerror", lambda e: err.append(str(e)[:200])); g.add_init_script(COUNT); g.route("**/*", serve); g.goto("https://asif-charts.github.io/" + ("map.html" if K == ["map"] else "earth.html")); g.wait_for_timeout(2000); q = c.new_cdp_session(g)
    def count(t):
        for _ in range(3): q.send("HeapProfiler.collectGarbage"); g.wait_for_timeout(150)
        d = q.send("Memory.getDOMCounters"); print(f"{t:<28} heap {q.send('Runtime.getHeapUsage')['usedSize'] / 1e6:5.1f} MB, nodes {d['nodes']}, listeners {d['jsEventListeners']}, {g.evaluate('T9')}, {g.evaluate('pix9()')}", flush=True)
    if K == ["map"]:
        for k in range(7): g.wait_for_timeout(10000); count(f"after {10 * (k + 1)} seconds")
    else:
        g.evaluate("document.querySelector('#moving').scrollIntoView({block:'center'})"); g.wait_for_function("window.asifMap && window.asifStory", timeout=90000); g.wait_for_timeout(7000); count("the globe is open")
        for r in range(3):
            for k in K:
                g.evaluate(f"asifStory.open('{k}')"); g.wait_for_timeout(1800); n = g.evaluate("asifStory.lines().length")
                for i in range(0, n, max(1, n // 5)): g.evaluate(f"asifStory.tell({i});asifStory.go(true);1"); g.wait_for_timeout(900)
                g.evaluate("asifStory.close()"); g.wait_for_timeout(500); count(f"round {r + 1}, after {k}")
    print("errors", err[:3]); b.close()
