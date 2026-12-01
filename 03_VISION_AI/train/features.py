"""Pose -> model input. The phone page (vanta.js, poseFeatures) does exactly the same maths."""
import numpy as np

# order of the 13 keypoints (MediaPipe pose indices 0, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28)
MP_IDX = [0, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28]
N_FEAT = 13 * 2 + 3


def features(k):
    """k: (13, 2) pixel coords, y down. Returns N_FEAT floats."""
    k = np.asarray(k, np.float32)
    hip = (k[7] + k[8]) / 2
    sh = (k[1] + k[2]) / 2
    span = np.maximum(np.ptp(k, 0), 1e-3)
    scale = span.max()
    rel = (k - hip) / scale
    t = sh - hip
    t = t / (np.linalg.norm(t) + 1e-6)
    aspect = span[1] / (span[0] + span[1])
    return np.concatenate([rel.ravel(), t, [aspect]]).astype(np.float32)
