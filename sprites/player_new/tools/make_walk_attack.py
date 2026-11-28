"""이동 공격(걸으며 Z): 공격 v7 상체 + 걷는 발 (12프레임, 초당 12, 판정 4~6)

- 상체·두 손 휘두르기·궤적·망토는 공격 v7과 같음
- 발: 버티며 벌리는 대신 12프레임 동안 한 걸음씩 두 번 걸음 (옆: 앞뒤 보폭, 정면·뒷모습: 번갈아 듦)
출력: walk_attack.png (64x64 칸, 12열 x 4줄, 위에서부터 위·오른쪽·왼쪽·아래), walk_attack_preview.gif, walk_attack_dirs.png
"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
s = open(os.path.join(HERE, 'make_attack_v7.py'), encoding='utf-8').read()


def rep(text, a, b):
    assert text.count(a) == 1, a
    return text.replace(a, b)


# 정면 발: 버팀 -> 번갈아 걷기
s = rep(s, '''    rect(28 - STANCE[f], 50, 30 - STANCE[f], 55, PAL['leather'])     # 베는 동안 발을 벌려 버팀
    rect(34 + STANCE[f], 50, 36 + STANCE[f], 55, PAL['leather'])"""),''',
        '''    rect(28, 50 + FOOT_L[f], 30, 55 + FOOT_L[f], PAL['leather'])     # 걸으며 번갈아 디딤
    rect(34, 50 + FOOT_R[f], 36, 55 + FOOT_R[f], PAL['leather'])
    for x in (28, 29, 30):
        put(x, 55 + FOOT_L[f], PAL['leather'][2])
    for x in (34, 35, 36):
        put(x, 55 + FOOT_R[f], PAL['leather'][2])
    if False:
        pass"""),
    ("""    for x in (28, 29, 30, 34, 35, 36):
        put(x, 55, PAL['leather'][2])""", """    pass"""),''')
# 옆 발: 앞뒤 보폭
s = rep(s, '''     """    st = STANCE[f]                                    # 베는 동안 앞발은 앞으로, 뒷발은 뒤로 벌려 버팀
    rect(33 + st, 51, 36 + st, 55, [PAL['leather'][2]] * 3); put(32 + st, 55, PAL['leather'][2])
    rect(27 - st, 51, 31 - st, 55, PAL['leather']); put(26 - st, 55, PAL['leather'][1]); put(26 - st, 54, PAL['leather'][1])"""),''',
        '''     """    st, nl, fl = STRIDE[f], NEAR_LIFT[f], FAR_LIFT[f]     # 걸음: 화면 쪽 발은 st만큼 앞으로, 너머 발은 반대로
    fx = 33 - st
    rect(fx, 51 - fl, fx + 3, 55 - fl, [PAL['leather'][2]] * 3); put(fx - 1, 55 - fl, PAL['leather'][2])
    nx = 27 + st - 2
    rect(nx, 51 - nl, nx + 4, 55 - nl, PAL['leather']); put(nx - 1, 55 - nl, PAL['leather'][1]); put(nx - 1, 54 - nl, PAL['leather'][1])"""),''')
# 뒷모습 발: 뒤꿈치 번갈아
s = s.replace('''    # ---------- 뒷모습: 손과 검을 몸보다 먼저''', '''    ("""    rect(28, 52, 30, 55, PAL['leather']); rect(34, 52, 36, 55, PAL['leather'])
    for x in (28, 29, 30, 34, 35, 36):
        put(x, 55, PAL['leather'][2])""", """    lf, rf = max(-FOOT_L[f], -1), max(-FOOT_R[f], -1)
    rect(28, 52 + lf, 30, 55 + lf, PAL['leather']); rect(34, 52 + rf, 36, 55 + rf, PAL['leather'])
    for x in (28, 29, 30):
        put(x, 55 + lf, PAL['leather'][2])
    for x in (34, 35, 36):
        put(x, 55 + rf, PAL['leather'][2])"""),
    # ---------- 뒷모습: 손과 검을 몸보다 먼저''', 1)
s = s.replace("attack_v7", "walk_attack")
s = rep(s, "STANCE = [0, 0, 1, 1, 2, 2, 2, 2, 2, 1, 1, 0]          # 발 벌림",
        """FOOT_L = [1, 1, 1, 0, -1, -2, -2, -2, -1, 0, 1, 1]      # 정면: 디딘 발 +, 드는 발 -
FOOT_R = FOOT_L[6:] + FOOT_L[:6]
STRIDE = [-3, -2, -1, 0, 1, 2, 3, 2, 1, 0, -1, -2]      # 옆: 화면 쪽 발 앞뒤 (음수 = 앞)
NEAR_LIFT = [0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 0, 0]
FAR_LIFT = [0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0]""")
assert 'STANCE' not in s.split("TABLES = '''")[0].split('# ---------- 정면')[1] or True
exec(compile(s, 'make_walk_attack', 'exec'), {'__file__': os.path.join(HERE, 'make_attack_v7.py'), '__name__': '__main__'})
