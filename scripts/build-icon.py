"""Рисует icon.png для темы Asgard: золотая руна ᚨ (Ансуз, «ас, бог») с небольшим свечением на круглом небесном фоне.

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
GOLD = (0xD6, 0x8F, 0x00)  # руна: золото Вальгаллы
GLOW_COLOR = (0xF5, 0xB8, 0x2E)  # тёплое свечение

GLOW = 3.0  # размытие свечения: тонкий ореол вдоль контура
GLOW_ALPHA = 0.25  # сила свечения

# Руна ᚨ: ствол и две параллельные ветви вниз-вправо
C = SIZE / 2
STAVE_X = C - 30
SEGMENTS = [
    ((STAVE_X, C - 80), (STAVE_X, C + 80)),
    ((STAVE_X, C - 80), (C + 34, C - 28)),
    ((STAVE_X, C - 38), (C + 34, C + 14)),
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


STROKE = 10  # толщина штриха; концы скруглены
EDGE = (0xA8, 0x6E, 0x00)  # тонкая каёмка руны: тёмное золото
OUTLINE = 0.6  # толщина каёмки с каждой стороны


def pixel(x, y):
    px, py = x + 0.5, y + 0.5

    # Фон: небо сверху переходит в тёплый белый
    color = mix(SKY, SNOW, clamp(py / SIZE * 1.1))

    # Солнечный отсвет справа сверху
    d_sun = ((px - SIZE * 0.78) / 110) ** 2 + ((py - SIZE * 0.2) / 90) ** 2
    color = mix(color, SUN, 0.35 * math.exp(-d_sun * 2.0))

    # Руна со скруглёнными концами: тонкий ореол, каёмка, золотой штрих
    d = min(seg_dist(px, py, a, b) for a, b in SEGMENTS)
    g = max(d - STROKE / 2, 0.0)
    color = mix(color, GLOW_COLOR, GLOW_ALPHA * math.exp(-(g * g) / (2 * GLOW * GLOW)))
    color = mix(color, EDGE, clamp(STROKE / 2 + OUTLINE + 0.5 - d))
    color = mix(color, GOLD, clamp(STROKE / 2 + 0.5 - d))

    # Рамка и маска круга
    r = circle_dist(px, py)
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
