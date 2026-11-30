"""보스3 드래곤 낙하 기술 그림 고치기 (원본은 sprites/boss3/source/에 두고, 휘어서 phase1·phase2에 씀)

통째로 돌리면 뻣뻣해서, 세로 줄(열)마다 위아래로 조금씩 다르게 옮겨 몸통을 부드럽게 휜다.
열을 옮기는 것이라 다리는 기울지 않고 아래로 늘어진 채 남고, 머리 쪽과 꼬리 쪽이 곡선으로 휜다.

- dragon_hover(_p2).png  256x200 칸 6프레임: 앞(머리·앞다리)은 위, 뒤(뒷다리·꼬리)는 아래로 휘어 나는 모습
    날갯짓에 맞춰 휘는 정도와 몸 높이가 조금씩 출렁임 (내려칠 때 몸이 들리고 앞이 더 들림)
    뒷다리는 아래로 쭉 펴서 늘이고(발톱 길이는 그대로), 꼬리는 끝으로 갈수록 아래로 축 처지게
    앞·뒷모습: 배 아래(다리·꼬리)를 아래로 늘여 다리가 늘어진 느낌
- dragon_dive(_p2).png   256x200 칸 8프레임: 0~3 떨어지며 점점 머리부터 내리꽂힘 (다리·꼬리는 뒤로 들림)
    4 땅에 닿는 순간 아직 머리가 조금 숙여짐, 5 거의 펴짐, 6~7 원래대로
    앞·뒷모습: 위아래로 눌러 내려다보는 느낌
줄 순서 (위에서부터): 뒷모습, 머리 오른쪽, 머리 왼쪽, 앞모습
실행: python sprites/boss3/make_dragon_fly.py
"""
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'source')

# sprites/make_boss_deaths.py의 도구 함수(읽기·쓰기)만 떼어 씀 (그 파일 아래쪽은 실행하지 않음)
_text = open(os.path.join(os.path.dirname(HERE), 'make_boss_deaths.py'), encoding='utf-8').read()
_tools = {'__name__': 'tools'}
_head = _text.split('# ===================== 보스 1')[0].replace('SPR, PREV = sys.argv[1], sys.argv[2]', '')
exec(compile(_head, 'make_boss_deaths_tools', 'exec'), _tools)
load, save, cell, build, transform, CLEAR = (_tools[k] for k in ('load', 'save', 'cell', 'build', 'transform', 'CLEAR'))

W, H = 256, 200
# 옆모습: 몸 가운데에서 머리 끝까지 HEAD_LIFT칸, 꼬리 끝까지 TAIL_DROP칸 (tanh 곡선, 가운데는 완만)
HOVER_HEAD_LIFT, HOVER_TAIL_DROP = 26, 18
HOVER_WAVE = [0.85, 0.95, 1.1, 1.15, 1.05, 0.9]     # 날갯짓 프레임마다 휘는 정도 (2~4 내려침에서 앞이 더 들림)
HOVER_BOB = [0, -1, -3, -4, -2, 0]                   # 몸 높이 (- = 위로)
HOVER_LEG_HANG = 1.18                                # 앞·뒷모습: 배 아래를 이만큼 늘임
# 날 때 뒷다리·꼬리 (원본 옆모습, 머리 왼쪽 그림 기준 좌표: 머리 오른쪽 줄은 좌우를 뒤집어 같은 값으로 고침)
HIND_LEG_X = (136, 182)      # 뒷다리가 있는 열
BELLY_Y = 137                # 배 아랫선: 이 아래가 다리
CLAW_LEN = 7                 # 발톱 길이 (늘이지 않음)
LEG_STRETCH = 2.0            # 뒷다리를 이만큼 길게 쭉 폄
TAIL_X = (183, 238)          # 꼬리가 있는 열 (뒷다리 뒤 ~ 끝)
TAIL_DROOP = 0               # (허리 아래로 휘기가 대신함) 꼬리 끝이 아래로 처지는 칸
# 허리부터 꼬리까지 아래(남쪽)로 휘어 늘어뜨림: 허리(WAIST)를 축으로, 뒤로 갈수록 더 많이 돌려 아래를 향하게
WAIST = (125, 108)           # 앞다리와 뒷다리 사이 몸 가운데 (머리 왼쪽 그림 기준)
REAR_LEN = 113               # 허리에서 꼬리 끝까지
REAR_BEND = 72               # 꼬리 끝이 꺾이는 각도 (도, 90이면 똑바로 아래)
REAR_CURVE = 1.25            # 1보다 크면 허리 쪽은 덜, 꼬리 쪽이 더 꺾임 (부드러운 곡선)
WING_FOLLOW = 0.35           # 날개는 뿌리에서 이 비율(0 = 뿌리, 1 = 끝)쯤 되는 곳의 휘는 각도만큼 통째로 돌림
WING_MARGIN = 2              # 날개가 펴진 프레임에서 날개 없는 프레임(2)의 등선보다 이만큼 위 = 날개 (휘지 않고 얹음)
DIVE_HEAD_DROP, DIVE_TAIL_LIFT = 34, 22              # 떨어질 때 머리 끝이 내려가는 칸, 꼬리 끝이 올라가는 칸
DIVE_BY_FRAME = [0.6, 0.85, 1.0, 1.0, 0.45, 0.15, 0.0, 0.0]
# 떨어질 때(0~3) 옆모습: 앞발은 앞으로, 뒷발은 뒤로, 꼬리도 뒤로 쭉 편 채 머리부터 대각선으로 내리꽂힘 (dragon_dive 원본, 머리 왼쪽 그림 기준 좌표)
DIVE_FRONT_LEG = (62, 112, 127)   # 앞다리 열 시작·끝, 붙은 높이 (이 아래가 다리)
DIVE_HIND_LEG = (138, 182, 136)   # 뒷다리
DIVE_LEG_REACH = 50               # 다리를 아래에서 앞(앞다리)·뒤(뒷다리)로 돌리는 각도 (도)
DIVE_LEG_STRETCH = 1.6            # 쭉 펴서 길게
DIVE_TAIL_BASE = (186, 112)       # 꼬리 뿌리 (이 뒤를 들어 올려 뒤로 쭉 폄)
DIVE_TAIL_LEN = 52
DIVE_TAIL_RAISE = 25              # 꼬리 끝을 들어 올리는 각도 (도)
DIVE_ANGLE = 34                   # 몸 전체를 머리가 아래로 기울이는 각도 (도)
DIVE_POSE_BY_FRAME = [0.7, 0.9, 1.0, 1.0]   # 0~3 프레임마다 기울기 (점점 더 내리꽂힘)
DIVE_SQUASH = 0.88                                   # 앞·뒷모습: 위아래로 누름


def bbox(c):
    pts = [(x, y) for y in range(H) for x in range(W) if c[y][x][3]]
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def bend_side(c, head_right, head_up, tail_down, bob=0):
    """열마다 세로로 옮겨 몸을 휨. head_up > 0 머리 쪽이 위로 (음수면 아래로), tail_down > 0 꼬리 쪽이 아래로."""
    x0, y0, x1, y1 = bbox(c)
    cx = (x0 + x1) / 2
    half = (x1 - x0) / 2 or 1
    out = [[CLEAR] * W for _ in range(H)]
    for x in range(W):
        u = (x - cx) / half                         # -1 (왼쪽 끝) ~ 1 (오른쪽 끝)
        if not head_right:
            u = -u                                  # u > 0 = 머리 쪽
        s = math.tanh(1.6 * u) / math.tanh(1.6)     # 가운데 완만, 끝으로 갈수록 휨
        dy = -head_up * s if s > 0 else -tail_down * s   # 화면 y는 아래로 +
        dy = round(dy + bob)
        for y in range(H):
            if c[y][x][3]:
                ny = y + dy
                if 0 <= ny < H:
                    out[ny][x] = c[y][x]
    return out


def mirror(c):
    return [list(reversed(row)) for row in c]


def hang_legs_tail(c, head_right):
    """뒷다리를 아래로 쭉 펴서 늘이고(발톱은 그대로), 꼬리를 끝으로 갈수록 아래로 처지게."""
    if head_right:
        c = mirror(c)                               # 머리 왼쪽 그림으로 바꿔서 같은 좌표로 고침
    out = [[CLEAR] * W for _ in range(H)]
    for x in range(W):
        ys = [y for y in range(H) if c[y][x][3]]
        if not ys:
            continue
        bottom = max(ys)
        if HIND_LEG_X[0] <= x <= HIND_LEG_X[1] and bottom > BELLY_Y + CLAW_LEN:
            shin = bottom - CLAW_LEN - BELLY_Y          # 배 아래 ~ 발톱 위
            grow = round(shin * (LEG_STRETCH - 1))
            for y in range(H):
                if y <= BELLY_Y:
                    src = y
                elif y <= BELLY_Y + shin + grow:
                    src = BELLY_Y + round((y - BELLY_Y) / LEG_STRETCH)
                else:
                    src = y - grow                      # 발톱은 길이 그대로 아래로
                if 0 <= src < H and c[src][x][3]:
                    out[y][x] = c[src][x]
            continue
        dy = 0
        if x >= TAIL_X[0]:
            t = min(1.0, (x - TAIL_X[0]) / (TAIL_X[1] - TAIL_X[0]))
            dy = round(TAIL_DROOP * t ** 1.4)
        for y in ys:
            if 0 <= y + dy < H:
                out[y + dy][x] = c[y][x]
    return mirror(out) if head_right else out


def hang_rear(c, head_right):
    """허리 뒤를 아래로 휘어 늘어뜨림. 몸·꼬리는 허리 축으로 돌리고(뒤로 갈수록 많이), 뒷다리는 붙은 자리를 따라 옮겨 아래로 곧게."""
    if head_right:
        c = mirror(c)
    px, py = WAIST

    def bend(x, y):
        d = x - px
        if d <= 0:
            return x, y
        a = math.radians(REAR_BEND) * min(1.0, d / REAR_LEN) ** REAR_CURVE
        rx, ry = x - px, y - py
        return px + rx * math.cos(a) - ry * math.sin(a), py + rx * math.sin(a) + ry * math.cos(a)

    out = [[CLEAR] * W for _ in range(H)]
    sub = (0.17, 0.5, 0.83)                         # 한 칸을 3x3로 나눠 옮겨서 구멍이 덜 생기게
    for y in range(H):
        for x in range(W):
            p = c[y][x]
            if not p[3]:
                continue
            leg = HIND_LEG_X[0] <= x <= HIND_LEG_X[1] and y > BELLY_Y
            for sy in sub:
                for sx in sub:
                    if leg:                          # 다리: 배에 붙은 자리만 따라가고 방향은 아래 그대로
                        ax, ay = bend(x + sx, BELLY_Y)
                        nx, ny = ax, ay + (y + sy - BELLY_Y)
                    else:
                        nx, ny = bend(x + sx, y + sy)
                    ix, iy = int(nx), int(ny)
                    if 0 <= ix < W and 0 <= iy < H:
                        out[iy][ix] = p
    # 옮기며 생긴 구멍 메우기
    for _ in range(2):
        filled = [row[:] for row in out]
        for y in range(1, H - 1):
            for x in range(1, W - 1):
                if not out[y][x][3]:
                    n = [out[y + b][x + a] for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) if out[y + b][x + a][3]]
                    if len(n) >= 3:
                        filled[y][x] = max(set(n), key=n.count)
        out = filled
    return mirror(out) if head_right else out


def with_wing(c, ref):
    """(머리 왼쪽 그림) 몸은 날개가 등에 붙은 프레임 ref로 휘고, 이 프레임 c의 날개(등선 위)는
    날개 뿌리 쪽 휘는 각도만큼 허리 축으로 통째로 돌려 등에 붙여 얹음."""
    top = [min([y for y in range(H) if ref[y][x][3]] or [H]) for x in range(W)]
    body = hang_rear(hang_legs_tail(ref, False), False)
    wing = {(x, y): c[y][x] for y in range(H) for x in range(W)
            if c[y][x][3] and y < top[x] - WING_MARGIN}
    # 떨어진 부스러기(이웃 날개 칸이 2개 미만)는 버림
    wing = {p: v for p, v in wing.items()
            if sum((p[0] + a, p[1] + b) in wing for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))) >= 2}
    out = [[CLEAR] * W for _ in range(H)]
    if wing:
        xs = [p[0] for p in wing]
        d = min(xs) + (max(xs) - min(xs)) * WING_FOLLOW - WAIST[0]
        ang = math.radians(REAR_BEND) * max(0.0, min(1.0, d / REAR_LEN)) ** REAR_CURVE
        ca, sa = math.cos(ang), math.sin(ang)
        px, py = WAIST
        for (x, y), v in wing.items():
            for sy in (0.25, 0.75):
                for sx in (0.25, 0.75):
                    rx, ry = x + sx - px, y + sy - py
                    nx, ny = int(px + rx * ca - ry * sa), int(py + rx * sa + ry * ca)
                    if 0 <= nx < W and 0 <= ny < H:
                        out[ny][nx] = v
    for y in range(H):
        for x in range(W):
            if body[y][x][3]:
                out[y][x] = body[y][x]                  # 몸이 날개 뿌리를 덮음
    return out


def splat(out, p, nx, ny):
    ix, iy = int(nx), int(ny)
    if 0 <= ix < W and 0 <= iy < H:
        out[iy][ix] = p


def fill_holes(out, times=2):
    for _ in range(times):
        filled = [row[:] for row in out]
        for y in range(1, H - 1):
            for x in range(1, W - 1):
                if not out[y][x][3]:
                    n = [out[y + b][x + a] for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) if out[y + b][x + a][3]]
                    if len(n) >= 3:
                        filled[y][x] = max(set(n), key=n.count)
        out = filled
    return out


def dive_limbs(c):
    """(머리 왼쪽 그림) 꼬리를 들어 뒤로 쭉 펴고, 앞다리는 앞으로·뒷다리는 뒤로 쭉 뻗게."""
    out = [[CLEAR] * W for _ in range(H)]
    tx, ty = DIVE_TAIL_BASE
    sub = (0.17, 0.5, 0.83)
    for y in range(H):
        for x in range(W):
            p = c[y][x]
            if not p[3]:
                continue
            leg = None
            for x0, x1, top, sign in ((*DIVE_FRONT_LEG, -1), (*DIVE_HIND_LEG, 1)):
                if x0 <= x <= x1 and y > top:
                    leg = (top, sign)
            for sy in sub:
                for sx in sub:
                    fx, fy = x + sx, y + sy
                    if leg:                          # 붙은 자리에서 아래 -> 앞(-x) 또는 뒤(+x)로 돌리고 길게
                        top, sign = leg
                        d = (fy - top) * DIVE_LEG_STRETCH
                        a = math.radians(DIVE_LEG_REACH)
                        splat(out, p, fx + sign * d * math.sin(a), top + d * math.cos(a))
                    elif fx > tx:                    # 꼬리: 뒤로 갈수록 더 들어 올림
                        a = -math.radians(DIVE_TAIL_RAISE) * min(1.0, (fx - tx) / DIVE_TAIL_LEN) ** 1.2
                        rx, ry = fx - tx, fy - ty
                        splat(out, p, tx + rx * math.cos(a) - ry * math.sin(a), ty + rx * math.sin(a) + ry * math.cos(a))
                    else:
                        splat(out, p, fx, fy)
    return fill_holes(out)


def center_cell(c):
    x0, y0, x1, y1 = bbox(c)
    dx = round(W / 2 - (x0 + x1) / 2)
    dy = round(H / 2 - (y0 + y1) / 2)
    out = [[CLEAR] * W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            if c[y][x][3] and 0 <= x + dx < W and 0 <= y + dy < H:
                out[y + dy][x + dx] = c[y][x]
    return out


def fit_vertical(c, margin=3):
    """칸 밖으로 나가지 않게 위아래로 옮김."""
    x0, y0, x1, y1 = bbox(c)
    dy = 0
    if y1 > H - 1 - margin:
        dy = (H - 1 - margin) - y1
    if y0 + dy < margin:
        dy = margin - y0
    if not dy:
        return c
    out = [[CLEAR] * W for _ in range(H)]
    for y in range(H):
        if 0 <= y + dy < H:
            out[y + dy] = c[y]
    return out


def stretch_below(c, k, bob=0):
    """앞·뒷모습: 몸 가운데 줄 아래를 k배로 늘이거나 누름 (위는 그대로)."""
    x0, y0, x1, y1 = bbox(c)
    mid = (y0 + y1) / 2
    out = [[CLEAR] * W for _ in range(H)]
    for y in range(H):
        src = y if y <= mid else mid + (y - mid) / k
        iy = round(src) - bob
        if 0 <= iy < H:
            for x in range(W):
                if c[iy][x][3]:
                    out[y][x] = c[iy][x]
    return out


def make(name, p2):
    suffix = '_p2' if p2 else ''
    folder = 'phase2' if p2 else 'phase1'
    sheet = load(os.path.join(SRC, f'dragon_{name}{suffix}.png'))
    frames = len(sheet[0]) // W
    rows = []
    for row in range(4):
        cells = []
        for f in range(frames):
            c = cell(sheet, f, row, W, H)
            if name == 'hover':
                k, bob = HOVER_WAVE[f], HOVER_BOB[f]
                if row in (1, 2):
                    # 몸은 날개가 등에 붙은 프레임(2)으로 휘고, 이 프레임의 날개(등선 위)는 휘지 않고 그대로 얹음
                    ref = cell(sheet, 2, row, W, H)
                    if row == 1:                             # 머리 왼쪽 그림으로 바꿔서 같은 좌표로
                        c, ref = mirror(c), mirror(ref)
                    out = with_wing(c, ref)
                    if row == 1:
                        out = mirror(out)
                    c = bend_side(out, row == 1, HOVER_HEAD_LIFT * k, 0, bob)
                    c = fit_vertical(c)
                else:
                    c = stretch_below(c, 1 + (HOVER_LEG_HANG - 1) * k, bob)
            else:
                k = DIVE_BY_FRAME[f]
                if row in (1, 2) and f < len(DIVE_POSE_BY_FRAME):
                    if row == 1:
                        c = mirror(c)
                    c = dive_limbs(c)
                    x0, y0, x1, y1 = bbox(c)
                    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
                    c = transform(c, W, H, cx, cy, deg=DIVE_ANGLE * DIVE_POSE_BY_FRAME[f], pivot=(cx, cy))
                    c = center_cell(c)
                    if row == 1:
                        c = mirror(c)
                elif k:
                    if row in (1, 2):
                        c = bend_side(c, row == 1, -DIVE_HEAD_DROP * k, -DIVE_TAIL_LIFT * k)
                    else:
                        c = stretch_below(c, 1 - (1 - DIVE_SQUASH) * k)
            cells.append(c)
        rows.append(cells)
    save(os.path.join(HERE, folder, f'dragon_{name}{suffix}.png'), build(rows))
    print('saved', folder, name + suffix)


if __name__ == '__main__':
    for p2 in (False, True):
        for name in ('hover', 'dive'):
            make(name, p2)
