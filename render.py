"""Render preview images into out/ (needs pyvista)."""
import tempfile
from pathlib import Path

import pyvista as pv

from case import *

OUTDIR = Path(__file__).parent / "out"
COL = {"pcb": "#1f5fa8", "gpio": "#222222", "uart": "#222222", "audio": "#222222",
       "ir": "#222222", "soc": "#333333", "button": "#222222"}


def mesh(shape):
    with tempfile.TemporaryDirectory() as d:
        export_stl(shape, d + "/m.stl", tolerance=0.05, angular_tolerance=0.2)
        return pv.read(d + "/m.stl")


base, lid, fan = mesh(make_base()), mesh(make_lid()), mesh(make_fan())
feet = mesh(Compound([Pos(x, y, 0) * make_foot() for x, y in HOLES]))
board = {n: mesh(s) for n, s in make_board().items()}
ORANGE, GREY = "#f08a24", "#d9d9d9"
C = (42, 28, 12)


def shot(name, items, direction, zoom=1.0):
    p = pv.Plotter(off_screen=True, window_size=(1000, 720))
    p.set_background("white")
    p.enable_anti_aliasing("ssaa")
    for m, dz, col in items:
        m = m.translate((0, 0, dz), inplace=False)
        p.add_mesh(m, color=col, smooth_shading=False, specular=0.1)
        p.add_mesh(m.extract_feature_edges(30), color="#333333", line_width=1)
    p.camera_position = [tuple(c + d for c, d in zip(C, direction)), C, (0, 0, 1)]
    p.reset_camera()
    p.camera.zoom(1.25 * zoom)
    p.screenshot(str(OUTDIR / f"{name}.png"))
    p.close()


pcb = [(m, 0, COL.get(n, "#b8bcc2")) for n, m in board.items()]
closed = [(base, 0, GREY), (feet, 0, "#444444"), (lid, 0, ORANGE), (fan, 0, "#333333")] + pcb
shot("exploded", [(feet, -36, "#444444"), (base, -24, GREY), (fan, 18, "#555555"), (lid, 42, ORANGE)] + pcb,
     (120, -140, 80), 0.85)
shot("front_right", closed, (130, -130, 80))
shot("back_left", closed, (-130, 130, 80))
shot("front_left", closed, (-130, -110, 60))
shot("bottom", closed, (-80, -100, -140))
shot("lid_inside", [(lid, 0, ORANGE), (fan, 0, "#555555")], (90, -110, -140))
shot("top", closed, (40, -60, 170))
shot("base_only", [(base, 0, GREY)], (90, -110, 130))
