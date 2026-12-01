"""Synthetic training poses for VANTA's posture model.

Builds random 3D stick figures (standing, sitting, lying, arm up), puts a camera anywhere from
8 cm off the floor (VANTA's eye level) up to head height, projects the joints to a 640x480 image
the way the OV5640 sees it, and saves the 2D keypoints. features.py turns those into model inputs,
exactly like the phone page does with MediaPipe's landmarks.

Real recordings from the phone page are better; this is so the model works on day one.
"""
import numpy as np

CLASSES = ["standing", "sitting", "lying", "arm_up"]
W, H, HFOV = 640, 480, 66.0
# MediaPipe pose indices we use: nose, shoulders, elbows, wrists, hips, knees, ankles
JOINTS = ["nose", "l_sh", "r_sh", "l_el", "r_el", "l_wr", "r_wr", "l_hip", "r_hip", "l_kn", "r_kn", "l_an", "r_an"]
rng = np.random.default_rng(0)


def unit(v):
    return v / np.linalg.norm(v)


def rot(axis, ang):
    axis = unit(axis)
    k = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return np.eye(3) + np.sin(ang) * k + (1 - np.cos(ang)) * k @ k


def limb(start, up, side, fwd, elev, azim, bend, l1, l2, bend_toward):
    """elev 0 = straight down the body, 90 = out sideways/forwards, 180 = straight up."""
    e, a = np.radians(elev), np.radians(azim)
    d1 = unit(-np.cos(e) * up + np.sin(e) * (np.cos(a) * side + np.sin(a) * fwd))
    axis = np.cross(d1, bend_toward)
    if np.linalg.norm(axis) < 1e-3:
        axis = side
    d2 = rot(axis, np.radians(bend)) @ d1
    mid = start + d1 * l1
    return mid, mid + unit(d2) * l2


def figure(cls):
    s = rng.uniform(0.85, 1.12)                       # body size (kids to tall adults)
    torso, shw, hipw = 0.52 * s, 0.38 * s, 0.26 * s
    ua, fa, th, sh = 0.30 * s, 0.30 * s, 0.45 * s, 0.44 * s
    up, side, fwd = np.array([0, 0, 1.0]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0])

    lean = rng.normal(0, 6)
    if cls == "sitting":
        lean = rng.uniform(-25, 20)
    R = rot(side, np.radians(lean))
    u, f = R @ up, R @ fwd
    hip_c = np.zeros(3)
    sh_c = hip_c + u * torso
    nose = sh_c + u * 0.2 * s + f * 0.08 * s + rng.normal(0, 0.02, 3)
    pts = {"nose": nose}

    arm_up = cls == "arm_up"
    raise_both = arm_up and rng.random() < 0.4
    raise_side = rng.choice([-1, 1])
    for k, sgn in (("l", -1), ("r", 1)):
        sh_p = sh_c + side * sgn * shw / 2
        if arm_up and (raise_both or sgn == raise_side):
            elev, azim, bend = rng.uniform(130, 185), rng.uniform(-40, 60), rng.uniform(-10, 60)
        elif cls == "lying":
            elev, azim, bend = rng.uniform(0, 150), rng.uniform(-90, 90), rng.uniform(0, 120)
        else:
            elev, azim, bend = rng.uniform(0, 70), rng.uniform(-30, 90), rng.uniform(0, 110)
        el, wr = limb(sh_p, u, side * sgn, f, elev, azim, bend, ua, fa, f)
        pts[f"{k}_sh"], pts[f"{k}_el"], pts[f"{k}_wr"] = sh_p, el, wr

    sitting_kind = rng.choice(["chair", "floor", "kneel"]) if cls == "sitting" else None
    for k, sgn in (("l", -1), ("r", 1)):
        hp = hip_c + side * sgn * hipw / 2
        if cls in ("standing", "arm_up"):
            if arm_up and rng.random() < 0.3:          # waving while sitting on a chair
                elev, bend = rng.uniform(70, 100), rng.uniform(70, 100)
            else:
                elev, bend = rng.normal(0, 12), rng.uniform(0, 25)   # walking/standing
        elif sitting_kind == "chair":
            elev, bend = rng.uniform(70, 100), rng.uniform(60, 110)
        elif sitting_kind == "floor":
            elev, bend = rng.uniform(70, 100), rng.uniform(0, 140)
        elif sitting_kind == "kneel":
            elev, bend = rng.uniform(-10, 30), rng.uniform(90, 150)
        else:                                          # lying: straight, bent, curled up
            elev, bend = rng.choice([rng.uniform(-10, 20), rng.uniform(20, 120)]), rng.uniform(0, 130)
        leg_up = up if cls == "sitting" else u   # sitting: legs hang from the seat, not from the leaning torso
        kn, an = limb(hp, leg_up, side * sgn, fwd, elev, rng.uniform(-15, 15), bend, th, sh, -fwd)
        pts[f"{k}_hip"], pts[f"{k}_kn"], pts[f"{k}_an"] = hp, kn, an

    P = np.array([pts[j] for j in JOINTS])
    # place the body in the room
    if cls == "lying":
        roll = rng.uniform(0, 2 * np.pi)                # on the back, front or side
        Rb = rot(np.array([0, 1.0, 0]), np.radians(rng.uniform(80, 100))) @ rot(up, roll)
        P = (Rb @ P.T).T
        P[:, 2] -= P[:, 2].min() - 0.03
    else:
        P[:, 2] -= P[:, 2].min() - 0.06                # lowest joint (ankle or knee) just above the floor
    yaw = rng.uniform(0, 2 * np.pi)
    P = (rot(up, yaw) @ P.T).T
    return P


def project(P):
    """Returns pixel keypoints (13x2) or None if the person isn't on screen."""
    robot = rng.random() < 0.65
    ch = rng.uniform(0.08, 0.35) if robot else rng.uniform(0.35, 1.7)
    dist, az = rng.uniform(1.0, 6.0), rng.uniform(0, 2 * np.pi)
    cam = np.array([np.cos(az) * dist, np.sin(az) * dist, ch])
    target = P.mean(0)
    look = unit(target - cam)
    yaw = np.arctan2(look[1], look[0]) + np.radians(rng.normal(0, 12))
    pitch = np.radians(rng.normal(10, 6)) if robot else np.arcsin(look[2])
    fwd = np.array([np.cos(yaw) * np.cos(pitch), np.sin(yaw) * np.cos(pitch), np.sin(pitch)])
    right = unit(np.cross(fwd, [0, 0, 1.0]))
    down = np.cross(fwd, right)
    rel = P - cam
    z = rel @ fwd
    if (z < 0.3).any():
        return None
    fpx = W / 2 / np.tan(np.radians(HFOV / 2))
    u = W / 2 + fpx * (rel @ right) / z
    v = H / 2 + fpx * (rel @ down) / z
    inside = (u > -20) & (u < W + 20) & (v > -20) & (v < H + 20)
    if inside.sum() < 10:
        return None
    k = np.stack([u, v], 1)
    if rng.random() < 0.5:                             # some phones/mounts mirror the picture
        k[:, 0] = W - k[:, 0]
        k = k[[0, 2, 1, 4, 3, 6, 5, 8, 7, 10, 9, 12, 11]]
    span = np.ptp(k, 0).max()
    return k + rng.normal(0, 0.015 * span, k.shape)


def make(n_per_class=20000):
    X, y = [], []
    for ci, c in enumerate(CLASSES):
        got = 0
        while got < n_per_class:
            k = project(figure(c))
            if k is None:
                continue
            X.append(k)
            y.append(ci)
            got += 1
    return np.array(X, np.float32), np.array(y)


if __name__ == "__main__":
    X, y = make()
    np.savez_compressed("synthetic_poses.npz", X=X, y=y)
    print("saved", X.shape, np.bincount(y))
