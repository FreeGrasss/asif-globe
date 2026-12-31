"""How good is our forecast of the ice? Its way (this row and the next ones) and, since the same night, its edge: new ice and ice that goes (edge(), newice.py). (Freegrass, 31 December 2026: "If we keep them, and compare them with the actual figures a few days later, we can see how far we are off, and keep getting better and better at it.")
  python tools/icemove/score.py        once after every run of "The globe" (.github/workflows/forecast-check.yml)
1. keep: the forecast that the globe shows (ice/m/way/n_ahead.webp: how far the ice goes after the last measured map) is put away once for every last measured day, with what is needed to judge it: the way of the day before,
   the Navy's forecast of the same days (HYCOM, daily means), and where the ice was. kept/f<day>.npz, and in the release "forecasts" of this repository.
2. score: as soon as the real way of those days has been measured, the two are laid beside each other, one to six days after the start. Always the whole way since the start, in km, at the place where the ice should be.
   Beside us: "still" (the ice does not move), "same" (it goes on as on the last measured day) and "navy" (as it comes, and times 0.6: with that it fits the radar best, see FIT in test/globe.js).
   Two judges: our own measured ways (many places, but the same method as our start, and 13% slow beside buoys) and the buoys of the IABP (few places, but they know).
3. the edge: new<day>.webp and new<day>.json are the forecast of newice.py (the chance of ice for six days, 25 km), kept as it was. The measured map of a later day stands in the forecast of that day. Beside us: "still" (nothing changes) and, for how much ice there is, "usual" (the change of an ordinary year).
   edge.csv: wrong = thousand km² where the forecast says ice and there was none, or the other way round; all = how far the whole amount was off; seas = the same per sea, added up.
Out: score.csv (a row per forecast, day ahead, judge and method: number of places, median error, the middle 90% of it, mean way, and how much of the real way the forecast makes) and score.json (all of them together, for the page)."""
import csv, datetime as D, io, json, sys, urllib.request
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as nd
S, HY, TR = "https://freegrasss.github.io/asif-globe/", "https://freegrasss.github.io/asif-hycom/", "https://asif-charts.github.io/charts/buoys/tracks.csv"
KEEP, N, LIM, CY, LEAD = Path("kept"), 180, 4500., 900., 6
WRONG = {"20261230"}      # forecasts that began with a torn map (icemove.py, whole()): kept, never judged, and never a judge of others
C = 2 * LIM / N; J, I = np.indices((N, N)).astype(float); PX, PY = -LIM + C * (I + .5), CY + LIM - C * (J + .5)
day = lambda s: D.datetime.strptime(s, "%Y%m%d"); near = lambda s, k: (day(s) + D.timedelta(days=k)).strftime("%Y%m%d")
def get(u, t=60): return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "ASIF Charts"}), timeout=t).read()
def picture(b): return np.asarray(Image.open(io.BytesIO(b)).convert("RGB")).astype(int)
def ways(a):
    """a picture of ways under each other: right + up j, km"""
    a = a.reshape(-1, N, N, 3); return ((a[..., 0] << 4 | a[..., 2] >> 4) / 4 - 512) + 1j * ((a[..., 1] << 4 | a[..., 2] & 15) / 4 - 512)
def at(q, dx, dy):
    """the field q at the place dx, dy (km, right and up) further on"""
    g = lambda r: nd.map_coordinates(r, [J - dy / C, I + dx / C], order=1, mode="nearest"); return g(q.real) + 1j * g(q.imag) if np.iscomplexobj(q) else g(q)
def chain(steps):
    """the whole way after every step, at the place where the ice comes: each step is given at the place where it ends"""
    tot, out = np.zeros((N, N), complex), []
    for q in steps: tot = q + at(tot, -q.real, -q.imag); out.append(tot)
    return out
ends = lambda q: at(q, -q.real, -q.imag)      # a speed that belongs to where the ice is now, told at the place where it ends
def xy(lo, la, E=.081816153, A=6378.273):
    T = lambda f: np.tan(np.pi / 4 - f / 2) / ((1 - E * np.sin(f)) / (1 + E * np.sin(f))) ** (E / 2); f, s = np.radians(la), np.radians(70); r = A * np.cos(s) / np.sqrt(1 - (E * np.sin(s)) ** 2) * T(f) / T(s); g = np.radians(np.asarray(lo) + 45); return r * np.sin(g), -r * np.cos(g)
def pick(F, x, y):
    """where a buoy at x, y comes to, by the whole way F, which is told at the end: look for the end that has this beginning"""
    u = np.zeros(len(x), complex)
    for _ in range(12): c, r = (x + u.real + LIM) / C - .5, (CY + LIM - y - u.imag) / C - .5; u = nd.map_coordinates(F.real, [r, c], order=1, mode="nearest") + 1j * nd.map_coordinates(F.imag, [r, c], order=1, mode="nearest")
    return u
def pack(q): return np.round(np.stack([q.real, q.imag]) * 2).clip(-32000, 32000).astype(np.int16)
def unpack(a): return a[0] / 2 + 1j * (a[1] / 2)


def keep(J9):
    m = J9["move"]["n"]; d = m["days"][-1]; f = KEEP / f"f{d}.npz"
    if f.exists(): return None
    A = ways(picture(get(S + "ice/m/way/n_ahead.webp"))); w = json.loads(get(S + "weather.json")); out = {"ahead": np.array([pack(A[k]) for k in range(3, len(A), 4)][:LEAD])}
    out["before"] = pack(ways(picture(get(f"{S}ice/m/way/n{near(d, -1)}.webp")))[-1]) if near(d, -1) in m["ways"] else pack(np.zeros((N, N), complex))
    out["ice"] = picture(get(f"{S}ice/drift/mn{d}.webp"))[..., 2].astype(np.uint8)
    try:      # the Navy: what it says today of the days to come, km a day on the same frame
        H = json.loads(get(HY + "hycom.json")); q, F = H["fields"]["drift"], H["frames"][""]; L = []
        for k in range(LEAD + 1):
            a = picture(get(f"{HY}{day(near(d, k)):%Y-%m-%d}/drift.webp")).astype(float); n = len(a); c, r = ((PX + F["lim"]) / 2 / F["lim"] * n).astype(int), ((F["cy"] + F["lim"] - PY) / 2 / F["lim"] * n).astype(int); bad = (c < 0) | (c >= n) | (r < 0) | (r >= n); z = a[r.clip(0, n - 1), c.clip(0, n - 1)]; v = (z[..., :2] - 2) / 253 * (q["hi"] - q["lo"]) + q["lo"]; v[bad | (z[..., 2] < 200)] = 0; L.append(pack(v[..., 0] + 1j * v[..., 1]))
        out["navy"] = np.array(L); navy = H.get("run") or H.get("made")
    except Exception as e: print("without the Navy", repr(e)[:150]); navy = None
    np.savez_compressed(f, **out, about=json.dumps({"start": d + "18", "run": w["run"], "kept": f"{D.datetime.now(D.timezone.utc):%Y-%m-%dT%H:%MZ}", "share": m["share"], "turn": m["turn"], "navy": str(navy)}))
    print("kept", f, round(f.stat().st_size / 1e3), "kB", w["run"]); return f


def methods(z):
    """the whole way after 1 to 6 days, for every method"""
    b = unpack(z["before"]); M = {"ours": [unpack(q) for q in z["ahead"]], "still": [np.zeros((N, N), complex)] * LEAD, "same": chain([b] * LEAD)}
    if "navy" in z:      # from 18 UTC to 18 UTC: a quarter of the first day and three quarters of the next
        v = [unpack(q) for q in z["navy"]]
        for n, k in (("navy", 1.), ("navy x 0.6", .6)): M[n] = chain([ends((v[i] * .25 + v[i + 1] * .75) * k) for i in range(len(v) - 1)])
    return M
def judge(F, T):
    """F, T: forecast and truth, km (complex)"""
    e = np.abs(F - T); s = (np.abs(T) ** 2).sum(); return [len(T), round(float(np.median(e)), 2), round(float(np.percentile(e, 90)), 2), round(float(np.sqrt((e ** 2).mean())), 2), round(float(np.abs(T).mean()), 2), round(float((F * np.conj(T)).real.sum() / s), 3) if s else 0]
HEAD = ["start", "days", "judge", "method", "places", "median_km", "p90_km", "rms_km", "way_km", "share"]
def score(d, z, real, ice, buoys):
    """real(day): the measured way from that day to the next or None; ice(day): 255 deep in the ice; buoys: {id: {day: (x, y)}}"""
    M, rows, T = methods(z), [], np.zeros((N, N), complex); good = z["ice"] >= 254
    for k in range(1, LEAD + 1):
        q = real(near(d, k - 1)); w = ice(near(d, k)) if T is not None and q is not None else None
        if w is None: T = None
        else:
            T = q + at(T, -q.real, -q.imag); m = (w >= 254) & (at(good.astype(float), -T.real, -T.imag) > .99)
            if m.sum() > 200: rows += [[d, k, "ice", n, *judge(F[k - 1][m], T[m])] for n, F in M.items() if len(F) >= k]
        B = [(p[d], p[near(d, k)]) for p in buoys.values() if d in p and near(d, k) in p]
        if len(B) >= 5:
            a, b = np.array(B).transpose(1, 0, 2); x, y = a.T; c, r = np.clip(((x + LIM) / C).astype(int), 0, N - 1), np.clip(((CY + LIM - y) / C).astype(int), 0, N - 1); t = (b[:, 0] - x) + 1j * (b[:, 1] - y); u = good[r, c] & (np.abs(t) < 90 * k)
            if u.sum() >= 5: rows += [[d, k, "buoys", n, *judge(pick(F[k - 1], x[u], y[u]), t[u])] for n, F in M.items() if len(F) >= k]
    return rows
def keep_new():
    """the new ice that the globe shows today"""
    j = json.loads(get(S + "ice/m/new.json")); d = j["day"]
    if (KEEP / f"new{d}.webp").exists(): return None
    b = get(f"{S}ice/m/new.webp?v={d}{j['run'][5:13]}"); (KEEP / f"new{d}.webp").write_bytes(b); (KEEP / f"new{d}.json").write_text(json.dumps(j, separators=(",", ":"))); return d
def edge():
    """every kept forecast of the edge beside the maps that were measured later"""
    q = np.load(Path(__file__).parent / "clim25.npz"); sea, A, seas = q["sea"], q["area"] / 1000., q["seas"]; n = sea.shape[0]; L = {}
    for f in sorted(KEEP.glob("new*.webp")):
        if f.stem[3:] in WRONG: continue
        a = picture(f.read_bytes()).reshape(-1, *sea.shape, 3); L[f.stem[3:]] = (a[..., 0] / 250., a[0, ..., 1] / 2.5, json.loads(f.with_suffix(".json").read_text()))
    rows = []; per = lambda m: np.array([(A * m)[sea & (seas == k)].sum() for k in range(1, 15)])
    for d, (F, c, j) in L.items():
        for k in range(1, 7):
            if near(d, k) not in L: continue
            t = (L[near(d, k)][1] >= 15) & sea; now = (c >= 15) & sea; P = {"ours": F[k] >= .5, "still": now}; T = per(t); U = per(now) + np.array([z["usual"][k] for z in j["seas"]])
            for name, m in P.items(): rows.append([d, k, name, round(float((A * ((m & sea) != t)).sum()), 1), round(float(abs(per(m).sum() - T.sum())), 1), round(float(np.abs(per(m) - T).sum()), 1)])
            rows.append([d, k, "usual", "", round(float(abs(U.sum() - T.sum())), 1), round(float(np.abs(U - T).sum()), 1)])
    return rows
def together(rows):
    """all forecasts together: the mean over the forecasts, only days that every method has"""
    out = {}
    for j in ("ice", "buoys"):
        for k in range(1, LEAD + 1):
            R = [r for r in rows if r[2] == j and int(r[1]) == k]; full = set.intersection(*[{r[0] for r in R if r[3] == n} for n in {r[3] for r in R}]) if R else set()
            for n in sorted({r[3] for r in R}): q = np.array([[float(v) for v in r[4:]] for r in R if r[3] == n and r[0] in full]); out.setdefault(j, {}).setdefault(n, []).append({"days": k, "forecasts": len(q), **dict(zip(("median", "p90", "rms", "way", "share"), q[:, 1:].mean(0).round(2).tolist()))}) if len(q) else None
    return out


def main():
    KEEP.mkdir(exist_ok=True); J9 = json.loads(get(S + "ice.json" if False else S + "ice/ice.json")); m = J9["move"]["n"]; new = keep(J9); W, G = {}, {}
    def real(d):
        if d not in W: W[d] = ways(picture(get(f"{S}ice/m/way/n{d}.webp")))[-1] if d in m["ways"] and d not in m.get("lent", []) and near(d, 1) not in m.get("lent", []) else None
        return W[d]
    def ice(d):
        if d not in G: G[d] = picture(get(f"{S}ice/drift/mn{d}.webp"))[..., 2] if d in m["drift"] and d in m["days"] else None
        return G[d]
    buoys = {}
    try:
        for r in csv.DictReader(io.StringIO(get(TR).decode())): buoys.setdefault(r["id"], {})[r["date"].replace("-", "")] = tuple(map(float, xy(float(r["lon"]), float(r["lat"]))))
    except Exception as e: print("no buoys", repr(e)[:100])
    old = list(csv.reader(open("score.csv")))[1:] if Path("score.csv").exists() else []; rows = {}
    for r in old: rows[tuple(r[:4])] = r
    for f in sorted(KEEP.glob("f*.npz")):
        d = f.stem[1:]
        if d in WRONG or day(d) < D.datetime.now() - D.timedelta(days=20): continue      # judged long ago
        with np.load(f) as z: z = {k: z[k] for k in z.files}
        for r in score(d, z, real, ice, buoys): rows[tuple(map(str, r[:4]))] = r
    R = [rows[k] for k in sorted(rows) if k[0] not in WRONG]
    with open("score.csv", "w", newline="") as o: w = csv.writer(o); w.writerow(HEAD); w.writerows(R)
    try:      # the edge of the ice
        print("new ice kept:", keep_new()); E = edge(); old = {tuple(r[:3]): r for r in (list(csv.reader(open("edge.csv")))[1:] if Path("edge.csv").exists() else [])}; old.update({tuple(map(str, r[:3])): r for r in E}); E = [old[k] for k in sorted(old) if not {k[0], near(k[0], int(k[1]))} & WRONG]
        with open("edge.csv", "w", newline="") as o: w = csv.writer(o); w.writerow(["start", "days", "method", "wrong", "all", "seas"]); w.writerows(E)
        EG = {n: [{"days": k, "forecasts": len(q), "wrong": round(float(np.mean([float(r[3]) for r in q])), 1) if n != "usual" else None, "all": round(float(np.mean([float(r[4]) for r in q])), 1), "seas": round(float(np.mean([float(r[5]) for r in q])), 1)} for k in range(1, 7) if (q := [r for r in E if r[2] == n and int(r[1]) == k])] for n in ("ours", "still", "usual")}
        for n, L in EG.items(): print("edge", f"{n:6}", " ".join(f"{e['days']}d {e['wrong']} / {e['all']} / {e['seas']} ({e['forecasts']})" for e in L))
    except Exception as e: print("::warning::the edge:", repr(e)[:200]); EG = {}
    T = together(R); Path("score.json").write_text(json.dumps({"made": f"{D.datetime.now(D.timezone.utc):%Y-%m-%dT%H:%MZ}", "forecasts": len({r[0] for r in R}), "first": min((r[0] for r in R), default=None), "score": T, "edge": EG}, indent=1))
    print("new:", new, "| forecasts judged:", len({r[0] for r in R}))
    for j, q in T.items():
        for n, L in q.items(): print(f"{j:6} {n:11}", " ".join(f"{e['days']}d {e['median']:5.1f} ({e['share']:.2f}, {e['forecasts']})" for e in L))
if __name__ == "__main__": main()
