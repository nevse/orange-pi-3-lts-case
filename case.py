"""Parametric two-part enclosure for the Orange Pi 3 LTS (PCB rev. V1.4), built with build123d.

Units: mm. Origin: lower-left PCB corner in XY (HDMI side = low Y, USB/RJ45 side = high X),
outer bottom face of the case at Z = 0. Heights in the connector table are above the PCB top.

XY positions come from the vendor DXF (orange_pi_3_Lts-V1_4_top/bottom.dxf). The DXF has no
heights; those were cross-checked against an existing printed case, see README.md.
"""
from functools import cache
from math import sqrt
from pathlib import Path

from build123d import *

# ---------------------------------------------------------------- parameters
PCB_L, PCB_W, PCB_T, PCB_R = 85.0, 56.0, 1.6, 3.0
HOLES = [(2.94, 2.89), (82.05, 2.89), (2.94, 53.0), (82.05, 53.0)]

GAP = 0.5            # PCB edge to inner wall
WALL = 2.2
FLOOR = 2.0
ROOF = 2.0
STANDOFF = 4.0       # room under the PCB (TF slot, through-hole pins)
HEADROOM = 17.5      # PCB top to lid ceiling (dual USB is about 16)

SCREW_CLEAR = 3.4    # M3 countersunk, inserted from below
SCREW_HEAD = 6.4
SCREW_PILOT = 2.5    # M3 cuts its own thread in the lid posts
PILOT_DEPTH = 12.0
POST_D = 6.0

TONGUE_T, TONGUE_H, TONGUE_CLEAR = 1.0, 1.5, 0.2
POCKET_DEPTH = 1.2   # recess in the outer wall for plug overmolds

FAN_SIZE, FAN_PITCH, FAN_H = 30.0, 24.0, 10.0   # sits inside, flush under the roof

FAN_SCREW_CLEAR, FAN_SCREW_HEAD = 3.3, 5.9     # countersink in the roof, fits M3 and M2.5
FAN_PAD = 8.8                   # solid ring around each fan screw

HEX_AF, HEX_WEB = 5.0, 1.2      # honeycomb cell across flats, rib between cells
HEX_FRAME = 1.6                 # solid margin the honeycomb leaves around connectors and slots
HEX_MIN = 0.15                  # drop clipped cells smaller than this share of a whole one
FOOT_D, FOOT_H = 9.0, 5.0       # printed feet: the floor grille needs an air gap
SOC = (49.8, 26.9)   # centre of the Allwinner H6
FAN_POS = (SOC[0], SOC[1] + 1.5)   # shifted so the fan nuts clear the audio jack

# ---------------------------------------------------------------- derived
PCB_Z = FLOOR + STANDOFF
TOP = PCB_Z + PCB_T              # PCB top face
SPLIT = TOP - 0.3                # base/lid parting plane
CEIL = TOP + HEADROOM
HEIGHT = CEIL + ROOF
OUT = GAP + WALL                 # PCB edge to outer wall

# Openings as (x0, x1, y0, y1, z0, z1), z above PCB top.
FAR = 12.0
X_IN, X_OUT = PCB_L - 1, PCB_L + FAR
OPENINGS = {
    "usb3":  (X_IN, X_OUT, 6.2, 21.0, 0, 16.6),
    "rj45":  (X_IN, X_OUT, 24.2, 40.9, 0, 14.3),
    "usb2":  (X_IN, X_OUT, 42.2, 50.5, 0, 14.8),
    "hdmi":  (29.2, 45.3, -FAR, 1, 0, 6.8),
    "ir":    (62.0, 69.4, PCB_W - 1, PCB_W + FAR, 0, 8.9),
    "typec": (-FAR, 1, 32.9, 45.9, -2.1, 5.4),   # sized for the plug overmold
}
HDMI_POCKET = (26.2, 48.3, -FAR, -OUT + POCKET_DEPTH, -2.9, 9.1)
AUDIO_X, AUDIO_Z, AUDIO_D, AUDIO_POCKET_D = 64.7, 2.9, 7.2, 11.0
BUTTON_Y, BUTTON_Z, BUTTON_D = 10.35, 2.8, 4.0
GPIO_SLOT = (7.8, 42.2, 48.8, 55.3)


# ---------------------------------------------------------------- helpers
def box(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def cyl(x, y, z0, z1, d):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(d / 2, z1 - z0)


def slab(offset, z0, z1):
    """Rounded PCB outline grown by `offset`, between two heights."""
    sk = RectangleRounded(PCB_L + 2 * offset, PCB_W + 2 * offset, PCB_R + offset)
    return Pos(PCB_L / 2, PCB_W / 2, z0) * extrude(sk, z1 - z0)


def honeycomb(u0, u1, v0, v1, rects=(), circles=(), origin=None):
    """Continuous honeycomb inside a rounded rectangle, trimmed smoothly around obstacles.

    Cells that meet an obstacle are cut by its outline instead of being dropped, so the grid
    flows around round pads and rounded frames. Returns the 2D faces of the cells.
    rects: (u0, u1, v0, v1), padded by HEX_FRAME; circles: (u, v, r), r is the solid pad.
    Cells have a vertex along V, so on vertical walls they print without supports.
    """
    pitch, row = HEX_AF + HEX_WEB, (HEX_AF + HEX_WEB) * sqrt(3) / 2
    ou, ov = origin or ((u0 + u1) / 2, (v0 + v1) / 2)

    def rounded(a, b, c, d, radius):
        return Pos((a + b) / 2, (c + d) / 2) * RectangleRounded(b - a, d - c, radius)

    f = HEX_FRAME
    region = rounded(u0, u1, v0, v1, 2.5)
    for a, b, c, d in rects:
        region -= rounded(a - f, b + f, c - f, d + f, f + 0.4)
    for u, v, rad in circles:
        region -= Pos(u, v) * Circle(rad)

    cell = RegularPolygon(HEX_AF / sqrt(3), 6, rotation=90)
    faces = []
    for j in range(int((v0 - ov) / row) - 2, int((v1 - ov) / row) + 3):
        for i in range(int((u0 - ou) / pitch) - 2, int((u1 - ou) / pitch) + 3):
            cut = Pos(ou + (i + (j % 2) / 2) * pitch, ov + j * row) * cell & region
            if cut is not None:
                faces += [q for q in cut.faces() if q.area >= HEX_MIN * cell.area]
    return faces


def hex_prisms(plane, faces, depth):
    """Prisms over the cell faces, `depth` to each side of `plane`."""
    return [extrude(plane * q, depth, both=True) for q in faces]


def fan_holes():
    h = FAN_PITCH / 2
    return [(FAN_POS[0] + a * h, FAN_POS[1] + b * h) for a in (-1, 1) for b in (-1, 1)]


@cache
def vent_layouts():
    """name -> (plane, cell faces). U, V are the in-plane coordinates."""
    z0, z1 = SPLIT + TONGUE_H + TONGUE_CLEAR + 1.0, CEIL - 0.5
    m = 0.8     # frame along the inner edge of the roof and the floor

    def pads(points, radius):
        return [(x, y, radius) for x, y in points]

    return {
        "roof": (Plane.XY.offset(CEIL + ROOF / 2), honeycomb(
            m, PCB_L - m, m, PCB_W - m, [GPIO_SLOT],
            pads(HOLES, 4.4) + pads(fan_holes(), FAN_PAD / 2), origin=FAN_POS)),
        "floor": (Plane.XY.offset(FLOOR / 2), honeycomb(
            m, PCB_L - m, m, PCB_W - m, [(-9, 2.0, 16.0, 31.6)], pads(HOLES, 5.4))),
        "gpio wall": (Plane((0, PCB_W + OUT, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0)), honeycomb(
            6, PCB_L - 6, z0, z1, [(62.0, 69.4, 0, TOP + 8.9)])),
        "hdmi wall": (Plane((0, -OUT, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0)), honeycomb(
            6, PCB_L - 6, z0, z1, [(26.2, 48.3, 0, TOP + 9.1)],
            [(AUDIO_X, TOP + AUDIO_Z, AUDIO_POCKET_D / 2 + HEX_FRAME)])),
        "type-c wall": (Plane((-OUT, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)), honeycomb(
            6, PCB_W - 6, z0, z1, [(32.9, 45.9, 0, TOP + 5.4)],
            [(BUTTON_Y, TOP + BUTTON_Z, BUTTON_D / 2 + HEX_FRAME)])),
    }


def vents(*names):
    # Wall planes lie on the outer face: long enough to pierce the wall, short of the posts.
    return [prism for n in names for prism in hex_prisms(*vent_layouts()[n], WALL + 0.4)]


def solid(shape):
    """Fail loudly when a boolean leaves loose fragments."""
    parts = shape.solids()
    assert len(parts) == 1, f"expected one solid, got {len(parts)}: {[p.volume for p in parts]}"
    return parts[0]


# ---------------------------------------------------------------- shared cutters
def connector_cuts():
    cuts = []
    for x0, x1, y0, y1, z0, z1 in OPENINGS.values():
        # Reach down to the parting plane so the lid can be lowered over the connectors.
        cuts.append(box(x0, x1, y0, y1, min(TOP + z0, SPLIT), TOP + z1))
    x0, x1, y0, y1, z0, z1 = HDMI_POCKET
    cuts.append(box(x0, x1, y0, y1, TOP + z0, TOP + z1))

    along_y = Rot(90, 0, 0)
    cuts.append(Pos(AUDIO_X, -5, TOP + AUDIO_Z) * along_y * Cylinder(AUDIO_D / 2, 12))
    cuts.append(box(AUDIO_X - AUDIO_D / 2, AUDIO_X + AUDIO_D / 2, -11, 1, SPLIT, TOP + AUDIO_Z))
    cuts.append(Pos(AUDIO_X, -OUT + POCKET_DEPTH - 5, TOP + AUDIO_Z) * along_y
                * Cylinder(AUDIO_POCKET_D / 2, 10))

    cuts.append(Pos(-3, BUTTON_Y, TOP + BUTTON_Z) * Rot(0, 90, 0) * Cylinder(BUTTON_D / 2, 8))
    cuts.append(box(-GAP - 0.8, 1, BUTTON_Y - BUTTON_D / 2, BUTTON_Y + BUTTON_D / 2,
                    SPLIT, TOP + BUTTON_Z))
    return cuts


def tongue(clear=0.0):
    """Alignment tongue on the base rim; with clearance it is the groove in the lid."""
    ring = (slab(GAP + TONGUE_T + clear, SPLIT - 0.01, SPLIT + TONGUE_H + clear)
            - slab(GAP - (0.01 if clear else 0), SPLIT - 1, SPLIT + TONGUE_H + 1))
    m = 1.5 - clear     # keep the joint away from every opening
    z = (SPLIT - 2, SPLIT + 5)
    keep_out = [
        box(80, 95, 6.2 - m, 60, *z),                          # USB3, RJ45, USB2, corner
        box(26.2 - m, 48.3 + m, -5, 4, *z),                    # HDMI
        box(AUDIO_X - 5.5 - m, AUDIO_X + 5.5 + m, -5, 4, *z),  # audio
        box(62.0 - m, 69.4 + m, 52, 60, *z),                   # IR
        box(-5, 4, 32.9 - m, 45.9 + m, *z),                    # Type-C
        box(-5, 4, BUTTON_Y - 2 - m, BUTTON_Y + 2 + m, *z),    # power button
    ]
    return ring - keep_out


# ---------------------------------------------------------------- parts
def make_base():
    outer = slab(OUT, 0, SPLIT)
    outer = chamfer(outer.faces().sort_by(Axis.Z)[0].edges(), 0.8)
    body = outer - slab(GAP, FLOOR, SPLIT + 1)
    for x, y in HOLES:
        body += cyl(x, y, FLOOR - 0.5, FLOOR + 2, 8.4) & slab(OUT - 1, 0, SPLIT)
        body += cyl(x, y, FLOOR, PCB_Z, POST_D)
    body += tongue()

    cuts = connector_cuts()
    cuts += [cyl(x, y, -1, PCB_Z + 1, SCREW_CLEAR) for x, y in HOLES]
    # TF card: open through the wall and the floor edge so a fingertip reaches the card.
    cuts.append(box(-FAR, 2.0, 16.0, 31.6, -1, PCB_Z + 0.2))
    return solid(body - cuts - vents("floor"))


def make_foot():
    """Clamped under each corner by the case screw; the top face (Z = 0) touches the floor."""
    cone_h = (SCREW_HEAD - SCREW_CLEAR) / 2
    foot = cyl(0, 0, -FOOT_H, 0, FOOT_D)
    foot = chamfer(foot.edges().sort_by(Axis.Z)[0], 0.4)
    foot -= cyl(0, 0, -FOOT_H - 1, 1, SCREW_CLEAR)
    foot -= cyl(0, 0, -FOOT_H - 1, -FOOT_H + 0.6, SCREW_HEAD)
    foot -= Pos(0, 0, -FOOT_H + 0.6 + cone_h / 2) * Cone(SCREW_HEAD / 2, SCREW_CLEAR / 2, cone_h)
    return solid(foot)


def make_fan():
    """Fan envelope for checks and renders."""
    f = Pos(*FAN_POS, CEIL - FAN_H / 2) * Box(FAN_SIZE, FAN_SIZE, FAN_H)
    f -= cyl(*FAN_POS, CEIL - FAN_H - 1, CEIL + 1, FAN_SIZE - 2)
    f += cyl(*FAN_POS, CEIL - FAN_H + 0.5, CEIL - 0.5, 14)
    return f


def make_lid():
    outer = slab(OUT, SPLIT, HEIGHT)
    outer = chamfer(outer.faces().sort_by(Axis.Z)[-1].edges(), 0.8)
    body = outer - slab(GAP, SPLIT - 1, CEIL)
    for x, y in HOLES:
        body += cyl(x, y, TOP + 0.1, CEIL + 0.5, POST_D)

    cuts = connector_cuts() + [tongue(TONGUE_CLEAR)]
    cuts += [cyl(x, y, TOP - 1, TOP + 0.1 + PILOT_DEPTH, SCREW_PILOT) for x, y in HOLES]
    # The vertical USB2 connector sits close to one post: flatten that post.
    cuts.append(box(73, X_OUT, 42.2, 50.5, SPLIT, TOP + 14.8))
    zz = (CEIL - 1, HEIGHT + 1)
    cuts.append(box(*GPIO_SLOT, *zz))
    cone_h = (FAN_SCREW_HEAD - FAN_SCREW_CLEAR) / 2
    for x, y in fan_holes():
        cuts.append(cyl(x, y, *zz, FAN_SCREW_CLEAR))
        cuts.append(cyl(x, y, HEIGHT - 0.2, HEIGHT + 1, FAN_SCREW_HEAD))
        cuts.append(Pos(x, y, HEIGHT - 0.2 - cone_h / 2)
                    * Cone(FAN_SCREW_CLEAR / 2, FAN_SCREW_HEAD / 2, cone_h))
    return solid(body - cuts - vents("roof", "gpio wall", "hdmi wall", "type-c wall"))


def make_board():
    """Simplified board used for interference checks and renders, not for printing."""
    b = slab(0, PCB_Z, TOP)
    for x, y in HOLES:
        b -= cyl(x, y, 0, 20, 3.0)
    t = TOP
    return {
        "pcb": b,
        "usb3": box(74.5, 88.6, 7.2, 20.0, t, t + 16.0),
        "rj45": box(67.65, 89.2, 24.8, 40.4, t, t + 13.6),
        "usb2": box(74.7, 88.6, 42.7, 49.95, t, t + 14.2),
        "hdmi": box(29.7, 44.8, -1.8, 7, t, t + 6.2),
        "audio": box(61.6, 67.8, 0, 11.9, t, t + 5.2)
                 + Pos(AUDIO_X, -1, t + AUDIO_Z) * Rot(90, 0, 0) * Cylinder(2.9, 2.2),
        "typec": box(-0.9, 7.7, 34.9, 43.9, t, t + 3.3),
        "button": box(1.3, 4.3, 7.9, 12.7, t, t + 4.5)
                  + box(-0.8, 1.3, 9.1, 11.6, t + 1.8, t + 3.8),
        "ir": box(62.3, 69.1, 50.7, 55.9, t, t + 8.0) + box(63.5, 67.8, 55.9, 57.0, t + 2, t + 8),
        "gpio": box(8.55, 41.5, 49.5, 54.6, t, t + 8.6),
        "uart": box(18.3, 25.9, 1.3, 3.9, t, t + 8.6),
        "soc": box(42.1, 57.5, 19.2, 34.6, t, t + 1.3),
        "tf": box(-0.2, 14.5, 16.3, 31.2, PCB_Z - 2.0, PCB_Z),
    }


def main():
    out = Path(__file__).parent / "out"
    out.mkdir(exist_ok=True)
    base, lid, foot = make_base(), make_lid(), make_foot()
    flip = Pos(0, PCB_W, HEIGHT) * Rot(180, 0, 0)      # the lid prints roof-down
    feet = Compound([Pos(i * 14, 0, 0) * Rot(180, 0, 0) * foot for i in range(4)])
    for name, part, printed in (("base", base, base), ("lid", lid, flip * lid),
                                ("feet_x4", foot, feet)):
        export_step(part, str(out / f"{name}.step"))
        export_stl(printed, str(out / f"{name}.stl"), tolerance=0.02, angular_tolerance=0.2)
        s = part.bounding_box().size
        print(f"{name:10s} {s.X:.1f} x {s.Y:.1f} x {s.Z:.1f} mm, {part.volume / 1000:.1f} cm3")
    for name, (_, cells) in vent_layouts().items():
        print(f"vent {name:12s} {len(cells):3d} cells, {sum(c.area for c in cells) / 100:5.1f} cm2")


if __name__ == "__main__":
    main()
