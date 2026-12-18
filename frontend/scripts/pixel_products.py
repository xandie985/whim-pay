"""Draws the pixel-art product images for the demo (replay) catalogue into public/products/.

Same palette and outline as the robots in src/features/pixel/Pixel.tsx. Run from frontend/: python3 scripts/pixel_products.py
"""

from pathlib import Path

K = "#1d1a16"  # outline
INK, G1, G2, G3, W = "#141210", "#d3d6dc", "#9aa0ab", "#5b616c", "#ffffff"
O, Y, R, B, T, E = "#ff7000", "#ffc21a", "#e10500", "#2f6bff", "#16c6b2", "#38d0ff"
SUN = ["#ffd800", "#ffbf00", "#ffa200", "#ff8205", "#fa500f", "#e10500"]


class Pic:
    def __init__(self, w=32, h=24):
        self.w, self.h, self.px = w, h, {}

    def rect(self, x, y, w, h, c):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.px[(xx, yy)] = c

    def box(self, x, y, w, h, fill):  # filled rectangle with a 1px outline
        self.rect(x, y, w, h, K)
        self.rect(x + 1, y + 1, w - 2, h - 2, fill)

    def disc(self, cx, cy, r, c):
        for yy in range(int(cy - r) - 1, int(cy + r) + 2):
            for xx in range(int(cx - r) - 1, int(cx + r) + 2):
                if (xx + 0.5 - cx) ** 2 + (yy + 0.5 - cy) ** 2 <= r * r:
                    self.px[(xx, yy)] = c

    def text(self, x, y, s, c):  # 3x5 glyphs
        F = {"4": ["1.1", "1.1", "111", "..1", "..1"], "K": ["1.1", "11.", "1..", "11.", "1.1"]}
        for i, ch in enumerate(s):
            for yy, row in enumerate(F[ch]):
                for xx, v in enumerate(row):
                    if v == "1":
                        self.px[(x + i * 4 + xx, y + yy)] = c

    def svg(self, label):
        rects = "".join(f'<rect x="{x}" y="{y}" width="1.02" height="1.02" fill="{c}"/>' for (x, y), c in sorted(self.px.items()))
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" shape-rendering="crispEdges" '
            f'role="img" aria-label="{label}"><title>{label}</title>{rects}</svg>\n'
        )


def monitor(screen, stand=True):
    p = Pic()
    p.box(2, 0, 28, 18, INK)  # bezel
    sx, sy, sw, sh = 4, 2, 24, 13
    screen(p, sx, sy, sw, sh)
    p.rect(15, 16, 2, 1, G2)  # logo dot on the chin
    if stand:
        p.box(14, 18, 4, 4, G2)
        p.box(9, 21, 14, 3, G1)
    return p


def sunset(p, x, y, w, h):
    for r in range(h):
        p.rect(x, y + r, w, 1, SUN[min(5, r * 6 // h)])
    p.disc(x + w * 0.68, y + h * 0.62, 3.2, "#fff3b0")
    p.rect(x, y + h - 3, w, 3, INK)
    for xx in range(x, x + w, 4):
        p.rect(xx, y + h - 3, 2, 1, Y)


def hills(p, x, y, w, h):
    for r in range(h):
        p.rect(x, y + r, w, 1, ["#bfe9ff", "#9fdcff", "#7fcfff", "#5fc2f5"][min(3, r * 4 // h)])
    for xx in range(w):
        top = int(h * 0.55 + 2.2 * __import__("math").sin(xx / 3.2))
        p.rect(x + xx, y + top, 1, h - top, T if xx % 7 else "#0fa292")
    p.disc(x + 5, y + 3, 1.8, W)


def static(p, x, y, w, h):
    seed = 7
    for yy in range(h):
        for xx in range(w):
            seed = seed * 16807 % 2147483647
            p.px[(x + xx, y + yy)] = [G1, G2, G3, "#c4c8cf"][seed % 4]


def refurb():
    p = monitor(static)
    p.box(21, 9, 10, 7, Y)  # price tag hanging off the corner
    p.rect(23, 11, 1, 1, K)
    p.rect(25, 11, 4, 1, K)
    p.rect(25, 13, 3, 1, K)
    return p


def usb_c():
    p = monitor(sunset)
    p.rect(30, 11, 2, 1, B)  # USB-C cable from the side
    p.rect(31, 12, 1, 6, B)
    return p


def webcam_shutter():
    p = Pic()
    p.box(6, 4, 20, 11, INK)
    p.disc(16, 9.5, 4.2, G3)
    p.disc(16, 9.5, 3, K)
    p.disc(16, 9.5, 1.6, B)
    p.rect(15, 8, 1, 1, E)
    p.box(9, 3, 7, 4, O)  # privacy shutter slider, half over the lens
    p.rect(23, 6, 1, 1, "#3ad16b")  # status light
    p.box(12, 15, 8, 3, G2)  # clip
    p.box(9, 17, 14, 3, G1)
    p.rect(10, 20, 12, 1, K)
    return p


def webcam_4k():
    p = Pic()
    p.box(3, 5, 26, 12, INK)
    p.disc(19, 11, 5.2, G3)
    p.disc(19, 11, 4, K)
    p.disc(19, 11, 2.6, B)
    p.disc(19, 11, 1.2, "#1b3fa0")
    p.rect(17, 9, 2, 1, E)
    p.rect(25, 7, 1, 1, R)  # recording light
    p.text(5, 7, "4K", Y)
    p.box(13, 17, 6, 3, G2)
    p.box(8, 19, 16, 3, G1)
    return p


def microphone():
    p = Pic()
    p.box(11, 0, 10, 14, G2)  # grille
    for yy in range(2, 13, 2):
        for xx in range(13, 20, 2):
            p.rect(xx, yy, 1, 1, G3)
    p.rect(12, 1, 8, 1, W)
    p.box(10, 13, 12, 3, O)  # collar
    p.box(15, 16, 3, 5, G2)  # stem
    p.box(9, 20, 15, 3, INK)  # base
    p.rect(23, 21, 6, 1, INK)  # USB cable
    p.rect(28, 18, 1, 4, INK)
    return p


IMAGES = {
    "monitor-usbc": (usb_c(), "Pixel-art monitor showing a sunset, with a USB-C cable"),
    "monitor-ips": (monitor(hills), "Pixel-art monitor showing blue sky and green hills"),
    "monitor-refurb": (refurb(), "Pixel-art monitor with a static screen and a refurbished price tag"),
    "webcam-shutter": (webcam_shutter(), "Pixel-art webcam with an orange privacy shutter"),
    "webcam-4k": (webcam_4k(), "Pixel-art 4K webcam with a large lens"),
    "mic-usb": (microphone(), "Pixel-art USB condenser microphone on a stand"),
}

if __name__ == "__main__":
    out = Path(__file__).parent.parent / "public" / "products"
    out.mkdir(parents=True, exist_ok=True)
    for name, (pic, label) in IMAGES.items():
        (out / f"{name}.svg").write_text(pic.svg(label))
    print("wrote", ", ".join(IMAGES))
