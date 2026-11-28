"""피격, 사망 (4방향). 대기 그림(idle_v7.png) 첫 프레임을 밀고, 젖히고, 무릎 꿇리고, 쓰러뜨려서 만듦.

피격 6프레임 (초당 12, 0.5초)
 0  맞는 순간: 하얗게 번쩍, 뒤로 밀리며 상체가 젖혀짐
 1  가장 많이 젖혀짐, 붉게 물듦
 2~4 돌아옴
 5  대기 자세
사망 14프레임 (초당 10, 1.4초, 마지막 프레임에서 멈춤)
 0~1 피격과 같음
 2  비틀거리며 검을 놓침 (2~4 검이 돌며 떨어져 바닥에 닿고, 5에서 한 번 튐)
 3~7 한쪽 무릎을 꿇고 고개를 떨굼
 8~11 앞으로 쓰러짐 (11에서 바닥에 닿으며 살짝 튐)
 12~13 엎드린 채 멈춤
- 정면·뒷모습은 맞으면 진행 반대쪽으로 밀리고, 쓰러질 땐 옆으로 넘어짐
출력: hit.png (6열), death.png (14열) (64x64 칸, 4줄, 위에서부터 위·오른쪽·왼쪽·아래), *_preview.gif
"""
import os, struct, zlib, math

HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, 'make_idle_v2.py'), encoding='utf-8').read()
_i = _src.index('def lzw_encode')
_j = _src.index('\n\n\n', _i)
exec(_src[_i:_j])
OUTLINE = (16, 13, 20)


def load_png(path):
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
    return w, rows


def save_png(path, rows, w, h):
    raw = b''.join(b'\0' + bytes(r) for r in rows)
    chunk = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0))
                           + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))


# 대기 그림 첫 프레임 (줄: 위, 오른쪽, 왼쪽, 아래)
_w, _rows = load_png(os.path.join(HERE, 'idle_v7.png'))


def cell(row):
    return [[(tuple(_rows[row * 64 + y][x * 4:x * 4 + 3]) if _rows[row * 64 + y][x * 4 + 3] else None)
             for x in range(64)] for y in range(64)]


BASE = {'up': cell(0), 'right': cell(1), 'left': cell(2), 'down': cell(3)}


def blank():
    return [[None] * 64 for _ in range(64)]


def mirror(img):
    return [list(reversed(r)) for r in img]


def shift(img, dx, dy):
    out = blank()
    for y in range(64):
        for x in range(64):
            if img[y][x] is not None and 0 <= x + dx < 64 and 0 <= y + dy < 64:
                out[y + dy][x + dx] = img[y][x]
    return out


def cleanup(out):
    """돌리거나 기울이며 생긴 구멍 메우고 윤곽선 다시 두르기."""
    nb = lambda x, y: [out[y + b][x + a] for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= x + a < 64 and 0 <= y + b < 64]
    for y in range(64):
        for x in range(64):
            if out[y][x] is None:
                n = [c for c in nb(x, y) if c is not None and c != OUTLINE]
                if len(n) >= 3:
                    out[y][x] = max(set(n), key=n.count)
    for y in range(64):
        for x in range(64):
            if out[y][x] is None and any(c is not None and c != OUTLINE for c in nb(x, y)):
                out[y][x] = OUTLINE
    return out


def shear(img, lean, pivot=40, top=6):
    """위로 갈수록 x를 -lean만큼 (왼쪽을 볼 때 +lean = 앞으로 숙임, -lean = 뒤로 젖힘)."""
    out = blank()
    for y in range(64):
        u = max(0, pivot - y) / (pivot - top)
        s = round(lean * u)
        for x in range(64):
            c = img[y][x]
            if c is not None and 0 <= x - s < 64:
                if out[y][x - s] is None or y >= pivot:
                    out[y][x - s] = c
    return cleanup(out)


def kneel(img, k, hip=44, droop=0):
    """엉덩이 위를 k칸 내림(무릎 꿇기), droop: 상체를 앞으로 숙임."""
    out = blank()
    for y in range(64):
        if y >= hip:
            out[y] = img[y][:]
        elif y - k >= 0:
            out[y] = img[y - k][:]
    return shear(out, droop, pivot=hip) if droop else out


def fall(img, deg, hip=44):
    """왼쪽(앞)으로 쓰러짐: 엉덩이 위는 엉덩이를 축으로 돌며 바닥으로, 아래(다리)는 납작하게 뒤로."""
    t = min(1.0, deg / 90)
    out = blank()
    hgt = 56 - hip
    nh = max(3, round(hgt * (1 - 0.6 * t)))
    for k in range(nh):
        sy = hip + min(hgt - 1, round(k * hgt / nh))
        yy = 56 - nh + k
        for x in range(64):
            c = img[sy][x]
            nx = x + round(6 * t)
            if c is not None and 0 <= nx < 64:
                out[yy][nx] = c
    a = math.radians(deg)
    c_, s_ = math.cos(a), math.sin(a)
    px, py = 33.0, float(hip)
    tx, ty = 10 * t, 6 * t
    for y in range(64):
        for x in range(64):
            rx, ry = x - tx - px, y - ty - py
            sx, sy = round(px + rx * c_ - ry * s_), round(py + rx * s_ + ry * c_)
            if 0 <= sx < 64 and 0 <= sy < hip and img[sy][sx] is not None:
                out[y][x] = img[sy][sx]
    return cleanup(out)


def tint(img, color, a):
    return [[c if c is None or c == OUTLINE else tuple(round(c[i] * (1 - a) + color[i] * a) for i in range(3)) for c in row] for row in img]   # 윤곽선은 그대로


WHITE, RED = (255, 255, 255), (200, 40, 40)
# 피격 (뒤로 밀림, 젖힘, 색, 세기) - 왼쪽을 보는 옆모습 기준
HIT = [(3, -4, WHITE, 0.55), (4, -6, RED, 0.3), (3, -4, None, 0), (2, -2, None, 0), (1, -1, None, 0), (0, 0, None, 0)]


def hit_side(img, f):
    push, lean, col, a = HIT[f]
    out = shift(shear(img, lean), push, 0)
    return tint(out, col, a) if col else out


def hit_vertical(img, f, back_dy):
    push, _, col, a = HIT[f]
    out = shift(img, 0, round(back_dy * push / 2))
    return tint(out, col, a) if col else out


# 사망 (무릎 꿇는 칸, 숙임, 쓰러짐 각도). 0~1은 피격과 같음
DEATH = [None, None, (0, 3, 0), (3, 4, 0), (6, 5, 0), (8, 6, 0), (8, 7, 0), (8, 7, 0),
         (8, 7, 25), (8, 7, 55), (8, 7, 80), (8, 7, 96), (8, 7, 90), (8, 7, 90)]


BLADE = [(232, 237, 244), (178, 186, 199), (122, 130, 145)]
IRON = [(170, 176, 188), (112, 118, 132), (70, 75, 88)]
LEATHER = [(96, 72, 58), (68, 50, 41), (44, 32, 27)]


def take_sword(img):
    """손에 든 검을 떼어냄 -> (검 없는 그림, 크로스가드 위치, 칼끝 방향 각도)."""
    out = [r[:] for r in img]
    blade = [(x, y) for y in range(64) for x in range(64) if img[y][x] in BLADE]
    guard = [(x, y) for y in range(64) for x in range(64) if img[y][x] in IRON
             and any(abs(x - bx) <= 2 and abs(y - by) <= 2 for bx, by in blade)]
    for x, y in blade + guard:
        out[y][x] = None
    if guard:
        gx = sum(x for x, _ in guard) / len(guard)
        gy = sum(y for _, y in guard) / len(guard)
    else:                                                 # 뒷모습: 크로스가드가 망토에 가려짐 -> 몸 쪽 칼날 끝
        gx, gy = min(blade, key=lambda p: (p[0] - 32) ** 2 + (p[1] - 30) ** 2)
    tx, ty = max(blade, key=lambda p: (p[0] - gx) ** 2 + (p[1] - gy) ** 2)
    ang = math.degrees(math.atan2(ty - gy, tx - gx))
    for y in range(64):                                   # 검을 두르던 윤곽선 지우기
        for x in range(64):
            if out[y][x] == OUTLINE and not any(
                    out[y + b][x + a] not in (None, OUTLINE)
                    for a in (-1, 0, 1) for b in (-1, 0, 1) if 0 <= x + a < 64 and 0 <= y + b < 64):
                out[y][x] = None
    return cleanup(out), (gx, gy), ang


def draw_sword(img, guard, ang, length=20):
    """바닥에 떨어지는 검을 따로 그려 그림 위에 얹음 (한 칸 윤곽선 포함)."""
    layer = blank()
    gx, gy = guard
    ux, uy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    px, py = -uy, ux

    def put(x, y, c):
        x, y = round(x), round(y)
        if 0 <= x < 64 and 0 <= y < 64:
            layer[y][x] = c
    for k in range(2, length * 2 + 1):                    # 칼날
        t = k / 2
        put(gx + ux * t, gy + uy * t, BLADE[0])
        if t < length - 2:
            put(gx + ux * t + px * 0.7, gy + uy * t + py * 0.7, BLADE[1] if t < length - 5 else BLADE[2])
    for k in range(-3, 4):                                # 크로스가드
        put(gx + px * k, gy + py * k, IRON[2] if abs(k) == 3 else IRON[1] if k > 0 else IRON[0])
    for k in range(1, 5):                                 # 손잡이
        put(gx - ux * k, gy - uy * k, LEATHER[1] if k % 2 else LEATHER[2])
    put(gx - ux * 5, gy - uy * 5, IRON[0])                # 폼멜
    out = [r[:] for r in img]
    for y in range(64):
        for x in range(64):
            if layer[y][x] is None and any(0 <= x + a < 64 and 0 <= y + b < 64 and layer[y + b][x + a] is not None
                                           for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out[y][x] = OUTLINE
    for y in range(64):
        for x in range(64):
            if layer[y][x] is not None:
                out[y][x] = layer[y][x]
    return out


# 떨어지는 검 (진행 0~1, 튀어오름). 2에서 손을 놓고 4에서 바닥에 닿아 5에서 한 번 튐
DROP = {2: (0.2, 0), 3: (0.6, 0), 4: (1.0, 0), 5: (1.0, 1)}
GROUND = 58


def death_frame(img, f, hit):
    if DEATH[f] is None:
        return hit(img, f)
    body, (gx, gy), ang = take_sword(img)
    k, droop, deg = DEATH[f]
    out = kneel(body, k, droop=droop)
    out = fall(out, deg) if deg else out
    # 바닥에 놓일 자세: 가까운 가로 방향으로 눕고, 칼이 칸 밖으로 나가지 않게
    end_ang = 180.0 if math.cos(math.radians(ang)) < 0 else 0.0
    egx = min(max(gx, 24), 58) if end_ang == 180 else min(max(gx, 6), 40)
    t, bounce = DROP.get(f, (1.0, 0))
    e = t * t                                             # 떨어질수록 빨라짐
    cx = gx + (egx - gx) * t
    cy = gy + (GROUND - gy) * e - bounce * 2
    ca = ang + (end_ang - ang + (360 if end_ang - ang < -180 else -360 if end_ang - ang > 180 else 0)) * t
    if bounce:
        ca += 10 if end_ang == 0 else -10
    return draw_sword(out, (cx, cy), ca)


hit_down = lambda i, g: hit_vertical(i, g, -1)       # 아래를 볼 때 맞으면 위(뒤)로 밀림
hit_up = lambda i, g: hit_vertical(i, g, 1)
hit = {
    'left': [hit_side(BASE['left'], f) for f in range(6)],
    'right': [mirror(hit_side(mirror(BASE['right']), f)) for f in range(6)],
    'down': [hit_down(BASE['down'], f) for f in range(6)],
    'up': [hit_up(BASE['up'], f) for f in range(6)],
}
death = {
    'left': [death_frame(BASE['left'], f, hit_side) for f in range(14)],
    'right': [mirror(death_frame(mirror(BASE['right']), f, hit_side)) for f in range(14)],
    'down': [death_frame(BASE['down'], f, hit_down) for f in range(14)],
    'up': [mirror(death_frame(mirror(BASE['up']), f, hit_up)) for f in range(14)],
}


def write(name, anim, n, fps):
    sheet = []
    for d in ('up', 'right', 'left', 'down'):
        for y in range(64):
            row = bytearray()
            for fr in anim[d]:
                for x in range(64):
                    c = fr[y][x]
                    row += bytes((*c, 255)) if c else b'\0\0\0\0'
            sheet.append(row)
    save_png(os.path.join(HERE, name + '.png'), sheet, 64 * n, 256)
    BG, SCALE, GAP = (52, 50, 58), 4, 10
    order = [anim[d] for d in ('down', 'left', 'right', 'up')]
    GW, GH = (64 * SCALE + GAP) * 4, 64 * SCALE
    colors = [BG]
    for d in order:
        for fr in d:
            for row in fr:
                for c in row:
                    if c and c not in colors:
                        colors.append(c)
    colors = colors[:256]
    index = {c: i for i, c in enumerate(colors)}

    def idx(c):
        if c in index:
            return index[c]
        return min(range(len(colors)), key=lambda i: sum((colors[i][k] - c[k]) ** 2 for k in range(3)))
    ps = 1
    while (1 << ps) < len(colors):
        ps += 1
    gif = bytearray(b'GIF89a' + struct.pack('<HHBBB', GW, GH, 0x80 | (ps - 1), 0, 0))
    for i in range(1 << ps):
        gif += bytes(colors[i] if i < len(colors) else (0, 0, 0))
    gif += b'!\xff\x0bNETSCAPE2.0\x03\x01\x00\x00\x00'
    for f in range(n):
        delay = round(100 / fps) * (10 if (name == 'death' and f == n - 1) else 1)
        gif += b'!\xf9\x04\x00' + struct.pack('<H', delay) + b'\x00\x00'
        gif += b',' + struct.pack('<HHHHB', 0, 0, GW, GH, 0)
        pixels = []
        for py in range(GH):
            for px in range(GW):
                d, x = divmod(px, 64 * SCALE + GAP)
                c = order[d][f][py // SCALE][x // SCALE] if x < 64 * SCALE else None
                pixels.append(idx(c or BG))
        ms = max(2, ps)
        data = lzw_encode(pixels, ms)
        gif += bytes([ms])
        for k in range(0, len(data), 255):
            gif += bytes([len(data[k:k + 255])]) + data[k:k + 255]
        gif += b'\x00'
    gif += b';'
    open(os.path.join(HERE, name + '_preview.gif'), 'wb').write(gif)


write('hit', hit, 6, 12)
write('death', death, 14, 10)
print('ok')
