"""Рисует icon.png для расширения: ледяная руна ᚺ (Хагалаз, «град») на ночном фоне.

Без зависимостей: рубленые штрихи — многоугольники с прямым срезом, PNG пишется вручную.
Запуск: python3 scripts/build-icon.py
"""

import math
import struct
import zlib
from pathlib import Path

SIZE = 256
OUT = Path(__file__).resolve().parent.parent / "icon.png"

VOID = (0x0A, 0x11, 0x18)
NIGHT = (0x11, 0x1B, 0x25)
RIM = (0x27, 0x42, 0x5E)
AURORA = (0x7E, 0xDB, 0xC8)
DUSK = (0xBF, 0xA4, 0xF0)
ICE_LIGHT = (0xE8, 0xF7, 0xFD)  # лёд: светлый верх руны
ICE = (0xA6, 0xDC, 0xF2)  # лёд: голубой низ руны
GLACIER = (0x8C, 0xD3, 0xEE)  # свечение

GLOW = 3.0  # размытие свечения: тонкий ореол вдоль контура
GLOW_ALPHA = 0.22  # сила свечения

# Руна ᚺ: две вертикали и косая перекладина, которая спускается слева направо
C = SIZE / 2
TOP_Y = C - 74  # верх вертикалей: отсюда начинается переход цвета льда
FOOT_Y = C + 74  # низ вертикалей: здесь он заканчивается
LEFT_X = C - 38
RIGHT_X = C + 38
BAR = 23  # на сколько концы перекладины выше и ниже центра
SEGMENTS = [
    ((LEFT_X, TOP_Y), (LEFT_X, FOOT_Y)),
    ((RIGHT_X, TOP_Y), (RIGHT_X, FOOT_Y)),
    ((LEFT_X, C - BAR), (RIGHT_X, C + BAR)),
]


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


def mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def seg_dist(px, py, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    t = clamp(((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def circle_dist(px, py):
    # Знаковое расстояние до круга во весь холст (отступ 4px)
    return math.hypot(px - C, py - C) - (SIZE / 2 - 4)


def glow(px, py, cx, cy, rx, ry):
    d = ((px - cx) / rx) ** 2 + ((py - cy) / ry) ** 2
    return math.exp(-d * 2.2)


H_MID = 4.6  # половина толщины штриха: одинаковая по всей длине
H_END = H_MID  # свободные концы той же толщины, срез прямой
H_JOIN = H_MID  # места стыка той же толщины
OVERLAP = H_MID  # заход за точку стыка на половину толщины: углы 90° сходятся острой вершиной


def stroke_poly(a, b):
    """Штрих руны: многоугольник с прямым срезом на концах и чуть уже в середине."""
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    ln = math.hypot(dx, dy)
    nx, ny = -dy / ln, dx / ln
    ux, uy = dx / ln, dy / ln
    mx, my = (ax + bx) / 2, (ay + by) / 2
    # Концы в местах стыка не расширяются и чуть заходят за точку стыка, свободные концы — расширены
    ha, hb = (H_JOIN, H_END) if a in JOINTS else (H_END, H_END)
    if b in JOINTS:
        hb = H_JOIN
    if a in JOINTS:
        ax, ay = ax - ux * OVERLAP, ay - uy * OVERLAP
    if b in JOINTS:
        bx, by = bx + ux * OVERLAP, by + uy * OVERLAP
    side = [(ax, ay, ha), (mx, my, H_MID), (bx, by, hb)]
    return [(x + nx * h, y + ny * h) for x, y, h in side] + [(x - nx * h, y - ny * h) for x, y, h in reversed(side)]


# Точки стыка: концы, которые совпадают с концом другого штриха. Конец, упёртый в середину штриха
# (перекладина ᚺ), сюда не входит: с заходом за точку стыка он торчал бы с другой стороны вертикали
ENDS = [pt for seg in SEGMENTS for pt in seg]
JOINTS = {pt for pt in ENDS if ENDS.count(pt) > 1}
POLYS = [stroke_poly(a, b) for a, b in SEGMENTS]


def inside(px, py, poly):
    hit = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > py) != (yj > py) and px < (xj - xi) * (py - yi) / (yj - yi) + xi:
            hit = not hit
        j = i
    return hit


def edge_dist(px, py):
    """Расстояние до контура руны снаружи (0 внутри штриха)."""
    if any(inside(px, py, poly) for poly in POLYS):
        return 0.0
    best = 1e9
    for poly in POLYS:
        for i in range(len(poly)):
            best = min(best, seg_dist(px, py, poly[i - 1], poly[i]))
    return best


def rune_coverage(px, py):
    """Доля пикселя, закрытая руной (4×4 подвыборки только на краях), и расстояние до осей штрихов."""
    d = min(seg_dist(px, py, a, b) for a, b in SEGMENTS)
    if d > H_END + 1.5:
        return 0.0, d
    hits = 0
    for sy in range(4):
        for sx in range(4):
            qx, qy = px - 0.5 + (sx + 0.5) / 4, py - 0.5 + (sy + 0.5) / 4
            if any(inside(qx, qy, poly) for poly in POLYS):
                hits += 1
    return hits / 16, d


def pixel(x, y):
    px, py = x + 0.5, y + 0.5

    # Фон: ночь сверху светлее, внизу уходит в бездну
    color = mix(NIGHT, VOID, py / SIZE)

    # Северное сияние в верхней части
    color = mix(color, AURORA, 0.22 * glow(px, py, SIZE * 0.3, SIZE * 0.22, 120, 60))
    color = mix(color, DUSK, 0.16 * glow(px, py, SIZE * 0.76, SIZE * 0.3, 100, 56))

    # Рубленая ледяная руна с небольшим свечением
    cov, d = rune_coverage(px, py)
    if d < H_END + 4 * GLOW:
        g = edge_dist(px, py)
        color = mix(color, GLACIER, GLOW_ALPHA * math.exp(-(g * g) / (2 * GLOW * GLOW)))
    ice = mix(ICE_LIGHT, ICE, clamp((py - TOP_Y) / (FOOT_Y - TOP_Y)))
    color = mix(color, ice, cov)

    # Тонкая рамка и маска круга
    r = circle_dist(px, py)
    border = clamp(1.0 - abs(r + 1.0))
    color = mix(color, RIM, 0.8 * border)
    alpha = clamp(0.5 - r)

    return bytes(int(round(c)) for c in color) + bytes([int(round(alpha * 255))])


def png(width, height, rows):
    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    raw = b"".join(b"\x00" + row for row in rows)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )


def main():
    rows = [b"".join(pixel(x, y) for x in range(SIZE)) for y in range(SIZE)]
    OUT.write_bytes(png(SIZE, SIZE, rows))
    print(f"icon: {OUT}")


if __name__ == "__main__":
    main()
