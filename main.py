#!/usr/bin/env python3
"""Night Shift Operator: a retro-futuristic mission patch.

Pure standard library. A small scanline rasteriser draws flat
screen-print shapes at twice final size, box-downsamples to
1024x1024, and a hand-written PNG encoder (zlib + struct) writes
the card. No third-party imaging library is needed or used.
"""
import math
import os
import struct
import zlib

SS = 2                 # supersampling factor
W = 1024               # final width and height
S = W * SS             # raster size

NAVY = (10, 36, 54)
TEAL = (20, 80, 92)
CREAM = (244, 227, 193)
AMBER = (242, 169, 59)
CORAL = (228, 87, 61)

buf = bytearray(bytes(NAVY) * (S * S))


def span(y, x0, x1, col):
    """Fill one horizontal run, coordinates already supersampled."""
    if y < 0 or y >= S:
        return
    x0 = max(0, int(math.ceil(x0)))
    x1 = min(S - 1, int(math.floor(x1)))
    if x1 < x0:
        return
    i = (y * S + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)


def disc(cx, cy, r, col):
    cx, cy, r = cx * SS, cy * SS, r * SS
    for y in range(int(cy - r), int(cy + r) + 1):
        dy = y - cy
        if abs(dy) > r:
            continue
        dx = math.sqrt(r * r - dy * dy)
        span(y, cx - dx, cx + dx, col)


def ellipse(cx, cy, rx, ry, col):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(y, cx - dx, cx + dx, col)


def polygon(points, col):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(y, nodes[i], nodes[i + 1], col)


def segment(p, q, width, col):
    """Thick round-capped line, drawn by distance in its bounding box."""
    x1, y1 = p[0] * SS, p[1] * SS
    x2, y2 = q[0] * SS, q[1] * SS
    half = width * SS / 2
    vx, vy = x2 - x1, y2 - y1
    length2 = vx * vx + vy * vy or 1.0
    for y in range(int(min(y1, y2) - half), int(max(y1, y2) + half) + 1):
        if y < 0 or y >= S:
            continue
        for x in range(int(min(x1, x2) - half), int(max(x1, x2) + half) + 1):
            if x < 0 or x >= S:
                continue
            t = max(0.0, min(1.0, ((x - x1) * vx + (y - y1) * vy) / length2))
            dx = x - (x1 + t * vx)
            dy = y - (y1 + t * vy)
            if dx * dx + dy * dy <= half * half:
                i = (y * S + x) * 3
                buf[i:i + 3] = bytes(col)


def sparkle(cx, cy, r, col):
    """Four-point star, the patch's only ornament."""
    k = r * 0.22
    polygon([(cx, cy - r), (cx + k, cy - k), (cx + r, cy), (cx + k, cy + k),
             (cx, cy + r), (cx - k, cy + k), (cx - r, cy), (cx - k, cy - k)], col)


# Bold slab capitals as stroke polylines on a 10 x 14 grid.
# Only the letters the patch spells are defined.
GLYPHS = {
    "A": [[(0, 14), (5, 0), (10, 14)], [(2.4, 9.4), (7.6, 9.4)]],
    "E": [[(10, 0), (0, 0), (0, 14), (10, 14)], [(0, 7), (8, 7)]],
    "F": [[(10, 0), (0, 0), (0, 14)], [(0, 7), (8, 7)]],
    "G": [[(9.5, 2.5), (6, 0), (2, 1), (0, 4), (0, 10), (2, 13),
           (6, 14), (10, 12), (10, 8), (5.5, 8)]],
    "H": [[(0, 0), (0, 14)], [(10, 0), (10, 14)], [(0, 7), (10, 7)]],
    "I": [[(5, 0), (5, 14)], [(1, 0), (9, 0)], [(1, 14), (9, 14)]],
    "N": [[(0, 14), (0, 0), (10, 14), (10, 0)]],
    "O": [[(3, 0), (7, 0), (10, 3), (10, 11), (7, 14), (3, 14),
           (0, 11), (0, 3), (3, 0)]],
    "P": [[(0, 14), (0, 0), (7, 0), (10, 3), (10, 6), (7, 8.4), (0, 8.4)]],
    "R": [[(0, 14), (0, 0), (7, 0), (10, 3), (10, 6), (7, 8.4), (0, 8.4)],
          [(5.5, 8.4), (10, 14)]],
    "S": [[(9, 2), (6, 0), (2, 1), (0, 4), (1.2, 6.8), (5, 7.8),
           (8.8, 9), (10, 11.8), (7, 14), (2, 13), (0, 11)]],
    "T": [[(0, 0), (10, 0)], [(5, 0), (5, 14)]],
}


def arc_text(text, radius, height, start_deg, end_deg, flip, col):
    """Set capitals along a circular arc, each letter upright to the rim."""
    n = len(text)
    for idx, ch in enumerate(text):
        if ch == " ":
            continue
        frac = idx / (n - 1)
        ang = math.radians(start_deg + (end_deg - start_deg) * frac)
        cx = 512 + radius * math.cos(ang)
        cy = 512 + radius * math.sin(ang)
        radial = (math.cos(ang), math.sin(ang))
        tangent = (-math.sin(ang), math.cos(ang))
        if flip:      # bottom arc: tops point at the centre, read left to right
            up = (-radial[0], -radial[1])
            right = (-tangent[0], -tangent[1])
        else:         # top arc: tops point at the rim
            up = radial
            right = tangent
        scale = height / 14.0
        width = 10 * scale

        def place(gx, gy):
            lx = (gx * scale - width / 2)
            ly = (height / 2 - gy * scale)
            return (cx + right[0] * lx + up[0] * ly,
                    cy + right[1] * lx + up[1] * ly)

        for stroke in GLYPHS[ch]:
            for a, b in zip(stroke, stroke[1:]):
                segment(place(*a), place(*b), height * 0.21, col)


def draw():
    # Patch body: cream rim, coral pinstripe, deep teal field.
    disc(512, 512, 474, CREAM)
    disc(512, 512, 446, CORAL)
    disc(512, 512, 430, TEAL)
    disc(512, 512, 414, NAVY)

    # Crescent moon behind the operator, cut by an offset disc.
    disc(392, 462, 216, AMBER)
    disc(474, 424, 192, NAVY)

    # A few large stars only; nothing small enough to turn to mush.
    sparkle(268, 596, 22, CREAM)

    # Orbit arc sweeping behind the helmet, satellite riding its
    # right-hand end, clear of the lettering band.
    prev = None
    for step in range(0, 61):
        t = math.radians(235 + step * 1.75)
        ex, ey = 288 * math.cos(t), 126 * math.sin(t)
        rot = math.radians(-16)
        x = 512 + ex * math.cos(rot) - ey * math.sin(rot)
        y = 556 + ex * math.sin(rot) + ey * math.cos(rot)
        if prev is not None:
            segment(prev, (x, y), 13, CREAM)
        prev = (x, y)
    polygon([(742, 430), (806, 414), (814, 446), (750, 462)], CORAL)
    polygon([(694, 446), (742, 434), (748, 460), (700, 472)], AMBER)
    disc(778, 438, 17, CREAM)
    disc(778, 438, 8, NAVY)

    # Shoulders and flight suit: one solid coral mass under the
    # helmet, cream collar, cream chest plate with a star badge.
    polygon([(362, 800), (388, 662), (636, 662), (662, 800)], CORAL)
    polygon([(388, 662), (636, 662), (642, 706), (382, 706)], CREAM)
    polygon([(446, 800), (460, 722), (564, 722), (578, 800)], CREAM)
    # Signal pulse across the chest plate: the operator's own mark,
    # a watch-line that never sleeps, instead of a generic star.
    pulse = [(468, 762), (492, 762), (504, 736), (520, 786), (532, 762), (556, 762)]
    for a, b in zip(pulse, pulse[1:]):
        segment(a, b, 13, CORAL)

    # Helmet dome, ear caps, dark face plate.
    segment((512, 356), (512, 292), 15, CREAM)
    disc(340, 536, 44, CORAL)
    disc(684, 536, 44, CORAL)
    disc(512, 512, 178, CREAM)
    disc(512, 524, 146, NAVY)
    disc(340, 536, 20, AMBER)
    disc(684, 536, 20, AMBER)
    # Antenna beacon is a small crescent, echoing the big moon:
    # the night shift's own signal light.
    disc(512, 266, 32, AMBER)
    disc(530, 256, 26, NAVY)
    disc(512, 266, 9, CORAL)

    # Glowing visor slit with two operator eyes, and a headset mic.
    segment((428, 500), (596, 500), 58, AMBER)
    disc(472, 500, 17, NAVY)
    disc(552, 500, 17, NAVY)
    segment((472, 592), (552, 592), 16, CREAM)
    prev = None
    for step in range(0, 41):
        t = math.radians(18 + step * 2.4)
        point = (512 + 158 * math.cos(t), 524 + 158 * math.sin(t))
        if prev is not None:
            segment(prev, point, 13, CORAL)
        prev = point
    disc(586, 646, 17, CORAL)
    disc(586, 646, 7, CREAM)

    # Lettering last, on top of everything, cream on navy.
    arc_text("NIGHT SHIFT", 356, 82, -158, -22, False, CREAM)
    arc_text("OPERATOR", 356, 82, 152, 28, True, CREAM)
    sparkle(150, 512, 27, CORAL)
    sparkle(874, 512, 27, CORAL)


def downsample():
    """Box-average the supersampled raster down to 1024x1024."""
    out = bytearray(W * W * 3)
    for y in range(W):
        row0 = (2 * y) * S * 3
        row1 = (2 * y + 1) * S * 3
        base = y * W * 3
        for x in range(W):
            i0 = row0 + 6 * x
            i1 = row1 + 6 * x
            o = base + 3 * x
            for c in range(3):
                out[o + c] = (buf[i0 + c] + buf[i0 + 3 + c] +
                              buf[i1 + c] + buf[i1 + 3 + c] + 2) // 4
    return out


def write_png(path, pixels):
    raw = bytearray()
    stride = W * 3
    for y in range(W):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]

    def chunk(kind, data):
        body = kind + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, W, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), downsample())


if __name__ == "__main__":
    main()
