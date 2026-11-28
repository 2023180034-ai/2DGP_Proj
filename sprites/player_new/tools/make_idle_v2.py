"""대기(idle) 애니메이션 시안: 아래(정면) 방향, 8프레임, 초당 8프레임 (1초에 한 번 반복)

시안 v7을 기준으로 프레임마다 다르게:
- 숨쉬기: 상체(머리·어깨·팔·검·벨트)가 1칸 내려갔다 올라옴, 로브 윗부분도 같이 눌림
- 로브(망토 느낌이 메인): 밑단이 바람에 살짝 좌우로 흔들리고, 해진 끝자락 모양이 바뀜
- 목도리 끝: 바람에 날리듯 흔들림
출력: idle_down_v2.png (64x64 8칸 가로 시트), idle_down_v2_preview.gif (6배 확대 움직이는 그림),
      idle_down_v2_frames.png (6배 확대 8칸 나란히)
"""
import os, struct, zlib

W = H = 64
OUT = os.path.dirname(os.path.abspath(__file__))
FRAMES = 8
FPS = 8
DY = [0, 0, 1, 1, 1, 1, 0, 0]                 # 상체가 내려간 칸 수 (숨쉬기)
SWAY = [0, 1, 1, 1, 0, -1, -1, 0]             # 로브 밑단 좌우 흔들림
HEM = [0, 0, 1, 1, 2, 2, 1, 1]                # 해진 끝자락 모양 (3가지)
SCARF = [0, 1, 1, 2, 2, 1, 0, 0]              # 목도리 끝 흔들림

PAL = {
    'outline': (16, 13, 20),
    'robe': [(64, 60, 78), (40, 37, 52), (25, 23, 34)],
    'robe_deep': (18, 16, 25),
    'scarf': [(176, 48, 58), (132, 28, 40), (84, 16, 28)],
    'leather': [(96, 72, 58), (68, 50, 41), (44, 32, 27)],
    'iron': [(170, 176, 188), (112, 118, 132), (70, 75, 88)],
    'blade': [(232, 237, 244), (178, 186, 199), (122, 130, 145)],
}
SKIN = [(156, 122, 104), (118, 90, 77), (80, 60, 55)]
SHADOW_EDGE = (46, 38, 44)
HEM_PATTERNS = [
    [(21, 3), (22, 1), (24, 2), (27, 1), (29, 3), (30, 2), (35, 2), (37, 1), (39, 3), (40, 1), (42, 2)],
    [(21, 2), (23, 3), (24, 1), (26, 2), (28, 1), (30, 3), (34, 1), (36, 3), (38, 1), (40, 2), (42, 3)],
    [(21, 1), (22, 3), (25, 2), (27, 3), (29, 1), (31, 2), (35, 3), (37, 2), (38, 1), (41, 3), (43, 1)],
]


def draw_frame(f):
    img = [[None] * W for _ in range(H)]
    dy, sway = DY[f], SWAY[f]

    def put(x, y, c):
        if 0 <= x < W and 0 <= y < H:
            img[y][x] = c

    def get(x, y):
        return img[y][x] if 0 <= x < W and 0 <= y < H else None

    def shade(tones, x, cx, half):
        t = (x - cx) / max(1, half)
        return tones[0] if t < -0.35 else tones[2] if t > 0.35 else tones[1]

    def fill(test, tones, x0, y0, x1, y1, cx=None, half=None):
        cx = (x0 + x1) / 2 if cx is None else cx
        half = (x1 - x0) / 2 if half is None else half
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if test(x, y):
                    put(x, y, shade(tones, x, cx, half) if isinstance(tones, list) else tones)

    def ellipse(cx, cy, rx, ry, tones):
        fill(lambda x, y: ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0,
             tones, int(cx - rx) - 1, int(cy - ry) - 1, int(cx + rx) + 1, int(cy + ry) + 1, cx, rx)

    def trapezoid(top_y, bottom_y, top_l, top_r, bot_l, bot_r, tones, ragged=None):
        def test(x, y):
            u = (y - top_y) / max(1, bottom_y - top_y)
            left = top_l + (bot_l - top_l) * u
            right = top_r + (bot_r - top_r) * u
            if ragged and y > bottom_y - ragged.get(x, 0):
                return False
            return left <= x <= right
        cx = (min(top_l, bot_l) + max(top_r, bot_r)) / 2
        half = (max(top_r, bot_r) - min(top_l, bot_l)) / 2
        fill(test, tones, int(min(top_l, bot_l)), top_y, int(max(top_r, bot_r)) + 1, bottom_y, cx, half)

    def rect(x0, y0, x1, y1, tones):
        fill(lambda x, y: True, tones, x0, y0, x1, y1)

    # ---------- 장화 (움직이지 않음) ----------
    rect(28, 50, 30, 55, PAL['leather'])
    rect(34, 50, 36, 55, PAL['leather'])
    for x in (28, 29, 30, 34, 35, 36):
        put(x, 55, PAL['leather'][2])

    # ---------- 로브: 윗부분은 숨쉬기만큼 눌리고, 밑단은 좌우로 흔들림 ----------
    ragged = {x + sway: cut for x, cut in HEM_PATTERNS[HEM[f]]}
    trapezoid(21 + dy, 53, 26, 38, 21 + sway, 43 + sway, PAL['robe'], ragged=ragged)
    trapezoid(38 + dy, 53, 31, 33, 29 + sway, 35 + sway, [PAL['robe_deep']] * 3)
    for y in range(38 + dy, 54):
        u = (y - 38 - dy) / max(1, 15 - dy)
        put(round(31 + (29 + sway - 31) * u), y, PAL['robe'][0])
    for (x, y0, y1) in [(27, 40, 52), (37, 41, 52), (40, 46, 51), (24, 46, 51)]:
        for y in range(y0, y1):
            xx = x + round(sway * (y - 38) / 15)            # 주름도 밑으로 갈수록 같이 흔들림
            if get(xx, y) in PAL['robe']:
                put(xx, y, PAL['robe'][2])

    # ---------- 여기부터 상체: 숨쉬기만큼 아래로 ----------
    def up(y):
        return y + dy

    # 허리: 가죽 벨트 + 쇠 버클 + 주머니 + 단검집
    rect(26, up(33), 38, up(34), PAL['leather'])
    for x in range(26, 39):
        if get(x, up(34)) in (PAL['leather'][0], PAL['leather'][1]):
            put(x, up(34), PAL['leather'][2])
    rect(31, up(32), 33, up(35), PAL['iron'])
    put(32, up(33), PAL['robe_deep']); put(32, up(34), PAL['robe_deep'])
    rect(28, up(35), 30, up(38), PAL['leather'])
    put(28, up(35), PAL['leather'][2]); put(29, up(36), PAL['iron'][1])
    for i in range(6):
        put(35 + i // 2, up(35 + i), PAL['leather'][1]); put(36 + i // 2, up(35 + i), PAL['leather'][2])
    put(34, up(34), PAL['iron'][1]); put(35, up(34), PAL['iron'][0])

    # 왼팔(화면 오른쪽): 소매 끝이 밑단처럼 살짝 흔들림
    trapezoid(up(23), up(37), 38, 41, 38 + (1 if sway > 0 else 0), 43 + (1 if sway > 0 else 0), PAL['robe'])
    rect(39, up(37), 41, up(40), PAL['leather'])
    # 오른팔(화면 왼쪽) 소매
    trapezoid(up(23), up(31), 22, 26, 21, 27, PAL['robe'])

    # 검: 손잡이를 주먹으로 쥐고, 칼날은 몸 바깥쪽 아래로 비스듬히 내려 칼끝이 땅 가까이 (힘 뺀 자세)
    GUARD = (22.5, 36.0)                       # 크로스가드 가운데 (손 바로 아래)
    TIP = (14.5, 57.0)                         # 칼끝
    length = ((TIP[0] - GUARD[0]) ** 2 + (TIP[1] - GUARD[1]) ** 2) ** 0.5
    ux, uy = (TIP[0] - GUARD[0]) / length, (TIP[1] - GUARD[1]) / length   # 칼날 방향
    px, py = -uy, ux                           # 칼날과 수직 (크로스가드 방향)
    # 칼날 (두 칸 폭: 바깥쪽 밝게, 안쪽 어둡게, 가운데 홈 한 줄)
    steps = int(length * 2)
    for k in range(steps + 1):
        t = k / 2
        bx, by = GUARD[0] + ux * (t + 1), GUARD[1] + uy * (t + 1)
        if t + 1 > length:
            break
        near_tip = t + 1 > length - 2
        put(round(bx - 0.5), up(round(by)), PAL['blade'][0])
        if not near_tip:
            put(round(bx + 0.5), up(round(by)), PAL['blade'][1] if t < length - 4 else PAL['blade'][2])
    for k in range(3, int(length) - 6, 2):     # 홈
        put(round(GUARD[0] + ux * k + 0.5), up(round(GUARD[1] + uy * k)), PAL['blade'][2])
    # 크로스가드 (칼날과 수직, 양끝 어둡게)
    for k in range(-4, 5):
        put(round(GUARD[0] + px * k), up(round(GUARD[1] + py * k)), PAL['iron'][2] if abs(k) == 4 else PAL['iron'][1] if k > 0 else PAL['iron'][0])
    # 손잡이 + 폼멜 (주먹 위로 살짝 보임)
    for k in range(1, 5):
        gx, gy = round(GUARD[0] - ux * k), up(round(GUARD[1] - uy * k))
        put(gx, gy, PAL['leather'][1] if k % 2 else PAL['leather'][2])
    put(round(GUARD[0] - ux * 5), up(round(GUARD[1] - uy * 5)), PAL['iron'][0])
    put(round(GUARD[0] - ux * 5) + 1, up(round(GUARD[1] - uy * 5)), PAL['iron'][2])
    # 주먹 (가죽 장갑): 손잡이 가운데를 감쌈
    for (x, y) in [(22, 32), (23, 32), (24, 32), (21, 33), (22, 33), (23, 33), (24, 33), (25, 33),
                   (21, 34), (22, 34), (23, 34), (24, 34), (25, 34), (22, 35), (23, 35), (24, 35)]:
        put(x, up(y), PAL['leather'][0] if x <= 22 else PAL['leather'][2] if x >= 25 else PAL['leather'][1])
    put(23, up(33), PAL['leather'][2]); put(24, up(34), PAL['leather'][2])   # 손가락 마디

    # 어깨 보호대
    ellipse(26.5, up(23), 3.0, 2.3, PAL['leather'])
    for x in range(23, 30):
        if get(x, up(22)) is not None:
            put(x, up(22), PAL['iron'][1])
    put(24, up(22), PAL['iron'][0])

    # 붉은 목도리: 끝자락이 바람에 흔들림
    ellipse(32, up(21), 6.0, 2.0, PAL['scarf'])
    s = SCARF[f]
    tail = [(36, 23), (37, 23), (37, 24), (38, 24), (37, 25), (38, 25), (38, 26), (39, 26), (38, 27), (39, 27), (39, 28)]
    for (x, y) in tail:
        sx = x + (s if y >= 26 else (1 if s == 2 and y >= 25 else 0))   # 끝으로 갈수록 더 날림
        put(sx, up(y) - (1 if s == 2 and y == 28 else 0), PAL['scarf'][1])
    for (x, y) in [(37, 24), (38, 26), (39, 28)]:
        sx = x + (s if y >= 26 else 0)
        put(sx, up(y) - (1 if s == 2 and y == 28 else 0), PAL['scarf'][2])

    # 후드와 얼굴
    ellipse(32, up(13), 6.2, 8.4, PAL['robe'])
    ellipse(32, up(15.5), 4.8, 5.6, PAL['robe_deep'])
    for (x, y) in [(28, 10), (27, 11), (27, 12), (29, 8), (29, 9), (30, 7)]:
        put(x, up(y), PAL['robe'][0])
    face_rows = {16: (29, 35), 17: (29, 35), 18: (30, 34), 19: (30, 34), 20: (31, 33)}
    for y, (x0, x1) in face_rows.items():
        for x in range(x0, x1 + 1):
            if y == 16:
                put(x, up(y), SHADOW_EDGE if x in (x0, x1) else SKIN[2])
            else:
                put(x, up(y), SKIN[0] if x < 32 else SKIN[1] if x == 32 else SKIN[2] if x == x1 else SKIN[1])
    for x in range(30, 35):
        put(x, up(15), SHADOW_EDGE)
    put(32, up(16), SKIN[1]); put(32, up(17), SKIN[0]); put(33, up(17), SKIN[2])
    for x in (31, 32, 33):
        put(x, up(18), (58, 40, 40))
    put(31, up(18), (74, 52, 50))
    for (x, y) in [(30, 19), (34, 19), (31, 20), (33, 20), (34, 18)]:
        put(x, up(y), SKIN[2])
    put(32, up(20), SKIN[1])

    # 바깥 외곽선
    mask = [[img[y][x] is not None for x in range(W)] for y in range(H)]
    for y in range(H):
        for x in range(W):
            if not mask[y][x] and any(0 <= x + ddx < W and 0 <= y + ddy < H and mask[y + ddy][x + ddx]
                                      for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                img[y][x] = PAL['outline']
    return img


frames = [draw_frame(f) for f in range(FRAMES)]


# ---------- 저장 ----------
def save_png(path, rows, w, h, alpha=True):
    raw = b''.join(b'\0' + bytes(r) for r in rows)
    chunk = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6 if alpha else 2, 0, 0, 0))
                           + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))


# 게임용 시트: 64x64 칸 8개 가로
sheet = []
for y in range(H):
    row = bytearray()
    for f in range(FRAMES):
        for x in range(W):
            c = frames[f][y][x]
            row += bytes((*c, 255)) if c else b'\0\0\0\0'
    sheet.append(row)
save_png(os.path.join(OUT, 'idle_down_v2.png'), sheet, W * FRAMES, H)

BG = (52, 50, 58)
SCALE = 6
# 확대 8칸 나란히
rows = []
for py in range(H * SCALE):
    row = bytearray()
    for f in range(FRAMES):
        for px in range(W * SCALE):
            c = frames[f][py // SCALE][px // SCALE] or BG
            row += bytes(c)
        row += bytes(BG) * 6
    rows.append(row)
save_png(os.path.join(OUT, 'idle_down_v2_frames.png'), rows, (W * SCALE + 6) * FRAMES, H * SCALE, alpha=False)


# ---------- 움직이는 GIF (직접 인코딩) ----------
def lzw_encode(indices, min_size):
    clear, end = 1 << min_size, (1 << min_size) + 1
    table = {bytes([i]): i for i in range(clear)}
    size, next_code = min_size + 1, end + 1
    out, bits, nbits = bytearray(), 0, 0

    def emit(code):
        nonlocal bits, nbits
        bits |= code << nbits
        nbits += size
        while nbits >= 8:
            out.append(bits & 255)
            bits >>= 8
            nbits -= 8
    emit(clear)
    w = b''
    for i in indices:
        wc = w + bytes([i])
        if wc in table:
            w = wc
            continue
        emit(table[w])
        if next_code < 4096:
            table[wc] = next_code
            next_code += 1
            if next_code > (1 << size) and size < 12:
                size += 1
        else:
            emit(clear)
            table = {bytes([k]): k for k in range(clear)}
            size, next_code = min_size + 1, end + 1
        w = bytes([i])
    if w:
        emit(table[w])
    emit(end)
    if nbits:
        out.append(bits & 255)
    return bytes(out)


colors = [BG]
for fr in frames:
    for row in fr:
        for c in row:
            if c and c not in colors:
                colors.append(c)
assert len(colors) <= 256, len(colors)
palette_size = 1
while (1 << palette_size) < len(colors):
    palette_size += 1
index = {c: i for i, c in enumerate(colors)}
GW, GH = W * SCALE, H * SCALE
gif = bytearray(b'GIF89a' + struct.pack('<HHBBB', GW, GH, 0x80 | (palette_size - 1), 0, 0))
for i in range(1 << palette_size):
    gif += bytes(colors[i] if i < len(colors) else (0, 0, 0))
gif += b'!\xff\x0bNETSCAPE2.0\x03\x01\x00\x00\x00'           # 무한 반복
for fr in frames:
    gif += b'!\xf9\x04\x00' + struct.pack('<H', round(100 / FPS)) + b'\x00\x00'
    gif += b',' + struct.pack('<HHHHB', 0, 0, GW, GH, 0)
    pixels = [index[fr[py // SCALE][px // SCALE] or BG] for py in range(GH) for px in range(GW)]
    min_size = max(2, palette_size)
    data = lzw_encode(pixels, min_size)
    gif += bytes([min_size])
    for k in range(0, len(data), 255):
        block = data[k:k + 255]
        gif += bytes([len(block)]) + block
    gif += b'\x00'
gif += b';'
open(os.path.join(OUT, 'idle_down_v2_preview.gif'), 'wb').write(gif)
print('ok', len(colors), 'colors')
