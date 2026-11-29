"""플레이어 스킬 동작 3가지 (+ 막기 이펙트). 대기(idle_v7.png)·공격(attack_v7.png) 그림을 바탕으로 만듦.

- player_guard.png      64칸 8프레임: 0~2 검을 들어 올려 가로로 막는 자세로 낮게 웅크림 / 3~7 그 자세로 버팀 (숨쉬듯 1칸)
- guard_barrier.png     96칸 10프레임 (1줄): 0~2 하얀 막이 퍼지며 생김 / 3~6 반투명하게 일렁임(반복) / 7~9 깨지며 사라짐
- player_spread.png     64칸 10프레임: 0~2 검을 머리 위로 들어 올림 / 3 모음 / 4 앞으로 겨눔(번쩍 = 화살 발사) / 5~6 버팀 / 7~9 돌아옴
- player_breath.png     64칸 10프레임: 0~2 숨을 들이쉼(뒤로 젖히며 가슴을 폄) / 3 고개를 앞으로 쭉 내밂 / 4~7 내민 채 불을 뿜음(반복, 3초) / 8~9 돌아옴
칸 배치는 다른 플레이어 시트와 같음 (줄: 위에서부터 위·오른쪽·왼쪽·아래)
출력: 위 png들 + skills_preview.png (확인용)
"""
import math, os, struct, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
OUTLINE = (16, 13, 20)
ROWS = ('up', 'right', 'left', 'down')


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
    return rows


def save_png(path, pic):
    """pic: [[(r,g,b) or (r,g,b,a) or None]]"""
    def px(c):
        if c is None:
            return b'\0\0\0\0'
        return bytes(c) if len(c) == 4 else bytes((*c, 255))
    raw = b''.join(b'\0' + b''.join(px(c) for c in row) for row in pic)
    ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', len(pic[0]), len(pic), 8, 6, 0, 0, 0))
                           + ch(b'IDAT', zlib.compress(raw, 9)) + ch(b'IEND', b''))


def cells(path):
    rows = load_png(os.path.join(HERE, path))
    frames = len(rows[0]) // 4 // 64
    out = {}
    for r, name in enumerate(ROWS):
        out[name] = [[[tuple(rows[r * 64 + y][(f * 64 + x) * 4:(f * 64 + x) * 4 + 3]) if rows[r * 64 + y][(f * 64 + x) * 4 + 3] else None
                       for x in range(64)] for y in range(64)] for f in range(frames)]
    return out


IDLE = cells('idle_v7.png')
ATTACK = cells('attack_v7.png')


def blank():
    return [[None] * 64 for _ in range(64)]


def copy(img):
    return [r[:] for r in img]


def cleanup(out):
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


def lean(img, row, amount, pivot=40, top=6):
    """상체를 보는 쪽 앞(+)·뒤(-)로 기울임. 옆모습은 가로로, 앞·뒷모습은 머리가 아래(앞쪽)·위로 움직임."""
    if amount == 0:
        return copy(img)
    out = blank()
    fwd = {'left': -1, 'right': 1}.get(row, 0)
    for y in range(64):
        u = max(0, pivot - y) / (pivot - top)
        for x in range(64):
            c = img[y][x]
            if c is None:
                continue
            if fwd:
                nx, ny = x + round(amount * u * fwd), y + round(abs(amount) * 0.25 * u * u)
            else:
                sign = 1 if row == 'down' else -1        # 앞모습: 앞(화면 아래)으로 숙임 / 뒷모습: 머리가 위(멀리)로
                nx, ny = x, y + round(amount * 0.8 * u * sign)
            if 0 <= nx < 64 and 0 <= ny < 64 and (out[ny][nx] is None or y >= pivot):
                out[ny][nx] = c
    return cleanup(out)


def crouch(img, k, hip=44):
    """엉덩이 위를 k칸 내림 (낮은 자세)."""
    out = blank()
    for y in range(64):
        src = y if y >= hip else y - k
        if 0 <= src < 64:
            out[y] = img[src][:]
    return out


def shift(img, dx, dy):
    out = blank()
    for y in range(64):
        for x in range(64):
            if img[y][x] is not None and 0 <= x + dx < 64 and 0 <= y + dy < 64:
                out[y + dy][x + dx] = img[y][x]
    return out


BLADE = {(232, 237, 244), (178, 186, 199), (122, 130, 145)}


def sword_tip(img, row):
    """칼날 끝 (보는 쪽으로 가장 먼 칼날 칸)."""
    pts = [(x, y) for y in range(64) for x in range(64) if img[y][x] in BLADE]
    if not pts:
        return 32, 30
    key = {'left': lambda p: -p[0], 'right': lambda p: p[0], 'down': lambda p: p[1], 'up': lambda p: -p[1]}[row]
    return max(pts, key=key)


def flash(img, cx, cy, size, color=(235, 245, 255)):
    """번쩍 (별 모양 빛)."""
    out = copy(img)
    for k in range(-size, size + 1):
        for (x, y) in ((cx + k, cy), (cx, cy + k)):
            if 0 <= x < 64 and 0 <= y < 64:
                out[y][x] = color if abs(k) < size else (150, 190, 240)
    for k in range(-(size // 2), size // 2 + 1):
        for (x, y) in ((cx + k, cy + k), (cx + k, cy - k)):
            if 0 <= x < 64 and 0 <= y < 64 and out[y][x] is None:
                out[y][x] = (190, 215, 250)
    return out


def flatten_alpha(img):
    return img


# ---------- 막기 ----------
guard = {}
for row in ROWS:
    a = ATTACK[row]
    hold = crouch(a[3], 2)                       # 검을 가로로 들어 막는 자세로 낮게
    guard[row] = [a[0], a[2], hold, hold, crouch(a[3], 3), crouch(a[3], 3), hold, hold]

# ---------- 막기 이펙트 (하얀 막) ----------
B = 96
barrier = []


def dome(radius, alpha_fill, alpha_ring, phase, cracks=0.0, scatter=0.0):
    pic = [[None] * B for _ in range(B)]
    cx, cy = B / 2, B / 2 + 4
    rx, ry = radius, radius * 1.05
    for y in range(B):
        for x in range(B):
            dx, dy = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            d = math.hypot(dx, dy)
            if d > 1.0:
                continue
            ring = d > 0.86
            shine = 0.55 < d < 0.7 and -0.9 < math.atan2(dy, dx) + 2.2 < 0.5   # 왼쪽 위 반짝임
            wave = 0.5 + 0.5 * math.sin(d * 9 - phase)
            if cracks and ((x * 7 + y * 13) % 11 < cracks * 11) and not ring:
                continue                                            # 깨질 때 구멍이 숭숭
            a = alpha_ring if ring else alpha_fill * (0.7 + 0.3 * wave)
            if shine:
                a = min(255, a + 90)
            color = (240, 248, 255) if ring or shine else (205, 225, 250)
            nx, ny = x, y
            if scatter:                                             # 깨지면 조각이 바깥으로
                nx, ny = round(cx + (x - cx) * (1 + scatter)), round(cy + (y - cy) * (1 + scatter))
            if 0 <= nx < B and 0 <= ny < B:
                pic[ny][nx] = (*color, round(a))
    return pic


for i, r in enumerate((14, 30, 40)):
    barrier.append(dome(r, 70, 230 - i * 20, i))
for i in range(4):
    barrier.append(dome(40 + (i % 2), 60, 200, i * 1.6))
for i, s in enumerate((0.05, 0.18, 0.35)):
    barrier.append(dome(40, 50 - i * 15, 180 - i * 60, i, cracks=0.3 + 0.25 * i, scatter=s))

# ---------- 스프레드 애로우 ----------
spread = {}
for row in ROWS:
    a = ATTACK[row]
    point = a[7]                                 # 앞으로 겨눈 자세
    tx, ty = sword_tip(point, row)
    spread[row] = [a[0], a[1], a[2], a[2], flash(point, tx, ty, 6), flash(point, tx, ty, 3), point, a[9], a[10], a[11]]

# ---------- 브레스 ----------
FIRE = [(255, 240, 170), (255, 170, 60), (220, 80, 30)]


def mouth(img, row):
    """입 자리: 옆모습은 머리(위쪽 10~24줄)에서 보는 쪽으로 가장 앞, 앞모습은 얼굴 아래 가운데. 뒷모습은 없음."""
    head = [(x, y) for y in range(6, 26) for x in range(64) if img[y][x] is not None]
    if not head or row == 'up':
        return None
    if row == 'down':
        ys = [y for x, y in head if 28 <= x <= 36]
        return 32, (max(ys) - 3) if ys else 20
    key = (lambda p: -p[0]) if row == 'left' else (lambda p: p[0])
    x, y = max(head, key=key)
    return x, y + 4


def glow(img, row, size):
    """입에 불씨 (size 0 = 없음)."""
    m = mouth(img, row)
    if m is None or size == 0:
        return img
    out = copy(img)
    mx, my = m
    for y in range(my - size, my + size + 1):
        for x in range(mx - size, mx + size + 1):
            d = abs(x - mx) + abs(y - my)
            if d <= size and 0 <= x < 64 and 0 <= y < 64:
                out[y][x] = FIRE[min(2, d)]
    return out


breath = {}
for row in ROWS:
    base = IDLE[row][0]
    inhale = [lean(base, row, -2), shift(lean(base, row, -4), 0, -1), shift(lean(base, row, -5), 0, -1)]   # 뒤로 젖히며 가슴을 폄
    out = [glow(lean(base, row, 9), row, 2)]                                                       # 고개를 앞으로 쭉
    loop = [glow(lean(base, row, k), row, g) for k, g in ((11, 2), (12, 3), (11, 2), (12, 3))]     # 내민 채 불을 뿜음
    back = [lean(base, row, 5), lean(base, row, 2)]
    breath[row] = inhale + out + loop + back


def write(name, anim):
    frames = len(anim['up'])
    pic = []
    for row in ROWS:
        for y in range(64):
            pic.append([anim[row][f][y][x] for f in range(frames) for x in range(64)])
    save_png(os.path.join(HERE, name), pic)


write('player_guard.png', guard)
write('player_spread.png', spread)
write('player_breath.png', breath)
save_png(os.path.join(HERE, 'guard_barrier.png'), [[px for f in barrier for px in f[y]] for y in range(B)])

# 확인용: 아래·오른쪽 줄을 3배로, 막기 칸에는 막을 겹쳐서
S = 3
BG = (90, 88, 96)
prev = []


def put_row(frames_imgs, overlay=None):
    for y in range(64 * S):
        line = []
        for f, img in enumerate(frames_imgs):
            for x in range(64 * S):
                c = img[y // S][x // S]
                base = c if c is not None else BG
                if overlay is not None:
                    o = overlay[f][(y // S) + 16][(x // S) + 16] if overlay[f] else None
                    if o is not None:
                        a = o[3] / 255
                        base = tuple(round(base[i] * (1 - a) + o[i] * a) for i in range(3))
                line.append(base + (255,) if len(base) == 3 else base)
            line += [(30, 30, 36, 255)] * 4
        width = (64 * S + 4) * 10
        line += [(30, 30, 36, 255)] * (width - len(line))
        prev.append(line)


for anim, ov in ((guard, [barrier[min(i, 6)] for i in range(8)]), (spread, None), (breath, None)):
    for row in ('down', 'right'):
        put_row(anim[row], ov)
save_png(os.path.join(HERE, 'skills_preview.png'), prev)
print('ok')
