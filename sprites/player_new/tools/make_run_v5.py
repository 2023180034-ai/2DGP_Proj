"""달리기 v5 (v4 + 허리를 곧게 편 채 몸 전체를 앞으로 기울임, 다리를 크게 뻗음)

달리기 v2: 더 깊게 숙이고, 망토를 더 크게 펄럭, 다리를 더 빠르게 (8프레임, 초당 16 = 한 바퀴 0.5초)

걷기(make_walk.py) 그림 코드를 가져와 표와 몇 군데만 바꿔 실행
출력: run_v5.png (64x64 칸, 8열 x 4줄, 위에서부터 위·오른쪽·왼쪽·아래), run_v5_preview.gif, run_v5_dirs.png
"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
s = open(os.path.join(HERE, 'make_walk.py'), encoding='utf-8').read()

TABLES = """TABLES = '''
FRAMES = 8
FPS = 20                                      # 다리가 더 빨리 (한 바퀴 0.4초)
DY = [0, 2, 1, 0, 0, 2, 1, 0]
SWAY = [4, 2, 0, -2, -4, -2, 0, 2]
FLARE = [3, 4, 5, 4, 3, 4, 5, 4]              # 정면·뒷모습: 밑단이 크게 퍼짐
HEM = [0, 1, 2, 0, 1, 2, 0, 1]
SCARF = [2, 2, 2, 2, 2, 2, 2, 2]
FOOT_L = [1, 1, 0, -1, -2, -3, -2, 0]
FOOT_R = FOOT_L[4:] + FOOT_L[:4]
STRIDE = [-6, -4, 0, 4, 6, 4, 0, -4]          # 옆: 보폭 더 크게
NEAR_LIFT = [0, 0, 0, 1, 2, 3, 2, 1]
FAR_LIFT = [1, 2, 3, 2, 1, 0, 0, 0]
TRAIL = [9, 12, 14, 11, 9, 12, 14, 11]        # 옆: 뒷자락이 등 뒤로 더 길게 물결
LIFT = [4, 6, 8, 5, 4, 6, 8, 5]               # 옆: 뒷자락이 들려 펄럭
TIP_DX = [0, 1, 1, 0, 0, -1, -1, 0]
LEAN = [9, 10, 10, 9, 9, 10, 10, 9]           # 옆: 허리부터 더 깊게 숙임
RUN_SWORD = [(46, 52), (47, 51), (47, 51), (46, 52), (46, 52), (47, 51), (47, 51), (46, 52)]


LEAN_DEG = [22, 23, 24, 23, 22, 23, 24, 23]   # 옆: 엉덩이를 축으로 상체 전체를 곧게 앞으로 기울임 (구부정하지 않게)
# 다리 (왼쪽을 볼 때, 엉덩이 기준 (무릎, 발)). 화면 쪽 다리는 이 표, 너머 다리는 반 바퀴 늦게
LEG = [((-7, 6), (-15, 13)),   # 앞발 착지
       ((-6, 7), (-4, 13)),    # 몸 밑 지지 (무릎 굽힘)
       ((-1, 8), (7, 13)),     # 밀기
       ((6, 7), (16, 10)),     # 뒤로 쭉 뻗음
       ((6, 8), (15, 3)),      # 뒤꿈치 차올림
       ((-4, 4), (4, 8)),      # 앞으로 당겨옴
       ((-11, 2), (-9, 9)),    # 무릎 높이 듦
       ((-11, 4), (-17, 10))]  # 앞으로 뻗음
PANTS = [(72, 68, 88), (54, 50, 68), (38, 35, 50)]


def _seg(put, a, b, w, tones):
    (sx, sy), (wx, wy) = a, b
    vx, vy = wx - sx, wy - sy
    seg = vx * vx + vy * vy or 1
    for yy in range(int(min(sy, wy) - w), int(max(sy, wy) + w + 1)):
        for xx in range(int(min(sx, wx) - w), int(max(sx, wx) + w + 1)):
            t = max(0.0, min(1.0, ((xx - sx) * vx + (yy - sy) * vy) / seg))
            off = xx - sx - vx * t
            if (off ** 2 + (yy - sy - vy * t) ** 2) ** 0.5 <= w / 2:
                put(xx, yy, tones if not isinstance(tones, list) else tones[0] if off < -0.8 else tones[2] if off > 0.8 else tones[1])


def run_legs(put, f, dy):
    # 옆모습 다리: 너머 다리(어둡게) 먼저, 그다음 화면 쪽 다리. 로브 밑으로 정강이와 장화가 보임
    for k, dark in ((4, True), (0, False)):
        (kx, ky), (fx, fy) = LEG[(f + k) % 8]
        hip = (32.0 + (1 if dark else -1), 41.0 + dy)
        knee = (hip[0] + kx, hip[1] + ky)
        foot = (hip[0] + fx, min(55.0, hip[1] + fy))
        tones = [PANTS[2]] * 3 if dark else PANTS
        leather = [PAL['leather'][2]] * 3 if dark else PAL['leather']
        for (p, q) in ((hip, knee), (knee, foot)):
            _seg(put, p, q, 5.2, PAL['outline'])
        _seg(put, hip, knee, 3.4, tones)
        _seg(put, knee, foot, 3.2, tones)
        bx, by = round(foot[0]), round(foot[1])
        for yy in range(by - 3, by + 1):                      # 장화 (발끝이 왼쪽)
            for xx in range(bx - 3, bx + 2):
                c = PAL['outline'] if yy in (by - 3,) and xx > bx - 1 else None
                put(xx, yy, leather[0] if xx < bx - 1 else leather[1])
        for xx in range(bx - 3, bx + 2):
            put(xx, by, leather[2])
        put(bx - 4, by, leather[1]); put(bx - 4, by - 1, leather[1])


def lean_side(img, f):
    # 엉덩이를 축으로 위쪽을 통째로 회전: 등이 곧은 채로 앞으로 기울어짐
    import math
    t = math.radians(LEAN_DEG[f])
    c, s_ = math.cos(t), math.sin(t)
    px, py = 33.0, 39.0
    out = [row[:] if y >= py else [None] * 64 for y, row in enumerate(img)]
    for y in range(int(py)):
        for x in range(64):
            rx, ry = x - px, y - py
            sx, sy = round(px + rx * c - ry * s_), round(py + rx * s_ + ry * c)
            if 0 <= sx < 64 and 0 <= sy < 64 and img[sy][sx] is not None:
                if sy < py or out[y][x] is None:
                    out[y][x] = img[sy][sx]
    # 돌리면서 생긴 구멍 메우기, 윤곽선 다시 두르기
    ol = PAL['outline']
    nb = lambda x, y: [out[y + b][x + a] for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= x + a < 64 and 0 <= y + b < 64]
    for y in range(int(py) + 1):
        for x in range(64):
            if out[y][x] is None:
                n = [c for c in nb(x, y) if c is not None and c != ol]
                if len(n) >= 3:
                    out[y][x] = max(set(n), key=n.count)
    for y in range(int(py) + 1):
        for x in range(64):
            if out[y][x] is None and any(c is not None and c != ol for c in nb(x, y)):
                out[y][x] = ol
    return out
"""
i, j = s.index("TABLES = '''"), s.index("'''\n# 대기 표를 걷기 표로")
s = s[:i] + TABLES + s[j:]

EDITS = [
    # 옆: 검은 뒤 아래로 끌기
    ('"        sword((26.5, 33.0), (16.0, 55.0), dy)", "        sword((26.5, 33.0), (16.0 + TIP_DX[f], 55.0), dy)"',
     '"        sword((26.5, 33.0), (16.0, 55.0), dy)", "        sword((27.5, 34.0), RUN_SWORD[f], dy)"'),
    ('"        sword((26.8, 36.0), (17.0, 56.0), dy)", "        sword((26.8, 36.0), (17.0 + TIP_DX[f], 56.0), dy)"',
     '"        sword((26.8, 36.0), (17.0, 56.0), dy)", "        sword((27.5, 35.0), RUN_SWORD[f], dy)"'),
    # 옆: 뒷자락이 들림
    ('"    trapezoid(up(24), 53, 35, 38, 36 + back_sway, 46 + back_sway + TRAIL[f], PAL[\'robe\'], ragged=ragged)"',
     '"    trapezoid(up(24) + LIFT[f] // 3, 53 - LIFT[f], 35, 38, 36 + back_sway, 46 + back_sway + TRAIL[f], PAL[\'robe\'], ragged=ragged)"'),
    # 출력 이름
    ('("\'idle_v7.png\'", "\'walk.png\'")', '("\'idle_v7.png\'", "\'run_v5.png\'")'),
    ('("\'idle_v7_preview.gif\'", "\'walk_preview.gif\'")', '("\'idle_v7_preview.gif\'", "\'run_v5_preview.gif\'")'),
    ('("\'idle_v7_dirs.png\'", "\'walk_dirs.png\'")', '("\'idle_v7_dirs.png\'", "\'run_v5_dirs.png\'")'),
]
for a, b in EDITS:
    assert s.count(a) == 1, a
    s = s.replace(a, b)

# 표와 팔 그리기 도우미 추가
s = s.replace("RUN_SWORD = [", '''import math
SWING = [-32, -20, 0, 20, 32, 20, 0, -20]     # 옆: 화면 쪽 팔 앞(+)/뒤(-) 흔들기 (도), 화면 쪽 발과 반대
ARMF = [2, 1, 0, -1, -2, -1, 0, 1]            # 정면: 검 든 손 위아래 (빈손은 반대로)
SLEEVE = [(74, 69, 90), (52, 48, 66), (34, 31, 45)]


def run_arm(put, shoulder, swing, dy, reach=11.5, base=110, glove=False, dark=False):
    """어깨를 축으로 흔드는 곧은 팔 (로브 소매 + 윤곽). 손목 위치를 돌려줌."""
    a = math.radians(base + swing)
    sx, sy = shoulder
    wx, wy = sx + math.cos(a) * reach, sy + math.sin(a) * reach
    tones = [(46, 43, 59), (34, 31, 45), (24, 22, 32)] if dark else SLEEVE
    for (w0, w1, tn) in ((6.2, 7.0, PAL['outline']), (4.4, 5.2, tones)):
        vx, vy = wx - sx, wy - sy
        seg = vx * vx + vy * vy
        for yy in range(int(min(sy, wy) - 5), int(max(sy, wy) + 6)):
            for xx in range(int(min(sx, wx) - 5), int(max(sx, wx) + 6)):
                t = max(0.0, min(1.0, ((xx - sx) * vx + (yy - sy) * vy) / seg))
                off = xx - sx - vx * t
                if (off ** 2 + (yy - sy - vy * t) ** 2) ** 0.5 <= (w0 + (w1 - w0) * t) / 2:
                    put(xx, yy + dy, tn if not isinstance(tn, list) else tn[0] if off < -0.8 else tn[2] if off > 0.8 else tn[1])
    if glove:
        for (ox, oy) in [(-1, 0), (0, 0), (1, 0), (-1, 1), (0, 1), (1, 1), (0, 2)]:
            put(round(wx) + ox, round(wy) + oy + dy, PAL['leather'][0] if ox < 0 else PAL['leather'][1] if ox == 0 else PAL['leather'][2])
    return wx, wy


def run_sword_pose(shoulder, swing, reach=13.5, base=110):
    """주먹 위치와 칼끝 (칼끝은 뒤 아래로 끌리되 팔 흔들림을 조금 따라감)."""
    a = math.radians(base + swing)
    fx, fy = shoulder[0] + math.cos(a) * reach, shoulder[1] + math.sin(a) * reach
    b = math.radians(42 + swing * 0.35)
    return (fx, fy), (fx + math.cos(b) * 21, fy + math.sin(b) * 21)


RUN_SWORD = [''', 1)


def HOOK(src, idle_src):
    """생성되는 그림 코드에 바꿀 것들 (숙이기, 밑단 퍼짐, 팔 흔들기)."""
    def rep(text, a, b):
        assert text.count(a) == 1, a
        return text.replace(a, b)
    src = rep(src, "left = [draw_side(f, sword_near=False) for f in range(FRAMES)]",
              "left = [lean_side(draw_side(f, sword_near=False), f) for f in range(FRAMES)]")
    src = rep(src, "right = [mirror(draw_side(f, sword_near=True)) for f in range(FRAMES)]",
              "right = [mirror(lean_side(draw_side(f, sword_near=True), f)) for f in range(FRAMES)]")
    src = rep(src, "    trapezoid(up(20), 53, 24, 40, 20 + sway, 44 + sway, PAL['robe'], ragged=ragged)",
              "    trapezoid(up(20), 53, 24, 40, 20 + sway - FLARE[f], 44 + sway + FLARE[f], PAL['robe'], ragged=ragged)")
    idle_src = rep(idle_src, "    trapezoid(21 + dy, 53, 26, 38, 21 + sway, 43 + sway, PAL['robe'], ragged=ragged)",
                   "    trapezoid(21 + dy, 53, 26, 38, 21 + sway - FLARE[f], 43 + sway + FLARE[f], PAL['robe'], ragged=ragged)")
    # 옆: 화면 쪽 검 든 팔을 흔듦
    src = rep(src, "        SHOULDER, ELBOW, WRIST = (32.0, 23.0), (29.8, 28.6), (27.6, 33.6)   # 거의 편 팔 (팔꿈치만 살짝)",
              "        SHOULDER = (32.0, 23.0)")
    i0 = src.index("        limb(SHOULDER, ELBOW, 6.2, PAL['outline'])")
    i1 = src.index("        ellipse(32, up(23), 3.0, 2.2, PAL['leather'])          # 어깨 보호대")
    src = src[:i0] + "        run_arm(put, SHOULDER, SWING[f], dy)\n" + src[i1:]
    src = rep(src, "        sword((27.5, 35.0), RUN_SWORD[f], dy)", "        sword(*run_sword_pose((32.0, 23.0), SWING[f]), dy)")
    src = rep(src, "        sword((27.5, 34.0), RUN_SWORD[f], dy)", "        sword(*run_sword_pose((30.5, 23.0), -SWING[f]), dy)   # 너머 팔은 반대로")
    src = rep(src, "        trapezoid(up(22), up(36), 31, 35, 30, 36, PAL['robe'])\n        rect(31, up(36), 34, up(39), PAL['leather'])\n        put(31, up(37), PAL['leather'][0]); put(34, up(38), PAL['leather'][2])",
              "        run_arm(put, (33.0, 23.0), SWING[f], dy, glove=True)   # 빈손 팔")
    # 정면: 검 든 손과 빈손이 번갈아 위아래로
    idle_src = rep(idle_src, "    GUARD = (22.5, 36.0)", "    GUARD = (22.5, 36.0 + ARMF[f])")
    idle_src = rep(idle_src, "    TIP = (14.5 + TIP_DX[f], 57.0)", "    TIP = (14.5 + TIP_DX[f], 57.0 + ARMF[f])")
    idle_src = rep(idle_src, "        put(x, up(y), PAL['leather'][0] if x <= 22 else", "        put(x, up(y) + ARMF[f], PAL['leather'][0] if x <= 22 else")
    idle_src = rep(idle_src, "    put(23, up(33), PAL['leather'][2]); put(24, up(34), PAL['leather'][2])",
                   "    put(23, up(33) + ARMF[f], PAL['leather'][2]); put(24, up(34) + ARMF[f], PAL['leather'][2])")
    idle_src = rep(idle_src, "    rect(39, up(37), 41, up(40), PAL['leather'])", "    rect(39, up(37) - ARMF[f], 41, up(40) - ARMF[f], PAL['leather'])")
    i0 = src.index("    st, nl, fl = STRIDE[f], NEAR_LIFT[f], FAR_LIFT[f]")
    i1 = src.index("        put(x, 55 - nl, PAL['leather'][2])\n") + len("        put(x, 55 - nl, PAL['leather'][2])\n")
    src = src[:i0] + "    run_legs(put, f, dy)\n" + src[i1:]
    src = rep(src, "    trapezoid(up(21), 53, 27, 37, 24 + sway // 2, 38 + sway // 2, PAL['robe'], ragged=ragged)",
              "    trapezoid(up(21), 45, 27, 37, 26 + sway // 2, 38 + sway // 2, PAL['robe'], ragged=ragged)   # 달릴 땐 앞자락이 젖혀져 다리가 보임")
    src = rep(src, "    for (x, y0, y1) in [(30, 38, 52), (34, 40, 52)]:", "    for (x, y0, y1) in [(30, 38, 44), (34, 40, 44)]:")
    src = rep(src, "    for y in range(up(38), 53):               # 앞자락 가장자리 밝은 선\n        put(25 + (53 - y) // 12, y, PAL['robe'][0])",
              "    for y in range(up(38), 47):\n        put(26 + (47 - y) // 12, y, PAL['robe'][0])")
    return src, idle_src


s = s.replace("exec(compile(src, 'make_walk(generated)', 'exec')",
              "src, idle_src = HOOK(src, idle_src)\nexec(compile(src, 'make_walk(generated)', 'exec')", 1)
exec(compile(s, 'make_run_v5', 'exec'), {'__file__': os.path.join(HERE, 'make_walk.py'), '__name__': '__main__', 'HOOK': HOOK})
