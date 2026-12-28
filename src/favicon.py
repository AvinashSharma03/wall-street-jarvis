"""Site icon for the dashboard, weekly report and raw report pages.

Draws a gold star on a green rounded square (the ★ consistent-ranker mark in
the screen) once and writes it as SVG, ICO (16 + 32 px) and a 180 px
apple-touch-icon into site/. No image library needed: the PNG is encoded with
zlib and packed into the ICO by hand, so the weekly run keeps the icons fresh.
"""
import math
import os
import struct
import zlib

import config

BG = (30, 107, 75)      # --green  #1e6b4b
STAR = (243, 198, 79)   # gold that stays readable at 16 px
GRID = 64.0             # geometry grid; the SVG viewBox is 0 0 64 64
RADIUS = 14.0           # corner radius of the rounded square


def _star_points(cx=32.0, cy=32.5, outer=21.0, inner=8.5):
    pts = []
    for k in range(10):
        ang = math.radians(-90 + k * 36)
        r = outer if k % 2 == 0 else inner
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    return pts


STAR_PTS = _star_points()


def svg():
    d = "M" + " L".join("%.1f %.1f" % (x, y) for x, y in STAR_PTS) + " Z"
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">\n'
            '<rect width="64" height="64" rx="14" fill="#1e6b4b"/>\n'
            '<path d="%s" fill="#f3c64f"/>\n</svg>\n' % d)


def _in_star(x, y):
    inside = False
    j = len(STAR_PTS) - 1
    for i in range(len(STAR_PTS)):
        xi, yi = STAR_PTS[i]
        xj, yj = STAR_PTS[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def _in_bg(x, y, r):
    if not (0.0 <= x <= GRID and 0.0 <= y <= GRID):
        return False
    if r <= 0.0:
        return True
    cx = min(max(x, r), GRID - r)
    cy = min(max(y, r), GRID - r)
    return (x - cx) ** 2 + (y - cy) ** 2 <= r * r


def render(size, rounded=True):
    """RGBA pixels for one icon size, 4x4 supersampled for clean edges."""
    ss = 4
    n = ss * ss
    r = RADIUS if rounded else 0.0
    scale = GRID / size
    buf = bytearray(size * size * 4)
    for py in range(size):
        for px in range(size):
            bg = star = 0
            for sy in range(ss):
                y = (py + (sy + 0.5) / ss) * scale
                for sx in range(ss):
                    x = (px + (sx + 0.5) / ss) * scale
                    if _in_bg(x, y, r):
                        bg += 1
                        if _in_star(x, y):
                            star += 1
            i = (py * size + px) * 4
            if bg:
                t = star / bg
                buf[i] = int(BG[0] + (STAR[0] - BG[0]) * t + 0.5)
                buf[i + 1] = int(BG[1] + (STAR[1] - BG[1]) * t + 0.5)
                buf[i + 2] = int(BG[2] + (STAR[2] - BG[2]) * t + 0.5)
                buf[i + 3] = int(255 * bg / n + 0.5)
    return bytes(buf)


def _png(size, pixels):
    stride = size * 4
    raw = b"".join(b"\x00" + pixels[y * stride:(y + 1) * stride] for y in range(size))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9))
            + chunk(b"IEND", b""))


def _ico(sizes=(16, 32)):
    blobs = [_png(s, render(s)) for s in sizes]
    header = struct.pack("<HHH", 0, 1, len(blobs))
    offset = 6 + 16 * len(blobs)
    entries = b""
    for s, blob in zip(sizes, blobs):
        entries += struct.pack("<BBBBHHII", s if s < 256 else 0, s if s < 256 else 0,
                               0, 0, 1, 32, len(blob), offset)
        offset += len(blob)
    return header + entries + b"".join(blobs)


def write_assets(out_dir=None):
    """Write favicon.svg, favicon.ico and apple-touch-icon.png. Returns names."""
    out_dir = out_dir or config.SITE_DIR
    os.makedirs(out_dir, exist_ok=True)
    files = {
        "favicon.svg": svg().encode("utf-8"),
        "favicon.ico": _ico((16, 32)),
        "apple-touch-icon.png": _png(180, render(180, rounded=False)),
    }
    for name, data in files.items():
        with open(os.path.join(out_dir, name), "wb") as f:
            f.write(data)
    return sorted(files)


if __name__ == "__main__":
    print("Wrote", ", ".join(write_assets()), "to", config.SITE_DIR)
