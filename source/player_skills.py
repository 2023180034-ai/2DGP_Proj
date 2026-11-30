"""플레이어 스킬 3종: 막기, 스프레드 에로우, 브레스 (+ 처음부터 가진 연속 베기)

- 강화 창 '스킬' 탭에서 보스 재화 + 골드로 해방하고, X·C 두 칸 중 하나에 넣어서 씀

- 막기: 하얀 막이 생기며 1.5초 동안 무적 (막은 무적이 끝날 때 깨짐). 걸을 수 있고, 처음 1초는 공격·대쉬 불가
- 스프레드 에로우: 칼을 뒤로 뺐다가 앞으로 내지르며 부채꼴로 화살 7발 (보스2 스프레드 애로우처럼)
- 브레스: 숨을 들이쉬고 고개를 앞으로 내밀어 3초 동안 불을 뿜음. 걸으며 뿜고, 불은 늘 바라보는 쪽으로 나감

시간·쿨타임·피해 값은 여기서만 바꾸면 된다. 동작(상태)은 player.py, 보스 피해 판정은 ingame_mode.py.
피해는 모두 플레이어 공격력 x 배율 (강화하면 같이 오름).
"""
import math
import random
from pathlib import Path

import pico2d

SPRITE_DIRECTORY = Path(__file__).resolve().parent.parent / "sprites"

# ---------- 스킬 칸 · 해방 ----------
SLOT_KEYS = {pico2d.SDLK_x: "x", pico2d.SDLK_c: "c"}   # 스킬 칸 (강화 창 스킬 탭에서 넣음)
SLOT_LABELS = {"x": "X", "c": "C"}
DEFAULT_SLOTS = {"x": "combo_slash", "c": None}
SKILL_ORDER = ("combo_slash", "guard", "spread", "breath")
SKILL_NAMES = {"combo_slash": "연속 베기", "guard": "막기", "spread": "스프레드 에로우", "breath": "브레스"}
SKILL_ICONS = {"combo_slash": "slash", "guard": "guard", "spread": "spread", "breath": "breath"}   # sprites/ui/skill_<이름>_icon.png
SKILL_INFO = {
    "combo_slash": "앞으로 다섯 번 연속 베기",
    "guard": "하얀 막: 1.5초 무적 (걸으며)",
    "spread": "부채꼴로 화살 7발",
    "breath": "3초 동안 걸으며 보는 쪽으로 불 뿜기",
}
# 보스 재화: 보스를 잡을 때마다 1개
MATERIALS = ("shield", "arrow", "breath")
MATERIAL_NAMES = {"shield": "방패병의 방패", "arrow": "궁수의 화살", "breath": "드래곤의 숨결"}
BOSS_MATERIALS = {"boss1": "shield", "boss2": "arrow", "boss3": "breath"}
# 해방 비용: 스킬 -> (재화, 개수, 골드). 연속 베기는 처음부터 가짐
UNLOCK_COSTS = {
    "guard": ("shield", 1, 3000),       # 골드는 그 보스를 잡으면 받는 골드의 약 30% (보스1 10,000 / 보스2 50,000 / 보스3 100,000)
    "spread": ("arrow", 1, 15000),
    "breath": ("breath", 1, 30000),
}

# ---------- 막기 ----------
GUARD_COOLDOWN = 10.0
GUARD_ROOT_TIME = 1.0               # 막는 자세 시간 (걸을 수는 있음, 공격·대쉬·다른 스킬은 못 씀)
GUARD_INVULNERABLE_TIME = 1.5       # 무적 시간 (막이 보이는 시간)
GUARD_ENTER_FPS = 12                # player_guard.png: 0~2 자세 잡기 / 3~7 웅크려 버팀
GUARD_HOLD_FPS = 8
BARRIER_CELL = 96                   # guard_barrier.png: 96칸 10프레임
BARRIER_APPEAR_TIME = 0.2           # 0~2 생김
BARRIER_LOOP_FPS = 8                # 3~6 반짝임 반복
BARRIER_BREAK_TIME = 0.3            # 7~9 금이 가며 깨짐 (무적이 끝나기 직전)

# ---------- 스프레드 에로우 ----------
SPREAD_COOLDOWN = 10.0
SPREAD_FRAME_COUNT = 10             # player_spread.png: 0~3 뒤로 뺌 / 4 내지르며 발사 / 5~9 돌아옴
SPREAD_FPS = 15                     # 공격 속도가 오르면 같이 빨라짐 (X 연속 베기와 같음)
SPREAD_FIRE_FRAME = 4
SPREAD_ARROW_COUNT = 7
SPREAD_TOTAL_ANGLE = 50             # 도
SPREAD_DAMAGE_RATIO = 0.8           # 한 발 = 공격력 x 0.8 (다 맞으면 x 5.6)
SPREAD_ARROW_SCALE = 0.7            # 보스2 화살 그림을 이만큼 작게 (화면 배율에 곱함)
SPREAD_ARROW_SPEED = 1500           # 기획 px / 초 (화살 배율에 곱함)
SPREAD_ARROW_RANGE = 1000

# ---------- 브레스 ----------
BREATH_COOLDOWN = 15.0
BREATH_INHALE_TIME = 0.3            # player_breath.png 0~2: 뒤로 젖히며 들이쉼
BREATH_THRUST_TIME = 0.1            # 3: 고개를 앞으로 쭉
BREATH_FIRE_TIME = 3.0              # 4~7 반복: 불을 뿜음
BREATH_RECOVER_TIME = 0.2           # 8~9: 돌아옴
BREATH_LOOP_FPS = 10
BREATH_TOTAL_TIME = BREATH_INHALE_TIME + BREATH_THRUST_TIME + BREATH_FIRE_TIME + BREATH_RECOVER_TIME
BREATH_TICK = 0.25                  # 이 간격마다 한 번 피해 (3초 = 12번)
BREATH_TICK_COUNT = round(BREATH_FIRE_TIME / BREATH_TICK)
BREATH_DAMAGE_RATIO = 0.6           # 한 번 = 공격력 x 0.6 (다 맞으면 x 7.2)
BREATH_PILLAR_EVERY = 2             # 기둥은 피해 두 번마다 한 대 (0.5초에 1)
BREATH_SOUND = "fire_breath"
# 판정 원뿔 (입에서 바라보는 쪽으로): 길이 = FLAME_LENGTH x FLAME_SCALE (기획 px, 화면 배율 곱함)
FLAME_SCALE = 0.9
FLAME_LENGTH = 206                  # 드래곤 브레스 원뿔 길이 (이걸 작게 줄여 씀)
FLAME_HALF_TAN = 0.2354             # 원뿔 반각 (약 13도, 드래곤과 같음)
FLAME_TURN_SPEED = math.radians(540)   # 바라보는 쪽이 바뀌면 불길이 이 속도로 돌아감 (확 꺾이지 않게)
# 불길 그림: 입에서 불꽃 덩어리(breath_puff.png, 32칸 8프레임: 뜨거운 불 -> 붉은 불 -> 연기)를 계속 뿜어 냄.
# 덩어리는 각자 날아가며 느려지고, 커지고, 좌우로 일렁이고, 식어서 연기가 되어 흐려짐.
# 이미 뿜은 덩어리는 그대로 날아가므로 돌거나 걸으면 불길이 휘어지며 따라옴.
PUFF_CELL, PUFF_FRAMES = 32, 8
PUFF_RATE = 48                      # 초당 덩어리 수
PUFF_LIFE = (0.42, 0.58)            # 덩어리 수명 (초, 이 사이 무작위)
PUFF_SPEED = 650                    # 처음 속도 (기획 px/초). 느려지며 원뿔 길이쯤에서 사라짐
PUFF_DRAG = 2.5                     # 느려지는 정도 (1/초)
PUFF_SPREAD = math.radians(10)      # 뿜는 방향 흔들림 (± 이 각도)
PUFF_WOBBLE = 70                    # 좌우로 일렁이는 세기 (기획 px/초)
PUFF_RISE = 40                      # 식은 연기가 위로 떠오르는 속도 (기획 px/초, 끝으로 갈수록)
PUFF_INHERIT = 0.5                  # 플레이어가 걷는 속도를 이만큼 물려받음 (불길이 몸에 붙어 따라오게)
PUFF_SIZE = (0.45, 1.45)            # 그리는 크기 (처음 -> 끝, 도트 한 칸 = 플레이어 도트 크기)
PUFF_FADE_FROM = 0.55               # 수명의 이 비율부터 흐려짐
# 불을 뿜는 동안 입 위치 (64칸 그림, 왼쪽 위 기준): player_breath.png 4~7 프레임에서 잰 값. 뒷모습은 머리 위
MOUTH = {0: (32, 22), 1: (15, 16), 2: (48, 16), 3: (32, 9)}   # direction 값 -> (x, y)


class SkillEffects:
    """막과 불꽃 덩어리 그림 (한 번만 읽음)."""
    barrier = puff = None

    @classmethod
    def load(cls):
        if cls.barrier is None:
            cls.barrier = pico2d.load_image(str(SPRITE_DIRECTORY / "player_new" / "guard_barrier.png"))
            cls.puff = pico2d.load_image(str(SPRITE_DIRECTORY / "player_new" / "breath_puff.png"))


class BreathStream:
    """브레스 불길: 입에서 뿜어 낸 불꽃 덩어리들 (월드 좌표, 그림에 보이는 높이)."""

    def __init__(self):
        # 덩어리: [x, y, vx, vy, age, life, 회전, 회전 속도, 일렁임 위상, 크기 배율, 옆 방향 x, 옆 방향 y]
        self.puffs = []
        self.carry = 0.0
        self.rng = random.Random()

    def update(self, delta_time, emitting, origin, angle, scale, carrier_velocity):
        """scale: 화면 배율 / carrier_velocity: 플레이어가 움직인 속도 (화면 px/초)."""
        drag = math.exp(-PUFF_DRAG * delta_time)
        alive = []
        for puff in self.puffs:
            puff[4] += delta_time
            u = puff[4] / puff[5]
            if u >= 1:
                continue
            puff[2] *= drag
            puff[3] *= drag
            wobble = PUFF_WOBBLE * scale * math.sin(puff[8] + puff[4] * 13)
            puff[0] += (puff[2] + puff[10] * wobble) * delta_time
            puff[1] += (puff[3] + puff[11] * wobble + PUFF_RISE * scale * u * u) * delta_time
            puff[6] += puff[7] * delta_time
            alive.append(puff)
        self.puffs = alive
        if not emitting:
            self.carry = 0.0
            return
        rng = self.rng
        self.carry += PUFF_RATE * delta_time
        while self.carry >= 1:
            self.carry -= 1
            a = angle + rng.uniform(-PUFF_SPREAD, PUFF_SPREAD)
            speed = PUFF_SPEED * scale * rng.uniform(0.85, 1.15)
            vx = math.cos(a) * speed + carrier_velocity[0] * PUFF_INHERIT
            vy = math.sin(a) * speed + carrier_velocity[1] * PUFF_INHERIT
            head = rng.uniform(0, delta_time)      # 한 프레임에 여러 개 나와도 뭉치지 않게 조금씩 앞에서
            self.puffs.append([
                origin[0] + vx * head, origin[1] + vy * head, vx, vy, head,
                rng.uniform(*PUFF_LIFE), rng.uniform(0, math.tau), rng.uniform(-4, 4),
                rng.uniform(0, math.tau), rng.uniform(0.85, 1.15), -math.sin(a), math.cos(a),
            ])

    def draw(self, pixel, camera_x, camera_y):
        """pixel: 도트 한 칸 크기 (플레이어와 같게). 오래된 덩어리(연기)부터 그려서 뜨거운 불이 위로."""
        if not self.puffs:
            return
        SkillEffects.load()
        image = SkillEffects.puff
        start, end = PUFF_SIZE
        for x, y, _, _, age, life, rotation, _, _, size, _, _ in self.puffs:
            u = age / life
            frame = min(PUFF_FRAMES - 1, int(u * PUFF_FRAMES))
            draw_size = PUFF_CELL * pixel * (start + (end - start) * math.sqrt(u)) * size
            alpha = 1.0 if u < PUFF_FADE_FROM else max(0.0, 1 - (u - PUFF_FADE_FROM) / (1 - PUFF_FADE_FROM))
            image.opacify(alpha)
            image.clip_composite_draw(
                frame * PUFF_CELL, 0, PUFF_CELL, PUFF_CELL, rotation, "",
                x - camera_x, y - camera_y, draw_size, draw_size,
            )
        image.opacify(1.0)


def turn_toward(current, target, max_step):
    """각도 current를 target 쪽으로 max_step만큼 돌림 (짧은 쪽으로)."""
    diff = (target - current + math.pi) % math.tau - math.pi
    if abs(diff) <= max_step:
        return target
    return current + math.copysign(max_step, diff)


def barrier_frame(age):
    """막기를 쓰고 age초 지났을 때 막 프레임 (없으면 None)."""
    if age >= GUARD_INVULNERABLE_TIME:
        return None
    if age < BARRIER_APPEAR_TIME:
        return min(2, int(age / BARRIER_APPEAR_TIME * 3))
    left = GUARD_INVULNERABLE_TIME - age
    if left < BARRIER_BREAK_TIME:
        return 7 + min(2, int((1 - left / BARRIER_BREAK_TIME) * 3))
    return 3 + int((age - BARRIER_APPEAR_TIME) * BARRIER_LOOP_FPS) % 4


def guard_frame(elapsed):
    enter = 3 / GUARD_ENTER_FPS
    if elapsed < enter:
        return int(elapsed * GUARD_ENTER_FPS)
    return 3 + int((elapsed - enter) * GUARD_HOLD_FPS) % 5


def breath_fire_time(elapsed):
    """불을 뿜기 시작하고 지난 시간 (아직이면 음수, 끝났으면 BREATH_FIRE_TIME 이상)."""
    return elapsed - BREATH_INHALE_TIME - BREATH_THRUST_TIME


def breath_frames(elapsed):
    """(플레이어 프레임, 불길 프레임 또는 None)."""
    if elapsed < BREATH_INHALE_TIME:
        return min(2, int(elapsed / BREATH_INHALE_TIME * 3)), None
    t = breath_fire_time(elapsed)
    if t < 0:
        return 3, None
    if t < BREATH_FIRE_TIME:
        step = int(t * BREATH_LOOP_FPS)
        flame = step if step < 3 else 3 + (step - 3) % 6        # 드래곤과 같이: 0~2 뿜어 나감, 3~8 반복
        return 4 + step % 4, flame
    t -= BREATH_FIRE_TIME
    u = min(0.999, t / BREATH_RECOVER_TIME)
    return 8 + int(u * 2), 9 + int(u * 3)                        # 불길도 사그라듦


def draw_barrier(frame, x, y, pixel, camera_x, camera_y):
    """(x, y) = 플레이어 그림 가운데, pixel = 도트 한 칸 크기."""
    SkillEffects.load()
    size = BARRIER_CELL * pixel
    SkillEffects.barrier.clip_draw(
        frame * BARRIER_CELL, 0, BARRIER_CELL, BARRIER_CELL, x - camera_x, y - camera_y, size, size,
    )


def _axis_points(origin, angle, length):
    ux, uy = math.cos(angle), math.sin(angle)
    for k in range(1, 11):
        along = length * k / 10
        yield origin[0] + ux * along, origin[1] + uy * along, along * FLAME_HALF_TAN


def cone_hits_circle(origin, angle, length, cx, cy, radius):
    """원뿔(꼭짓점 origin, 방향 angle, 길이 length)에 원이 닿는지: 축을 따라 열 군데에서 잼."""
    return any(math.hypot(cx - px, cy - py) <= half + radius for px, py, half in _axis_points(origin, angle, length))


def cone_hits_box(origin, angle, length, box):
    left, bottom, right, top = box
    if left == right:
        return False
    for px, py, half in _axis_points(origin, angle, length):
        nx, ny = min(max(px, left), right), min(max(py, bottom), top)
        if math.hypot(nx - px, ny - py) <= half:
            return True
    return False
