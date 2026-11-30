"""발소리 만들기: 받은 녹음 두 개에서 발걸음을 하나씩 잘라 걷기·달리기 소리로

- 풀 위 (보스1 맵 등): Pixabay kokoreli777 "walking on a gravel" 에서 또렷한 발걸음 4개
    -> 높은 소리를 조금 깎아(위쪽 거름) 자갈보다 부드러운 풀 밟는 소리, step_grass_1~4.wav
- 돌바닥 (보스2·3 성 안): Pixabay dragon-studio "footsteps on wood" 에서 발걸음 4개
    -> 낮은 나무 울림을 깎고(아래쪽 거름) 꼬리를 짧게 끊어 딱딱한 돌 위 구두 소리, step_stone_1~4.wav
- 달리기: 같은 발걸음을 1.25배 빠르게 읽어 음높이를 올리고 더 짧게, step_grass_run_1~4.wav / step_stone_run_1~4.wav
실행: python make_footsteps.py <원본 폴더(gravel.mp3, wood.mp3)> <sounds 폴더>
원본 파일은 저장소에 넣지 않음 (편집한 발걸음만 넣음, Pixabay 라이선스: 원본 그대로 따로 배포 금지)
"""
import array, ctypes, math, sys, wave
import pico2d, pico2d.pico2d as core

SRC, OUT = sys.argv[1], sys.argv[2]
pico2d.open_canvas(100, 100)
f, fm, ch = ctypes.c_int(), ctypes.c_uint16(), ctypes.c_int()
core.Mix_QuerySpec(ctypes.byref(f), ctypes.byref(fm), ctypes.byref(ch))
R = f.value
_keep = []


def read(name):
    w = pico2d.load_wav(f'{SRC}/{name}')
    _keep.append(w)
    c = w.wav.contents
    a = array.array('h'); a.frombytes(ctypes.string_at(c.abuf, c.alen))
    return [(a[i] + a[i + 1]) / 65536 for i in range(0, len(a) - 1, 2)]


def env(x, win):
    return [math.sqrt(sum(v * v for v in x[i:i + win]) / win) for i in range(0, len(x) - win, win)]


def pick_steps(x, count, length, min_gap):
    """소리가 갑자기 커지는 곳(발이 닿는 순간)을 찾아, 그 뒤 length초가 가장 또렷한 count개."""
    win = int(0.01 * R)
    e = env(x, win)
    mx = max(e)
    cands = []
    for i in range(10, len(e) - int(length / 0.01)):
        before = sum(e[i - 10:i]) / 10 + 1e-6
        if e[i] > 0.2 * mx and e[i] > 2.2 * before:
            score = max(e[i:i + 8]) / before          # 앞이 조용하고 확 커질수록 좋은 발걸음
            cands.append((score, i))
    chosen = []
    for score, i in sorted(cands, reverse=True):
        if all(abs(i - j) * 0.01 > min_gap for _, j in chosen):
            chosen.append((score, i))
        if len(chosen) == count:
            break
    return sorted(int(max(0, i - 1) * win) for _, i in chosen)   # 발이 닿기 10ms 전부터


def lowpass(x, hz):
    a = 1 - math.exp(-2 * math.pi * hz / R)
    out, y = [], 0.0
    for v in x:
        y += (v - y) * a
        out.append(y)
    return out


def highpass(x, hz):
    lp = lowpass(x, hz)
    return [v - l for v, l in zip(x, lp)]


def speed(x, k):
    out = []
    p = 0.0
    while p + 1 < len(x):
        i = int(p); t = p - i
        out.append(x[i] * (1 - t) + x[i + 1] * t)
        p += k
    return out


def shape(x, fade_in, hold, fade_out):
    """앞 fade_in 동안 커지고, hold 뒤 fade_out 동안 줄어 끝남."""
    n_in, n_hold, n_out = int(fade_in * R), int(hold * R), int(fade_out * R)
    x = x[:n_in + n_hold + n_out]
    out = []
    for k, v in enumerate(x):
        if k < n_in:
            g = k / n_in
        elif k < n_in + n_hold:
            g = 1.0
        else:
            g = max(0.0, 1 - (k - n_in - n_hold) / n_out) ** 2
        out.append(v * g)
    return out


def save(name, x, peak_db=-1.0):
    peak = max(abs(v) for v in x) or 1
    g = 10 ** (peak_db / 20) / peak
    data = array.array('h')
    for v in x:
        s = max(-32767, min(32767, int(v * g * 32767)))
        data.append(s); data.append(s)
    with wave.open(f'{OUT}/{name}.wav', 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(R)
        w.writeframes(data.tobytes())
    print(f'{name}.wav {len(x) / R:.2f}s')


RUN_SPEED = 1.25
gravel = read('gravel.mp3')
wood = read('wood.mp3')

for k, start in enumerate(pick_steps(gravel, 4, 0.32, 0.4), 1):
    step = lowpass(gravel[start:start + int(0.36 * R)], 3200)          # 풀: 바스락거리는 높은 소리를 줄임
    save(f'step_grass_{k}', shape(step, 0.004, 0.10, 0.18))
    save(f'step_grass_run_{k}', shape(speed(step, RUN_SPEED), 0.003, 0.07, 0.12))

for k, start in enumerate(pick_steps(wood, 4, 0.3, 0.35), 1):
    step = highpass(wood[start:start + int(0.32 * R)], 220)            # 돌: 나무의 낮은 울림을 깎음
    save(f'step_stone_{k}', shape(step, 0.002, 0.05, 0.12))            # 꼬리를 짧게 끊어 딱딱하게
    save(f'step_stone_run_{k}', shape(speed(step, RUN_SPEED), 0.002, 0.035, 0.09))
pico2d.close_canvas()
