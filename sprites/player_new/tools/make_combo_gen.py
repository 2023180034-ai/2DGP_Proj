"""기본 공격(Z) v5: 예시 그림처럼 두 손으로 검을 쥐고 크게 휘두름 (12프레임, 초당 12, 판정 4~6)

 0      두 손 낮은 자세 (칼끝이 앞 아래)
 1~2    머리 뒤로 높이 들어 올림 (멈칫)
 3      내려치기 시작
 4~6    앞 아래로 크게 대각선으로 베고(궤적), 앞으로 쭉 뻗음  <- 판정
 7~8    앞 아래에서 버팀
 9~11   돌아옴
- 두 손: 위 손은 크로스가드 바로 아래, 아래 손은 폼멜 쪽. 팔은 곧게(어깨~손), 너머 팔은 어둡게
- 옆모습: 베는 동안 발을 앞뒤로 크게 벌려 버팀, 망토 뒷자락이 등 뒤로 크게 휘날림
- 뒷모습: 팔과 검을 몸(망토·후드)보다 먼저 그림 -> 몸에 가려지고 머리 위·옆으로 나온 칼만 보임 (뚫고 나오지 않음)
출력: combo.png (64x64 칸, 12열 x 4줄, 위에서부터 위·오른쪽·왼쪽·아래), combo_preview.gif, combo_dirs.png
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, 'make_idle_all_v7.py'), encoding='utf-8').read()
idle_src = open(os.path.join(HERE, 'make_idle_v2.py'), encoding='utf-8').read()


def patch(text, pairs):
    for a, b in pairs:
        assert text.count(a) == 1, a
        text = text.replace(a, b)
    return text


def cut(text, start, end, new):
    i, j = text.index(start), text.index(end)
    assert i < j, (start, end)
    return text[:i] + new + text[j:]


# ---------- 정면 ----------
idle_src = patch(idle_src, [
    ("    trapezoid(21 + dy, 53, 26, 38, 21 + sway, 43 + sway, PAL['robe'], ragged=ragged)",
     "    trapezoid(21 + dy, 53, 26, 38, 21 + sway - FLARE[f], 43 + sway + FLARE[f], PAL['robe'], ragged=ragged)"),
    ("""    rect(28, 50, 30, 55, PAL['leather'])
    rect(34, 50, 36, 55, PAL['leather'])""", """    rect(28 - STANCE[f], 50, 30 - STANCE[f], 55, PAL['leather'])     # 베는 동안 발을 벌려 버팀
    rect(34 + STANCE[f], 50, 36 + STANCE[f], 55, PAL['leather'])"""),
])
idle_src = cut(idle_src, "    # 왼팔(화면 오른쪽): 소매 끝이 밑단처럼 살짝 흔들림", "    # 어깨 보호대",
               "    # 두 팔과 검: 두 손으로 쥐고 휘두름 (머리보다 먼저 그려서 들어 올린 칼은 후드 뒤로)\n"
               "    two_hands(put, FRONT_SH[f][0], FRONT_SH[f][1], FRONT[f], dy, far_dark=False, elbows=True)\n\n")
idle_src = patch(idle_src, [("""                img[y][x] = PAL['outline']
    return img""", """                img[y][x] = PAL['outline']
    swing_arc(put, FRONT, f, dy)
    return img""")])
src = src.replace("open(os.path.join(HERE, 'make_idle_v2.py'), encoding='utf-8').read()", "IDLE_SRC")

# ---------- 옆모습 ----------
src = cut(src, "    if not sword_near:\n        # 몸 너머의 오른손", "    # 장화: 앞발(왼쪽)과 뒷발, 발끝이 왼쪽", "")
src = patch(src, [
    ("""    rect(27, 51, 31, 55, PAL['leather']); put(26, 55, PAL['leather'][1]); put(26, 54, PAL['leather'][1])
    rect(33, 51, 36, 55, PAL['leather']); put(32, 55, PAL['leather'][2])""",
     """    st = STANCE[f]                                    # 베는 동안 앞발은 앞으로, 뒷발은 뒤로 벌려 버팀
    rect(33 + st, 51, 36 + st, 55, [PAL['leather'][2]] * 3); put(32 + st, 55, PAL['leather'][2])
    rect(27 - st, 51, 31 - st, 55, PAL['leather']); put(26 - st, 55, PAL['leather'][1]); put(26 - st, 54, PAL['leather'][1])"""),
    ("    for x in range(26, 37):\n        if get(x, 55) is not None:", "    for x in range(20, 44):\n        if get(x, 55) is not None:"),
    ("    trapezoid(up(24), 53, 35, 38, 36 + back_sway, 46 + back_sway, PAL['robe'], ragged=ragged)",
     "    trapezoid(up(24) + LIFT[f], 53 - LIFT[f], 35, 38, 36 + back_sway, 46 + back_sway + TRAIL[f], PAL['robe'], ragged=ragged)"),
])
src = cut(src, "    if sword_near:\n        # 화면 쪽 팔이 검 든 오른팔", "    # 목도리: 목에 감기고 끝이 뒤로 날림",
          "    # 두 팔과 검: 너머 팔(어둡게) -> 검 -> 화면 쪽 팔 순서, 머리보다 먼저 그려서 들어 올린 칼은 후드 뒤로\n"
          "    two_hands(put, (30.5, 23.0), (32.0, 23.0), SIDE[f], dy, far_dark=True)\n"
          "    if sword_near:\n"
          "        ellipse(32, up(23), 3.0, 2.2, PAL['leather'])          # 어깨 보호대 (오른쪽 어깨)\n"
          "        for x in range(29, 36):\n"
          "            if get(x, up(22)) is not None:\n"
          "                put(x, up(22), PAL['iron'][1])\n\n")
src = patch(src, [
    ("""        put(x, up(y), c)
    outline()
    return img""", """        put(x, up(y), c)
    outline()
    swing_arc(put, SIDE, f, dy)
    return img"""),
    # ---------- 뒷모습: 손과 검을 몸보다 먼저 (팔은 몸에 가려짐) ----------
    ("    sword((40.0, 34.0), (50.0, 55.0), dy, show_fist=False)",
     "    two_hands(put, None, None, BACK[f], dy, far_dark=True)"),
    ("    trapezoid(up(20), 53, 24, 40, 20 + sway, 44 + sway, PAL['robe'], ragged=ragged)",
     "    trapezoid(up(20), 53, 24, 40, 20 + sway - FLARE[f], 44 + sway + FLARE[f], PAL['robe'], ragged=ragged)"),
    ("""        put(x, up(y), PAL['robe'][0])
    outline()
    return img""", """        put(x, up(y), PAL['robe'][0])
    outline()
    swing_arc(put, BACK, f, dy)
    return img"""),
    ("'idle_v7.png'", "'combo.png'"), ("'idle_v7_preview.gif'", "'combo_preview.gif'"), ("'idle_v7_dirs.png'", "'combo_dirs.png'"),
])

TABLES = '''
import math
FRAMES = 18
FPS = 15
DY =     [0, 1, 1, 0, 1, 1, 0, 1, 1, 0, 1, 1, 1, 2, 1, 0, 0, 0]
SWAY =   [0, 1, -2, -4, -2, 2, 4, 1, -2, -4, -1, 2, 4, 2, -3, -5, -4, -1]
FLARE =  [0, 1, 3, 4, 3, 4, 5, 3, 4, 5, 3, 4, 5, 4, 6, 7, 6, 2]
HEM =    [0, 0, 1, 1, 2, 2, 0, 0, 1, 1, 2, 2, 0, 0, 1, 1, 2, 0]
SCARF =  [0, 1, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 1, 0]
TRAIL =  [0, 2, 4, 6, 4, 6, 8, 6, 8, 10, 7, 9, 11, 8, 11, 13, 10, 3]
LIFT =   [0, 1, 2, 3, 2, 3, 4, 3, 4, 5, 4, 5, 6, 5, 6, 7, 5, 1]
STANCE = [0, 1, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 3, 3, 3, 1]
ARC_FRAMES = {3, 6, 9, 12, 15}
SLEEVE = [(74, 69, 90), (52, 48, 66), (34, 31, 45)]
SLEEVE_DARK = [(46, 43, 59), (34, 31, 45), (24, 22, 32)]
SLASH = [(246, 250, 253), (206, 218, 236), (150, 170, 200)]

# (두 손 위치(위 손 = 크로스가드 쪽), 칼날 방향(화면 각도, 0 = 오른쪽, 90 = 아래), 칼 길이)
# (두 손 위치, 칼날 방향(화면 각도, 0 = 오른쪽, 90 = 아래), 칼 길이)
FRONT = [((32, 33), 112, 21),
         ((27, 20), 215, 20), ((28, 25), 170, 21), ((33, 31), 70, 21),       # 1타 내려베기
         ((36, 32), 40, 21), ((35, 28), 350, 21), ((31, 22), 280, 18),        # 2타 올려베기
         ((26, 24), 200, 21), ((31, 28), 110, 21), ((37, 28), 10, 21),        # 3타 가로베기
         ((38, 27), 350, 21), ((33, 29), 90, 21), ((26, 27), 175, 21),        # 4타 반대로
         ((24, 19), 225, 19), ((29, 24), 150, 21), ((33, 31), 80, 21),        # 5타 끝내기
         ((34, 32), 65, 21), ((32, 33), 105, 21)]
FRONT_SH = [((39.5, 23.5), (25, 23.5))] * 18
SIDE = [((26, 33), 150, 21),
        ((32, 18), 310, 21), ((29, 20), 230, 21), ((24, 28), 160, 21),
        ((25, 32), 150, 21), ((25, 26), 190, 21), ((26, 20), 235, 21),
        ((30, 22), 300, 21), ((27, 24), 200, 21), ((23, 28), 170, 21),
        ((25, 32), 150, 21), ((25, 27), 195, 21), ((26, 21), 230, 21),
        ((33, 16), 325, 21), ((29, 18), 225, 21), ((23, 30), 160, 21),
        ((24, 31), 158, 21), ((26, 33), 150, 21)]
# 뒷모습: 정면 자세를 좌우로 뒤집고(등 뒤에서 본 모양), 칼은 몸 너머라 조금 짧게. 손·팔은 몸에 가려짐
BACK = [((64 - x, y), (180 - a) % 360, min(l, 19)) for (x, y), a, l in FRONT]
BACK[0] = BACK[17] = ((40, 34), 64, 21)


def _taper(put, p0, p1, w0, w1, tones, dy):
    x0, y0 = p0; x1, y1 = p1
    vx, vy = x1 - x0, y1 - y0
    seg = max(1e-6, vx * vx + vy * vy)
    span = max(w0, w1)
    for yy in range(int(min(y0, y1) - span) - 1, int(max(y0, y1) + span) + 2):
        for xx in range(int(min(x0, x1) - span) - 1, int(max(x0, x1) + span) + 2):
            t = max(0.0, min(1.0, ((xx - x0) * vx + (yy - y0) * vy) / seg))
            off = xx - x0 - vx * t
            if (off ** 2 + (yy - y0 - vy * t) ** 2) ** 0.5 <= (w0 + (w1 - w0) * t) / 2:
                put(xx, yy + dy, tones if not isinstance(tones, list) else
                    tones[0] if off < -0.8 else tones[2] if off > 0.8 else tones[1])


def _arm(put, shoulder, hand, dy, tones, elbows=False):
    """elbows=True: 윗팔·아래팔 길이가 같은 두 마디 팔. 팔꿈치는 어깨가 있는 쪽 바깥(몸 가운데 x=32에서 먼 쪽)으로 접힘."""
    if not elbows:
        _taper(put, shoulder, hand, 6.2, 7.0, PAL['outline'], dy)
        _taper(put, shoulder, hand, 4.4, 5.2, tones, dy)
        return
    sx, sy = shoulder
    hx, hy = hand
    dx_, dy_ = hx - sx, hy - sy
    dist = max(1e-6, (dx_ * dx_ + dy_ * dy_) ** 0.5)
    seg = 7.2
    mx, my = sx + dx_ / 2, sy + dy_ / 2
    if dist < seg * 2:
        h = (seg * seg - (dist / 2) ** 2) ** 0.5
        nx, ny = -dy_ / dist, dx_ / dist
        outward = -1 if sx < 32 else 1
        if (nx * outward) < 0 or (abs(nx) < 0.2 and ny < 0):
            nx, ny = -nx, -ny
        elbow = (mx + nx * h, my + ny * h)
    else:
        elbow = (mx, my)
    _taper(put, shoulder, elbow, 6.2, 6.2, PAL['outline'], dy)
    _taper(put, elbow, hand, 6.2, 7.0, PAL['outline'], dy)
    _taper(put, shoulder, elbow, 4.4, 4.4, tones, dy)           # 윗팔
    _taper(put, elbow, hand, 4.4, 5.2, tones, dy)               # 아래팔 (소매가 손목 쪽으로 넓어짐)
    put(round(elbow[0]), round(elbow[1]) + dy, tones[2])         # 팔꿈치


def _fist(put, x, y, dy, dark=False):
    tones = [PAL['leather'][1], PAL['leather'][2], PAL['leather'][2]] if dark else PAL['leather']
    for (ox, oy) in [(-1, -1), (0, -1), (1, -1), (-1, 0), (0, 0), (1, 0), (-1, 1), (0, 1), (1, 1)]:
        put(round(x) + ox, round(y) + oy + dy, tones[0] if ox < 0 else tones[1] if ox == 0 else tones[2])


def two_hands(put, far_shoulder, near_shoulder, pose, dy, far_dark=True, elbows=False):
    """두 손으로 쥔 검. far_shoulder/near_shoulder가 None이면 팔은 안 그림 (몸에 가려지는 뒷모습)."""
    (hx, hy), angle, length = pose
    a = math.radians(angle)
    ux, uy = math.cos(a), math.sin(a)
    px, py = -uy, ux
    upper = (hx, hy)                              # 위 손: 크로스가드 바로 아래
    lower = (hx - ux * 3.5, hy - uy * 3.5)        # 아래 손: 폼멜 쪽
    if far_shoulder is not None:                  # 너머 팔 (위 손을 잡음)
        _arm(put, far_shoulder, upper, dy, SLEEVE_DARK if far_dark else SLEEVE, elbows)
    gx0, gy0 = hx + ux * 2.5, hy + uy * 2.5       # 크로스가드
    for k in range(int(length * 2) + 1):          # 칼날
        t = k / 2
        if t + 1 > length:
            break
        bx, by = gx0 + ux * (t + 1), gy0 + uy * (t + 1)
        put(round(bx - 0.5), round(by) + dy, PAL['blade'][0])
        if t + 1 <= length - 2:
            put(round(bx + 0.5), round(by) + dy, PAL['blade'][1] if t < length - 4 else PAL['blade'][2])
    for k in range(-4, 5):
        put(round(gx0 + px * k), round(gy0 + py * k) + dy,
            PAL['iron'][2] if abs(k) == 4 else PAL['iron'][1] if k > 0 else PAL['iron'][0])
    for k in range(1, 8):                         # 두 손이 쥘 만큼 긴 손잡이
        put(round(gx0 - ux * k), round(gy0 - uy * k) + dy, PAL['leather'][1] if k % 2 else PAL['leather'][2])
    put(round(gx0 - ux * 8), round(gy0 - uy * 8) + dy, PAL['iron'][0])
    if near_shoulder is not None:                 # 화면 쪽 팔 (아래 손을 잡음)
        _arm(put, near_shoulder, lower, dy, SLEEVE, elbows)
    if far_shoulder is not None or near_shoulder is not None:
        _fist(put, *upper, dy, dark=far_dark)
        _fist(put, *lower, dy)


def swing_arc(put, table, f, dy):
    """베는 프레임: 이전 프레임 -> 지금 프레임 사이 칼날이 지나간 자리 (칼끝 쪽 초승달, 외곽선 없이 위에)."""
    if f not in ARC_FRAMES:
        return
    (h0, a0, l0), (h1, a1, l1) = table[f - 1], table[f]
    if abs(a1 - a0) > 180:
        a1 += 360 if a1 < a0 else -360
    for i in range(61):
        t = i / 60
        if f == min(ARC_FRAMES) and t < 0.35:
            continue
        hx, hy = h0[0] + (h1[0] - h0[0]) * t, h0[1] + (h1[1] - h0[1]) * t
        a = math.radians(a0 + (a1 - a0) * t)
        length = l0 + (l1 - l0) * t
        for k in range(int(length * 0.68), int(length) + 4):
            r = k / (length + 3)
            if t < 0.3 and r < 0.88:
                continue
            c = SLASH[0] if (r > 0.85 and t > 0.4) else SLASH[1] if r > 0.66 else SLASH[2]
            put(round(hx + math.cos(a) * (k + 2.5)), round(hy + math.sin(a) * (k + 2.5)) + dy, c)
'''
src = src.replace("draw_down = draw_frame\n", "draw_down = draw_frame\n" + TABLES, 1)
exec(compile(src, 'make_combo(generated)', 'exec'), {'__file__': os.path.join(HERE, 'make_idle_all_v7.py'), 'IDLE_SRC': idle_src, '__name__': '__main__'})
