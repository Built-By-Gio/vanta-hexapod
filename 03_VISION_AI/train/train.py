"""Train VANTA's posture model and write model.json for the phone page.

  python train.py                      synthetic poses only (what the first model was trained on)
  python train.py vanta_data*.json     synthetic + your own recordings from the phone page (Record buttons)

Recordings count 5x as much as synthetic samples, and 20% of them are held back to test on,
so the number it prints at the end is accuracy on real VANTA-camera data you never trained on.
Copy the new model.json into vanta_cam_stream/ as model_json.h with make_header.py.
"""
import json, sys, glob
import numpy as np
from features import features, MP_IDX
from make_synthetic import CLASSES

rng = np.random.default_rng(1)


def load_recordings(paths):
    X, y = [], []
    for p in paths:
        for s in json.load(open(p)):
            k = np.array(s["k"], np.float32)        # 13 x 2 pixels, already in MP_IDX order
            X.append(features(k))
            y.append(CLASSES.index(s["label"]))
    return np.array(X, np.float32).reshape(-1, 29), np.array(y, int)


def mlp_train(X, y, w, sizes=(29, 64, 32, 4), epochs=40, lr=2e-3, batch=256):
    params = []
    for a, b in zip(sizes[:-1], sizes[1:]):
        params += [rng.normal(0, np.sqrt(2 / a), (a, b)).astype(np.float32), np.zeros(b, np.float32)]
    m = [np.zeros_like(p) for p in params]
    v = [np.zeros_like(p) for p in params]
    t = 0
    for ep in range(epochs):
        order = rng.permutation(len(X))
        for i in range(0, len(X), batch):
            idx = order[i:i + batch]
            xb, yb, wb = X[idx], y[idx], w[idx]
            acts = [xb]
            h = xb
            for li in range(0, len(params) - 2, 2):
                h = np.maximum(h @ params[li] + params[li + 1], 0)
                acts.append(h)
            z = h @ params[-2] + params[-1]
            p = np.exp(z - z.max(1, keepdims=True))
            p /= p.sum(1, keepdims=True)
            g = p.copy()
            g[np.arange(len(yb)), yb] -= 1
            g *= (wb / wb.sum())[:, None]
            grads = [None] * len(params)
            for li in range(len(params) - 2, -1, -2):
                grads[li] = acts[li // 2].T @ g
                grads[li + 1] = g.sum(0)
                if li:
                    g = (g @ params[li].T) * (acts[li // 2] > 0)
            t += 1
            for j in range(len(params)):
                grads[j] += 1e-4 * params[j] if j % 2 == 0 else 0
                m[j] = 0.9 * m[j] + 0.1 * grads[j]
                v[j] = 0.999 * v[j] + 0.001 * grads[j] ** 2
                params[j] -= lr * (m[j] / (1 - 0.9 ** t)) / (np.sqrt(v[j] / (1 - 0.999 ** t)) + 1e-8)
        if ep % 10 == 9:
            print(f"epoch {ep + 1}: train acc {np.mean(predict(params, X) == y):.3f}")
    return params


def predict(params, X):
    h = X
    for li in range(0, len(params) - 2, 2):
        h = np.maximum(h @ params[li] + params[li + 1], 0)
    return (h @ params[-2] + params[-1]).argmax(1)


def confusion(params, X, y, title):
    pred = predict(params, X)
    print(f"\n{title}: accuracy {np.mean(pred == y):.3f}  (rows = truth, cols = guess)")
    print("            " + " ".join(f"{c:>9s}" for c in CLASSES))
    for i, c in enumerate(CLASSES):
        row = [np.sum((y == i) & (pred == j)) for j in range(len(CLASSES))]
        print(f"{c:>10s}  " + " ".join(f"{r:9d}" for r in row))


if __name__ == "__main__":
    d = np.load("synthetic_poses.npz")
    Xs = np.array([features(k) for k in d["X"]], np.float32)
    ys = d["y"]
    test = rng.random(len(Xs)) < 0.1
    X, y, w = Xs[~test], ys[~test], np.ones((~test).sum(), np.float32)

    paths = [p for a in sys.argv[1:] for p in glob.glob(a)]
    Xr = yr = None
    if paths:
        Xr, yr = load_recordings(paths)
        hold = rng.random(len(Xr)) < 0.2
        print(f"{len(Xr)} recorded samples from {len(paths)} files, {hold.sum()} held back for testing")
        X = np.concatenate([X, Xr[~hold]])
        y = np.concatenate([y, yr[~hold]])
        w = np.concatenate([w, np.full((~hold).sum(), 5.0, np.float32)])
        Xr, yr = Xr[hold], yr[hold]

    mu, sd = X.mean(0), X.std(0) + 1e-6
    params = mlp_train((X - mu) / sd, y, w)
    confusion(params, (Xs[test] - mu) / sd, ys[test], "synthetic test set")
    if Xr is not None and len(Xr):
        confusion(params, (Xr - mu) / sd, yr, "YOUR held-back recordings")

    out = {"classes": CLASSES, "mp_idx": MP_IDX, "mu": mu.tolist(), "sd": sd.tolist(),
           "layers": [[p.tolist() for p in params[i:i + 2]] for i in range(0, len(params), 2)]}
    json.dump(out, open("model.json", "w"))
    print("\nwrote model.json")
