"""능력치 강화 창 · 캐릭터 정보 창 그림에 새 능력치 3줄 끼워 넣기 + 바뀐 '강화 시' 숫자 다시 쓰기

- 새 줄 (7~9번째, 기존 줄 모양을 번갈아 복사): 대쉬 쿨타임 / 폭탄 피해 / 물약 회복량 (아이콘 36x36 + 이름)
- 정보 창 '강화 시' 열: 체력 +20, 공격력 +8, 스태미나 +10 으로 고침, 새 줄은 -0.3 / +100 / +10, 대쉬 쿨타임에 단위 '초'
- 정보 창 맨 아래 'C 키로 닫기' -> 'N 키로 닫기'
원본: sprites/ui/source/ (처음 실행 때 지금 그림을 복사해 둠), 결과: sprites/ui/
실행: python sprites/ui/make_stat_rows.py
"""
import ctypes, os, shutil, struct, zlib
import pico2d
import pico2d.pico2d as core

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'source')
ITEM = os.path.join(os.path.dirname(HERE), 'item')
FONT = r'C:\Windows\Fonts\malgunbd.ttf'
TEXT = (240, 236, 226)
GREEN = (120, 200, 120)
UNIT = (150, 145, 150)
NEW_ROWS = [  # (아이콘 이름, 이름, 정보 창 '강화 시', 단위)
    ('dash', '대쉬 쿨타임', '-0.3', '초'),
    ('bomb_dmg', '폭탄 피해', '+100', None),
    ('heal', '물약 회복량', '+10', None),
]
STATUS_FIX = {0: '+20', 1: '+8', 3: '+10'}   # 정보 창 줄 번호 -> 새 '강화 시'


def load(path):
    d = open(path, 'rb').read(); pos = 8; idat = b''
    while pos < len(d):
        n, = struct.unpack('>I', d[pos:pos + 4]); t = d[pos + 4:pos + 8]; b = d[pos + 8:pos + 8 + n]; pos += 12 + n
        if t == b'IHDR':
            w, h, bd, ct = struct.unpack('>IIBB', b[:10])
        elif t == b'IDAT':
            idat += b
    bpp = {2: 3, 6: 4}[ct]
    raw = zlib.decompress(idat); st = w * bpp; prev = bytearray(st); rows = []; i = 0
    for y in range(h):
        f = raw[i]; line = bytearray(raw[i + 1:i + 1 + st]); i += 1 + st
        if f == 1:
            for x in range(bpp, st): line[x] = (line[x] + line[x - bpp]) & 255
        elif f == 2:
            for x in range(st): line[x] = (line[x] + prev[x]) & 255
        elif f == 3:
            for x in range(st): line[x] = (line[x] + ((line[x - bpp] if x >= bpp else 0) + prev[x]) // 2) & 255
        elif f == 4:
            for x in range(st):
                a = line[x - bpp] if x >= bpp else 0; b = prev[x]; c = prev[x - bpp] if x >= bpp else 0
                p = a + b - c; pa = abs(p - a); pb = abs(p - b); pc = abs(p - c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append(line); prev = line
    return [[tuple(r[x * bpp:x * bpp + bpp]) + ((255,) if bpp == 3 else ()) for x in range(w)] for r in rows]


def save_png(path, pic):
    raw = b''.join(b'\0' + b''.join(bytes(c) for c in row) for row in pic)
    ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', len(pic[0]), len(pic), 8, 6, 0, 0, 0))
                           + ch(b'IDAT', zlib.compress(raw, 9)) + ch(b'IEND', b''))


CW, CH = 400, 80
pico2d.open_canvas(CW, CH)
fonts = {}


def text_mask(size, text):
    f = fonts.setdefault(size, pico2d.load_font(FONT, size))
    pico2d.clear_canvas()
    pico2d.draw_rectangle(0, 0, CW, CH, 0, 0, 0, 255, True)
    f.draw(10, CH // 2, text, (255, 255, 255))
    buf = (ctypes.c_uint8 * (CW * CH * 4))()
    core.SDL_RenderReadPixels(core.renderer, None, core.SDL_PIXELFORMAT_ABGR8888, buf, CW * 4)
    raw = bytes(buf)
    val = lambda x, y: raw[(y * CW + x) * 4] if 0 <= x < CW else 0
    cells = [(x, y, max(val(x, y), val(x - 1, y)) / 255) for y in range(CH) for x in range(CW) if max(val(x, y), val(x - 1, y)) > 10]
    x0, y0 = min(c[0] for c in cells), min(c[1] for c in cells)
    return [(x - x0, y - y0, a) for x, y, a in cells], max(c[0] for c in cells) - x0 + 1, max(c[1] for c in cells) - y0 + 1


def ink_bbox(pic, x0, x1, y0, y1, test):
    pts = [(x, y) for y in range(y0, y1) for x in range(x0, x1) if test(pic[y][x])]
    return min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts)


def best_size(ref_text, ref_w):
    return min(range(12, 40), key=lambda s: abs(text_mask(s, ref_text)[1] - ref_w))


def paste_text(pic, text, size, left, top, color, right=None):
    cells, w, h = text_mask(size, text)
    if right is not None:
        left = right - w + 1
    for x, y, a in cells:
        bg = pic[top + y][left + x]
        pic[top + y][left + x] = tuple(round(bg[i] * (1 - a) + color[i] * a) for i in range(3)) + (255,)


def paste_icon(pic, icon, left, top):
    for y, row in enumerate(icon):
        for x, c in enumerate(row):
            if c[3] == 255:
                pic[top + y][left + x] = c
            elif c[3]:
                bg = pic[top + y][left + x]
                a = c[3] / 255
                pic[top + y][left + x] = tuple(round(bg[i] * (1 - a) + c[i] * a) for i in range(3)) + (255,)


def clear(pic, y0, y1, x0, x1, from_x):
    for y in range(y0, y1):
        for x in range(x0, x1):
            pic[y][x] = pic[y][from_x]


# ---------- 아이콘 36x36 ----------
def scale(pic, k, size=36):
    n = len(pic)
    off = (size - round(n * k)) // 2
    out = [[(0, 0, 0, 0)] * size for _ in range(size)]
    for y in range(size):
        for x in range(size):
            sx, sy = int((x - off) / k), int((y - off) / k)
            if 0 <= sx < n and 0 <= sy < n:
                out[y][x] = pic[sy][sx]
    return out


def icon_dash():
    """대쉬 아이콘(32칸)의 겹화살표만 떼어 1.5배."""
    pic = load(os.path.join(HERE, 'skill_dash_icon.png'))
    inner = [row[4:28] for row in pic[4:28]]
    keep = {(130, 180, 220), (70, 110, 150), (235, 245, 255)}        # 화살표 색 (make_dash_icon.py)
    art = {(x, y) for y in range(24) for x in range(24) if inner[y][x][:3] in keep}
    out = [[(0, 0, 0, 0)] * 24 for _ in range(24)]
    for y in range(24):
        for x in range(24):
            if (x, y) in art:
                out[y][x] = inner[y][x]
            elif any((x + a, y + b) in art for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out[y][x] = (10, 9, 12, 255)                        # 둘레 검은 선
    return scale(out, 1.5)


def icon_bomb_dmg():
    """폭탄 몸통 + 오른쪽 위 불꽃 별."""
    body = load(os.path.join(ITEM, 'item_bomb_body.png'))
    out = scale(body, 1.25)
    spark = {(0, -3): 0, (0, -2): 1, (0, -1): 1, (0, 0): 2, (0, 1): 1, (0, 2): 1, (0, 3): 0,
             (-3, 0): 0, (-2, 0): 1, (-1, 0): 1, (1, 0): 1, (2, 0): 1, (3, 0): 0,
             (-1, -1): 1, (1, 1): 1, (1, -1): 1, (-1, 1): 1}
    cols = [(220, 80, 30, 255), (255, 170, 60, 255), (255, 240, 170, 255)]
    cx, cy = 28, 7
    for (dx, dy), k in spark.items():
        out[cy + dy][cx + dx] = cols[k]
    return out


def icon_heal():
    return scale(load(os.path.join(ITEM, 'item_heal_body.png')), 1.5)


ICONS = {'dash': icon_dash(), 'bomb_dmg': icon_bomb_dmg(), 'heal': icon_heal()}

# 원본 보관 (처음 한 번)
os.makedirs(SRC, exist_ok=True)
for name in ('upgrade_window.png', 'status_window.png'):
    if not os.path.exists(os.path.join(SRC, name)):
        shutil.copy(os.path.join(HERE, name), os.path.join(SRC, name))

# ---------- 능력치 강화 창 (줄 가운데 168 + 58i, 짝수 줄은 밝은 띠) ----------
up = load(os.path.join(SRC, 'upgrade_window.png'))
lx0, lx1, ly0, ly1 = ink_bbox(up, 75, 232, 374, 426, lambda c: sum(c[:3]) > 450)
size = best_size('이동 속도', lx1 - lx0 + 1)
ix0, ix1, iy0, iy1 = ink_bbox(up, 26, 75, 374, 426, lambda c: c[:3] != (44, 38, 52))
bands = []
for k, (key, label, _, _) in enumerate(NEW_ROWS):
    src_row = 4 if (7 + k) % 2 == 0 else 1                   # 밝은 띠 / 띠 없음 번갈아
    y0 = 168 + 58 * src_row - 29
    band = [row[:] for row in up[y0:y0 + 58]]
    clear(band, 0, 58, 26, 234, 236)
    paste_icon(band, ICONS[key], (ix0 + ix1) // 2 - 18 + 1, (iy0 + iy1) // 2 - (168 + 58 * 4 - 29) - 18 + 1)
    paste_text(band, label, size, lx0, ly0 - (168 + 58 * 4 - 29), TEXT)
    bands += band
cut = 168 + 58 * 6 + 29                                       # 7번째 줄(폭탄 개수) 끝
new_up = up[:cut] + bands + up[cut:]
save_png(os.path.join(HERE, 'upgrade_window.png'), new_up)
print('강화 창', len(new_up[0]), len(new_up))

# ---------- 캐릭터 정보 창 (줄 가운데 158 + 56i, 짝수 줄은 밝은 띠) ----------
st = load(os.path.join(SRC, 'status_window.png'))
lx0, lx1, ly0, ly1 = ink_bbox(st, 75, 250, 357, 408, lambda c: sum(c[:3]) > 450)
size2 = best_size('이동 속도', lx1 - lx0 + 1)
gx0, gx1, gy0, gy1 = ink_bbox(st, 450, 580, 357, 408, lambda c: c[1] > 150 and c[0] < 140)
gsize = best_size('+0.5', gx1 - gx0 + 1)
ux0, ux1, uy0, uy1 = ink_bbox(st, 400, 500, 410, 466, lambda c: 120 < c[0] < 200 and abs(c[0] - c[1]) < 15 and sum(c[:3]) > 380)
wx0, wx1, _, _ = ink_bbox(st, 400, 510, 242, 298, lambda c: 120 < c[0] < 200 and abs(c[0] - c[1]) < 15 and sum(c[:3]) > 380)
usize = best_size('회/초', wx1 - wx0 + 1)                     # '회/초'와 같은 크기
unit_color = max((st[y][x][:3] for y in range(uy0, uy1 + 1) for x in range(ux0, ux1 + 1)), key=sum)   # '배' 글자에서 가장 밝은 색
ix0, ix1, iy0, iy1 = ink_bbox(st, 26, 75, 357, 408, lambda c: c[:3] != (44, 38, 52))
row4_top = 158 + 56 * 4 - 28
# 바뀐 '강화 시' 숫자
for row, text in STATUS_FIX.items():
    top = 158 + 56 * row - 28
    clear(st, top + 4, top + 52, 500, 573, 498)
    paste_text(st, text, gsize, 0, gy0 - row4_top + top, GREEN, right=gx1)
bands = []
for k, (key, label, inc, unit) in enumerate(NEW_ROWS):
    src_row = 4 if (7 + k) % 2 == 0 else 1
    y0 = 158 + 56 * src_row - 28
    band = [row[:] for row in st[y0:y0 + 56]]
    clear(band, 0, 56, 26, 255, 258)
    clear(band, 0, 56, 442, 573, 440)
    paste_icon(band, ICONS[key], (ix0 + ix1) // 2 - 18 + 1, (iy0 + iy1) // 2 - row4_top - 18 + 1)
    paste_text(band, label, size2, lx0, ly0 - row4_top, TEXT)
    paste_text(band, inc, gsize, 0, gy0 - row4_top, GREEN, right=gx1)
    if unit:
        paste_text(band, unit, usize, ux0, uy0 - (158 + 56 * 5 - 28), unit_color)
    bands += band
cut = 158 + 56 * 6 + 28
new_st = st[:cut] + bands + st[cut:]
# 맨 아래 'C 키로 닫기' -> 'N 키로 닫기'
H = len(new_st)
kx0, kx1, ky0, ky1 = ink_bbox(new_st, 150, 450, H - 40, H - 12, lambda c: sum(c[:3]) > 380)
ksize = best_size('C 키로 닫기', kx1 - kx0 + 1)
kcolor = max((new_st[y][x][:3] for y in range(ky0, ky1 + 1) for x in range(kx0, kx1 + 1)), key=sum)
clear(new_st, ky0 - 1, ky1 + 2, kx0 - 2, kx1 + 3, kx0 - 6)
text = 'N 키로 닫기'
cells, tw, th = text_mask(ksize, text)
paste_text(new_st, text, ksize, (kx0 + kx1) // 2 - tw // 2, ky0, kcolor)
save_png(os.path.join(HERE, 'status_window.png'), new_st)
print('정보 창', len(new_st[0]), len(new_st))
pico2d.close_canvas()
