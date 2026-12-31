"""Before publishing: a part of the globe that failed this time keeps its last pictures, for a day and a half (the gases four days: globe.py looks after those itself too)."""
import datetime as dt, json, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
site = Path("site"); site.mkdir(exist_ok=True); BASES = ["https://freegrasss.github.io/asif-globe/", "https://freegrasss.github.io/asif-gifs/globe/"]      # the second is the old address, until January 2027
PARTS = (("weather", "weather.json", 36), ("past", "past/weather.json", 96), ("air", "air.json", 96), ("sea", "sea/sea.json", 36), ("deep", "deep/deep.json", 96), ("anom", "anom/anom.json", 480), ("ecmwf", "ecmwf/weather.json", 36), ("gdps", "gdps/weather.json", 48), ("ukmo", "ukmo/weather.json", 48))
def web(name, base): return urllib.request.urlopen(base + name, timeout=60).read()
def names(part, old):
    if part == "air": return [g + n for _, n in old["frames"] for g in old["gas"]]
    if part == "sea": return ["sea/land"] + [f"sea/{n}w" for _, n in old.get("waves", [])] + [f"sea/{n}c" for _, n in old["currents"]] + ([f"sea/{n}s" for _, n in old["currents"]] if old.get("salt") else [])
    if part == "deep": return [f"deep/land{z}" for z in old["depths"]] + [f"deep/{n}c{z}" for _, n in old["frames"] for z in old["depths"]] + [f"deep/{n}t{z}" for _, n in old.get("ts", []) for z in old["depths"]]
    if part == "anom": return [f"anom/{f[1]}a" for f in old["frames"]]
    d = "" if part == "weather" else part + "/"; L = old.get("layers"); sets = ["", "p"] + ["j"] * (not L or "jet" in L or "water" in L) + ["r"] * (not L or "rain" in L)
    sets += ["v"] * ("river" in (L or []))
    sky = [f for k, f in (("humid", "a"), ("cloud", "b"), ("gust", "c"), ("t700", "d"), ("t850", "k"), ("z500", "m"), ("w70", "n"), ("w10", "q")) if k in (L or [])]; sets += sky
    return [d + h + n + k for h in (("", "h/") if old.get("fine") else ("",)) for _, n in old["frames"] for k in sets if not (h and k in ("n", "q"))] + ["ice"] * (part == "weather") + [d + n + "i" for n in old.get("ice", [])]
fresh = [p for p, f, _ in PARTS if (site / f).exists()]; print("made now:", fresh)
if not fresh: sys.exit("nothing new: the site stays as it is")
for part, file, hours in PARTS:
    if part in fresh: continue
    for base in BASES:
        try:
            old = json.loads(web(file, base)); made = dt.datetime.fromisoformat(old["run"].replace("Z", "+00:00"))
            if dt.datetime.now(dt.timezone.utc) - (made if made.tzinfo else made.replace(tzinfo=dt.timezone.utc)) > dt.timedelta(hours=hours): print("too old to keep:", part, old["run"]); break
            def bring(name): f = site / (name + ".webp"); f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(web(name + ".webp", base))
            if part == "air":                                          # an hour that is not there for every gas is left out
                for f in list(old["frames"]):
                    try: [bring(g + f[1]) for g in old["gas"]]
                    except Exception: old["frames"].remove(f)
            else:
                with ThreadPoolExecutor(8) as pool: list(pool.map(bring, names(part, old)))
            (site / file).parent.mkdir(parents=True, exist_ok=True); (site / file).write_text(json.dumps(old)); print("carried over", part, "from", base); break
        except Exception as e:
            print(f"{part} is not at {base}: {e!r}")
(site / "index.html").write_text("<!DOCTYPE html><meta charset='utf-8'><title>The numbers for the globe</title><p>The numbers behind <a href='https://asif-charts.github.io/globe.html'>the globe of ASIF Charts</a>.</p>")
print(f"the whole site: {sum(f.stat().st_size for f in site.rglob('*') if f.is_file()) / 1e6:.0f} MB (GitHub allows 1000), parts:", [p for p, f, _ in PARTS if (site / f).exists()])
