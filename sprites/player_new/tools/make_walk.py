"""걷기(walk) 4방향: 대기 v7 그림을 바탕으로 프레임마다 발·몸·로브·목도리·검을 움직임

8프레임, 초당 10프레임 (0.8초에 두 걸음)
 0 왼발 디딤 / 1 몸 내려감 / 2 오른발 지나감 / 3 몸 올라옴 / 4 오른발 디딤 / 5 / 6 왼발 지나감 / 7
- 몸: 디딘 뒤 1칸 내려갔다 올라옴
- 발: 정면·뒷모습은 디딘 발이 한 칸 앞(아래), 드는 발은 로브 속으로 올라감
       옆모습은 두 발이 앞뒤로 3칸씩 벌어졌다 모이고, 드는 발은 한 칸 뜸
- 로브(망토 느낌): 대기보다 크게 좌우로 흔들리고(디딘 발 반대쪽으로), 해진 끝 모양이 더 빨리 바뀜
                  옆모습은 뒷자락이 등 뒤로 더 길게 끌리며 펄럭임
- 목도리 끝: 대기보다 많이 날림 / 검: 칼끝이 걸음에 맞춰 1칸씩 흔들림
출력: walk.png (64x64 칸, 8열 x 4줄, 위에서부터 위·오른쪽·왼쪽·아래), walk_preview.gif, walk_dirs.png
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


# 정면(아래) 그림: 발과 칼끝을 프레임 표로
idle_src = patch(idle_src, [
    ("""    rect(28, 50, 30, 55, PAL['leather'])
    rect(34, 50, 36, 55, PAL['leather'])
    for x in (28, 29, 30, 34, 35, 36):
        put(x, 55, PAL['leather'][2])""",
     """    lf, rf = FOOT_L[f], FOOT_R[f]                   # 디딘 발은 아래로(+), 드는 발은 로브 속으로(-)
    rect(28, 50 + lf, 30, 55 + lf, PAL['leather'])
    rect(34, 50 + rf, 36, 55 + rf, PAL['leather'])
    for x in (28, 29, 30):
        put(x, 55 + lf, PAL['leather'][2])
    for x in (34, 35, 36):
        put(x, 55 + rf, PAL['leather'][2])"""),
    ("    TIP = (14.5, 57.0)", "    TIP = (14.5 + TIP_DX[f], 57.0)"),
])
src = src.replace("open(os.path.join(HERE, 'make_idle_v2.py'), encoding='utf-8').read()", "IDLE_SRC")

# 옆모습: 두 발이 앞뒤로, 뒷자락이 더 길게, 칼끝 흔들림
src = patch(src, [
    ("""    rect(27, 51, 31, 55, PAL['leather']); put(26, 55, PAL['leather'][1]); put(26, 54, PAL['leather'][1])
    rect(33, 51, 36, 55, PAL['leather']); put(32, 55, PAL['leather'][2])
    for x in range(26, 37):
        if get(x, 55) is not None:
            put(x, 55, PAL['leather'][2])""",
     """    st, nl, fl = STRIDE[f], NEAR_LIFT[f], FAR_LIFT[f]     # 앞(화면 쪽) 발은 st만큼 앞으로, 뒤 발은 반대로
    fx = 33 - st                                          # 너머 발 (어둡게, 먼저 그림)
    rect(fx, 51 - fl, fx + 3, 55 - fl, [PAL['leather'][2]] * 3); put(fx - 1, 55 - fl, PAL['leather'][2])
    nx = 27 + st - 2                                      # 화면 쪽 발
    rect(nx, 51 - nl, nx + 4, 55 - nl, PAL['leather']); put(nx - 1, 55 - nl, PAL['leather'][1]); put(nx - 1, 54 - nl, PAL['leather'][1])
    for x in range(nx - 1, nx + 5):
        put(x, 55 - nl, PAL['leather'][2])"""),
    ("    trapezoid(up(24), 53, 35, 38, 36 + back_sway, 46 + back_sway, PAL['robe'], ragged=ragged)",
     "    trapezoid(up(24), 53, 35, 38, 36 + back_sway, 46 + back_sway + TRAIL[f], PAL['robe'], ragged=ragged)"),
    ("        sword((26.5, 33.0), (16.0, 55.0), dy)", "        sword((26.5, 33.0), (16.0 + TIP_DX[f], 55.0), dy)"),
    ("        sword((26.8, 36.0), (17.0, 56.0), dy)", "        sword((26.8, 36.0), (17.0 + TIP_DX[f], 56.0), dy)"),
    # 뒷모습: 발뒤꿈치 번갈아, 칼끝 흔들림
    ("""    rect(28, 52, 30, 55, PAL['leather']); rect(34, 52, 36, 55, PAL['leather'])
    for x in (28, 29, 30, 34, 35, 36):
        put(x, 55, PAL['leather'][2])""",
     """    lf, rf = -FOOT_L[f], -FOOT_R[f]                 # 뒤에서 보면 디딘 발이 위(멀리), 드는 발 뒤꿈치가 보임
    rect(28, 52 + max(lf, -1), 30, 55 + max(lf, -1), PAL['leather']); rect(34, 52 + max(rf, -1), 36, 55 + max(rf, -1), PAL['leather'])
    for x in (28, 29, 30):
        put(x, 55 + max(lf, -1), PAL['leather'][2])
    for x in (34, 35, 36):
        put(x, 55 + max(rf, -1), PAL['leather'][2])"""),
    ("    sword((40.0, 34.0), (50.0, 55.0), dy, show_fist=False)", "    sword((40.0, 34.0), (50.0 - TIP_DX[f], 55.0), dy, show_fist=False)"),
    ("'idle_v7.png'", "'walk.png'"), ("'idle_v7_preview.gif'", "'walk_preview.gif'"), ("'idle_v7_dirs.png'", "'walk_dirs.png'"),
])

TABLES = '''
FRAMES = 8
FPS = 10
DY = [0, 1, 1, 0, 0, 1, 1, 0]                 # 디딘 뒤 몸이 내려감
SWAY = [2, 1, 0, -1, -2, -1, 0, 1]            # 로브 밑단: 디딘 발 반대쪽으로 크게
HEM = [0, 1, 2, 0, 1, 2, 0, 1]                # 해진 끝 모양이 빨리 바뀜
SCARF = [1, 2, 2, 1, 1, 2, 2, 1]              # 목도리 끝이 계속 날림
FOOT_L = [1, 1, 0, 0, -1, -2, -1, 0]          # 정면: 왼발(화면 왼쪽) 앞(+)/뒤·듦(-)
FOOT_R = FOOT_L[4:] + FOOT_L[:4]
STRIDE = [-3, -2, 0, 2, 3, 2, 0, -2]          # 옆: 화면 쪽 발 앞뒤 (음수 = 앞)
NEAR_LIFT = [0, 0, 0, 0, 0, 1, 1, 0]          # 앞으로 내딛기 전 드는 칸
FAR_LIFT = [0, 1, 1, 0, 0, 0, 0, 0]
TRAIL = [1, 2, 2, 1, 1, 2, 2, 1]              # 옆: 뒷자락이 등 뒤로 더 끌림
TIP_DX = [0, 1, 1, 0, 0, -1, -1, 0]           # 칼끝 흔들림
'''
# 대기 표를 걷기 표로 덮어쓰도록: 정면 그림 코드(exec) 다음에 표를 넣음
src = src.replace("draw_down = draw_frame\n", "draw_down = draw_frame\n" + TABLES, 1)
exec(compile(src, 'make_walk(generated)', 'exec'), {'__file__': os.path.join(HERE, 'make_idle_all_v7.py'), 'IDLE_SRC': idle_src, '__name__': '__main__'})
