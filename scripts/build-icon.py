"""Рисует icon.png для темы Asgard: золотая руна ᚨ (Ансуз, «ас, бог») с обводкой цвета морёного дуба на небесном фоне.

Без зависимостей: геометрия считается через расстояния до отрезков, PNG пишется вручную.
Запуск: python3 scripts/build-icon.py
"""

import math
import struct
import zlib
from pathlib import Path

SIZE = 256
OUT = Path(__file__).resolve().parent.parent / "icon.png"

SKY = (0xCF, 0xE3, 0xF7)  # небо сверху
SNOW = (0xFB, 0xF6, 0xEA)  # тёплый белый снизу
SUN = (0xF5, 0xD2, 0x7A)  # солнечный отсвет
RIM = (0xDE, 0xD5, 0xC6)  # рамка: ясень
EDGE = (0x33, 0x2E, 0x29)  # обводка руны: морёный дуб
GOLD = (0xE8, 0xA3, 0x17)  # руна: золото Вальгаллы

RADIUS = 52
STROKE = 16  # толщина золотого штриха
OUTLINE = 5  # толщина тёмной обводки с каждой стороны

# Руна ᚨ: ствол и две параллельные ветви вниз-вправо
C = SIZE / 2
STAVE_X = C - 36
SEGMENTS = [
    ((STAVE_X, C - 84), (STAVE_X, C + 84)),
    ((STAVE_X, C - 84), (C + 36, C - 30)),
    ((STAVE_X, C - 38), (C + 36, C + 16)),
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
    half = SIZE / 2 - 4
    qx = abs(px - C) - (half - RADIUS)
    qy = abs(py - C) - (half - RADIUS)
    outside = math.hypot(max(qx, 0), max(qy, 0))
    inside = min(max(qx, qy), 0)
    return outside + inside - RADIUS


def pixel(x, y):
    px, py = x + 0.5, y + 0.5

    # Фон: небо сверху переходит в тёплый белый
    color = mix(SKY, SNOW, clamp(py / SIZE * 1.1))

    # Солнечный отсвет справа сверху
    d_sun = ((px - SIZE * 0.78) / 110) ** 2 + ((py - SIZE * 0.2) / 90) ** 2
    color = mix(color, SUN, 0.35 * math.exp(-d_sun * 2.0))

    # Руна: сначала тёмная обводка, поверх золотой штрих
    d = min(seg_dist(px, py, a, b) for a, b in SEGMENTS)
    color = mix(color, EDGE, clamp(STROKE / 2 + OUTLINE + 0.5 - d))
    color = mix(color, GOLD, clamp(STROKE / 2 + 0.5 - d))

    # Рамка и маска скруглённого квадрата
    r = rounded_rect_dist(px, py)
    color = mix(color, RIM, clamp(1.5 - abs(r + 1.5)))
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
