# Orange Pi 3 LTS case

Parametric two-part case for the Orange Pi 3 LTS (PCB V1.4), built with
[build123d](https://github.com/build123d/build123d). Outer size 90.4 x 61.4 x 32.1 mm including the 5 mm feet.
Honeycomb vents in the roof, floor and three walls (about 69 cm2 open in total) and an internal 30x30x10 mm fan.

![exploded](web/img/exploded.webp)

## Files

- `case.py` - the model; all parameters are at the top. Writes STEP and STL to `out/`.
- `check.py` - interference, assembly path, plug clearance and mesh checks.
- `render.py` - preview images in `out/`.
- `web/` - the product page: 3D preview, shopping list, STL downloads.
  `web/build_model.py` generates `web/model.js` and `web/stl/`; `web/render_web.py` redraws `web/img/`.
- `out/base.stl`, `out/lid.stl`, `out/feet_x4.stl` - the parts to print.

`out/`, `web/model.js` and `web/stl/` are generated and not in git.

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt   # requirements-render.txt for the pictures
.venv/bin/python case.py && .venv/bin/python check.py && .venv/bin/python web/build_model.py
open web/index.html
```

## Publishing to GitHub Pages

1. Create an empty GitHub repository and set **Settings > Pages > Source** to **GitHub Actions** before the first push.
2. Push `main`. `.github/workflows/pages.yml` builds the parts, runs `check.py` and publishes the page.
   A failed fit check stops the publication. Pull requests are built but not published.

The pictures in `web/img/` are not rebuilt by the workflow: run `web/render_web.py` and commit them after changing the shape.

## Printing and assembly

- The STLs are already oriented (lid roof-down). No supports; 0.2 mm layers, 3+ walls. PETG suits the heat better than PLA.
- Fan: 30x30x10 mm, 5 V, 24 mm hole pitch. It sits under the roof above the SoC, held by M2.5x16 countersunk screws from
  outside and nuts inside (4 pcs; the Sunon MF30100V1-1000U-A99 has only 3 mounting holes). The roof has countersinks that also fit M3x16. Point the airflow down at the SoC. The case also works without the fan.
- Fan power: header pin 4 (5V) and pin 6 (GND). There is 6 mm between the SoC and the fan, so use a heatsink of 5 mm or less.
- Put the board in the base, lower the lid, then fasten from below through the feet with 4 countersunk M3x20 screws.
  They cut their own thread in the lid posts (2.5 mm pilot). Do not skip the feet: the floor grille needs the air gap,
  and the countersinks are in the feet.
- Vents: `HEX_AF` (cell size), `HEX_WEB` (rib), `HEX_FRAME` (margin around connectors) in `case.py`. Cells are trimmed by
  round pads around the screws and rounded frames around the connectors.
- The power button is recessed: press it through the 4 mm hole with a pen.
- The Wi-Fi antenna stays inside the case.

## Where the dimensions come from

- XY: vendor drawings `orange_pi_3_Lts-V1_4_top.dxf` / `_bottom.dxf`, "Mechanical" on the
  [Orange Pi download page](http://www.orangepi.org/html/hardWare/computerAndMicrocontrollers/service-and-support/Orange-pi-3-LTS.html).
- Heights and PCB thickness (1.6 mm): not in the DXF. Derived from the cutouts of
  [an existing printed case](https://ctheroux.com/orange-pi-3-lts-case) and typical connector sizes.
  **Not measured on a real board.** Worth checking with calipers before printing: PCB thickness,
  dual USB (opening 16.6 mm), RJ45 (14.3), USB 2.0 (14.8), HDMI (6.8), IR receiver (8.9).
