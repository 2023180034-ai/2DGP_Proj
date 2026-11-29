"""보스 1·2·3 쓰러지는 그림 만들기 (원본 시트를 돌리고·누르고·옮겨서)

- sprites/boss1/boss1_death.png  64x64 칸 12프레임 x 4방향 (발 32, 59)
    0~1 맞고 휘청(뒤로 젖힘) / 2~4 한쪽 무릎을 꿇으며 숙임 / 5~8 앞으로 쓰러짐(돌림) / 9 바닥에 닿아 살짝 튐 / 10~11 엎드림
- sprites/boss2/boss2_death.png, phase2/boss2_death_p2.png  128x128 칸 14프레임 (발 64, 118)
    보스1과 같이 하얗게 번쩍 -> 위에서부터 가루로 부서져 흩날리며 사라짐
- sprites/boss3/phase1/dragon_death.png, phase2/dragon_death_p2.png  256x200 칸 10프레임 (발 = 칸 아래에서 46)
    0 대기 / 1~2 고개를 들어 울부짖음(위로 늘임) / 3~6 다리가 꺾이며 주저앉음(아래로 누르고 옆으로 퍼짐)
    / 7 배가 바닥에 닿음 / 8~9 엎드린 채 몸의 붉은 빛(눈·용암 금)이 꺼져 감
실행: python make_boss_deaths.py <프로젝트 sprites 폴더> <출력 폴더(미리보기)>
"""
import math, os, struct, sys, zlib

SPR, PREV = sys.argv[1], sys.argv[2]
INK = (10, 9, 12, 255)
CLEAR = (0, 0, 0, 0)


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
    return [[tuple(r[x * bpp:x * bpp + bpp]) + ((255,) if bpp == 3 else ()) for x in range(w)] for r in rows]


def save(path, pic):
    raw = b''.join(b'\0' + b''.join(bytes(c) for c in row) for row in pic)
    ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', len(pic[0]), len(pic), 8, 6, 0, 0, 0))
                           + ch(b'IDAT', zlib.compress(raw, 9)) + ch(b'IEND', b''))


def cell(sheet, frame, row, w, h):
    return [r[frame * w:(frame + 1) * w] for r in sheet[row * h:(row + 1) * h]]


def transform(c, w, h, fx, fy, deg=0.0, sx=1.0, sy=1.0, pivot=None, ground=None, center=False, dy=0):
    """발(fx, fy) 기준으로 누르기(sx, sy)·돌리기(deg, + = 머리가 화면 왼쪽) 뒤 정리.
    pivot: 돌리는 축 (없으면 발). ground: 돌린 뒤 가장 아래가 이 줄에 오게. center: 가로 가운데로."""
    px, py = pivot if pivot else (fx, fy)
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    out = [[CLEAR] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            # 화면(x, y) -> 원본: 돌린 걸 되돌리고, 누른 걸 되돌림
            rx, ry = x - px, y - py
            ox, oy = px + rx * ca - ry * sa, py + rx * sa + ry * ca
            ox = fx + (ox - fx) / sx
            oy = fy + (oy - fy) / sy
            ix, iy = round(ox), round(oy)
            if 0 <= ix < w and 0 <= iy < h and c[iy][ix][3] >= (128 if deg else 1):   # 안 돌리면 반투명 그림자도 같이
                out[y][x] = c[iy][ix]
    solid = lambda x, y: 0 <= x < w and 0 <= y < h and out[y][x][3] >= 128
    for y in range(h):                                  # 돌리며 생긴 구멍
        for x in range(w):
            if not solid(x, y):
                n = [out[y + b][x + a2] for a2, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) if solid(x + a2, y + b)]
                if len(n) >= 3:
                    out[y][x] = max(set(n), key=n.count)
    if deg:                                             # 돌렸으면 윤곽선 다시
        for y in range(h):
            for x in range(w):
                if not solid(x, y) and any(solid(x + a2, y + b) and out[y + b][x + a2][:3] != INK[:3]
                                           for a2, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    out[y][x] = INK
    pts = [(x, y) for y in range(h) for x in range(w) if out[y][x][3]]
    if not pts:
        return out
    mx = (w // 2 - (min(p[0] for p in pts) + max(p[0] for p in pts)) // 2) if center else 0
    my = (ground - max(p[1] for p in pts)) if ground is not None else 0
    my += dy
    if mx or my:
        moved = [[CLEAR] * w for _ in range(h)]
        for x, y in pts:
            if 0 <= x + mx < w and 0 <= y + my < h:
                moved[y + my][x + mx] = out[y][x]
        out = moved
    return out


def kneel(c, w, h, fy, k, hip):
    """엉덩이(hip) 위를 k칸 내림."""
    out = [[CLEAR] * w for _ in range(h)]
    for y in range(h):
        src = y if y >= hip else y - k
        if 0 <= src < h:
            out[y] = list(c[src])
    return out


def dim_glow(c, t):
    """밝고 붉은 빛(눈·용암·불)을 t만큼 어둡게 (0 = 그대로, 1 = 숯 색)."""
    out = []
    for row in c:
        r2 = []
        for px in row:
            r, g, b, a = px
            if a and r > 150 and r > b + 60:            # 주황·붉은 빛
                k = 1 - 0.75 * t
                r2.append((round(r * k), round(g * k), round(b * k + 20 * t), a))
            else:
                r2.append(px)
        out.append(r2)
    return out


def tint(c, color, amount):
    return [[px if px[3] == 0 or px[:3] == INK[:3] else tuple(round(px[i] * (1 - amount) + color[i] * amount) for i in range(3)) + (px[3],)
             for px in row] for row in c]


def build(cells_by_row):
    """[[cell, ...] (위->아래 줄 순서)] -> 시트."""
    sheet = []
    for cells in cells_by_row:
        for y in range(len(cells[0])):
            sheet.append([px for c in cells for px in c[y]])
    return sheet


def preview(sheet, w, h, rows, scale, name):
    BG = (80, 76, 86)
    out = []
    for row in rows:
        for y in range(row * h, (row + 1) * h):
            line = []
            for x in range(len(sheet[0])):
                c = sheet[y][x]
                a = c[3] / 255
                line += [tuple(round(BG[i] * (1 - a) + c[i] * a) for i in range(3)) + (255,)] * scale
            for _ in range(scale):
                out.append(line)
    save(os.path.join(PREV, name), out)


# ===================== 보스 1 (방패병) =====================
# 가루가 되어 사라짐: 96x96 칸 14프레임 (64칸 대기 그림을 (16, 26)에 놓음 -> 발 (48, 85))
# 0 맞고 하얗게 번쩍 / 1~12 위에서부터 잿빛 가루로 부서져 위로 흩날리며 흐려짐 / 13 빈칸
import random
W1 = H1 = 96
OFF1 = (16, 26)
idle1 = load(os.path.join(SPR, 'boss1', 'boss1_idle.png'))
ASH = [(150, 146, 142), (110, 106, 104), (78, 76, 78)]
DUST_FRAMES = 12          # 1~12
LIFE = 4                  # 가루 하나가 흩날리다 사라지는 프레임 수


def dust_frames(base, W1=W1, H1=H1, OFF1=OFF1):
    """base: 원본 칸 -> W1 x H1 칸 14장 (원본을 OFF1에 놓음)."""
    rnd = random.Random(7)
    pts = []
    bh, bw = len(base), len(base[0])
    ys = [y for y in range(bh) for x in range(bw) if base[y][x][3] >= 128]
    top, bottom = min(ys), max(ys)
    for y in range(bh):
        for x in range(bw):
            c = base[y][x]
            if c[3] < 128:
                continue
            h = (y - top) / max(1, bottom - top)            # 0 = 머리, 1 = 발
            start = h * 0.75 + rnd.random() * 0.25           # 위에서부터 부서짐 (조금씩 섞임)
            pts.append((x + OFF1[0], y + OFF1[1], c, start, rnd.uniform(-0.8, 1.4), rnd.uniform(0.9, 2.2)))
    frames = []
    first = [[CLEAR] * W1 for _ in range(H1)]
    for x, y, c, *_ in pts:
        first[y][x] = tuple(round(c[i] * 0.45 + 255 * 0.55) for i in range(3)) + (255,)   # 하얗게 번쩍
    frames.append(first)
    for f in range(1, DUST_FRAMES + 1):
        img = [[CLEAR] * W1 for _ in range(H1)]
        progress = f / DUST_FRAMES * 1.25            # 마지막 프레임 전에 다 부서지게
        for x, y, c, start, vx, vy in pts:
            if progress < start:
                # 아직 붙어 있음: 곧 부서질 자리는 잿빛으로 물듦
                k = max(0.0, 1 - (start - progress) * 4)
                ash = ASH[1]
                img[y][x] = tuple(round(c[i] * (1 - 0.6 * k) + ash[i] * 0.6 * k) for i in range(3)) + (255,)
                continue
            age = (progress - start) / 1.25 * DUST_FRAMES   # 부서지고 지난 프레임
            if age >= LIFE:
                continue
            nx, ny = round(x + vx * age), round(y - vy * age)   # 위·옆으로 흩날림
            if 0 <= nx < W1 and 0 <= ny < H1:
                a = round(255 * (1 - age / LIFE))
                if (x + y) % 2 == 0 or age < 1:          # 가루는 성기게
                    img[ny][nx] = ASH[min(2, int(age))] + (a,)
        frames.append(img)
    frames.append([[CLEAR] * W1 for _ in range(H1)])
    return frames


rows1 = []
for row in range(4):
    rows1.append(dust_frames(cell(idle1, 0, row, 64, 64)))
sheet1 = build(rows1)
save(os.path.join(SPR, 'boss1', 'boss1_death.png'), sheet1)
preview(sheet1, W1, H1, (3, 1), 3, 'boss1_death_preview.png')
print('boss1 ok')


# ===================== 보스 2 (궁수) =====================
# 보스1과 같이 가루가 되어 사라짐: 128x128 칸 14프레임 (대기 그림 그대로, 발 (64, 118))
# 1페이즈 그림(boss2_death.png)과 2페이즈 그림(phase2/boss2_death_p2.png)
for src, out in (('boss2_idle.png', 'boss2_death.png'), ('phase2/boss2_idle_p2.png', 'phase2/boss2_death_p2.png')):
    idle2 = load(os.path.join(SPR, 'boss2', src))
    rows2 = [dust_frames(cell(idle2, 0, row, 128, 128), 128, 128, (0, 0)) for row in range(4)]
    sheet2 = build(rows2)
    save(os.path.join(SPR, 'boss2', out), sheet2)
    if 'p2' in out:
        preview(sheet2, 128, 128, (3, 1), 2, 'boss2_death_preview.png')
    print('boss2', out, 'ok')

# ===================== 보스 3 (드래곤) =====================
W3, H3 = 256, 200
F3 = (128, 200 - 46)
for phase, src, out in ((1, 'phase1/dragon_idle.png', 'phase1/dragon_death.png'),
                        (2, 'phase2/dragon_idle_p2.png', 'phase2/dragon_death_p2.png')):
    idle3 = load(os.path.join(SPR, 'boss3', src))
    rows3 = []
    for row in range(4):
        base = cell(idle3, 0, row, W3, H3)
        frames = [
            base,
            transform(base, W3, H3, *F3, sx=0.98, sy=1.06),                 # 고개를 들며 울부짖음
            tint(transform(base, W3, H3, *F3, sx=0.97, sy=1.09), (255, 255, 255), 0.25),
            transform(base, W3, H3, *F3, sx=1.03, sy=0.93),                 # 다리가 꺾임
            transform(base, W3, H3, *F3, sx=1.07, sy=0.84),
            transform(base, W3, H3, *F3, sx=1.1, sy=0.75),
            transform(base, W3, H3, *F3, sx=1.13, sy=0.67),
            transform(base, W3, H3, *F3, sx=1.16, sy=0.6, dy=1),            # 배가 바닥에 닿음
        ]
        flat = transform(base, W3, H3, *F3, sx=1.15, sy=0.62)
        frames += [dim_glow(flat, 0.5), dim_glow(flat, 1.0)]                # 붉은 빛이 꺼져 감
        rows3.append(frames)
    sheet3 = build(rows3)
    save(os.path.join(SPR, 'boss3', out), sheet3)
    if phase == 2:
        preview(sheet3, W3, H3, (3, 1), 1, 'dragon_death_preview.png')
    print('boss3', phase, 'ok')
