"""Pack the assembled case into model.js for the 3D preview and copy the STLs for download.

Run case.py first.

A plain script instead of STL files: a page opened from disk may not fetch() its neighbours.
Vertices are int16 in 0.005 mm steps around CENTRE, indices are uint32, both base64.
"""
import base64
import json
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np
import trimesh

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from case import *

CENTRE, STEP = np.array([42.5, 28.0, 11.0]), 0.005
DARK, METAL = "#26262a", "#c3c7cc"
COLOURS = {"pcb": "#1c62b7", **dict.fromkeys(("usb3", "rj45", "usb2", "hdmi", "typec", "tf"), METAL)}


def fan_with_blades():
    f, (x, y) = make_fan(), FAN_POS
    for i in range(7):
        f += (Pos(x, y, CEIL - FAN_H / 2) * Rot(0, 0, i * 360 / 7) * Pos(10, 0, 0)
              * Rot(35, 0, 0) * Box(7, 8, 1))
    return f


def pack(shape, group, colour):
    with tempfile.TemporaryDirectory() as d:
        export_stl(shape, d + "/m.stl", tolerance=0.03, angular_tolerance=0.15)
        m = trimesh.load(d + "/m.stl")
    q = np.round((m.vertices - CENTRE) / STEP)
    assert abs(q).max() < 32767
    return {"group": group, "colour": colour, "tris": len(m.faces),
            "v": base64.b64encode(q.astype("<i2").tobytes()).decode(),
            "i": base64.b64encode(m.faces.astype("<u4").tobytes()).decode()}


feet = Compound([Pos(x, y, 0) * make_foot() for x, y in HOLES])
parts = [pack(make_lid(), "lid", "#f7f2ea"), pack(fan_with_blades(), "fan", "#46403b"),
         pack(make_base(), "base", "#3a332e"), pack(feet, "feet", "#3a332e")]
parts += [pack(s, "board", COLOURS.get(n, DARK)) for n, s in make_board().items()]
(HERE / "model.js").write_text("window.CASE_MODEL=" + json.dumps({"step": STEP, "parts": parts}) + ";\n")
(HERE / "stl").mkdir(exist_ok=True)
for name in ("base", "lid", "feet_x4"):
    shutil.copy(HERE.parent / "out" / f"{name}.stl", HERE / "stl")
print(sum(p["tris"] for p in parts), "triangles,", (HERE / "model.js").stat().st_size // 1024, "KB")
