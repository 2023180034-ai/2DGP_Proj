"""대기(idle) 4방향: 정면(make_idle_v2의 그림 그대로) + 옆모습(왼쪽, 오른쪽은 좌우 반전) + 뒷모습(위)

움직임은 정면과 같은 표: 숨쉬기(DY), 로브 밑단 흔들림(SWAY), 해진 끝 모양(HEM), 목도리 끝(SCARF)
- 옆모습: 로브 뒷자락이 등 뒤(오른쪽)로 길게 끌리며 흔들려 망토 느낌, 목도리 끝도 뒤로 날림,
          후드 앞쪽 그늘 속으로 코끝·턱 옆선만 보임, 검은 앞쪽 아래로 비스듬히
- 뒷모습: 후드 뒤통수와 등을 덮는 넓은 로브 뒷판(가운데 솔기·주름), 목도리는 목 양옆으로만 살짝,
          검은 오른손(화면 오른쪽)에 쥐고 바깥 아래로 비스듬히
출력: idle.png (64x64 칸, 8열 x 4줄, 위에서부터 위·오른쪽·왼쪽·아래 = pico2d 줄 번호 3·2·1·0),
      idle_preview.gif (4방향 나란히 움직이는 6배 그림), idle_all_frames.png
"""
import os, struct

HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, 'make_idle_v2.py'), encoding='utf-8').read()
exec(_src[:_src.index('frames = [draw_frame(f)')])          # PAL, 표, draw_frame(정면), lzw는 아래에서 다시
draw_down = draw_frame
exec(_src[_src.index('def save_png'):_src.index('# 게임용 시트')])
exec(_src[_src.index('def lzw_encode'):_src.index('colors = [BG]')])


def canvas():
    img = [[None] * W for _ in range(H)]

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

    def outline():
        mask = [[img[y][x] is not None for x in range(W)] for y in range(H)]
        for y in range(H):
            for x in range(W):
                if not mask[y][x] and any(0 <= x + dx < W and 0 <= y + dy < H and mask[y + dy][x + dx]
                                          for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    img[y][x] = PAL['outline']

    def sword(fist, angle_to, dy, length=21, show_fist=True):
        """fist: 주먹 가운데 (손잡이 한가운데를 쥠), angle_to: 칼끝이 향하는 점.
        손잡이는 주먹 위·아래로 한 칸씩 보이고, 주먹 바로 아래 크로스가드, 그 아래 칼날."""
        fx, fy = fist
        dx, dyy = angle_to[0] - fx, angle_to[1] - fy
        n = (dx * dx + dyy * dyy) ** 0.5
        ux, uy = dx / n, dyy / n
        px, py = -uy, ux
        gx0, gy0 = fx + ux * 3, fy + uy * 3      # 크로스가드: 주먹에서 칼날 쪽으로 3칸
        for k in range(int(length * 2) + 1):      # 칼날
            t = k / 2
            if t + 1 > length:
                break
            bx, by = gx0 + ux * (t + 1), gy0 + uy * (t + 1)
            put(round(bx - 0.5), round(by) + dy, PAL['blade'][0])
            if t + 1 <= length - 2:
                put(round(bx + 0.5), round(by) + dy, PAL['blade'][1] if t < length - 4 else PAL['blade'][2])
        for k in range(3, int(length) - 6, 2):
            put(round(gx0 + ux * k + 0.5), round(gy0 + uy * k) + dy, PAL['blade'][2])
        for k in range(-4, 5):                    # 크로스가드
            put(round(gx0 + px * k), round(gy0 + py * k) + dy,
                PAL['iron'][2] if abs(k) == 4 else PAL['iron'][1] if k > 0 else PAL['iron'][0])
        for k in range(1, 6):                     # 손잡이 (가죽 감김)
            put(round(gx0 - ux * k), round(gy0 - uy * k) + dy, PAL['leather'][1] if k % 2 else PAL['leather'][2])
        put(round(gx0 - ux * 6), round(gy0 - uy * 6) + dy, PAL['iron'][0])      # 폼멜
        put(round(gx0 - ux * 6 + px), round(gy0 - uy * 6 + py) + dy, PAL['iron'][2])
        if show_fist:                             # 주먹: 손잡이 가운데를 감쌈 (손등 밝게, 손가락 쪽 어둡게)
            for (ox, oy) in [(-1, -1), (0, -1), (1, -1), (-2, 0), (-1, 0), (0, 0), (1, 0), (2, 0),
                             (-2, 1), (-1, 1), (0, 1), (1, 1), (2, 1), (-1, 2), (0, 2), (1, 2)]:
                put(round(fx) + ox, round(fy) + oy + dy, PAL['leather'][0] if ox < 0 else PAL['leather'][1] if ox == 0 else PAL['leather'][2])
            for oy in (0, 1):                     # 손가락 마디 (손잡이를 감은 방향)
                put(round(fx) + 1, round(fy) + oy + dy, PAL['leather'][2])

    return img, put, get, ellipse, trapezoid, rect, outline, sword


FIST = [(0, 0, 1), (1, 0, 1), (2, 0, 1), (-1, 1, 0), (0, 1, 0), (1, 1, 2), (2, 1, 1), (3, 1, 2),
        (-1, 2, 0), (0, 2, 1), (1, 2, 1), (2, 2, 2), (3, 2, 2), (0, 3, 1), (1, 3, 1), (2, 3, 2)]


def fist_at(x0, y0, mirror=False):
    return [(x0 + (-dx if mirror else dx), y0 + dy, b) for dx, dy, b in FIST]


# ---------------- 옆모습 (왼쪽을 봄) ----------------
def draw_side(f, sword_near):
    """왼쪽을 보는 옆모습. sword_near=True: 검 든 오른손이 화면 쪽 (이 그림을 좌우로 뒤집어 '오른쪽'으로 씀)
    sword_near=False: 오른손이 몸 너머 (그대로 '왼쪽'으로 씀) -> 검과 주먹을 몸보다 먼저 그려 일부가 가려짐."""
    img, put, get, ellipse, trapezoid, rect, outline, sword = canvas()
    dy, sway, s = DY[f], SWAY[f], SCARF[f]
    up = lambda y: y + dy

    if not sword_near:
        # 몸 너머의 오른손: 몸통 앞자락 가장자리에서 주먹이 살짝 보이고 칼날은 앞 아래로 나옴
        trapezoid(up(23), up(31), 28, 33, 26, 31, [PAL['robe'][2]] * 3)          # 너머 팔 소매 (어둡게)
        sword((26.5, 33.0), (16.0, 55.0), dy)

    # 장화: 앞발(왼쪽)과 뒷발, 발끝이 왼쪽
    rect(27, 51, 31, 55, PAL['leather']); put(26, 55, PAL['leather'][1]); put(26, 54, PAL['leather'][1])
    rect(33, 51, 36, 55, PAL['leather']); put(32, 55, PAL['leather'][2])
    for x in range(26, 37):
        if get(x, 55) is not None:
            put(x, 55, PAL['leather'][2])

    # 로브 뒷자락: 등 뒤(오른쪽)로 끌리며 흔들림 (망토 느낌)
    back_sway = sway + (1 if sway > 0 else 0)
    ragged = {x + back_sway: c for x, c in [(36, 2), (38, 3), (40, 1), (42, 3), (44, 2), (45, 1)]}
    trapezoid(up(24), 53, 35, 38, 36 + back_sway, 46 + back_sway, PAL['robe'], ragged=ragged)
    for y in range(up(30), 52):               # 뒷자락 안쪽 주름
        xx = 39 + round(back_sway * (y - 30) / 22) + (y - 30) // 8
        if get(xx, y) in PAL['robe']:
            put(xx, y, PAL['robe'][2])

    # 로브 몸통 (옆에서 본 폭)
    ragged = {x + sway // 2: c for x, c in [(24, 2), (26, 1), (28, 3), (31, 1), (33, 2), (35, 3)]}
    trapezoid(up(21), 53, 27, 37, 24 + sway // 2, 38 + sway // 2, PAL['robe'], ragged=ragged)
    for (x, y0, y1) in [(30, 38, 52), (34, 40, 52)]:
        for y in range(y0, y1):
            xx = x + round(sway * (y - 38) / 30)
            if get(xx, y) in PAL['robe']:
                put(xx, y, PAL['robe'][2])
    for y in range(up(38), 53):               # 앞자락 가장자리 밝은 선
        put(25 + (53 - y) // 12, y, PAL['robe'][0])

    # 벨트 + 뒤쪽 주머니
    rect(27, up(33), 37, up(34), PAL['leather'])
    for x in range(27, 38):
        put(x, up(34), PAL['leather'][2])
    rect(35, up(35), 37, up(38), PAL['leather']); put(36, up(36), PAL['iron'][1])
    rect(28, up(32), 29, up(35), PAL['iron'])  # 버클이 옆으로 살짝 보임

    if sword_near:
        # 화면 쪽 팔이 검 든 오른팔: 어깨에서 몸 앞쪽으로 비스듬히 내밀어, 팔꿈치 아래가 몸통 밖 배경 위에 오게
        # (몸통과 겹치는 부분은 한 칸 외곽선 + 밝은 소매로 구분)
        SLEEVE = [(96, 90, 116), (76, 71, 93), (56, 52, 70)]
        SHOULDER, ELBOW, WRIST = (32.0, 23.0), (29.8, 28.6), (27.6, 33.6)   # 거의 편 팔 (팔꿈치만 살짝)

        def limb(p0, p1, width, tones):
            x0, y0 = p0; x1, y1 = p1
            vx, vy = x1 - x0, y1 - y0
            seg = vx * vx + vy * vy
            for yy in range(int(min(y0, y1) - width) - 1, int(max(y0, y1) + width) + 2):
                for xx in range(int(min(x0, x1) - width) - 1, int(max(x0, x1) + width) + 2):
                    t = max(0.0, min(1.0, ((xx - x0) * vx + (yy - y0) * vy) / seg))
                    if ((xx - x0 - vx * t) ** 2 + (yy - y0 - vy * t) ** 2) ** 0.5 <= width / 2:
                        put(xx, up(yy), tones if not isinstance(tones, list) else
                            tones[0] if (xx - x0 - vx * t) < -0.6 else tones[2] if (xx - x0 - vx * t) > 0.6 else tones[1])

        limb(SHOULDER, ELBOW, 6.2, PAL['outline'])              # 윤곽 (한 칸 두껍게)
        limb(ELBOW, WRIST, 5.6, PAL['outline'])
        limb(SHOULDER, ELBOW, 4.4, SLEEVE)                      # 윗팔
        limb(ELBOW, WRIST, 4.0, SLEEVE)                         # 아래팔 (소매가 손목 쪽으로 살짝 넓음)
        for (x, y) in [(30, 28), (31, 29)]:                     # 팔꿈치 주름
            put(x, up(y), SLEEVE[2])
        for (x, y) in [(26, 34), (27, 35), (28, 35), (29, 34)]: # 소매 끝 단
            put(x, up(y), SLEEVE[2])
        ellipse(32, up(23), 3.0, 2.2, PAL['leather'])          # 어깨 보호대
        for x in range(29, 36):
            if get(x, up(22)) is not None:
                put(x, up(22), PAL['iron'][1])
        sword((26.8, 36.0), (17.0, 56.0), dy)                   # 소매 끝 주먹이 손잡이를 쥠
    else:
        # 화면 쪽 팔은 빈손 왼팔: 몸 옆으로 늘어뜨림
        trapezoid(up(22), up(36), 31, 35, 30, 36, PAL['robe'])
        rect(31, up(36), 34, up(39), PAL['leather'])
        put(31, up(37), PAL['leather'][0]); put(34, up(38), PAL['leather'][2])

    # 목도리: 목에 감기고 끝이 뒤로 날림
    ellipse(32, up(21), 4.6, 1.9, PAL['scarf'])
    tail = [(36, 21), (37, 21), (38, 22), (39, 22), (40, 22), (41, 23), (42, 23), (43, 24)]
    for i, (x, y) in enumerate(tail):
        lift = (1 if s >= 1 and i >= 4 else 0) + (1 if s == 2 and i >= 6 else 0)
        put(x + (s if i >= 5 else 0), up(y) - lift, PAL['scarf'][1] if i % 3 else PAL['scarf'][2])
        put(x + (s if i >= 5 else 0), up(y) - lift + 1, PAL['scarf'][2])

    # 후드 (옆): 앞쪽(왼쪽)이 트여 있고 안은 그늘
    ellipse(33, up(13), 6.0, 8.4, PAL['robe'])
    for (x, y) in [(38, 18), (39, 17), (39, 16), (38, 19)]:   # 후드 뒤쪽이 목덜미로 흘러내림
        put(x, up(y), PAL['robe'][2])
    ellipse(29.2, up(15.5), 3.2, 5.2, PAL['robe_deep'])
    for (x, y) in [(29, 8), (28, 9), (27, 10), (27, 11), (30, 7)]:
        put(x, up(y), PAL['robe'][0])
    # 얼굴 옆선: 코끝, 입, 턱만 그늘 밖으로
    for x in range(27, 31):
        put(x, up(15), SHADOW_EDGE)
    for (x, y, c) in [(26, 16, SKIN[1]), (27, 16, SKIN[2]), (28, 16, SKIN[2]), (29, 16, SHADOW_EDGE),
                      (27, 17, SKIN[0]), (28, 17, SKIN[1]), (29, 17, SKIN[2]),
                      (27, 18, (64, 44, 44)), (28, 18, SKIN[1]), (29, 18, SKIN[2]),
                      (28, 19, SKIN[1]), (29, 19, SKIN[2]), (28, 20, SKIN[2]), (29, 20, SKIN[2])]:
        put(x, up(y), c)
    outline()
    return img


# ---------------- 뒷모습 (위를 봄) ----------------
def draw_up(f):
    img, put, get, ellipse, trapezoid, rect, outline, sword = canvas()
    dy, sway, s = DY[f], SWAY[f], SCARF[f]
    up = lambda y: y + dy

    # 장화 뒤꿈치
    rect(28, 52, 30, 55, PAL['leather']); rect(34, 52, 36, 55, PAL['leather'])
    for x in (28, 29, 30, 34, 35, 36):
        put(x, 55, PAL['leather'][2])

    # 팔은 망토 속에 숨김. 검만 망토 뒤에 먼저 그려서 칼날이 오른쪽(화면) 옆 아래로 비스듬히 나옴
    sword((40.0, 34.0), (50.0, 55.0), dy, show_fist=False)

    # 로브 뒷판: 넓게 퍼지고 밑단이 흔들림 (망토 느낌)
    ragged = {x + sway: c for x, c in HEM_PATTERNS[(HEM[f] + 1) % 3]}
    trapezoid(up(20), 53, 24, 40, 20 + sway, 44 + sway, PAL['robe'], ragged=ragged)
    ellipse(26.0, up(22.0), 3.6, 2.6, PAL['robe'])   # 어깨를 높고 둥글게 (망토가 어깨를 덮은 모양)
    ellipse(38.0, up(22.0), 3.6, 2.6, PAL['robe'])
    for (x, y) in [(24, 21), (25, 20), (26, 20)]:   # 왼쪽 어깨 위 빛
        put(x, up(y), PAL['robe'][0])
    for y in range(up(26), 53):               # 가운데 솔기
        put(32 + round(sway * (y - 26) / 27), y, PAL['robe'][2])
    for (x, y0, y1) in [(26, 36, 52), (38, 36, 52), (23, 44, 51), (41, 44, 51), (29, 42, 52), (35, 42, 52)]:
        for y in range(y0, y1):
            xx = x + round(sway * (y - 30) / 23)
            if get(xx, y) in PAL['robe']:
                put(xx, y, PAL['robe'][2] if x in (26, 38, 23, 41) else PAL['robe'][0])
    for y in range(up(25), up(32)):           # 망토 속 팔이 있는 자리: 어깨에서 내려오는 주름 그림자만
        put(25, y, PAL['robe'][2]); put(39, y, PAL['robe'][2])

    # 벨트·단검집은 망토에 덮여 뒤에서는 안 보임

    # 후드 뒤통수: 가운데 솔기, 아래 끝이 등으로 뾰족하게 늘어짐
    ellipse(32, up(13), 6.4, 8.6, PAL['robe'])
    for y in range(6, 21):                    # 뒤통수 가운데 솔기
        if get(32, up(y)) is not None:
            put(32, up(y), PAL['robe'][2])
    # 목도리: 후드 아래 끝에서 목 뒤를 가로질러 보이는 띠 (양 끝은 목을 감아 어깨 쪽으로 살짝 올라감)
    band_top = {26: 20, 27: 20, 28: 21, 29: 21, 30: 21, 31: 21, 32: 21, 33: 21, 34: 21, 35: 21, 36: 21, 37: 20, 38: 20}
    for x, top in band_top.items():
        put(x, up(top), PAL['scarf'][0] if x < 31 else PAL['scarf'][1])
        put(x, up(top + 1), PAL['scarf'][2] if x in (26, 38) else PAL['scarf'][1] if x < 34 else PAL['scarf'][2])
    for x in range(28, 37):                   # 띠 아랫선 그림자 (망토 위에 얹힌 느낌)
        if get(x, up(23)) in PAL['robe']:
            put(x, up(23), PAL['robe'][2])
    put(32, up(22), PAL['scarf'][2])          # 목 뒤 매듭 주름
    for (x, y) in [(28, 7), (27, 8), (27, 9), (26, 10), (26, 11), (26, 12)]:
        put(x, up(y), PAL['robe'][0])
    outline()
    return img


def mirror(img):
    return [list(reversed(row)) for row in img]


down = [draw_down(f) for f in range(FRAMES)]
left = [draw_side(f, sword_near=False) for f in range(FRAMES)]
right = [mirror(draw_side(f, sword_near=True)) for f in range(FRAMES)]
upward = [draw_up(f) for f in range(FRAMES)]
ROWS_TOP_TO_BOTTOM = [upward, right, left, down]          # pico2d 줄 번호 3, 2, 1, 0

sheet = []
for direction in ROWS_TOP_TO_BOTTOM:
    for y in range(H):
        row = bytearray()
        for fr in direction:
            for x in range(W):
                c = fr[y][x]
                row += bytes((*c, 255)) if c else b'\0\0\0\0'
        sheet.append(row)
save_png(os.path.join(HERE, 'idle_v7.png'), sheet, W * FRAMES, H * 4)

# 미리보기: 아래·왼쪽·오른쪽·위 순서로 나란히
BG = (52, 50, 58)
SCALE = 5
order = [down, left, right, upward]
GAP = 10
GW, GH = (W * SCALE + GAP) * 4, H * SCALE
colors = [BG]
for d in order:
    for fr in d:
        for row in fr:
            for c in row:
                if c and c not in colors:
                    colors.append(c)
palette_size = 1
while (1 << palette_size) < len(colors):
    palette_size += 1
index = {c: i for i, c in enumerate(colors)}
gif = bytearray(b'GIF89a' + struct.pack('<HHBBB', GW, GH, 0x80 | (palette_size - 1), 0, 0))
for i in range(1 << palette_size):
    gif += bytes(colors[i] if i < len(colors) else (0, 0, 0))
gif += b'!\xff\x0bNETSCAPE2.0\x03\x01\x00\x00\x00'
for f in range(FRAMES):
    gif += b'!\xf9\x04\x00' + struct.pack('<H', round(100 / FPS)) + b'\x00\x00'
    gif += b',' + struct.pack('<HHHHB', 0, 0, GW, GH, 0)
    pixels = []
    for py in range(GH):
        for px in range(GW):
            d, x = divmod(px, W * SCALE + GAP)
            c = order[d][f][py // SCALE][x // SCALE] if x < W * SCALE else None
            pixels.append(index[c or BG])
    min_size = max(2, palette_size)
    data = lzw_encode(pixels, min_size)
    gif += bytes([min_size])
    for k in range(0, len(data), 255):
        gif += bytes([len(data[k:k + 255])]) + data[k:k + 255]
    gif += b'\x00'
gif += b';'
open(os.path.join(HERE, 'idle_v7_preview.gif'), 'wb').write(gif)

rows = []
for py in range(GH):
    row = bytearray()
    for px in range(GW):
        d, x = divmod(px, W * SCALE + GAP)
        c = order[d][0][py // SCALE][x // SCALE] if x < W * SCALE else None
        row += bytes(c or BG)
    rows.append(row)
save_png(os.path.join(HERE, 'idle_v7_dirs.png'), rows, GW, GH, alpha=False)
print('ok', len(colors))
