"""보스2 뒷모습 화살통 고치기: 화살통 위(어깨, 화살 깃)와 아래(등 가운데 갈색 조각) 사이가 망토에 가려
조각만 보이던 것을, 어깨에서 허리까지 한 줄로 이어진 가죽 통으로 다시 그림.
- 뒷모습 줄(시트 맨 위 줄 = pico2d 3번 줄)의 모든 프레임
- 등 가운데 따로 떨어져 있던 갈색 조각은 망토 색으로 메우고, 어깨 입구에서 비스듬히 내려오는 통을 그림
실행: python fix_quiver.py <원본 시트 폴더> <출력 폴더> [미리보기 png]
"""
import os, struct, sys, zlib

SRC, OUT = sys.argv[1], sys.argv[2]
PREVIEW = sys.argv[3] if len(sys.argv) > 3 else None
CELL = 128
SHEETS = ('idle', 'walk', 'rain_shot', 'shoot', 'snipe_charge', 'snipe_fire', 'backstep')
INK = (10, 9, 12, 255)
DARK, MID, LIGHT, HI = (52, 36, 28, 255), (78, 54, 38, 255), (104, 74, 50, 255), (124, 90, 58, 255)
CLOAK = {(38, 46, 44), (26, 30, 30), (54, 64, 60)}
BROWN_BODY = {DARK[:3], MID[:3]}
TOP_BLOCK = {MID[:3], LIGHT[:3]}


def load(path):
    d = open(path, 'rb').read(); pos = 8; idat = b''
    while pos < len(d):
        n, = struct.unpack('>I', d[pos:pos + 4]); t = d[pos + 4:pos + 8]; b = d[pos + 8:pos + 8 + n]; pos += 12 + n
        if t == b'IHDR':
            w, h, bd, ct = struct.unpack('>IIBB', b[:10])
        elif t == b'IDAT':
            idat += b
    bpp = 4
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
    return [[tuple(r[x * 4:x * 4 + 4]) for x in range(w)] for r in rows]


def save(path, pic):
    raw = b''.join(b'\0' + b''.join(bytes(c) for c in row) for row in pic)
    ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', len(pic[0]), len(pic), 8, 6, 0, 0, 0))
                           + ch(b'IDAT', zlib.compress(raw, 9)) + ch(b'IEND', b''))


def seg(px, py, a, b):
    (ax, ay), (bx, by) = a, b
    vx, vy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / (vx * vx + vy * vy)))
    return px - ax - vx * t, py - ay - vy * t, vx, vy


def fix_cell(pic, x0):
    """pic: 시트 전체, x0: 칸 왼쪽. 뒷모습 줄(y 0~127)만 고침. 고쳤으면 True."""
    get = lambda x, y: pic[y][x0 + x]
    # 등 가운데 갈색 조각 (어깨보다 아래)
    patch = [(x, y) for y in range(56, 100) for x in range(40, 90) if get(x, y)[3] and get(x, y)[:3] in BROWN_BODY]
    if len(patch) < 15:
        return False
    py0, py1 = min(p[1] for p in patch), max(p[1] for p in patch)
    px0, px1 = min(p[0] for p in patch), max(p[0] for p in patch)
    # 어깨 입구 (조각 위쪽, 왼쪽의 갈색 덩어리)
    top = [(x, y) for y in range(max(0, py0 - 24), py0 - 3) for x in range(px0 - 10, px0 + 4)
           if get(x, y)[3] and get(x, y)[:3] in TOP_BLOCK]
    if top:
        tx = sum(p[0] for p in top) / len(top)
        ty = min(p[1] for p in top) + 1
    else:
        tx, ty = px0 - 2.5, py0 - 12
    # 1) 조각을 망토 색으로 메움 (위·아래 망토 색을 따라)
    for x, y in patch:
        for dy in range(1, 12):
            c = get(x, y + dy)
            if c[3] and c[:3] in CLOAK:
                pic[y][x0 + x] = c
                break
    # 2) 어깨 입구에서 조각 아래 끝까지 비스듬한 통
    a = (tx, ty)
    b = ((px0 + px1) / 2 + 1, py1 + 2)
    cells = {}
    for y in range(int(ty) - 1, int(b[1]) + 4):
        for x in range(int(min(a[0], b[0])) - 5, int(max(a[0], b[0])) + 6):
            dx, dy, vx, vy = seg(x + 0.5, y + 0.5, a, b)
            dist = (dx * dx + dy * dy) ** 0.5
            n = (vx * vx + vy * vy) ** 0.5
            side = (dx * vy - dy * vx) / n          # + = 화면 왼쪽(빛 받는 쪽)
            if dist <= 2.6:
                cells[(x, y)] = HI if side > 1.4 else LIGHT if side > 0.2 else MID if side > -1.2 else DARK
            elif dist <= 3.6:
                cells.setdefault((x, y), INK)
    for (x, y), c in cells.items():
        cur = get(x, y)
        if c == INK:
            if cur[3] and cur[:3] in CLOAK:          # 윤곽선은 망토 위에만
                pic[y][x0 + x] = INK
        elif cur[3]:                                 # 몸 안에서만 (바깥 허공엔 안 그림)
            if cur[:3] in CLOAK or cur[:3] in BROWN_BODY or cur[:3] in TOP_BLOCK or cur == INK:
                pic[y][x0 + x] = c
    # 통 가운데쯤 가죽 띠 한 줄
    mx, my = a[0] + (b[0] - a[0]) * 0.55, a[1] + (b[1] - a[1]) * 0.55
    for x in range(int(mx) - 2, int(mx) + 3):
        if (x, int(my)) in cells and cells[(x, int(my))] != INK:
            pic[int(my)][x0 + x] = (30, 22, 18, 255)
    return True


previews = []
for name in SHEETS:
    pic = load(os.path.join(SRC, f'boss2_{name}.png'))
    frames = len(pic[0]) // CELL
    fixed = [fix_cell(pic, f * CELL) for f in range(frames)]
    save(os.path.join(OUT, f'boss2_{name}.png'), pic)
    print(name, '고친 프레임', sum(fixed), '/', frames)
    previews.append([row[:] for row in pic[0:CELL]])

if PREVIEW:
    S = 3
    BG = (90, 88, 96)
    width = max(len(p[0]) for p in previews)
    rows = []
    for p in previews:
        for y in range(20, CELL):
            line = bytearray()
            for x in range(width):
                c = p[y][x] if x < len(p[0]) else (0, 0, 0, 0)
                line += bytes(c[:3] if c[3] else BG) * S
            for _ in range(S):
                rows.append([tuple(line[i:i + 3]) + (255,) for i in range(0, len(line), 3)])
    save(PREVIEW, rows)
