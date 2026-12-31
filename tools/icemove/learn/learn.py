"""learn.py : learns where new ice comes and where ice goes (the night of 31 December 2026), and judges itself on days that it never saw. By hand, once a year.
What it reads, all in one folder (WORK, default the current one):
  raw_*.npz.json   AWI's own map of every day, brought to 25 km (raw25.py in the test lane; one connection a job, three jobs at most)
  fx_*.json        the forecasts of NOAA's GFS and the warmth of the sea, every second day since April 2021 (get.py in the test lane)
  ice25.npz        the maps of the release "ice-history" at 25 km, days and ice, only for "how often there is ice on this date"
  index25.npz      the sea, its regions and the area of every cell (from data/masks of the charts repository)
What it writes: newice.npz (the rules) and clim25.npz (the usual ice of every five days), both for tools/icemove.
RULE: learn from AWI's own maps only. The maps that icemove.py draws are smoothed with the day after, so they already know a piece of the answer: the first try looked much better than it was.
The scikit-learn trees use threads: no second process may be started after the learning, or everything stands still for ever."""
import glob, json, multiprocessing as mp, os, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parents[2])]
import newice as N, rows9, judge9
C = os.environ.get("WORK", "."); UNTIL = "20250701"; t0 = time.time(); say = lambda *a: print(*a, round(time.time() - t0), "s", flush=True)
q = np.load(C + "/ice25.npz"); IC2, ID2 = q["ice"], q["days"]; m9 = np.load(C + "/index25.npz"); SEA, AREA, SEAS = m9["sea"], m9["cell"], m9["nsidc2023"]; P = N.Place(SEA)
L = [np.load(f) for f in sorted(glob.glob(C + "/fx_*.json"))]; WD, WF, WS = (np.concatenate([x[k] for x in L]) for k in ("days", "f", "sst")); o = np.argsort(WD); WD, WF, WS = WD[o], WF[o], WS[o]
L = [np.load(f) for f in sorted(glob.glob(C + "/raw_*.json"))]; RD, RI = (np.concatenate([x[k] for x in L]) for k in ("days", "ice")); o = np.argsort(RD); RD, RI = RD[o], RI[o]
def weather(i):
    f = WF[i].astype(np.float32); f = np.stack([(f[:, 0] - 128) / 2, (f[:, 1] - 128) / 4, (f[:, 2] - 128) / 4], 1); s = WS[i].astype(np.float32)
    return (f, None) if s.min() == 255 else (f, np.where(s == 255, np.nan, s / 8 - 3))
# no ice where the sea was warmer than 3 degrees; land takes the value of the nearest sea
wn = np.array([N.day(d).toordinal() for d in WD]); gd = np.where([WS[i].min() < 255 for i in range(len(WD))])[0]; WARM = {i: N.flat(N.fill(s := weather(i)[1], np.isnan(s)), .5) > 3 for i in gd}
for n, d in enumerate(RD): c = N.fill(RI[n], RI[n] > 100); i = gd[np.argmin(np.abs(wn[gd] - N.day(d).toordinal()))]; RI[n] = np.where(SEA & ~WARM[i], c, 0)
DAY = {d: i for i, d in enumerate(RD)}
class Ice(dict):
    def __contains__(s, d): return d in DAY
    def __getitem__(s, d): return RI[DAY[d]]
ice = Ice()
def truth(d0, k): d = N.near(d0, k); return RI[DAY[d]] if d in DAY else None
# how often there is ice: every five days, a window of nine days, without the year that is learned from or judged
yrs = np.array([int(d[:4]) for d in ID2]); doy = np.array([min(364, N.day(d).timetuple().tm_yday - 1) for d in ID2]); Y0 = yrs.min(); NYR = yrs.max() - Y0 + 1; B5 = np.zeros((NYR, 73, *SEA.shape), np.uint8); H5 = np.zeros((NYR, 73), bool)
for y in range(NYR):
    m = np.where(yrs == Y0 + y)[0]
    for b in range(73):
        s = m[np.abs((doy[m] - (5 * b + 2) + 182) % 365 - 182) <= 4]
        if len(s) >= 4: B5[y, b] = np.round((IC2[s] >= 15).mean(0) * 200); H5[y, b] = 1
def climof(out):
    keep = np.array([Y0 + y not in out for y in range(NYR)]); return N.usual(np.stack([B5[keep & H5[:, b], b].mean(0) / 2 for b in range(73)]).astype(np.float32))
CLF = {y: climof((y, y + 1)) for y in range(int(WD[0][:4]), int(WD[-1][:4]) + 1)}
np.savez_compressed(C + "/clim25.npz", clim=np.round(np.where(SEA, np.stack([B5[H5[:, b], b].mean(0) / 2 for b in range(73)]), 0)).astype(np.uint8), sea=SEA, seas=SEAS, area=np.round(AREA * 1e3).astype(np.uint16)); say("ready", len(WD), "forecasts,", len(RD), "maps")
rows9.G = globals()
with ProcessPoolExecutor(os.cpu_count(), mp_context=mp.get_context("fork")) as ex: R = [q for q in ex.map(rows9.rows, range(len(WD)), chunksize=8) if q]
Xt, yt, wt, it = [np.concatenate([q[j] for q in R]) for j in range(4)]; del R; say(Xt.shape)
from sklearn.ensemble import HistGradientBoostingClassifier as HGB
def learn(pick): s = pick & (np.random.default_rng(1).random(len(yt)) < .6); return HGB(max_iter=420, learning_rate=.07, max_leaf_nodes=80, min_samples_leaf=500, l2_regularization=3., max_bins=127, early_stopping=False, random_state=1, max_features=.6).fit(Xt[s], yt[s] >= 15, sample_weight=wt[s])
def export(clf, f):
    """the trees in one small file, read by Trees in newice.py"""
    st, F, T, A, B, V = [0], [], [], [], [], []
    for p in clf._predictors: n = p[0].nodes; leaf = n["is_leaf"].astype(bool); F.append(np.where(leaf, -1, n["feature_idx"]).astype(np.int8)); T.append(np.where(leaf, 0, n["num_threshold"]).astype(np.float32)); A.append(n["left"].astype(np.uint8)); B.append(n["right"].astype(np.uint8)); V.append(np.where(leaf, n["value"], 0).astype(np.float32)); st.append(st[-1] + len(n))
    np.savez_compressed(f, feature=np.concatenate(F), limit=np.concatenate(T), left=np.concatenate(A), right=np.concatenate(B), value=np.concatenate(V), start=np.array(st, np.int32), base=np.float32(np.ravel(clf._baseline_prediction)[0]))
clf = learn(WD[it] < "20250630"); say("learned until", UNTIL)      # the six days after the last one belong to it too
def prob(X): return np.array([clf.predict_proba(x)[:, 1] for x in X], np.float32)
judge9.G = globals(); V = [q for q in map(judge9.judge, [i for i in range(len(WD)) if WD[i] >= UNTIL]) if q]; say("judged", len(V))
for k in range(1, 7):
    Q = [(o[k], CLF[int(d[:4])], d) for d, o in V if k in o]; S = np.array([q["S"] for q, _, _ in Q]); U = np.array([[float((AREA * (f(N.near(d, k)) - f(d)) * (SEAS == n)).sum()) for n in range(1, 15)] for _, f, d in Q]); t = S[:, 1]; e = lambda E: f"{np.abs((E - t).sum(1)).mean():.0f}/{np.abs(E - t).mean(0).sum():.0f}"
    print(f"{k} days: wrong area {np.mean([q['still'] for q, _, _ in Q]):.0f} when nothing changes, {np.mean([q['ours'] for q, _, _ in Q]):.0f} ours | whole amount off / sum of the seas: nothing changes {e(S[:, 0])}, usual change {e(S[:, 0] + U)}, ours {e(S[:, 2])}")
export(learn(np.ones(len(yt), bool)), C + "/newice.npz"); say("done")      # the daily version learns from everything
