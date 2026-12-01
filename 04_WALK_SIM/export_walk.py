"""Turn the trained brains into walk_net.h for the robot.

    python export_walk.py

Reads vanta_brain.npy (six legs) and vanta_brain_no_RL.npy (rear-left leg missing) from this folder and
writes walk_net.h next to the sketch. Then upload vanta_hexapod_pad again.
"""
import os
import numpy as np
from vanta_sim import HIDDEN, N_PARAMS

here = os.path.dirname(os.path.abspath(__file__))
out = os.path.join(here, "..", "vanta_hexapod_pad", "walk_net.h")
text = f"// written by train/export_walk.py. Layout: w1[{HIDDEN}][4], b1[{HIDDEN}], w2[18][{HIDDEN}], b2[18]\n#define WALK_H {HIDDEN}\n"
for name, file in (("WALK6", "vanta_brain.npy"), ("WALK_NO_RL", "vanta_brain_no_RL.npy")):
    brain = np.load(os.path.join(here, file))
    assert brain.shape == (N_PARAMS,), file
    rows = [", ".join(f"{v:.5f}f" for v in brain[i:i + 8]) for i in range(0, N_PARAMS, 8)]
    text += f"const float {name}[{N_PARAMS}] = {{\n  " + ",\n  ".join(rows) + "};\n"
open(out, "w").write(text)
print("wrote", os.path.normpath(out))
