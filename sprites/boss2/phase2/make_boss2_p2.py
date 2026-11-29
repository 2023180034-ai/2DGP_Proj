"""보스2(궁수) 2페이즈 그림 만들기
- 모든 동작 시트를 '핏빛 궁수'로 색 바꾸기: 초록 망토 -> 검붉은 망토, 눈 -> 붉게 빛남, 붉은 장식 더 밝게
  (원본 그림의 색 20여 개를 표로 1:1로 바꿈 -> 칸 배치·프레임 수는 원본과 같음)
- boss2_summon_p2.png: 기둥 소환(변신) 동작 12프레임, 레인 샤워 동작으로 활을 하늘로 들고
  색이 1페이즈 -> 2페이즈로 서서히 바뀌며 붉은 기운이 몸을 감싸다가 7프레임에 하늘로 한 발 (이때 기둥이 솟아오름)
실행: python make_boss2_p2.py <sprites/boss2 폴더> <출력 폴더 (sprites/boss2/phase2)>
"""
import os, struct, sys, zlib

SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
CELL = 128
SHEETS = ('idle', 'walk', 'rain_shot', 'shoot', 'snipe_charge', 'snipe_fire', 'backstep')

# 1페이즈 색 -> 2페이즈 색 (알파는 그대로)
REMAP = {
    (26, 30, 30): (52, 16, 22),      # 망토 어두운 면
    (38, 46, 44): (84, 26, 32),      # 망토
    (54, 64, 60): (122, 40, 44),     # 망토 밝은 면
    (196, 214, 190): (255, 104, 70),  # 눈 -> 붉게 빛남
    (110, 38, 34): (196, 58, 42),    # 붉은 장식
    (230, 220, 200): (255, 150, 120),  # 화살 빛줄기 (반투명)
}
AURA = (230, 40, 30)


def load(path):
    d = open(path, 'rb').read(); pos = 8; idat = b''
    while pos < len(d):
        n, = struct.unpack('>I', d[pos:pos + 4]); t = d[pos + 4:pos + 8]; b = d[pos + 8:pos + 8 + n]; pos += 12 + n
        if t == b'IHDR':
            w, h, bd, ct = struct.unpack('>IIBB', b[:10])
        elif t == b'IDAT':
            idat += b
    bpp = {2: 3, 6: 4}[ct]
    raw = zlib.decompress(idat); st = w * bpp; prev = bytearray(st); rows = []; i = 0
    for y in range(h):
        f = raw[i]; line = bytearray(raw[i + 1:i + 1 + st]); i += 1 + st
        if f == 1:
            for x in range(bpp, st): line[x] = (line[x] + line[x - bpp]) & 255
        elif f == 2:
            for x in range(st): line[x] = (line[x] + prev[x]) & 255
        elif f == 3:
            for x in range(st): line[x] = (line[x] + ((line[x - bpp] if x >= bpp else 0) + prev[x]) // 2) & 255
        elif f == 4:
            for x in range(st):
                a = line[x - bpp] if x >= bpp else 0; b = prev[x]; c = prev[x - bpp] if x >= bpp else 0
                p = a + b - c; pa = abs(p - a); pb = abs(p - b); pc = abs(p - c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append(line); prev = line
    return w, h, [[tuple(r[x * 4:x * 4 + 4]) for x in range(w)] for r in rows]


def save(path, pic):
    raw = b''.join(b'\0' + b''.join(bytes(c) for c in row) for row in pic)
    ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', len(pic[0]), len(pic), 8, 6, 0, 0, 0))
                           + ch(b'IDAT', zlib.compress(raw, 9)) + ch(b'IEND', b''))


def recolor(c, t=1.0):
    """t: 0 = 1페이즈 색, 1 = 2페이즈 색 (사이는 섞음)."""
    if c[3] == 0:
        return c
    to = REMAP.get(c[:3])
    if to is None:
        return c
    return tuple(round(c[i] + (to[i] - c[i]) * t) for i in range(3)) + (c[3],)


for name in SHEETS:
    w, h, pic = load(os.path.join(SRC, f'boss2_{name}.png'))
    save(os.path.join(OUT, f'boss2_{name}_p2.png'), [[recolor(c) for c in row] for row in pic])

# ---------- 기둥 소환(변신) 동작 ----------
w, h, rain = load(os.path.join(SRC, 'boss2_rain_shot.png'))
# (레인 샤워 프레임, 색 바뀐 정도 0~1, 붉은 기운 0~1)
FRAMES = [(0, 0.0, 0.0), (1, 0.0, 0.1), (2, 0.1, 0.25), (3, 0.25, 0.45), (3, 0.5, 0.7), (3, 0.75, 0.9),
          (3, 1.0, 1.0), (4, 1.0, 1.0), (5, 1.0, 0.75), (6, 1.0, 0.5), (9, 1.0, 0.3), (9, 1.0, 0.1)]


def cell(pic, frame, row):
    return [r[frame * CELL:(frame + 1) * CELL] for r in pic[row * CELL:(row + 1) * CELL]]


def with_aura(c, strength, phase):
    out = [list(r) for r in c]
    solid = {(x, y) for y in range(CELL) for x in range(CELL) if c[y][x][3] >= 200}
    if strength <= 0:
        return out
    for ring, base in ((1, 0.75), (2, 0.4), (3, 0.18)):
        for y in range(CELL):
            for x in range(CELL):
                if out[y][x][3] or (x, y) in solid:
                    continue
                near = any((x + dx, y + dy) in solid for dx in range(-ring, ring + 1) for dy in range(-ring, ring + 1)
                           if max(abs(dx), abs(dy)) == ring)
                if near and (ring == 1 or (x * 3 + y * 5 + phase) % (ring + 1) == 0):   # 바깥 고리는 성글게 일렁임
                    out[y][x] = AURA + (round(255 * base * strength),)
    return out


sheet_rows = []
for row in range(4):
    cells = []
    for k, (f, t, aura) in enumerate(FRAMES):
        c = [[recolor(px, t) for px in r] for r in cell(rain, f, row)]
        cells.append(with_aura(c, aura, k))
    for y in range(CELL):
        sheet_rows.append([px for c in cells for px in c[y]])
save(os.path.join(OUT, 'boss2_summon_p2.png'), sheet_rows)

# 확인용: 한 줄씩 (아래 방향 = 시트 맨 아래 줄)
prev = []
BG = (80, 76, 86)
for row in (3, 1):
    for y in range(row * CELL + 20, row * CELL + 124):
        line = []
        for x in range(len(sheet_rows[0])):
            c = sheet_rows[y][x]
            a = c[3] / 255
            line += [tuple(round(BG[i] * (1 - a) + c[i] * a) for i in range(3)) + (255,)] * 2
        prev.append(line); prev.append(line)
save(os.path.join(OUT, 'summon_preview.png'), prev)
print('ok')
