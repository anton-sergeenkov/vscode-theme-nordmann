"""Рисует icon.png для расширения: золотая руна ᚼ (Хагалаз, «град») на ночном фоне.

Без зависимостей: геометрия считается через расстояния до отрезков, PNG пишется вручную.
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
GOLD = (0xE2, 0xC0, 0x7C)

RADIUS = 52  # скругление углов фона
STROKE = 17  # толщина штрихов руны
GLOW = 11  # размытие свечения вокруг руны

# Руна ᚼ: вертикальный ствол и две диагонали, пересекающиеся в центре
C = SIZE / 2
ARM = 58
SEGMENTS = [
    ((C, C - 86), (C, C + 86)),
    ((C - ARM, C - ARM), (C + ARM, C + ARM)),
    ((C + ARM, C - ARM), (C - ARM, C + ARM)),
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


def rounded_rect_dist(px, py):
    # Знаковое расстояние до скруглённого квадрата во весь холст (отступ 4px)
    half = SIZE / 2 - 4
    qx = abs(px - C) - (half - RADIUS)
    qy = abs(py - C) - (half - RADIUS)
    outside = math.hypot(max(qx, 0), max(qy, 0))
    inside = min(max(qx, qy), 0)
    return outside + inside - RADIUS


def glow(px, py, cx, cy, rx, ry):
    d = ((px - cx) / rx) ** 2 + ((py - cy) / ry) ** 2
    return math.exp(-d * 2.2)


def pixel(x, y):
    px, py = x + 0.5, y + 0.5

    # Фон: ночь сверху светлее, внизу уходит в бездну
    color = mix(NIGHT, VOID, py / SIZE)

    # Северное сияние в верхней части
    color = mix(color, AURORA, 0.22 * glow(px, py, SIZE * 0.3, SIZE * 0.22, 120, 60))
    color = mix(color, DUSK, 0.16 * glow(px, py, SIZE * 0.76, SIZE * 0.3, 100, 56))

    # Руна со свечением
    d = min(seg_dist(px, py, a, b) for a, b in SEGMENTS) - STROKE / 2
    if d > 0:
        color = mix(color, GOLD, 0.35 * math.exp(-(d * d) / (2 * GLOW * GLOW)))
    color = mix(color, GOLD, clamp(0.5 - d))

    # Тонкая рамка и маска скруглённого квадрата
    r = rounded_rect_dist(px, py)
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
