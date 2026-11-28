"""대쉬(구르기 대신) 4방향: 10프레임, 초당 20프레임 (0.5초, 지금 구르기와 같은 길이)

 0      웅크림 (힘 모으기)
 1~2    박차고 나감: 몸이 앞으로 크게 기울고, 뒷발이 땅을 차며 먼지
 3~6    질주: 망토가 등 뒤로 수평에 가깝게 길게 휘날리며 물결침, 뒤로 잔상 두 겹, 속도선
 7~8    제동: 몸을 세우며 망토가 앞으로 한 번 쏠림
 9      대기 자세로
- 검: 옆모습은 칼끝이 뒤 아래로 끌리듯 (스타일), 정면·뒷모습은 대기와 같은 손
- 정면(아래로 달림)·뒷모습(위로 달림): 몸을 낮추고 망토 밑단이 양옆으로 크게 퍼짐, 진행 반대쪽에 세로 속도선
출력: dash.png (64x64 칸, 10열 x 4줄, 위에서부터 위·오른쪽·왼쪽·아래), dash_preview.gif, dash_dirs.png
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


idle_src = patch(idle_src, [
    ("    trapezoid(21 + dy, 53, 26, 38, 21 + sway, 43 + sway, PAL['robe'], ragged=ragged)",
     "    trapezoid(21 + dy, 53, 26, 38, 21 + sway - FLARE[f], 43 + sway + FLARE[f], PAL['robe'], ragged=ragged)"),
])
src = src.replace("open(os.path.join(HERE, 'make_idle_v2.py'), encoding='utf-8').read()", "IDLE_SRC")
src = patch(src, [
    # 옆: 발을 앞뒤로 벌림, 망토 뒷자락이 길고 높게, 검은 뒤 아래로
    ("""    rect(27, 51, 31, 55, PAL['leather']); put(26, 55, PAL['leather'][1]); put(26, 54, PAL['leather'][1])
    rect(33, 51, 36, 55, PAL['leather']); put(32, 55, PAL['leather'][2])""",
     """    st = STANCE[f]
    rect(33 + st, 51 - KICK[f], 36 + st, 55 - KICK[f], [PAL['leather'][2]] * 3); put(32 + st, 55 - KICK[f], PAL['leather'][2])
    rect(27 - st, 51, 31 - st, 55, PAL['leather']); put(26 - st, 55, PAL['leather'][1]); put(26 - st, 54, PAL['leather'][1])"""),
    ("    for x in range(26, 37):\n        if get(x, 55) is not None:", "    for x in range(20, 44):\n        if get(x, 55) is not None:"),
    ("    trapezoid(up(24), 53, 35, 38, 36 + back_sway, 46 + back_sway, PAL['robe'], ragged=ragged)",
     "    trapezoid(up(24) + LIFT[f] // 3, 53 - LIFT[f], 35, 38, 36 + back_sway, 46 + back_sway + TRAIL[f], PAL['robe'], ragged=ragged)"),
    ("        sword((26.5, 33.0), (16.0, 55.0), dy)", "        sword((27.5, 34.0), DASH_SWORD_FAR[f], dy)"),
    ("        sword((26.8, 36.0), (17.0, 56.0), dy)", "        sword((27.5, 35.0), DASH_SWORD_NEAR[f], dy)"),
    ("    trapezoid(up(20), 53, 24, 40, 20 + sway, 44 + sway, PAL['robe'], ragged=ragged)",
     "    trapezoid(up(20), 53, 24, 40, 20 + sway - FLARE[f], 44 + sway + FLARE[f], PAL['robe'], ragged=ragged)"),
    # 효과를 입힌 뒤 저장
    ("""left = [draw_side(f, sword_near=False) for f in range(FRAMES)]
right = [mirror(draw_side(f, sword_near=True)) for f in range(FRAMES)]""",
     """left = [dash_side(draw_side(f, sword_near=False), f) for f in range(FRAMES)]
right = [mirror(dash_side(draw_side(f, sword_near=True), f)) for f in range(FRAMES)]
down = [dash_vertical(fr, f, toward='down') for f, fr in enumerate(down)]"""),
    ("upward = [draw_up(f) for f in range(FRAMES)]", "upward = [dash_vertical(draw_up(f), f, toward='up') for f in range(FRAMES)]"),
    ("'idle_v7.png'", "'dash_v3.png'"), ("'idle_v7_preview.gif'", "'dash_v3_preview.gif'"), ("'idle_v7_dirs.png'", "'dash_v3_dirs.png'"),
])

TABLES = '''
FRAMES = 10
FPS = 20
DY =     [3, 2, 2, 2, 2, 2, 2, 2, 1, 0]          # 웅크렸다가 낮게 숙인 채로 달림
SWAY =   [0, 0, 0, 1, 0, -1, 0, 1, 0, 0]
FLARE =  [1, 4, 6, 6, 7, 6, 6, 3, 1, 0]          # 정면·뒷모습: 밑단이 크게 퍼짐
HEM =    [0, 1, 2, 0, 1, 2, 0, 1, 2, 0]          # 질주 중엔 끝자락이 빠르게 펄럭
SCARF =  [1, 2, 2, 2, 2, 2, 2, 1, 1, 0]
TRAIL =  [2, 8, 12, 13, 13, 12, 13, 5, 1, 0]     # 옆: 뒷자락이 등 뒤로 길게
LIFT =   [1, 6, 10, 11, 10, 11, 10, 3, 0, 0]     # 옆: 뒷자락이 들려 거의 수평
STANCE = [1, 3, 4, 4, 4, 4, 3, 2, 1, 0]          # 옆: 발 앞뒤 벌림
KICK =   [0, 2, 1, 0, 0, 0, 0, 0, 0, 0]          # 옆: 뒷발이 땅을 차고 떠오름
LEAN =   [3, 10, 14, 14, 14, 14, 13, 5, -1, 0]   # 옆: 허리를 접어 상체를 깊게 숙임 (머리 쪽이 이만큼 앞으로)
AFTER = {2, 3, 4, 5}                              # 잔상
SPEED = {1, 2, 3, 4, 5, 6}                        # 속도선
DUST = {1: 0, 2: 1, 3: 2}                         # 먼지 (프레임: 퍼진 정도)
DASH_SWORD_NEAR = [(17.0, 56.0), (46, 52), (48, 50), (48, 50), (48, 50), (48, 50), (47, 51), (30, 56), (20, 56), (17.0, 56.0)]
DASH_SWORD_FAR = [(16.0, 55.0), (46, 50), (48, 48), (48, 48), (48, 48), (48, 48), (47, 49), (30, 55), (19, 55), (16.0, 55.0)]
GHOST = [(72, 66, 104), (48, 45, 74)]             # 잔상 (가까운 것, 먼 것)
STREAK = [(214, 222, 238), (132, 142, 172)]       # 속도선
DUSTC = [(150, 142, 134), (112, 106, 102), (84, 80, 80)]


def _empty_put(img, x, y, c):
    if 0 <= x < 64 and 0 <= y < 64 and img[y][x] is None:
        img[y][x] = c


def dash_side(img, f):
    """왼쪽을 보는 옆모습에 효과: 상체 기울이기(아래는 고정, 위로 갈수록 앞으로) -> 잔상 -> 속도선 -> 먼지."""
    lean = LEAN[f]
    if lean:
        # 허리(pivot)부터 위를 앞으로 접어 숙임: 위로 갈수록 앞으로 더 나가고, 머리는 조금 내려감
        pivot, top = 38, 6
        out = [[None] * 64 for _ in range(64)]
        for y in range(64):
            u = max(0, pivot - y) / (pivot - top)
            shift = round(lean * u)
            drop = round(abs(lean) * 0.28 * u * u)
            for x in range(64):
                c = img[y][x]
                if c is None:
                    continue
                nx, ny = x - shift, y + drop
                if 0 <= nx < 64 and 0 <= ny < 64 and (out[ny][nx] is None or y >= pivot):
                    out[ny][nx] = c
        img = out
    if f in AFTER:                                  # 몸 실루엣을 뒤(오른쪽)로 두 겹
        mask = [(x, y) for y in range(64) for x in range(64) if img[y][x] is not None]
        for off, c in ((11, GHOST[1]), (6, GHOST[0])):
            for x, y in mask:
                if (x + y) % (2 if off > 8 else 1) == 0:     # 먼 잔상은 성기게
                    _empty_put(img, x + off, y, c)
    if f in SPEED:                                  # 등 뒤로 흐르는 속도선
        for i, (y, length) in enumerate([(12, 9), (20, 14), (29, 11), (38, 15), (47, 9)]):
            start = 46 + ((f * 5 + i * 7) % 9)
            for k in range(length):
                _empty_put(img, start + k, y, STREAK[0] if k < length // 2 else STREAK[1])
    if f in DUST:                                   # 뒷발이 찬 자리 먼지
        g = DUST[f]
        for (cx, cy, r) in [(40 + g * 2, 54, 1 + g), (45 + g * 3, 53, g), (37 + g, 55, 1)]:
            for y in range(cy - r, cy + r + 1):
                for x in range(cx - r, cx + r + 1):
                    if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                        _empty_put(img, x, y, DUSTC[min(2, g)] if (x + y) % 3 else DUSTC[0])
    return img


def dash_vertical(img, f, toward):
    """정면(아래로 달림)·뒷모습(위로 달림): 진행 반대쪽에 세로 속도선, 박찰 때 발밑 먼지."""
    if f in SPEED:
        lines = [(16, 6), (21, 9), (43, 9), (48, 6)]
        for i, (x, length) in enumerate(lines):
            if toward == 'down':                    # 아래로 달리면 속도선은 위쪽(머리 뒤)으로
                y0 = 2 + ((f * 3 + i * 5) % 6)
                ys = range(y0, y0 + length)
            else:                                   # 위로 달리면 아래쪽(발 뒤)으로
                y0 = 61 - ((f * 3 + i * 5) % 6)
                ys = range(y0 - length, y0)
            for k, y in enumerate(ys):
                near = (k < length // 2) == (toward == 'up')
                _empty_put(img, x, y, STREAK[0] if near else STREAK[1])
    if f in DUST:
        g = DUST[f]
        for (cx, cy, r) in [(26 - g * 2, 55, 1 + g), (38 + g * 2, 55, 1 + g)]:
            for y in range(cy - r, cy + r + 1):
                for x in range(cx - r, cx + r + 1):
                    if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                        _empty_put(img, x, y, DUSTC[min(2, g)] if (x + y) % 3 else DUSTC[0])
    return img
'''
src = src.replace("draw_down = draw_frame\n", "draw_down = draw_frame\n" + TABLES, 1)
exec(compile(src, 'make_dash(generated)', 'exec'), {'__file__': os.path.join(HERE, 'make_idle_all_v7.py'), 'IDLE_SRC': idle_src, '__name__': '__main__'})
