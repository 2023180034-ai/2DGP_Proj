"""새 효과음 만들기: 이미 있는 소리(sounds/)를 늦추고·빠르게·겹치고, 사인파·잡음을 더해 만든다.

실행: python make_sfx.py <sounds 폴더> [이름 ...]   (이름을 주면 그것만 다시 만듦)
- 원본 mp3·wav는 pico2d(SDL_mixer)로 읽어서 게임과 같은 샘플 레이트로 다룸
- 모두 모노로 만들어 양쪽에 같게 쓰고, 가장 큰 곳을 -1dB로 맞춤 (실제 크기는 sound.py의 SFX_BASE_VOLUME)
"""
import array, ctypes, math, random, sys, wave
import pico2d, pico2d.pico2d as core

SOUNDS = sys.argv[1]
ONLY = set(sys.argv[2:])
pico2d.open_canvas(100, 100)
freq, fmt, channels = ctypes.c_int(), ctypes.c_uint16(), ctypes.c_int()
core.Mix_QuerySpec(ctypes.byref(freq), ctypes.byref(fmt), ctypes.byref(channels))
R = freq.value
assert fmt.value == 0x8010 and channels.value == 2
_keep = []


def read(name):
    wav = pico2d.load_wav(SOUNDS + '/' + name)
    _keep.append(wav)
    c = wav.wav.contents
    a = array.array('h'); a.frombytes(ctypes.string_at(c.abuf, c.alen))
    return [(a[i] + a[i + 1]) / 65536 for i in range(0, len(a) - 1, 2)]


SRC = {n: read(f) for n, f in (
    ('knife', 'knife_swish.mp3'), ('hit', 'boss_hit.mp3'), ('click', 'ui_click.mp3'),
    ('slam', 'shield_slam.mp3'), ('fire', 'fireball_impact.mp3'), ('breath', 'fire_breath.wav'),
)}
pico2d.close_canvas()


# ---------- 도구 ----------
def n_(sec):
    return int(sec * R)


def blank(sec):
    return [0.0] * n_(sec)


def take(buf, speed=1.0, start=0.0, sec=None):
    """buf를 speed배 빠르기로 읽음 (느리면 낮고 길게), start초부터 sec초 동안."""
    s0 = start * R
    count = n_(sec) if sec is not None else int((len(buf) - s0) / speed)
    out = []
    for k in range(count):
        p = s0 + k * speed
        i = int(p)
        if i + 1 >= len(buf):
            break
        f = p - i
        out.append(buf[i] * (1 - f) + buf[i + 1] * f)
    return out


def add(dst, src, at=0.0, gain=1.0):
    o = n_(at)
    for k, v in enumerate(src):
        if 0 <= o + k < len(dst):
            dst[o + k] += v * gain
    return dst


def env(t, attack, tau):
    return t / attack if t < attack else math.exp(-(t - attack) / tau)


def tone(freq_fn, sec, attack=0.005, tau=0.2, shape='sine'):
    """freq_fn(t) Hz (숫자면 고정), attack 뒤 tau로 줄어듦."""
    out, ph = [], 0.0
    f = freq_fn if callable(freq_fn) else (lambda t, v=freq_fn: v)
    for k in range(n_(sec)):
        t = k / R
        ph += 2 * math.pi * f(t) / R
        if shape == 'sine':
            w = math.sin(ph)
        elif shape == 'tri':
            w = 2 / math.pi * math.asin(math.sin(ph))
        else:                                       # 'saw'
            w = (ph / math.pi) % 2 - 1
        out.append(w * env(t, attack, tau))
    return out


def noise(sec, seed=1, attack=0.005, tau=0.1, lo=None, hi=None, hi_fn=None):
    """잡음, lo~hi Hz로 거름 (hi_fn(t)면 시간에 따라 바뀌는 위쪽 거름)."""
    rnd = random.Random(seed)
    out = []
    lp = lp2 = 0.0
    for k in range(n_(sec)):
        t = k / R
        x = rnd.uniform(-1, 1)
        h = hi_fn(t) if hi_fn else hi
        if h:
            a = 1 - math.exp(-2 * math.pi * h / R)
            lp += (x - lp) * a
            x = lp
        if lo:
            a2 = 1 - math.exp(-2 * math.pi * lo / R)
            lp2 += (x - lp2) * a2
            x = x - lp2
        out.append(x * env(t, attack, tau))
    return out


def fade(buf, fade_in=0.0, fade_out=0.0):
    fi, fo = n_(fade_in), n_(fade_out)
    for k in range(min(fi, len(buf))):
        buf[k] *= k / fi
    for k in range(min(fo, len(buf))):
        buf[len(buf) - 1 - k] *= k / fo
    return buf


def save(name, buf, peak_db=-1.0):
    peak = max(abs(v) for v in buf) or 1
    g = 10 ** (peak_db / 20) / peak
    data = array.array('h')
    for v in buf:
        s = max(-32767, min(32767, int(v * g * 32767)))
        data.append(s); data.append(s)
    with wave.open(f'{SOUNDS}/{name}.wav', 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(R)
        w.writeframes(data.tobytes())
    print(f'{name}.wav {len(buf) / R:.2f}s')


RECIPES = {}


def recipe(fn):
    RECIPES[fn.__name__] = fn
    return fn


# ---------- 플레이어 ----------
@recipe
def dash_whoosh():
    """대쉬 '휙': 칼 소리를 조금 빠르게 + 위로 쓸고 내려가는 바람."""
    out = blank(0.42)
    add(out, noise(0.42, 2, 0.03, 0.09, lo=300, hi_fn=lambda t: 900 + 5000 * math.exp(-((t - 0.06) / 0.07) ** 2)), gain=1.0)
    add(out, take(SRC['knife'], 1.25, sec=0.32), 0.0, 0.6)
    return fade(out, 0.0, 0.08)


@recipe
def guard_up():
    """막기 막이 생길 때: 맑은 종소리 화음이 차례로 + 반짝임."""
    out = blank(0.8)
    for i, f in enumerate((784, 1175, 1568)):
        add(out, tone(f, 0.8 - i * 0.04, 0.004, 0.28), i * 0.04, 0.5)
        add(out, tone(f * 1.003, 0.8 - i * 0.04, 0.004, 0.28), i * 0.04, 0.3)
    add(out, noise(0.4, 3, 0.002, 0.08, lo=4000), 0.0, 0.25)
    return fade(out, 0.0, 0.2)


@recipe
def guard_break():
    """막이 깨질 때: 유리 금 가는 소리 (높은 잡음 + 짧은 높은 음 여러 개)."""
    out = blank(0.55)
    add(out, noise(0.4, 4, 0.001, 0.07, lo=2500), 0.0, 0.7)
    rnd = random.Random(5)
    for _ in range(9):
        add(out, tone(rnd.uniform(2200, 5200), 0.2, 0.001, 0.035), rnd.uniform(0.0, 0.16), rnd.uniform(0.25, 0.5))
    add(out, tone(140, 0.2, 0.002, 0.05), 0.0, 0.35)
    return fade(out, 0.0, 0.1)


@recipe
def bow_release():
    """활 쏘는 '팅': 시위 떨림(낮은 음) + 화살 바람 (스프레드 에로우, 보스2 스프레드 애로우)."""
    out = blank(0.4)
    add(out, tone(98, 0.4, 0.002, 0.11, 'tri'), 0.0, 0.8)
    add(out, tone(196, 0.3, 0.002, 0.07), 0.0, 0.35)
    add(out, noise(0.01, 6, 0.0005, 0.003, lo=1500), 0.0, 0.8)
    add(out, take(SRC['knife'], 1.45, sec=0.3), 0.015, 0.7)
    return fade(out, 0.0, 0.08)


@recipe
def bow_heavy():
    """대궁 쏘는 소리 (보스2 스나이핑): 더 낮고 묵직하게."""
    out = blank(0.7)
    add(out, tone(68, 0.7, 0.002, 0.2, 'tri'), 0.0, 0.9)
    add(out, tone(136, 0.5, 0.002, 0.1), 0.0, 0.35)
    add(out, take(SRC['hit'], 0.7, sec=0.4), 0.0, 0.35)
    add(out, take(SRC['knife'], 0.95, sec=0.45), 0.01, 0.9)
    return fade(out, 0.0, 0.15)


@recipe
def bow_charge():
    """대궁을 끝까지 당기는 소리 (보스2 스나이핑 차징): 끼익 올라가는 소리."""
    sec = 1.2
    out = blank(sec)
    add(out, tone(lambda t: 120 + 160 * t / sec, sec, 0.9, 0.08, 'saw'), 0.0, 0.25)
    add(out, noise(sec, 7, 0.9, 0.08, lo=600, hi=2200), 0.0, 0.5)
    rnd = random.Random(8)
    for k in range(14):                              # 나무가 삐걱이는 작은 딸깍
        t = k * sec / 14 + rnd.uniform(0, 0.03)
        add(out, noise(0.02, 20 + k, 0.001, 0.006, lo=800, hi=3000), t, 0.2 + 0.5 * t / sec)
    return fade(out, 0.0, 0.05)


@recipe
def ui_deny():
    """안 될 때 (쿨타임 중, 폭탄 없음, 골드 모자람): 낮은 '뚜뚜'."""
    out = blank(0.26)
    add(out, noise(0.0, 1), 0)
    add(out, tone(196, 0.09, 0.004, 0.05, 'tri'), 0.0, 0.8)
    add(out, tone(165, 0.12, 0.004, 0.06, 'tri'), 0.11, 0.8)
    return fade(out, 0.0, 0.03)


@recipe
def stamina_out():
    """스태미나를 다 써서 지쳤을 때: 숨을 '허억' 몰아쉬는 소리."""
    out = blank(0.6)
    add(out, noise(0.5, 9, 0.06, 0.12, lo=350, hi=1600), 0.0, 1.0)
    add(out, noise(0.4, 10, 0.05, 0.1, lo=300, hi=1200), 0.22, 0.6)
    return fade(out, 0.0, 0.1)


# ---------- 아이템 · 폭탄 ----------
@recipe
def item_land():
    """아이템이 바닥에 떨어질 때 '툭'."""
    out = take(SRC['slam'], 2.2, sec=0.25)
    add(out, tone(220, 0.2, 0.002, 0.04), 0.0, 0.3)
    return fade(out, 0.0, 0.08)


@recipe
def item_pickup():
    """아이템 주울 때 '띠링' (두 음 올라감)."""
    out = blank(0.36)
    add(out, tone(880, 0.12, 0.003, 0.05), 0.0, 0.6)
    add(out, tone(1320, 0.3, 0.003, 0.1), 0.07, 0.7)
    add(out, take(SRC['click'], 1.3, sec=0.08), 0.0, 0.4)
    return fade(out, 0.0, 0.08)


@recipe
def heal():
    """물약 회복: 부드럽게 올라가는 네 음 + 반짝임."""
    out = blank(0.9)
    for i, f in enumerate((523, 659, 784, 1047)):
        add(out, tone(f, 0.9 - i * 0.08, 0.01, 0.25), i * 0.08, 0.45)
        add(out, tone(f * 2, 0.5, 0.01, 0.12), i * 0.08, 0.1)
    add(out, noise(0.5, 11, 0.05, 0.15, lo=5000), 0.15, 0.12)
    return fade(out, 0.0, 0.25)


@recipe
def bomb_throw():
    """폭탄 던질 때 '휙'."""
    return fade(take(SRC['knife'], 0.85, sec=0.35), 0.0, 0.08)


@recipe
def bomb_explode():
    """폭탄 폭발: 파이어 볼 '쾅' + 방패 내려찍기 + 땅울림."""
    out = blank(1.4)
    add(out, take(SRC['fire'], 1.0, start=0.33, sec=1.2), 0.0, 1.0)
    add(out, take(SRC['slam'], 0.9, sec=1.0), 0.0, 0.6)
    add(out, noise(1.2, 12, 0.01, 0.35, hi=160), 0.0, 1.2)
    return fade(out, 0.0, 0.4)


# ---------- 보스 ----------
@recipe
def heavy_swing():
    """보스1 방패 휘두르기: 칼 소리를 낮고 느리게 + 바람."""
    out = blank(0.55)
    add(out, take(SRC['knife'], 0.6, sec=0.5), 0.0, 1.0)
    add(out, noise(0.5, 13, 0.05, 0.12, lo=150, hi=1200), 0.0, 0.5)
    return fade(out, 0.0, 0.12)


@recipe
def boss_charge():
    """보스1 돌진: 쿵쿵 내딛는 발 + 몰아치는 바람."""
    out = blank(1.0)
    for i in range(4):
        add(out, take(SRC['slam'], 1.9, sec=0.18), i * 0.18, 0.45)
    add(out, noise(0.9, 14, 0.2, 0.4, lo=120, hi=900), 0.0, 0.8)
    return fade(out, 0.0, 0.25)


@recipe
def heavy_land():
    """무거운 착지 (보스1 점프, 보스3 앞발·낙하 착지): 방패 내려찍기를 낮게 + 땅울림."""
    out = blank(1.0)
    add(out, take(SRC['slam'], 0.82, sec=1.0), 0.0, 1.0)
    add(out, take(SRC['fire'], 0.75, start=0.37, sec=0.6), 0.0, 0.25)
    add(out, noise(1.0, 15, 0.01, 0.3, hi=140), 0.0, 1.3)
    return fade(out, 0.0, 0.3)


@recipe
def arrow_rain():
    """보스2 레인 샤워 화살비 (4.2초): 화살이 촤라락 떨어져 꽂히는 소리."""
    sec = 4.2
    out = blank(sec)
    add(out, noise(sec, 16, 0.3, 99, lo=800, hi=4000), 0.0, 0.07)
    rnd = random.Random(17)
    for k in range(110):
        t = rnd.uniform(0.0, sec - 0.1)
        add(out, noise(0.03, 100 + k, 0.001, 0.006, lo=1800, hi=7000), t, rnd.uniform(0.25, 0.6))
        add(out, tone(rnd.uniform(240, 360), 0.05, 0.001, 0.012), t + 0.004, rnd.uniform(0.15, 0.3))
    return fade(out, 0.25, 0.5)


@recipe
def teleport():
    """보스2 텔레포트: 높은 데서 내려오는 휘익 + 반짝임."""
    out = blank(0.6)
    add(out, tone(lambda t: 1800 * math.exp(-t / 0.18) + 260, 0.6, 0.01, 0.18), 0.0, 0.5)
    add(out, noise(0.5, 18, 0.02, 0.1, lo=900, hi_fn=lambda t: 6000 * math.exp(-t / 0.15) + 800), 0.0, 0.8)
    add(out, noise(0.3, 19, 0.002, 0.06, lo=5000), 0.0, 0.2)
    return fade(out, 0.0, 0.15)


@recipe
def wing_flap():
    """보스3 날갯짓 (낙하 도약): 묵직한 '훅 훅'."""
    out = blank(0.8)
    for i, t in enumerate((0.0, 0.32)):
        add(out, noise(0.4, 20 + i, 0.06, 0.09, lo=60, hi=500), t, 1.0)
        add(out, tone(70, 0.3, 0.05, 0.08), t, 0.3)
    return fade(out, 0.0, 0.15)


@recipe
def fire_burst():
    """보스3 공중 브레스 한 번 (1.1초): 파이어 브레스 앞부분을 잘라 끝을 줄임."""
    return fade(take(SRC['breath'], 1.0, sec=1.1), 0.0, 0.35)


@recipe
def stone_hit():
    """기둥 맞을 때: 둔탁한 타격 + 돌 부스러기."""
    out = blank(0.35)
    add(out, take(SRC['hit'], 0.72, sec=0.3), 0.0, 0.8)
    add(out, noise(0.25, 22, 0.001, 0.03, lo=900, hi=4500), 0.0, 0.5)
    return fade(out, 0.0, 0.08)


@recipe
def stone_break():
    """기둥이 부서질 때: 쿵 + 와르르 무너지는 돌."""
    out = blank(1.3)
    add(out, take(SRC['slam'], 0.9, sec=1.0), 0.0, 0.8)
    rnd = random.Random(23)
    for k in range(34):
        t = rnd.uniform(0.05, 1.0)
        add(out, noise(0.06, 200 + k, 0.002, 0.02, lo=400, hi=3200), t, rnd.uniform(0.2, 0.55) * (1.15 - t))
    add(out, noise(1.2, 24, 0.05, 0.4, hi=200), 0.0, 0.8)
    return fade(out, 0.0, 0.3)


# ---------- 포털 ----------
@recipe
def portal_open():
    """포털이 열릴 때: 올라가며 떨리는 신비한 소리."""
    sec = 1.1
    out = blank(sec)
    vib = lambda t: 1 + 0.01 * math.sin(2 * math.pi * 6 * t)
    add(out, tone(lambda t: (220 + 660 * min(1, t / 0.6)) * vib(t), sec, 0.25, 0.35), 0.0, 0.5)
    add(out, tone(lambda t: (330 + 990 * min(1, t / 0.6)) * vib(t), sec, 0.3, 0.3), 0.0, 0.25)
    add(out, noise(sec, 25, 0.3, 0.3, lo=3000), 0.0, 0.2)
    return fade(out, 0.0, 0.3)


@recipe
def portal_enter():
    """포털에 들어갈 때: 빨려 들어가는 휘익 (내려감)."""
    sec = 0.8
    out = blank(sec)
    add(out, tone(lambda t: 900 * math.exp(-t / 0.3) + 160, sec, 0.02, 0.3), 0.0, 0.6)
    add(out, noise(sec, 26, 0.05, 0.25, lo=400, hi_fn=lambda t: 5000 * math.exp(-t / 0.25) + 600), 0.0, 0.7)
    add(out, tone(1568, 0.4, 0.005, 0.12), 0.0, 0.15)
    return fade(out, 0.0, 0.2)


# ---------- 화면 · 메뉴 ----------
@recipe
def ui_move():
    """메뉴에서 고르는 칸이 바뀔 때: 버튼 소리를 짧고 높게."""
    return fade(take(SRC['click'], 1.6, sec=0.09), 0.0, 0.03)


@recipe
def upgrade():
    """능력치 강화 성공: 동전 '딸깍' + 맑은 '띵'."""
    out = blank(0.5)
    add(out, take(SRC['click'], 1.2, sec=0.08), 0.0, 0.5)
    add(out, tone(1047, 0.5, 0.003, 0.16), 0.02, 0.6)
    add(out, tone(1568, 0.4, 0.003, 0.12), 0.06, 0.4)
    return fade(out, 0.0, 0.1)


@recipe
def unlock():
    """스킬 해방: 짧은 팡파레 (세 음 + 화음)."""
    out = blank(1.3)
    for i, f in enumerate((523, 659, 784)):
        add(out, tone(f, 0.25, 0.005, 0.1, 'tri'), i * 0.1, 0.5)
    for f in (1047, 1319, 1568):
        add(out, tone(f, 1.0, 0.01, 0.45), 0.3, 0.3)
    add(out, noise(0.8, 27, 0.05, 0.3, lo=5000), 0.3, 0.15)
    return fade(out, 0.0, 0.35)


@recipe
def reward():
    """보스 재화 획득: 종처럼 울리는 세 음."""
    out = blank(1.1)
    for i, f in enumerate((659, 880, 1175)):
        add(out, tone(f, 1.0 - i * 0.12, 0.004, 0.3), i * 0.12, 0.45)
        add(out, tone(f * 2.76, 0.4, 0.004, 0.08), i * 0.12, 0.12)    # 종소리 배음
    return fade(out, 0.0, 0.3)


for name, fn in RECIPES.items():
    if not ONLY or name in ONLY:
        save(name, fn())
