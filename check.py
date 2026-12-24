"""Fit checks: interference, assembly path, plug clearance and mesh validity."""
import sys
from pathlib import Path

import trimesh

from case import *


def vol(a, b):
    r = a & b
    if r is None:
        return 0.0
    return sum(s.volume for s in (r.solids() if hasattr(r, "solids") else r))


base, lid, fan = make_base(), make_lid(), make_fan()
board = make_board()
fails = 0


def check(label, value, limit=0.01):
    global fails
    bad = value > limit
    fails += bad
    if bad or "total" in label:
        print("FAIL" if bad else "ok  ", label, round(value, 3))


for lname, l in (("lid", lid),):
    check(f"{lname} vs base total", vol(l, base))
    for n, b in board.items():
        # raising the lid / lowering the board must be collision-free along the whole path
        for dz in (0, 1, 3, 6, 12):
            check(f"{lname} +{dz} vs {n}", vol(Pos(0, 0, dz) * l, b))
for n, b in board.items():
    for dz in (0, 1, 3, 6):
        check(f"base vs {n} +{dz}", vol(base, Pos(0, 0, dz) * b))

plugs = {
    "type-c overmold": box(-20, -1.0, 33.4, 45.4, TOP - 1.7, TOP + 4.9),
    "hdmi overmold": box(26.8, 47.7, -30, -1.9, TOP - 2.3, TOP + 8.5),
    "hdmi shell": box(30.2, 44.3, -10, 0, TOP + 0.6, TOP + 5.6),
    "audio overmold": Pos(AUDIO_X, -12, TOP + AUDIO_Z) * Rot(90, 0, 0) * Cylinder(5.2, 19),
    "tf card": box(-2, 10, 18, 29, PCB_Z - 1.6, PCB_Z - 0.6),
    "gpio plug": box(8.2, 41.8, 49.2, 54.9, TOP + 3, TOP + 40),
}
for n, p in plugs.items():
    for pn, part in (("base", base), ("lid", lid)):
        check(f"{n} vs {pn}", vol(p, part))

check("fan vs lid", vol(fan, lid))
for n, b in board.items():
    for dz in (0, 1, 3, 6, 12):     # the fan travels with the lid
        check(f"fan +{dz} vs {n}", vol(Pos(0, 0, dz) * fan, b))
# Countersunk fan screws, 16 mm long, with nuts under the fan. The M3 head (5.5 mm) must sit flush;
# the tip is taken 0.6 mm lower because a smaller M2.5 head sinks deeper into the same countersink.
for x, y in fan_holes():
    screw = (cyl(x, y, HEIGHT - 0.6 - 16, HEIGHT - 0.3, 3.0)
             + Pos(x, y, HEIGHT - 0.25 - 0.625) * Cone(1.5, 2.75, 1.25)
             + cyl(x, y, HEIGHT - 0.25, HEIGHT, 5.5)
             + cyl(x, y, CEIL - FAN_H - 2.5, CEIL - FAN_H, 6.4))
    check("fan screw vs lid", vol(screw, lid))
    for n, b in board.items():
        check(f"fan screw vs {n}", vol(screw, b))
# Every vent cell must be open right through, not blocked by a post or rib
for name, (plane, cells) in vent_layouts().items():
    part = base if name == "floor" else lid
    # reaches deeper than the cutter, so a post or rib right behind a cell is caught
    check(f"vents {name} blocked, total", sum(vol(c, part) for c in hex_prisms(plane, cells, WALL + 1.2)))

for f, bodies in (("base", 1), ("lid", 1), ("feet_x4", 4)):
    m = trimesh.load(Path(__file__).parent / "out" / f"{f}.stl")
    ok = m.is_watertight and m.body_count == bodies and abs(m.bounds[0][2]) < 1e-3
    fails += not ok
    print("ok  " if ok else "FAIL", f, "watertight" if m.is_watertight else "leaky",
          "bodies", m.body_count, "size", m.extents.round(1).tolist())
print("ALL OK" if not fails else f"{fails} FAILED")
sys.exit(bool(fails))
