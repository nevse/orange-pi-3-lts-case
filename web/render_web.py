"""Transparent product shots for the landing page (needs pyvista and pillow)."""
import sys
import tempfile
from pathlib import Path

import pyvista as pv
from PIL import Image

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from case import *

LID, BASE, FEET, FAN, PCB = "#fbf7f0", "#2b2622", "#2b2622", "#3a3531", "#1c62b7"
COL = {"pcb": PCB, "gpio": "#1b1b1b", "uart": "#1b1b1b", "audio": "#1b1b1b", "ir": "#1b1b1b",
       "soc": "#26262a", "button": "#1b1b1b"}


def mesh(shape):
    with tempfile.TemporaryDirectory() as d:
        export_stl(shape, d + "/m.stl", tolerance=0.02, angular_tolerance=0.1)
        return pv.read(d + "/m.stl")


def fan_with_blades():
    f = make_fan()
    x, y = FAN_POS
    for i in range(7):
        f += Pos(x, y, CEIL - FAN_H / 2) * Rot(0, 0, i * 360 / 7) * Pos(10, 0, 0) * Rot(35, 0, 0) * Box(7, 8, 1)
    return f


base, lid, fan = mesh(make_base()), mesh(make_lid()), mesh(fan_with_blades())
feet = mesh(Compound([Pos(x, y, 0) * make_foot() for x, y in HOLES]))
board = {n: mesh(s) for n, s in make_board().items()}


def shot(name, dz, direction, size, parallel=False):
    p = pv.Plotter(off_screen=True, window_size=size, lighting="none")
    for pos, k in (((-60, -200, 260), .75), ((220, -120, 90), .5), ((-200, 100, 60), .3)):
        p.add_light(pv.Light(position=pos, focal_point=(42, 28, 12), intensity=k))
    p.enable_anti_aliasing("ssaa")

    def add(m, z, c):
        m = m.translate((0, 0, z), inplace=False)
        p.add_mesh(m, color=c, ambient=.22, diffuse=.85, specular=.12)
        p.add_mesh(m.extract_feature_edges(35), color="#14100d", line_width=1.6, opacity=.55)

    parts = {"lid": [(lid, LID)], "fan": [(fan, FAN)], "base": [(base, BASE)], "feet": [(feet, FEET)],
             "pcb": [(m, COL.get(n, "#c3c7cc")) for n, m in board.items()]}
    for n, z in dz.items():
        for m, c in parts[n]:
            add(m, z, c)
    c = (42, 28, 12)
    p.camera_position = [tuple(a + b for a, b in zip(c, direction)), c, (0, 0, 1)]
    if parallel:
        p.enable_parallel_projection()
    p.reset_camera()
    img = Image.fromarray(p.screenshot(transparent_background=True, return_img=True))
    p.close()
    box = img.getbbox()
    img = img.crop(box)
    img.save(HERE / "img" / f"{name}.webp", quality=88)
    print(name, img.size)


closed = dict(lid=0, fan=0, pcb=0, base=0, feet=0)
shot("hero", closed, (125, -150, 105), (1800, 1400))
shot("exploded", dict(lid=68, fan=36, pcb=0, base=-34, feet=-54), (110, -150, 62), (1500, 1900), True)
shot("inside", dict(lid=0, fan=0), (70, -110, -150), (1500, 1200))
shot("ports", closed, (-150, -120, 70), (1500, 1100))
