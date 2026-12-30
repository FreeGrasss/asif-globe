"""The crack in the middle of the Mid-Atlantic Ridge, found in the heights themselves (stories/deep/ridge.webp): the path from the north to the south of the piece that stays in the narrow valley of the highest zone, at most three points to the side per row. Writes it into stories/deep/deep.json as ridge.crack, in the coordinates of the piece (-1 to 1). By hand, after deep_fetch.py."""
import json, numpy as np
from pathlib import Path
from PIL import Image
from scipy import ndimage as nd
O = Path(__file__).resolve().parent.parent / "stories/deep"; a = np.asarray(Image.open(O / "ridge.webp")).astype(int); h = (a[..., 0] * 256 + a[..., 1] - 11500).astype(float); N = h.shape[0]
up = nd.gaussian_filter(h, 70); cost = (nd.gaussian_filter(h, 2) - nd.gaussian_filter(h, 16)) / 350 - (up - up.mean()) / 500; C = np.full((N, N), 1e9); B = np.zeros((N, N), int); C[0] = cost[0]
for j in range(1, N):
    best, arg = np.full(N, 1e9), np.zeros(N, int)
    for d in range(-3, 4):
        s = np.roll(C[j - 1], d) + abs(d) * .03; s[:max(0, d)] = 1e9
        if d < 0: s[d:] = 1e9
        m = s < best; best = np.where(m, s, best); arg = np.where(m, -d, arg)
    C[j] = best + cost[j]; B[j] = arg
i, X = int(C[-1].argmin()), []
for j in range(N - 1, -1, -1): X.append(i); i += B[j][i]
X = nd.gaussian_filter1d(np.array(X[::-1], float), 6); d = json.loads((O / "deep.json").read_text()); d["ridge"]["crack"] = [[round(float(X[j]) / N * 2 - 1, 3), round(1 - (j + .5) / N * 2, 3)] for j in range(40, N - 40, 12)]; (O / "deep.json").write_text(json.dumps(d, separators=(",", ":"))); print(len(d["ridge"]["crack"]))
