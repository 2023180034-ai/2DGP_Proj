"""보스 위치 화살표 (24x24 도트, 오른쪽을 가리킴): 보스2가 기둥 위에 있을 때 화면 가장자리·머리 위에 띄움.
실행: python make_boss_pointer.py <출력 png>"""
import struct, sys, zlib

N = 24
INK = (24, 10, 12, 255)
FILL = (214, 58, 48, 255)
LIGHT = (255, 140, 110, 255)
DARK = (150, 30, 30, 255)

cells = {}
for y in range(N):
    for x in range(N):
        cy = (N - 1) / 2
        # 화살촉: x 9~21, 세로 폭이 오른쪽으로 갈수록 줄어듦 / 꼬리: x 3~9, 폭 3
        head = 9 <= x <= 21 and abs(y - cy) <= (21 - x) * 0.85
        tail = 3 <= x < 10 and abs(y - cy) <= 2.5
        if head or tail:
            cells[(x, y)] = LIGHT if y < cy - 0.6 else DARK if y > cy + 2 else FILL
pic = [[(0, 0, 0, 0)] * N for _ in range(N)]
for (x, y), c in cells.items():
    pic[y][x] = c
for y in range(N):
    for x in range(N):
        if (x, y) not in cells and any((x + a, y + b) in cells for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            pic[y][x] = INK
raw = b''.join(b'\0' + b''.join(bytes(c) for c in row) for row in pic)
ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
open(sys.argv[1], 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', N, N, 8, 6, 0, 0, 0))
                              + ch(b'IDAT', zlib.compress(raw, 9)) + ch(b'IEND', b''))
print('ok')
