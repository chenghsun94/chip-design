"""Original compact SKY130 inverter with separate body contacts."""
import argparse
from pathlib import Path

import klayout.db as db

WIDTH, HEIGHT = 3.68, 3.48
LAYERS = {
    "bound": (235, 4), "nwell": (64, 20), "diff": (65, 20),
    "tap": (65, 44), "nimp": (93, 44), "pimp": (94, 20),
    "hvt": (78, 44), "poly": (66, 20), "licon": (66, 44),
    "npc": (95, 20), "li": (67, 20), "mcon": (67, 44),
    "met1": (68, 20), "pin": (68, 16), "text": (68, 5),
}

def generate(out):
    layout = db.Layout()
    layout.dbu = 0.001
    cell = layout.create_cell("compact_inv")

    def rect(layer, x1, y1, x2, y2):
        assert x1 < x2 and y1 < y2
        cell.shapes(layout.layer(*LAYERS[layer])).insert(
            db.Box(*(round(v / layout.dbu) for v in (x1, y1, x2, y2)))
        )

    def contact(x, y):
        for layer, half in (("licon", .085), ("li", .17),
                            ("mcon", .085), ("met1", .23)):
            rect(layer, x-half, y-half, x+half, y+half)

    def port(name, x1, y1, x2, y2):
        rect("met1", x1, y1, x2, y2)
        rect("pin", x1, y1, x2, y2)
        cell.shapes(layout.layer(*LAYERS["text"])).insert(
            db.Text(name, round((x1+x2)/2/layout.dbu),
                    round((y1+y2)/2/layout.dbu)))

    rect("bound", 0, 0, WIDTH, HEIGHT)
    rect("nwell", .12, 1.50, 3.50, 3.38)
    rect("diff", 1.35, .45, 3.05, 1.10)
    rect("nimp", 1.15, .25, 3.25, 1.30)
    rect("diff", 1.35, 2.00, 3.05, 3.00)
    rect("pimp", 1.15, 1.80, 3.25, 3.20)
    rect("hvt", 1.05, 1.70, 3.35, 3.30)
    # Explicit, separate well and substrate taps.
    rect("tap", .30, .525, .80, 1.025)
    rect("pimp", .10, .325, 1.00, 1.225)
    rect("tap", .30, 2.25, .80, 2.75)
    rect("nimp", .10, 2.05, 1.00, 2.95)
    # Gate L=0.15; diffusion heights define Wn=.65 and Wp=1.
    rect("poly", 2.125, .22, 2.275, 3.23)
    rect("poly", 1.90, 1.30, 2.50, 1.80)
    rect("npc", 1.90, 1.30, 2.50, 1.80)
    for x, y in ((1.65,.775),(2.85,.775),(1.65,2.50),(2.85,2.50),
                 (.55,.775),(.55,2.50),(2.20,1.55)):
        contact(x, y)
    # Source rails, drain bus, independent bulk contacts.
    rect("met1", 1.42, .15, 1.88, 1.005)
    rect("met1", 1.42, 2.27, 1.88, 3.25)
    rect("met1", 2.62, .545, 3.08, 2.73)
    port("VGND", .12, .07, 3.56, .33)
    port("VPWR", .12, 3.12, 3.56, 3.38)
    port("VNB", .32, .545, .78, 1.005)
    port("VPB", .32, 2.27, .78, 2.73)
    port("A", 1.97, 1.32, 2.43, 1.78)
    port("Y", 2.62, 1.32, 3.08, 1.78)
    out.mkdir(parents=True, exist_ok=True)
    layout.write(str(out / "compact_inv.gds"))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    generate(parser.parse_args().out)
