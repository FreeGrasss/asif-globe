
import numpy as np
G = {}
def judge(i):
    g = G; d0 = str(g["WD"][i])
    if d0 not in g["DAY"]: return None
    f, s = g["weather"](i)
    if s is None: return None
    P, A, SEA = g["P"], g["AREA"], g["SEA"]; X, r = g["N"].known(P, g["ice"], d0, f, s, g["CLF"][int(d0[:4])]); now = g["ice"][d0]; now15 = (now >= 15) & SEA; out = {}
    p = g["prob"](X)
    for k in range(6):
        t = g["truth"](d0, k+1)
        if t is None: continue
        t15 = (t >= 15) & SEA; F = now15.astype(np.float32); F[r] = p[k]; m15 = F >= .5; a = now15.copy(); a[r] = X[k][:, 11] >= 15; err = lambda q: float((A*(q != t15)).sum())
        S = [[float((A*(q & (g["SEAS"] == n))).sum()) for n in range(1, 15)] for q in (now15, t15, m15)] + [[float((A*F*(g["SEAS"] == n)).sum()) for n in range(1, 15)]]
        new = t15 & ~now15; gone = now15 & ~t15; mn = m15 & ~now15; mg = now15 & ~m15; out[k+1] = dict(still=err(now15), drift=err(a), ours=err(m15), S=S, new=[float((A*q).sum()) for q in (new, mn, new & mn)], gone=[float((A*q).sum()) for q in (gone, mg, gone & mg)], brier=[float((A*(F-t15)**2).sum())])
    return d0, out
