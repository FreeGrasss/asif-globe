
import numpy as np
G = {}
def rows(i, near9=1300, far9=350):
    g = G; d0 = str(g["WD"][i])
    if d0 not in g["DAY"]: return None
    f, s = g["weather"](i)
    if s is None: return None
    y = int(d0[:4]); rng = np.random.default_rng(i); X, r = g["N"].known(g["P"], g["ice"], d0, f, s, g["CLF"][y]); XX, YY, WW = [], [], []
    for k in range(6):
        t = g["truth"](d0, k+1)
        if t is None: continue
        x = X[k]; hot = (np.abs(x[:, 8]) < 130) | (np.abs(x[:, 12]) < 130) | ((x[:, 21] > .1) & (x[:, 21] < .9)); a, b = np.where(hot)[0], np.where(~hot)[0]
        for q, n in ((a, near9), (b, far9)):
            if len(q) == 0: continue
            p = rng.choice(q, min(n, len(q)), replace=False); XX.append(x[p]); YY.append(t[r[0][p], r[1][p]]); WW.append(np.full(len(p), len(q)/len(p), np.float32)*g["AREA"][r[0][p], r[1][p]])
    return (np.concatenate(XX), np.concatenate(YY), np.concatenate(WW), np.full(sum(map(len, YY)), i, np.int16)) if XX else None
