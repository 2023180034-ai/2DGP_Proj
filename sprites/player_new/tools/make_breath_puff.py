"""플레이어 브레스 불꽃 덩어리 (32x32, 8프레임 가로): 뜨거운 노란 불 -> 주황 -> 붉은 불 -> 어두운 연기로 식으며 커지고 성겨짐.
게임에서는 입에서 계속 뿜어 내 날아가며 프레임이 진행되고, 커지고, 흐려짐 (player_skills.BreathStream).
실행: python make_breath_puff.py <출력 png>"""
import math
import random
import struct
import sys
import zlib

N, FRAMES = 32, 8
INK = (40, 18, 14)
# 프레임마다 (반지름, 안쪽 색, 가운데 색, 바깥 색, 성김 0~1)
STAGES = [
    (6.0, (255, 252, 220), (255, 236, 150), (255, 190, 70), 0.0),
    (7.5, (255, 244, 180), (255, 210, 90), (250, 150, 50), 0.0),
    (9.0, (255, 226, 120), (255, 170, 60), (232, 100, 36), 0.0),
    (10.5, (255, 196, 80), (246, 128, 44), (204, 70, 30), 0.03),
    (11.5, (250, 160, 60), (222, 92, 34), (160, 52, 32), 0.08),
    (12.5, (214, 100, 44), (160, 60, 36), (104, 44, 40), 0.2),
    (13.5, (120, 64, 54), (90, 70, 72), (70, 64, 70), 0.45),
    (14.0, (96, 88, 92), (78, 74, 82), (64, 62, 70), 0.62),
]


def frame(k):
    rnd = random.Random(1234 + k * 17)
    radius, inner, mid, outer, sparse = STAGES[k]
    # 둥글지 않게: 각도마다 반지름이 출렁임 (불꽃·연기 덩어리)
    bumps = [rnd.uniform(-0.18, 0.18) for _ in range(7)]
    phase = rnd.uniform(0, math.tau)
    cells = {}
    c = (N - 1) / 2
    for y in range(N):
        for x in range(N):
            dx, dy = x - c, y - c
            a = math.atan2(dy, dx)
            r = radius * (1 + sum(b * math.sin((i + 2) * a + phase * (i + 1)) for i, b in enumerate(bumps)) / 2)
            d = math.hypot(dx, dy)
            if d > r:
                continue
            u = d / r
            # 뜨거운 곳은 위쪽 앞으로 살짝 치우침 (불길이 일렁이는 느낌)
            hot = u - 0.15 * (-dy / max(r, 1))
            cells[(x, y)] = inner if hot < 0.4 else mid if hot < 0.75 else outer
    out = [[(0, 0, 0, 0)] * N for _ in range(N)]
    for (x, y), col in cells.items():
        out[y][x] = col + (255,)
    if k < 6:                                 # 불일 때만 바깥 둘레에 어두운 테두리 한 칸 (연기는 테두리 없이 흐릿하게)
        for y in range(N):
            for x in range(N):
                if (x, y) not in cells and any((x + a, y + b) in cells for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    out[y][x] = INK + (200,)
    if sparse:                                # 식을수록 구멍이 숭숭 (테두리를 그린 뒤에 뚫어서 구멍엔 테두리 없음)
        for (x, y) in cells:
            d = math.hypot(x - c, y - c) / radius
            if rnd.random() < sparse * (0.4 + d):
                out[y][x] = (0, 0, 0, 0)
    return out


pics = [frame(k) for k in range(FRAMES)]
rows = []
for y in range(N):
    row = b''
    for pic in pics:
        row += b''.join(bytes(p) for p in pic[y])
    rows.append(row)
raw = b''.join(b'\0' + r for r in rows)
ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
open(sys.argv[1], 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', N * FRAMES, N, 8, 6, 0, 0, 0))
                              + ch(b'IDAT', zlib.compress(raw, 9)) + ch(b'IEND', b''))
print('ok')
