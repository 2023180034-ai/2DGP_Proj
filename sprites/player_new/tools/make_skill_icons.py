"""플레이어 스킬 아이콘 3개 (32x32 도트): 막기(하얀 막 + 방패), 스프레드 에로우(부채꼴 화살), 브레스(불길).
연속 베기 아이콘의 틀·배경을 그대로 쓰고 안만 다시 그림. 쿨타임 그림(_cd)은 밝기를 회백색 범위로 옮김.
실행: python make_skill_icons.py <sprites/ui 폴더> <출력 폴더>"""
import math
import os
import struct
import sys
import zlib
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import img

UI, OUT = sys.argv[1], sys.argv[2]
INK = (10, 9, 12)


def load(name):
    rows = img.load(os.path.join(UI, name))[3]
    return [[tuple(rows[y][x * 4:x * 4 + 4]) for x in range(32)] for y in range(32)]


SLASH = load('skill_slash_icon.png')
SLASH_CD = load('skill_slash_icon_cd.png')


def background(pic, y):
    """그 줄 틀 안에서 가장 흔한 색 (연속 베기 그림이 아닌 배경)."""
    return Counter(pic[y][x] for x in list(range(4, 7)) + list(range(25, 28))).most_common(1)[0][0]


def clear(pic):
    out = [r[:] for r in pic]
    for y in range(4, 28):
        bg = background(pic, y)
        for x in range(4, 28):
            out[y][x] = bg
    return out


def to_gray(c):
    lum = (c[0] * 0.3 + c[1] * 0.59 + c[2] * 0.11) / 255
    g = round(86 + lum * (200 - 86))
    return (g, g, g + 2)


def paint(base, cells, gray=False):
    """cells: {(x, y): (r, g, b)} -> 둘레에 검은 선 한 칸."""
    out = [r[:] for r in base]
    ink = to_gray(INK) if gray else INK
    for (x, y), c in cells.items():
        out[y][x] = (to_gray(c) if gray else c) + (255,)
    for y in range(4, 28):
        for x in range(4, 28):
            if (x, y) not in cells and any((x + a, y + b) in cells for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out[y][x] = ink + (255,)
    return out


def inside(x, y):
    return 5 <= x <= 26 and 5 <= y <= 26


# ---------- 막기: 하얀 반구 막 안에 방패 ----------
def guard():
    cells = {}
    cx, cy, r = 15.5, 17.0, 10.5
    for y in range(4, 28):
        for x in range(4, 28):
            d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            if y + 0.5 > 25.5:
                continue
            if r - 1.4 <= d <= r:
                cells[(x, y)] = (235, 245, 255) if y < cy else (190, 210, 235)
    # 방패 (가운데): 위는 평평, 아래는 뾰족
    for y in range(10, 24):
        half = 5 if y < 18 else max(0, 5 - (y - 17))
        for x in range(16 - half, 16 + half):
            edge = x in (16 - half, 16 + half - 1) or y == 10
            cells[(x, y)] = (120, 150, 190) if edge else (200, 220, 245) if x < 16 else (160, 185, 220)
    for y in range(12, 21):              # 가운데 줄무늬
        if (15, y) in cells:
            cells[(15, y)] = (240, 248, 255)
    return cells


# ---------- 스프레드 에로우: 왼쪽 아래에서 부채꼴로 퍼지는 화살 3개 ----------
def spread():
    cells = {}
    ox, oy = 6.0, 25.0
    shaft, head, feather = (200, 170, 120), (235, 245, 255), (220, 80, 70)
    for angle in (20, 45, 70):
        a = math.radians(angle)
        dx, dy = math.cos(a), -math.sin(a)
        for i in range(2, 21):
            x, y = round(ox + dx * i), round(oy + dy * i)
            if inside(x, y):
                cells[(x, y)] = shaft if i < 17 else head
        tip = ox + dx * 20, oy + dy * 20       # 화살촉 양옆 한 칸씩
        for side in (1, -1):
            x, y = round(tip[0] - dx * 2 + dy * side * 1.4), round(tip[1] - dy * 2 - dx * side * 1.4)
            if inside(x, y):
                cells[(x, y)] = head
        for i in (2, 3, 4):                      # 깃
            for side in (1, -1):
                x, y = round(ox + dx * i + dy * side), round(oy + dy * i - dx * side)
                if inside(x, y):
                    cells[(x, y)] = feather
    return cells


# ---------- 브레스: 왼쪽에서 오른쪽으로 퍼지는 불길 ----------
def breath():
    cells = {}
    hot, mid, dark = (255, 240, 170), (255, 170, 60), (220, 80, 30)
    for y in range(4, 28):
        for x in range(4, 28):
            u = (x - 5) / 21                       # 0 = 입, 1 = 끝
            if u < 0:
                continue
            half = 1.5 + u * 8.5 + 1.5 * math.sin(u * 9 + y * 0.7) * u
            d = abs(y + 0.5 - 16)
            if d <= half and inside(x, y):
                k = d / max(half, 0.1)
                cells[(x, y)] = hot if k < 0.35 else mid if k < 0.7 else dark
    return cells


for name, make in (('guard', guard), ('spread', spread), ('breath', breath)):
    cells = make()
    icon = paint(clear(SLASH), cells)
    icon_cd = paint(clear(SLASH_CD), cells, gray=True)

    def save_png(path, pic):
        raw = b''.join(b'\0' + b''.join(bytes(c) for c in row) for row in pic)
        ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
        open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', 32, 32, 8, 6, 0, 0, 0))
                               + ch(b'IDAT', zlib.compress(raw, 9)) + ch(b'IEND', b''))

    save_png(os.path.join(OUT, f'skill_{name}_icon.png'), icon)
    save_png(os.path.join(OUT, f'skill_{name}_icon_cd.png'), icon_cd)

S = 8
pics = [load(f) for f in ('skill_slash_icon.png',)] + [
    [[tuple(p) for p in row] for row in img_rows]
    for img_rows in ()]
res = []
names = [os.path.join(UI, 'skill_slash_icon.png')] + [os.path.join(OUT, f'skill_{n}_icon{s}.png') for n in ('guard', 'spread', 'breath') for s in ('', '_cd')]
loaded = []
for p in names:
    rows = img.load(p)[3]
    loaded.append([[tuple(rows[y][x * 4:x * 4 + 3]) for x in range(32)] for y in range(32)])
for y in range(32 * S):
    r = bytearray()
    for pic in loaded:
        for x in range(32 * S):
            r += bytes(pic[y // S][x // S])
        r += bytes(8 * 3)
    res.append(r)
img.save(os.path.join(OUT, 'skill_icons_preview.png'), res, (32 * S + 8) * len(loaded))
print('ok')
