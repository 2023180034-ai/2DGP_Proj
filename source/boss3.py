"""보스 3 (드래곤)

지금 구현된 것: 대기·걷기(플레이어 쪽으로 다가감, 바라봄), 체력과 피격, 몸 충돌,
               스킬 1. 파이어 볼, 스킬 2. 파이어 브레스 (기술을 쓰는 동안은 멈춤),
               스킬 3. 낙하 (날아올라 플레이어를 노리다 떨어짐),
               스킬 4. 공중 브레스 (화면 밖에서 격자 모양으로 두 번 불을 뿜음),
               스킬 5. 앞발 공격 (앞쪽 부채꼴 내려치기),
               2페이즈 (체력 절반 이하: 몸의 금에 용암이 차오른 그림으로 바뀌고 더 빠르고 자주 공격)

스프라이트 규칙 (sprites/boss3/, 1페이즈와 2페이즈 시트의 규칙이 같음):
- 한 칸 256x200, 8프레임, 발 기준점 = 칸 아래에서 46px 위, 가로 가운데
- 방향 줄 (pico2d 아래 기준): down 0, left 1, right 2, up 3 = direction.py 값과 같음
- 화면에는 3배 x 캐릭터 배율로 그림 (보스 1, 2와 같음)

좌표: self.x, self.y = 드래곤 **발** 위치 (월드 좌표).
"""
import json
import math
import random
from pathlib import Path

import pico2d

import sound

import direction as dirs

FRAME_WIDTH, FRAME_HEIGHT = 256, 200
FOOT_FROM_BOTTOM = 46
IDLE_FRAME_COUNT = 8
IDLE_ANIMATION_FPS = 7
WALK_FRAME_COUNT = 8
WALK_ANIMATION_FPS = 9
# 걷기 속도 (기준 화면 px/초, x 화면 높이/600 x 캐릭터 배율). 개발 문서: 보스1 '3', 보스3 '4'
# -> 보스1 실제 속도 80 x 4/3. 플레이어 걷기(300)의 약 1/3
BOSS3_MOVE_SPEED = 107
# 플레이어 발이 몸에서 이만큼(도트 원본 px)보다 가까우면 멈춘다. 플레이어 공격이 닿는 거리 안쪽.
STOP_GAP = 20
SPRITE_SCALE = 3
BASE_SCREEN_HEIGHT = 600
BOSS3_MAX_HP = 100_000
# 몸 충돌 상자 (발 기준 left, bottom, right, top, 도트 원본 px). 네 발이 딛는 범위.
# 방향을 돌 때 옆에 있던 플레이어가 튕기지 않게 네 방향 모두 같은 상자를 쓴다.
BODY_BOX = (-60, -8, 60, 30)
# 맞는 범위 (발 기준, 도트 원본 px). 보는 방향에 따라 머리와 꼬리까지 포함한다.
HURT_BOXES = {
    dirs.DOWN: BODY_BOX,
    dirs.LEFT: (-97, -8, 97, 30),
    dirs.RIGHT: (-97, -8, 97, 30),
    dirs.UP: (-60, -28, 60, 30),
}
# 대각선 근처에서 방향이 깜빡이지 않게, 다른 축이 이만큼 더 커야 방향을 바꾼다.
TURN_MARGIN = 1.2

SPRITE_DIRECTORY = Path(__file__).resolve().parent.parent / "sprites" / "boss3"

# ---------------- 스킬 1. 파이어 볼 (스프라이트 README 기준, 비어 있는 값은 임시) ----------------
# 멈춰서 입에 불을 모음(0~4) -> 5프레임에 플레이어 발밑을 노려 발사 (착탄 자리에 붉은 예고 원)
# -> 날아가서 터짐(폭발 1~2프레임에 피해) -> 그 자리에 구덩이(crater)와 불 장판(초당 30)
FIREBALL_CAST_FRAME_COUNT = 10
FIREBALL_CAST_FPS = 10
FIREBALL_FIRE_FRAME = 5
FIREBALL_FIRST_DELAY = 3.0       # 보스3 맵에 들어오고 첫 사용까지 (임시)
FIREBALL_COOLDOWN = 12.0         # 기획서
FIREBALL_FLIGHT_TIME = 1.0       # 날아가는 시간 = 예고 시간 (기획서 1초, 거리와 상관없이 같게)
FIREBALL_RADIUS_X = 280          # 폭발·불 장판·구덩이 가로 반지름 (기획 px)
FIREBALL_RADIUS_Y = 174          # 세로 반지름 (탑뷰 원근으로 0.62배 눌림)
FIREBALL_DAMAGE = 120            # 폭발 피해 (기획서)
FIRE_FLOOR_DURATION = 4.0        # 불 장판 지속 (기획서)
FIRE_FLOOR_TICK = 0.5
FIRE_FLOOR_TICK_DAMAGE = 15      # 0.5초마다 15 = 초당 30 (README 값)
FIREBALL_TIME_EPSILON = 1e-9
FIREBALL_SOUND = "fireball_impact"
FIREBALL_SOUND_PEAK = 0.37       # 소리 파일에서 '쾅'이 가장 큰 때 (초) -> 이만큼 먼저 틀어 폭발에 맞춤
MAX_CRATERS = 12                 # 남는 구덩이 개수 (넘으면 오래된 것부터 지움)
EFFECT_SCALE = 3                 # 이펙트 도트 원본 -> 기획 px

EXPLOSION_CELL = 112
EXPLOSION_FRAME_COUNT = 10
EXPLOSION_FPS = 14
EXPLOSION_DAMAGE_FRAMES = (1, 2)
EXPLOSION_ART_WIDTH = 100        # 폭발 그림의 가장 넓은 폭 (도트 원본 px)
FLOOR_CELL_W, FLOOR_CELL_H = 112, 72
FLOOR_FRAME_COUNT = 8
FLOOR_FPS = 10
FLOOR_OVAL_W, FLOOR_OVAL_H = 104, 46   # 칸 안 바닥 타원 크기
FLOOR_OVAL_CENTER_FROM_TOP = 39
FIREBALL_CELL = 40
FIREBALL_FRAME_COUNT = 8
FIREBALL_FPS = 14
CRATER_HOLE_RATIO_W = 0.59       # crater.png 폭에서 구덩이가 차지하는 비율
RAIN_ZONE_CELL = 144             # 예고 원: 보스2 boss2_rain_zone.png (위 줄)
RAIN_ZONE_RADIUS = 66.5

# ---------------- 스킬 2. 파이어 브레스 (보스 3 스킬 기획서) ----------------
# 멈춰서 숨을 들이쉼(예고 1초, 머리 앞 원뿔 예고) -> 원뿔로 불을 5초 뿜음(0.5초마다 30 = 초당 60)
# -> 입을 다묾 0.5초 (빈틈). 예고·공격 동안 원뿔이 플레이어 쪽으로 천천히 따라 돈다.
# 판정은 플레이어 몸 가운데(그림 중심)가 원뿔 안에 있는지로 본다 (불길이 머리 높이에서 나가므로).
BREATH_WARNING_TIME = 1.0        # dragon_breath 0~2 프레임, breath_warning 8프레임 한 번
BREATH_FIRE_TIME = 5.0           # 3~8 프레임 반복
BREATH_SOUND = "fire_breath"     # 불을 뿜기 시작할 때부터 5.5초 (뿜기 5초 + 입 다물기 0.5초)
BREATH_END_TIME = 0.5            # 9~11 프레임
BREATH_LOOP_FPS = 12
BREATH_COOLDOWN = 15.0           # 기획서
BREATH_FIRST_DELAY = 6.0         # 보스3 맵에 들어오고 첫 사용까지 (임시)
BREATH_TICK = 0.5
BREATH_TICK_DAMAGE = 30          # 0.5초마다 30 = 초당 60 (기획서)
BREATH_CELL_W, BREATH_CELL_H = 208, 104   # 불길·예고 한 칸. 왼쪽 가운데가 입
BREATH_WARNING_FRAME_COUNT = 8
# 원뿔 판정 (도트 원본 px, 드래곤과 같은 배율): breath_warning.png 그림에서 잰 값
BREATH_LENGTH = 206              # 입에서 원뿔 끝까지
BREATH_HALF_TAN = 0.2354         # 반각 약 13도
BREATH_TURN_SPEED = math.radians(30)  # 원뿔이 플레이어를 따라 도는 속도 (초당, 임시)
# 원뿔은 시작할 때 보는 방향 기준 앞쪽 180도(좌우 90도) 안에서만 돈다. 뒤로 돌아가면 피할 수 있음
BREATH_FRONT_HALF = math.pi / 2
# 브레스를 쓸 차례인데 플레이어가 턱 밑(입보다 뒤)에 붙어 있으면, 플레이어를 바라본 채 뒷걸음질쳐
# 플레이어가 입 앞으로 이만큼(도트 원본 px) 나올 때까지 물러난 뒤 쓴다.
BREATH_ROOM = 20
BREATH_RETREAT_MAX_TIME = 3.0    # 이만큼 물러나도(또는 벽에 막혀) 안 되면 포기
BREATH_RETRY_DELAY = 3.0         # 포기하면 이만큼 뒤에 다시 시도
_FACING_ANGLE = {
    dirs.RIGHT: 0.0, dirs.UP: math.pi / 2, dirs.LEFT: math.pi, dirs.DOWN: -math.pi / 2,
}
BREATH_USE_RANGE = 0.9           # 플레이어가 원뿔 길이의 이 비율 안에 있을 때만 사용
# ---------------- 스킬 3. 낙하 (보스 3 스킬 기획서) ----------------
# 도약 1.4초 (주변 예고 1초 뒤 2프레임에 땅을 박차며 주변 40) -> 공중 1초 (날갯짓, 플레이어를 봄)
# -> 예고 2.5초 (플레이어 발밑을 따라다니는 원, 보스2 레인 샤워 원) -> 고정 0.5초
# -> 낙하 0.3초 (원 안 150, 착지 충격 + 구덩이) -> 날개 접기 0.4초 (빈틈, 임시)
# 공중에 있는 동안(높이 > 0)은 맞지 않고 몸 충돌도 없다. 원은 그림보다 아래로 눌린 타원(0.62배).
DIVE_KICK_TIME = 1.0             # dragon_jump 0~1 (웅크림·날개 펼침) = 도약 범위 예고 (예전 0.4초, 피하기 힘들어 늘림)
DIVE_TAKEOFF_TIME = 1.4          # 예고 1초 + 박차고 상승 0.4초 (기획서 0.8초에서 예고만 늘림), 2프레임에 박참 -> 3~7 상승
DIVE_AIR_TIME = 1.0              # 기획서 공중 1초
DIVE_WARNING_TIME = 2.5          # 기획서 예고 2.5초 (원이 플레이어를 따라다님)
DIVE_LOCK_TIME = 0.5             # 기획서 고정 0.5초
DIVE_FALL_TIME = 0.3             # 기획서 낙하 0.3초 (dragon_dive 0~3), 끝나는 순간 4프레임 착지
DIVE_RECOVER_TIME = 0.4          # dragon_dive 4~7 (임시)
DIVE_COOLDOWN = 18.0             # 기획서
DIVE_FIRST_DELAY = 10.0          # 보스3 맵에 들어오고 첫 사용까지 (임시)
DIVE_TAKEOFF_DAMAGE = 40         # 기획서
DIVE_LANDING_DAMAGE = 150        # 기획서
DIVE_HIT_WINDOW = 0.1            # 박참·착지 판정이 살아 있는 시간 (구르기 중이면 이 안에서 한 번 더 기회)
# 범위 (도트 원본 px, 드래곤과 같은 배율). 세로는 탑뷰라 0.62배로 눌린 타원 (파이어 볼과 같음)
DIVE_TAKEOFF_RADIUS = 120        # 몸 주변 (예전 90에서 늘림)
DIVE_LANDING_RADIUS = 70         # 몸보다 조금 큼. 고정 뒤 0.8초 안에 걸어서 빠져나갈 수 있는 크기 (임시)
DIVE_SQUASH = 0.62
DIVE_HOVER_HEIGHT = 300          # 공중 높이 (기준 화면 px, README 예시)
DIVE_AIR_SPEED = 450             # 공중에서 원 쪽으로 따라가는 속도 (기준 화면 px/초, 플레이어 걷기 300보다 빠름, 임시)
JUMP_FRAME_COUNT = 8
HOVER_FRAME_COUNT = 6
HOVER_FPS = 10
DIVE_FRAME_COUNT = 8
BURST_CELL_W, BURST_CELL_H = 192, 120
BURST_FRAME_COUNT = 12
BURST_FPS = 15
BURST_ART_WIDTH = 180            # 땅 갈라짐 그림의 폭 (도트 원본 px)
BURST_CENTER_FROM_TOP = 74       # 갈라짐 가운데 (칸 위에서)
SHADOW_W, SHADOW_H = 160, 44
SHADOW_BODY_WIDTH = 130          # 땅에 있을 때 그림자 폭 (도트 원본 px)

# ---------------- 스킬 4. 공중 브레스 (보스 3 스킬 기획서) ----------------
# 이륙 1초 (스킬 3 도약 동작으로 날아올라 화면 위로 사라짐, 사라진 동안 맞지 않음)
# -> 1차 예고 1.5초 (가로·세로 띠 격자, 띠 사이 네모 칸은 안전) -> 1차 브레스 1초 (띠 위면 80)
# -> 2차 예고 1.5초 (네모 칸, 이번엔 띠 위가 안전) -> 2차 브레스 1초 (칸 안이면 80)
# -> 착지 1초 (플레이어 근처 무작위 자리로 내려옴, 스킬 3 낙하 동작)
# 격자는 바닥 전체, 띠 굵기 120 / 칸 240 (기준 화면 px = 도트 원본 40 / 80의 3배). 판정은 플레이어 발 기준.
SKY_TAKEOFF_TIME = 1.0
SKY_WARNING_TIME = 1.5
SKY_BREATH_TIME = 1.0
SKY_LAND_FALL_TIME = 0.5         # dragon_dive 0~3, 끝나는 순간 4프레임 착지
SKY_LAND_RECOVER_TIME = 0.5      # dragon_dive 4~7 (착지 1초 = 0.5 + 0.5)
SKY_COOLDOWN = 25.0              # 기획서
SKY_FIRST_DELAY = 15.0           # 보스3 맵에 들어오고 첫 사용까지 (임시)
SKY_DAMAGE = 80                  # 1차 80 / 2차 80 (기획서), 각각 한 번
SKY_BAND = 40                    # 띠 굵기 (도트 원본 px, 드래곤과 같은 배율 -> 기준 화면 120)
SKY_CELL = 80                    # 네모 칸 (-> 기준 화면 240)
SKY_PERIOD = SKY_BAND + SKY_CELL
SKY_FLAME_FRAME_COUNT = 12
SKY_FLAME_EDGE_TIME = 0.15       # 불길 0~2 붙음 / 9~11 꺼짐에 쓰는 시간
SKY_FLAME_LOOP_FPS = 12
SKY_EXIT_HEIGHT = 1100           # 이 높이(기준 화면 px)까지 올라가면 화면 밖 (그리지 않음)
SKY_LAND_MIN, SKY_LAND_MAX = 350, 550   # 착지 자리: 플레이어 발에서 이 거리 (기준 화면 px, 임시)

# ---------------- 스킬 5. 앞발 공격 (보스 3 스킬 기획서) ----------------
# 예고 0.6초 (앞발을 치켜듦, 앞쪽 120도 부채꼴 예고) -> 공격 0.2초 (정점에서 멈칫 -> 내려침, 90)
# -> 종료 0.8초 (앞발을 내리고 원래 자세, 빈틈). 방향은 시작할 때 플레이어 쪽으로 정하고 고정.
# 부채꼴: 꼭짓점 = 앞발, 반지름 300 (기준 화면 px = 도트 원본 100의 3배), 120도, 탑뷰라 세로 0.62배
SLAM_WARNING_TIME = 0.6          # dragon_slam 0~3, paw_warning 8프레임
SLAM_PAUSE_TIME = 0.1            # 4 정점에서 멈칫
SLAM_HIT_TIME = 0.1              # 5 내려침 (피해 판정 + paw_impact)
SLAM_RECOVER_TIME = 0.8          # 6~8
SLAM_COOLDOWN = 6.0              # 기획서
SLAM_FIRST_DELAY = 5.0           # 보스3 맵에 들어오고 첫 사용까지 (임시)
SLAM_DAMAGE = 90                 # 기획서
SLAM_RADIUS = 100                # 도트 원본 px (드래곤과 같은 배율)
SLAM_HALF_ANGLE = math.radians(60)
SLAM_SQUASH = 0.62
SLAM_CELL = 208                  # paw_warning / paw_impact 한 칸, 가운데(104, 104)가 꼭짓점
SLAM_WARNING_FRAME_COUNT = 8
SLAM_IMPACT_FRAME_COUNT = 10
SLAM_IMPACT_FPS = 15
# 앞발 위치 (발 기준, 도트 원본 px): dragon_slam 5프레임에서 앞발이 땅에 닿는 자리
PAW_POINTS = {
    dirs.RIGHT: (57, 0), dirs.LEFT: (-57, 0), dirs.DOWN: (0, -8), dirs.UP: (0, 30),
}

BOSS3_SKILL_GAP = 4.0            # 기술이 끝나고 다음 기술까지 최소 간격 (보스2와 같음)

# ---------------- 2페이즈 (체력 절반 이하) ----------------
# 체력이 절반 이하가 되면, 쓰던 기술이 끝나는 대로 그 자리에서 변신:
#   0초      땅이 갈라지는 충격(takeoff_burst) + 몸이 떨림
#   0~0.9초  1페이즈 그림이 용암을 머금은 2페이즈 그림(phase2/*_p2.png)으로 서서히 바뀜
#   0.9초    용암이 터지는 충격(landing_burst) + 폭발음
#   ~2초     포효하며 서 있음 -> 2페이즈 시작
# 변신하는 2초 동안은 맞지 않는다.
# 2페이즈: 공격 속도는 1페이즈와 같음 (PHASE2_ATTACK_SPEED를 올리면 기술 동작이 빨라지고 쿨타임·간격이 그만큼 짧아짐),
#          피해 1.4배 (ingame_mode가 damage_rate를 곱함),
#          앞발 공격 3연타 '딱 딱 . 따닥' (두 번은 정박, 한 박 쉬고 마지막은 반 박 늦은 엇박),
#          파이어 볼 정박 2연발 + 불 장판 1.5배 오래
PHASE2_HP_RATIO = 0.5
PHASE_SHIFT_TIME = 2.0
PHASE_SHIFT_FADE = 0.9           # 그림이 바뀌는 시간 (끝에 용암 폭발)
PHASE_SHIFT_SHAKE = 2            # 변신 중 몸이 떨리는 폭 (도트 원본 px)
PHASE2_ATTACK_SPEED = 1.0          # 1.2로 했다가 되돌림 (1페이즈와 같은 속도)
PHASE2_DAMAGE_RATE = 1.4
SLAM_BEAT = 0.5                  # 2페이즈 앞발 3연타 한 박 (초)
SLAM_BEATS_P2 = (0, 1, 2.5)      # 첫 내려침 기준 박자: 딱(0) 딱(1) . 따닥(2.5 = 한 박 쉬고 엇박)
FIREBALL_BEAT = 0.5              # 2페이즈 파이어 볼 두 발 사이 (정박)
FIREBALL_SHOTS_P2 = 2
FIRE_FLOOR_RATE_P2 = 1.5         # 2페이즈 불 장판 지속 배율 (4초 -> 6초)
PHASE_SHIFT_SOUND = "fireball_impact"
SPRITE_NAMES = ("idle", "walk", "fireball", "breath", "jump", "hover", "dive", "slam")
# 쓰러짐 (phase1/dragon_death.png, phase2/dragon_death_p2.png 10프레임): 0 대기 / 1~2 고개를 들어 울부짖음
# / 3~6 다리가 꺾이며 주저앉음 / 7 배가 바닥에 닿음(쿵 + 착지 충격) / 8~9 몸의 붉은 빛이 꺼져 감 -> 흐려지며 사라짐
DEATH_FRAME_COUNT = 10
DEATH_FPS = 8
DEATH_IMPACT_FRAME = 7
DEATH_HOLD_TIME = 0.5
DEATH_FADE_TIME = 0.8
DEATH_TOTAL_TIME = DEATH_FRAME_COUNT / DEATH_FPS + DEATH_HOLD_TIME + DEATH_FADE_TIME
DEATH_SOUND = "heavy_land"

with open(SPRITE_DIRECTORY / "mouth_positions.json", encoding="utf-8") as _file:
    MOUTH_POSITIONS = json.load(_file)   # 칸 안 입 위치 (그림 위 기준)
_MOUTH_KEY = {dirs.DOWN: "down", dirs.LEFT: "left", dirs.RIGHT: "right", dirs.UP: "up"}


class Fireball:
    """날아가는 불덩이 -> 폭발 -> 불 장판. 착탄 지점 (tx, ty) 바닥 좌표."""

    images = {}

    def __init__(self, start_x, start_y, target_x, target_y, map_scale, floor_duration=FIRE_FLOOR_DURATION):
        if not Fireball.images:
            effect = SPRITE_DIRECTORY / "effect"
            Fireball.images = {
                "ball": pico2d.load_image(str(effect / "fireball.png")),
                "explosion": pico2d.load_image(str(effect / "fireball_explosion.png")),
                "floor": pico2d.load_image(str(effect / "fire_floor.png")),
                "warning": pico2d.load_image(str(SPRITE_DIRECTORY.parent / "boss2" / "boss2_rain_zone.png")),
            }
        self.start_x, self.start_y = start_x, start_y
        self.x, self.y = target_x, target_y
        self.map_scale = map_scale
        self.floor_duration = floor_duration
        self.elapsed = 0.0
        self.exploded_at = None
        self.explosion_hit_done = False
        self.next_tick = None
        self.ticks_due = 0
        self.crater_made = False
        self.sound_played = False

    @property
    def radius_x(self):
        return FIREBALL_RADIUS_X * self.map_scale

    @property
    def radius_y(self):
        return FIREBALL_RADIUS_Y * self.map_scale

    def contains(self, x, y):
        return ((x - self.x) / self.radius_x) ** 2 + ((y - self.y) / self.radius_y) ** 2 <= 1

    @property
    def flying(self):
        return self.elapsed < FIREBALL_FLIGHT_TIME

    @property
    def explosion_frame(self):
        if self.exploded_at is None:
            return None
        return int((self.elapsed - self.exploded_at) * EXPLOSION_FPS)

    @property
    def explosion_damage_active(self):
        frame = self.explosion_frame
        return (
            frame is not None
            and not self.explosion_hit_done
            and EXPLOSION_DAMAGE_FRAMES[0] <= frame <= EXPLOSION_DAMAGE_FRAMES[-1]
        )

    @property
    def floor_on(self):
        return (
            self.exploded_at is not None
            and self.elapsed - self.exploded_at
            < self.floor_duration - FIREBALL_TIME_EPSILON
        )

    @property
    def done(self):
        return self.exploded_at is not None and not self.floor_on and self.explosion_frame >= EXPLOSION_FRAME_COUNT

    def consume_floor_ticks(self):
        ticks, self.ticks_due = self.ticks_due, 0
        return ticks

    def update(self, delta_time):
        self.elapsed += delta_time
        if self.exploded_at is None and not self.flying:
            self.exploded_at = FIREBALL_FLIGHT_TIME
            self.next_tick = self.exploded_at + FIRE_FLOOR_TICK
        if self.next_tick is not None:
            end = self.exploded_at + self.floor_duration
            while (
                self.next_tick <= self.elapsed + FIREBALL_TIME_EPSILON
                and self.next_tick <= end + FIREBALL_TIME_EPSILON
            ):
                self.ticks_due += 1
                self.next_tick += FIRE_FLOOR_TICK

    def draw_ground(self, camera_x, camera_y):
        sx, sy = self.x - camera_x, self.y - camera_y
        if self.flying:
            # 착탄 예고: 붉은 원이 점점 진해짐 (타원으로 눌러 그림)
            frame = min(7, int(self.elapsed / FIREBALL_FLIGHT_TIME * 8))
            scale_x = self.radius_x / RAIN_ZONE_RADIUS
            scale_y = self.radius_y / RAIN_ZONE_RADIUS
            Fireball.images["warning"].clip_draw(
                frame * RAIN_ZONE_CELL, RAIN_ZONE_CELL, RAIN_ZONE_CELL, RAIN_ZONE_CELL,
                sx, sy, RAIN_ZONE_CELL * scale_x, RAIN_ZONE_CELL * scale_y,
            )
        elif self.floor_on:
            frame = int((self.elapsed - self.exploded_at) * FLOOR_FPS) % FLOOR_FRAME_COUNT
            scale_x = 2 * self.radius_x / FLOOR_OVAL_W
            scale_y = 2 * self.radius_y / FLOOR_OVAL_H
            center_shift = (FLOOR_OVAL_CENTER_FROM_TOP - FLOOR_CELL_H / 2) * scale_y
            Fireball.images["floor"].clip_draw(
                frame * FLOOR_CELL_W, 0, FLOOR_CELL_W, FLOOR_CELL_H,
                sx, sy + center_shift, FLOOR_CELL_W * scale_x, FLOOR_CELL_H * scale_y,
            )

    def draw_air(self, camera_x, camera_y):
        if self.flying:
            t = self.elapsed / FIREBALL_FLIGHT_TIME
            x = self.start_x + (self.x - self.start_x) * t
            y = self.start_y + (self.y - self.start_y) * t
            angle = math.atan2(self.y - self.start_y, self.x - self.start_x)
            frame = int(self.elapsed * FIREBALL_FPS) % FIREBALL_FRAME_COUNT
            size = FIREBALL_CELL * EFFECT_SCALE * self.map_scale
            Fireball.images["ball"].clip_composite_draw(
                frame * FIREBALL_CELL, 0, FIREBALL_CELL, FIREBALL_CELL,
                angle, "", x - camera_x, y - camera_y, size, size,
            )
        else:
            frame = self.explosion_frame
            if frame is not None and frame < EXPLOSION_FRAME_COUNT:
                size = EXPLOSION_CELL * 2 * self.radius_x / EXPLOSION_ART_WIDTH
                Fireball.images["explosion"].clip_draw(
                    frame * EXPLOSION_CELL, 0, EXPLOSION_CELL, EXPLOSION_CELL,
                    self.x - camera_x, self.y - camera_y, size, size * 0.8,
                )



class Boss3:
    def __init__(
        self,
        foot_x,
        foot_y,
        direction=dirs.DOWN,
        world_scale=1.0,
        max_hp=BOSS3_MAX_HP,
        floor_bounds=None,
        map_scale=1.0,
    ):
        """floor_bounds: 몸(BODY_BOX)이 나가지 못하는 바닥 범위 (성벽). 돌무더기와는 충돌하지 않음."""
        self.idle_sprite = pico2d.load_image(
            str(SPRITE_DIRECTORY / "phase1" / "dragon_idle.png")
        )
        self.x = foot_x
        self.y = foot_y
        self.direction = direction
        self.world_scale = world_scale
        self.max_hp = max_hp
        self.hp = max_hp
        self.walk_sprite = pico2d.load_image(
            str(SPRITE_DIRECTORY / "phase1" / "dragon_walk.png")
        )
        self.fireball_sprite = pico2d.load_image(
            str(SPRITE_DIRECTORY / "phase1" / "dragon_fireball.png")
        )
        self.crater_image = pico2d.load_image(
            str(SPRITE_DIRECTORY.parent / "map" / "crater.png")
        )
        self.breath_sprite = pico2d.load_image(
            str(SPRITE_DIRECTORY / "phase1" / "dragon_breath.png")
        )
        self.breath_flame = pico2d.load_image(
            str(SPRITE_DIRECTORY / "effect" / "breath_flame.png")
        )
        self.breath_warning = pico2d.load_image(
            str(SPRITE_DIRECTORY / "effect" / "breath_warning.png")
        )
        self.breath_cooldown = BREATH_FIRST_DELAY
        self.breath_angle = 0.0
        self.breath_facing = 0.0         # 브레스를 시작할 때 보는 방향 (앞쪽 180도의 가운데)
        self.breath_origin = (0.0, 0.0)  # 판정 원뿔의 꼭짓점 (입)
        self.breath_next_tick = None
        self.breath_ticks_due = 0
        self.skill_gap = 0.0
        self.last_skill = None
        self.retreat_time = 0.0          # 브레스 쓰려고 물러난 시간
        self.silent = False              # True면 소리를 내지 않음 (메인 화면 배경 장면)
        self.breath_channel = None       # 브레스 소리 채널 (중간에 끊을 때)
        self.jump_sprite = pico2d.load_image(
            str(SPRITE_DIRECTORY / "phase1" / "dragon_jump.png")
        )
        self.hover_sprite = pico2d.load_image(
            str(SPRITE_DIRECTORY / "phase1" / "dragon_hover.png")
        )
        self.dive_sprite = pico2d.load_image(
            str(SPRITE_DIRECTORY / "phase1" / "dragon_dive.png")
        )
        effect = SPRITE_DIRECTORY / "effect"
        self.takeoff_burst = pico2d.load_image(str(effect / "takeoff_burst.png"))
        self.landing_burst = pico2d.load_image(str(effect / "landing_burst.png"))
        self.shadow_image = pico2d.load_image(str(effect / "dragon_shadow.png"))
        self.zone_image = pico2d.load_image(
            str(SPRITE_DIRECTORY.parent / "boss2" / "boss2_rain_zone.png")
        )
        self.dive_cooldown = DIVE_FIRST_DELAY
        self.height = 0.0                # 공중 높이 (월드 px, 그림만 위로 올림)
        self.dive_target = (0.0, 0.0)    # 떨어질 자리 (발 위치)
        self.dive_fall_start = (0.0, 0.0)
        self.dive_kick_at = (0.0, 0.0)   # 박찬 자리
        self.dive_kicked = False
        self.dive_landed = False
        self.takeoff_hit_done = False
        self.landing_hit_done = False
        self.bursts = []                 # [이미지, x, y, 반지름, 지난 시간]
        self.grid_images = {
            name: pico2d.load_image(str(effect / f"grid_{name}.png"))
            for name in (
                "line_h_warning", "line_v_warning", "line_h_flame",
                "line_v_flame", "cell_warning", "cell_flame",
            )
        }
        self.sky_cooldown = SKY_FIRST_DELAY
        self.sky_origin = (0.0, 0.0)     # 격자 기준점 (띠가 교차하는 한 점)
        self.sky_hidden = False          # 화면 밖 (그리지 않음)
        self.sky_landing_spot = None
        self.sky_hit_done = [False, False]
        self.sky_landed = False
        self.slam_sprite = pico2d.load_image(
            str(SPRITE_DIRECTORY / "phase1" / "dragon_slam.png")
        )
        self.paw_warning = pico2d.load_image(str(effect / "paw_warning.png"))
        self.paw_impact = pico2d.load_image(str(effect / "paw_impact.png"))
        self.slam_cooldown = SLAM_FIRST_DELAY
        self.slam_hit_done = False
        self.paw_impacts = []            # [x, y, 방향, 지난 시간]
        self.floor_bounds = floor_bounds
        self.map_scale = map_scale
        self.casting = None            # 지금 쓰는 기술 ("fireball")
        self.cast_elapsed = 0.0
        self.fireball_fired = False
        self.fireball_cooldown = FIREBALL_FIRST_DELAY
        self.fireballs = []
        self.craters = []              # 파이어 볼이 남긴 구덩이 (x, y)
        self.animation_time = 0.0
        self.walk_animation_time = 0.0
        self.moving = False
        # 2페이즈: 두 페이즈 그림 (칸 배치·프레임 수가 같아서 이미지만 바꿔 끼움)
        self.phase = 1
        self.phase_shift = None          # 변신 중이면 지난 시간
        self.phase_bursted = False
        self.death_sprites = {
            1: pico2d.load_image(str(SPRITE_DIRECTORY / "phase1" / "dragon_death.png")),
            2: pico2d.load_image(str(SPRITE_DIRECTORY / "phase2" / "dragon_death_p2.png")),
        }
        self.death_elapsed = 0.0
        self.death_impacted = False
        self.phase_sprites = {
            1: {name: getattr(self, f"{name}_sprite") for name in SPRITE_NAMES},
            2: {
                name: pico2d.load_image(str(SPRITE_DIRECTORY / "phase2" / f"dragon_{name}_p2.png"))
                for name in SPRITE_NAMES
            },
        }

    @property
    def attack_speed(self):
        """기술 동작 속도 배율 (2페이즈 1.2배)."""
        return PHASE2_ATTACK_SPEED if self.phase == 2 else 1.0

    @property
    def cooldown_rate(self):
        """기술 쿨타임·기술 사이 간격 배율 (공격 속도가 빠른 만큼 짧아짐)."""
        return 1.0 / self.attack_speed

    @property
    def damage_rate(self):
        """플레이어가 받는 피해 배율 (2페이즈 1.4배, ingame_mode에서 곱함)."""
        return PHASE2_DAMAGE_RATE if self.phase == 2 else 1.0

    @property
    def move_speed(self):
        return BOSS3_MOVE_SPEED

    def _start_phase_shift(self):
        self.phase_shift = 0.0
        self.phase_bursted = False
        self.moving = False
        self.bursts.append([self.takeoff_burst, self.x, self.y, self.takeoff_radius, 0.0])

    def _update_phase_shift(self, delta_time):
        self.phase_shift += delta_time
        if not self.phase_bursted and self.phase_shift >= PHASE_SHIFT_FADE:
            self.phase_bursted = True
            self.phase = 2
            for name, image in self.phase_sprites[2].items():
                setattr(self, f"{name}_sprite", image)
            self.bursts.append([self.landing_burst, self.x, self.y, self.landing_radius, 0.0])
            if not self.silent:
                sound.play(PHASE_SHIFT_SOUND)
        if self.phase_shift >= PHASE_SHIFT_TIME:
            self.phase_shift = None
            self.skill_gap = BOSS3_SKILL_GAP * self.cooldown_rate

    @property
    def sprite_scale(self):
        """도트 원본 1px이 화면에서 몇 px인지."""
        return (
            pico2d.get_canvas_height()
            / BASE_SCREEN_HEIGHT
            * self.world_scale
            * SPRITE_SCALE
        )

    @property
    def is_dead(self):
        return self.hp <= 0

    @property
    def is_airborne(self):
        """공중에 떠 있으면 맞지 않고 몸 충돌도 없다."""
        return self.height > 0

    # ---------- 쓰러짐 (죽은 뒤 ingame_mode가 update_death를 부름) ----------
    @property
    def death_done(self):
        """쓰러지는 동작과 흐려지기까지 끝남 -> 화면에서 사라지고 포털이 나옴."""
        return self.death_elapsed >= DEATH_TOTAL_TIME

    def _death_alpha(self):
        fade_start = DEATH_TOTAL_TIME - DEATH_FADE_TIME
        return max(0.0, min(1.0, 1 - (self.death_elapsed - fade_start) / DEATH_FADE_TIME))

    def update_death(self, delta_time):
        self.death_elapsed += delta_time
        self._update_bursts(delta_time)
        if not self.death_impacted and self.death_elapsed * DEATH_FPS >= DEATH_IMPACT_FRAME:
            self.death_impacted = True
            self.bursts.append([self.landing_burst, self.x, self.y, self.landing_radius, 0.0])
            if not self.silent:
                sound.play(DEATH_SOUND)

    def take_damage(self, amount):
        """피해를 받고, 실제로 깎인 체력을 돌려준다 (이미 죽었거나 2페이즈로 변신 중이면 0)."""
        if self.is_dead or self.phase_shift is not None:
            return 0
        dealt = min(self.hp, amount)
        self.hp -= dealt
        if self.is_dead:
            self.casting = None
            self.height = 0.0
            self.stop_breath_sound()
            self.sky_hidden = False
            self.fireballs.clear()     # 날아가던 불덩이·불 장판은 사라지고 구덩이는 남음
        return dealt

    def get_bb(self):
        """플레이어가 지나갈 수 없는 몸 범위 (월드 좌표)."""
        return self._world_box(BODY_BOX)

    def hurt_box(self):
        """플레이어 공격에 맞는 범위 (월드 좌표)."""
        return self._world_box(HURT_BOXES[self.direction])

    def _world_box(self, box):
        scale = self.sprite_scale
        left, bottom, right, top = box
        return (
            self.x + left * scale,
            self.y + bottom * scale,
            self.x + right * scale,
            self.y + top * scale,
        )

    @property
    def movement_scale(self):
        return (
            pico2d.get_canvas_height() / BASE_SCREEN_HEIGHT * self.world_scale
        )

    def update(self, player, delta_time):
        self.animation_time += delta_time
        self.moving = False
        self._update_fireballs(delta_time)
        self.breath_cooldown = max(0.0, self.breath_cooldown - delta_time)
        self.dive_cooldown = max(0.0, self.dive_cooldown - delta_time)
        self.sky_cooldown = max(0.0, self.sky_cooldown - delta_time)
        self.slam_cooldown = max(0.0, self.slam_cooldown - delta_time)
        for impact in self.paw_impacts:
            impact[3] += delta_time
        self.paw_impacts = [
            i for i in self.paw_impacts if i[3] * SLAM_IMPACT_FPS < SLAM_IMPACT_FRAME_COUNT
        ]
        self._update_bursts(delta_time)
        if self.phase_shift is not None:
            self._update_phase_shift(delta_time)
            return                     # 변신하는 동안은 멈춤
        if (
            self.phase == 1
            and not self.casting
            and self.height == 0
            and not self.is_dead
            and self.hp <= self.max_hp * PHASE2_HP_RATIO
        ):
            self._start_phase_shift()  # 쓰던 기술이 끝나면 그 자리에서 변신
            return
        if not self.casting:
            self.skill_gap = max(0.0, self.skill_gap - delta_time)
        cast_dt = delta_time * self.attack_speed     # 2페이즈: 기술 동작이 빨라짐
        if self.casting == "fireball":
            self._update_fireball_cast(player, cast_dt)
        elif self.casting == "breath":
            self._update_breath_cast(player, cast_dt)
        elif self.casting == "dive":
            self._update_dive_cast(player, cast_dt)
        elif self.casting == "sky":
            self._update_sky_cast(player, cast_dt)
        elif self.casting == "slam":
            self._update_slam_cast(player, cast_dt)
        elif self.skill_gap == 0:
            self._choose_skill(player)
        if self.casting:
            self.walk_animation_time = 0.0
            return                     # 기술을 쓰는 동안은 멈춤
        foot_x, foot_y = player.hitbox_center
        dx, dy = foot_x - self.x, foot_y - self.y
        self._face(dx, dy)
        if self._needs_breath_room(player):
            self._retreat_for_breath(dx, dy, delta_time)
            return
        self.retreat_time = 0.0
        left, bottom, right, top = self.get_bb()
        gap = math.hypot(
            foot_x - min(max(foot_x, left), right),
            foot_y - min(max(foot_y, bottom), top),
        ) - player.collision_radius
        distance = math.hypot(dx, dy)
        stop = STOP_GAP * self.sprite_scale
        if distance > 0 and gap > stop:
            step = min(
                self.move_speed * self.movement_scale * delta_time, gap - stop
            )
            old_x, old_y = self.x, self.y
            self.x += dx / distance * step
            self.y += dy / distance * step
            self._clamp_to_floor()
            self.moving = math.hypot(self.x - old_x, self.y - old_y) > 0.01
        if self.moving:
            self.walk_animation_time += delta_time
        else:
            self.walk_animation_time = 0.0

    # ---------- 스킬 1. 파이어 볼 ----------
    def _update_fireballs(self, delta_time):
        self.fireball_cooldown = max(0.0, self.fireball_cooldown - delta_time)
        for fireball in self.fireballs:
            fireball.update(delta_time)
            # 날아오는 '쉬익' 끝의 '쾅'이 폭발 순간에 맞게 미리 틀어 둠
            if not fireball.sound_played and fireball.elapsed >= FIREBALL_FLIGHT_TIME - FIREBALL_SOUND_PEAK:
                fireball.sound_played = True
                self.play_sound(FIREBALL_SOUND)
            if fireball.exploded_at is not None and not fireball.crater_made:
                fireball.crater_made = True
                self._add_crater(fireball.x, fireball.y, fireball.radius_x)
        self.fireballs = [
            f for f in self.fireballs if not f.done or f.ticks_due
        ]

    def _start_fireball_cast(self, player):
        foot_x, foot_y = player.hitbox_center
        self._face(foot_x - self.x, foot_y - self.y)
        self.casting = "fireball"
        self.cast_elapsed = 0.0
        self.fireball_fired = 0          # 쏜 불덩이 수
        self.fireball_cooldown = FIREBALL_COOLDOWN * self.cooldown_rate

    @property
    def _fireball_shot_times(self):
        """불덩이를 쏘는 때 (기술 시간). 1페이즈 한 발, 2페이즈는 정박으로 두 발."""
        first = FIREBALL_FIRE_FRAME / FIREBALL_CAST_FPS
        shots = FIREBALL_SHOTS_P2 if self.phase == 2 else 1
        return [first + FIREBALL_BEAT * i for i in range(shots)]

    def _fireball_frame(self):
        """dragon_fireball 프레임: 2페이즈는 첫 발 뒤 3~4프레임으로 다시 입을 모았다가 5프레임에 또 쏨."""
        t = self.cast_elapsed
        shots = self._fireball_shot_times
        last = shots[-1]
        fire = FIREBALL_FIRE_FRAME / FIREBALL_CAST_FPS
        if t < shots[0]:
            return int(t * FIREBALL_CAST_FPS)
        if t >= last:                                     # 마지막 발부터는 원래 순서대로 5 -> 9
            return min(FIREBALL_CAST_FRAME_COUNT - 1, int((t - last + fire) * FIREBALL_CAST_FPS))
        since = t - max(s for s in shots if s <= t)
        if since < 1 / FIREBALL_CAST_FPS:
            return FIREBALL_FIRE_FRAME                    # 쏜 순간
        return 3 if since < (FIREBALL_BEAT + 1 / FIREBALL_CAST_FPS) / 2 else 4   # 다시 입에 불을 모음

    def _update_fireball_cast(self, player, delta_time):
        self.cast_elapsed += delta_time
        shots = self._fireball_shot_times
        while self.fireball_fired < len(shots) and self.cast_elapsed >= shots[self.fireball_fired]:
            self.fireball_fired += 1
            mouth_x, mouth_y = self.mouth_position("fireball", FIREBALL_FIRE_FRAME)
            target_x, target_y = player.hitbox_center   # 쏘는 순간 플레이어 발밑
            floor = FIRE_FLOOR_DURATION * (FIRE_FLOOR_RATE_P2 if self.phase == 2 else 1.0)
            self.fireballs.append(
                Fireball(mouth_x, mouth_y, target_x, target_y, self.map_scale, floor)
            )
        end = shots[-1] + (FIREBALL_CAST_FRAME_COUNT - FIREBALL_FIRE_FRAME) / FIREBALL_CAST_FPS
        if self.cast_elapsed >= end:
            self._end_skill()

    # ---------- 기술 고르기 ----------
    def _choose_skill(self, player):
        """쿨타임이 끝난 기술 중에서 무작위로 고른다. 같은 기술은 연달아 쓰지 않는다
        (쓸 수 있는 게 그것뿐이면 예외). 브레스는 플레이어가 닿는 거리에 있을 때만."""
        ready = []
        if self.fireball_cooldown == 0:
            ready.append("fireball")
        if self.breath_cooldown == 0 and self._breath_reaches(player):
            ready.append("breath")
        if self.dive_cooldown == 0:
            ready.append("dive")
        if self.sky_cooldown == 0:
            ready.append("sky")
        if self.slam_cooldown == 0 and self._slam_reaches(player):
            ready.append("slam")
        if len(ready) > 1 and self.last_skill in ready:
            ready.remove(self.last_skill)
        if not ready:
            return
        skill = random.choice(ready)
        if skill == "fireball":
            self._start_fireball_cast(player)
        elif skill == "breath":
            self._start_breath_cast(player)
        elif skill == "dive":
            self._start_dive_cast(player)
        elif skill == "sky":
            self._start_sky_cast(player)
        else:
            self._start_slam_cast(player)
        self.last_skill = skill

    def _end_skill(self):
        self.casting = None
        self.skill_gap = BOSS3_SKILL_GAP * self.cooldown_rate

    def _add_crater(self, x, y, radius_x):
        self.craters.append((x, y, radius_x))
        del self.craters[:-MAX_CRATERS]

    # ---------- 스킬 3. 낙하 ----------
    @property
    def takeoff_radius(self):
        return DIVE_TAKEOFF_RADIUS * self.sprite_scale

    @property
    def landing_radius(self):
        return DIVE_LANDING_RADIUS * self.sprite_scale

    @staticmethod
    def _in_oval(x, y, center_x, center_y, radius_x):
        radius_y = radius_x * DIVE_SQUASH
        return ((x - center_x) / radius_x) ** 2 + ((y - center_y) / radius_y) ** 2 <= 1

    @property
    def _dive_times(self):
        """(박참, 도약 끝, 공중 끝, 예고 끝, 고정 끝, 착지, 끝)."""
        air_end = DIVE_TAKEOFF_TIME + DIVE_AIR_TIME
        warning_end = air_end + DIVE_WARNING_TIME
        lock_end = warning_end + DIVE_LOCK_TIME
        landing = lock_end + DIVE_FALL_TIME
        return (DIVE_KICK_TIME, DIVE_TAKEOFF_TIME, air_end, warning_end,
                lock_end, landing, landing + DIVE_RECOVER_TIME)

    def _floor_point(self, x, y):
        """몸이 바닥 밖으로 나가지 않는 가장 가까운 발 위치."""
        if self.floor_bounds is None:
            return x, y
        scale = self.sprite_scale
        box_left, box_bottom, box_right, box_top = BODY_BOX
        left, bottom, right, top = self.floor_bounds
        return (
            min(max(x, left - box_left * scale), right - box_right * scale),
            min(max(y, bottom - box_bottom * scale), top - box_top * scale),
        )

    def _start_dive_cast(self, player):
        foot_x, foot_y = player.hitbox_center
        self._face(foot_x - self.x, foot_y - self.y)
        self.casting = "dive"
        self.cast_elapsed = 0.0
        self.dive_cooldown = DIVE_COOLDOWN * self.cooldown_rate
        self.dive_target = self._floor_point(foot_x, foot_y)
        self.dive_kicked = self.dive_landed = False
        self.takeoff_hit_done = self.landing_hit_done = False

    def _update_dive_cast(self, player, delta_time):
        self.cast_elapsed += delta_time
        t = self.cast_elapsed
        kick, takeoff_end, air_end, warning_end, lock_end, landing, end = self._dive_times
        foot_x, foot_y = player.hitbox_center
        if not self.dive_kicked and t >= kick:
            # 땅을 박참: 주변 범위 피해 + 땅 갈라짐
            self.dive_kicked = True
            self.dive_kick_at = (self.x, self.y)
            self.bursts.append([self.takeoff_burst, self.x, self.y, self.takeoff_radius, 0.0])
        # 높이
        full = DIVE_HOVER_HEIGHT * self.movement_scale
        if t < kick:
            self.height = 0.0
        elif t < takeoff_end:
            u = (t - kick) / (takeoff_end - kick)
            self.height = full * (1 - (1 - u) ** 2)
        elif t < lock_end:
            self.height = full
        elif t < landing:
            u = (t - lock_end) / DIVE_FALL_TIME
            self.height = full * (1 - u * u)
        else:
            self.height = 0.0
        # 원이 따라다님 (공중 + 예고), 고정 뒤로는 그대로
        if kick <= t < warning_end:
            self.dive_target = self._floor_point(foot_x, foot_y)
        # 몸(그림자)은 공중에서 원 쪽으로 따라가고, 떨어질 때 원 가운데로 내려앉는다
        if t < kick:
            pass                       # 아직 땅 위 (웅크림)
        elif t < lock_end:
            self._face(foot_x - self.x, foot_y - self.y)
            target_x, target_y = self.dive_target
            dx, dy = target_x - self.x, target_y - self.y
            distance = math.hypot(dx, dy)
            step = DIVE_AIR_SPEED * self.movement_scale * delta_time
            if distance <= step:
                self.x, self.y = target_x, target_y
            elif distance > 0:
                self.x += dx / distance * step
                self.y += dy / distance * step
            self.dive_fall_start = (self.x, self.y)
        elif t < landing:
            u = (t - lock_end) / DIVE_FALL_TIME
            start_x, start_y = self.dive_fall_start
            target_x, target_y = self.dive_target
            self.x = start_x + (target_x - start_x) * u
            self.y = start_y + (target_y - start_y) * u
        elif not self.dive_landed:
            self.dive_landed = True
            self.x, self.y = self.dive_target
            self.bursts.append([self.landing_burst, self.x, self.y, self.landing_radius, 0.0])
            self._add_crater(self.x, self.y, self.landing_radius)
        if t + FIREBALL_TIME_EPSILON >= end:
            self._end_skill()

    @property
    def takeoff_hit_active(self):
        kick = DIVE_KICK_TIME
        return (
            self.casting == "dive" and self.dive_kicked and not self.takeoff_hit_done
            and self.cast_elapsed < kick + DIVE_HIT_WINDOW
        )

    def takeoff_hits(self, x, y):
        return self._in_oval(x, y, *self.dive_kick_at, self.takeoff_radius)

    @property
    def landing_hit_active(self):
        landing = self._dive_times[5]
        return (
            self.casting == "dive" and self.dive_landed and not self.landing_hit_done
            and self.cast_elapsed < landing + DIVE_HIT_WINDOW
        )

    def landing_hits(self, x, y):
        return self._in_oval(x, y, *self.dive_target, self.landing_radius)

    def _update_bursts(self, delta_time):
        for burst in self.bursts:
            burst[4] += delta_time
        self.bursts = [
            b for b in self.bursts if b[4] * BURST_FPS < BURST_FRAME_COUNT
        ]

    def _dive_sprite_frame(self):
        t = self.cast_elapsed
        kick, takeoff_end, air_end, warning_end, lock_end, landing, end = self._dive_times
        if t < kick:
            return self.jump_sprite, min(1, int(t / kick * 2))
        if t < takeoff_end:
            frame = 2 + int((t - kick) / (takeoff_end - kick) * (JUMP_FRAME_COUNT - 2))
            return self.jump_sprite, min(JUMP_FRAME_COUNT - 1, frame)
        if t < lock_end:
            return self.hover_sprite, int(self.animation_time * HOVER_FPS) % HOVER_FRAME_COUNT
        if t < landing:
            return self.dive_sprite, min(3, int((t - lock_end) / DIVE_FALL_TIME * 4))
        frame = 4 + int((t - landing) / DIVE_RECOVER_TIME * 4)
        return self.dive_sprite, min(DIVE_FRAME_COUNT - 1, frame)

    def _draw_zone(self, frame, x, y, radius_x, camera_x, camera_y):
        """보스2 레인 샤워 예고 원 (위 줄)을 타원으로 눌러 그린다."""
        scale_x = radius_x / RAIN_ZONE_RADIUS
        self.zone_image.clip_draw(
            frame * RAIN_ZONE_CELL, RAIN_ZONE_CELL, RAIN_ZONE_CELL, RAIN_ZONE_CELL,
            x - camera_x, y - camera_y,
            RAIN_ZONE_CELL * scale_x, RAIN_ZONE_CELL * scale_x * DIVE_SQUASH,
        )

    def _draw_dive_ground(self, camera_x, camera_y):
        for image, x, y, radius_x, elapsed in self.bursts:
            frame = min(BURST_FRAME_COUNT - 1, int(elapsed * BURST_FPS))
            k = 2 * radius_x / BURST_ART_WIDTH
            image.clip_draw(
                frame * BURST_CELL_W, 0, BURST_CELL_W, BURST_CELL_H,
                x - camera_x,
                y + (BURST_CENTER_FROM_TOP - BURST_CELL_H / 2) * k - camera_y,
                BURST_CELL_W * k, BURST_CELL_H * k,
            )
        self._draw_shadow(camera_x, camera_y)
        if self.casting != "dive":
            return
        t = self.cast_elapsed
        kick, takeoff_end, air_end, warning_end, lock_end, landing, end = self._dive_times
        if t < kick:
            frame = min(7, int(t / kick * 8))
            self._draw_zone(frame, self.x, self.y, self.takeoff_radius, camera_x, camera_y)
        if air_end <= t < landing:
            frame = min(7, int((t - air_end) / DIVE_WARNING_TIME * 8))
            self._draw_zone(frame, *self.dive_target, self.landing_radius, camera_x, camera_y)

    def _draw_shadow(self, camera_x, camera_y):
        """공중에 떠 있으면 땅 위치에 그림자 (높을수록 작고 옅음). 화면 밖이면 안 그림."""
        if self.height <= 0 or self.sky_hidden:
            return
        full = DIVE_HOVER_HEIGHT * self.movement_scale
        ratio = max(0.3, 1 - 0.4 * self.height / full)
        width = SHADOW_BODY_WIDTH * self.sprite_scale * ratio
        self.shadow_image.opacify(0.4 + 0.5 * ratio - 0.3)
        self.shadow_image.draw(
            self.x - camera_x, self.y + 11 * self.sprite_scale - camera_y,
            width, width * SHADOW_H / SHADOW_W,
        )
        self.shadow_image.opacify(1.0)

    # ---------- 스킬 5. 앞발 공격 ----------
    @property
    def _slam_times(self):
        """(예고 끝, 내려침, 판정 끝, 끝)."""
        hit = SLAM_WARNING_TIME + SLAM_PAUSE_TIME
        return SLAM_WARNING_TIME, hit, hit + SLAM_HIT_TIME, hit + SLAM_HIT_TIME + SLAM_RECOVER_TIME

    def paw_position(self, direction=None):
        direction = self.direction if direction is None else direction
        paw_x, paw_y = PAW_POINTS[direction]
        scale = self.sprite_scale
        return self.x + paw_x * scale, self.y + paw_y * scale

    def _in_slam_fan(self, x, y, direction):
        """앞발에서 앞쪽 120도, 반지름 300 부채꼴 (세로 0.62배로 눌림) 안이면 True."""
        paw_x, paw_y = self.paw_position(direction)
        dx, dy = x - paw_x, (y - paw_y) / SLAM_SQUASH
        if math.hypot(dx, dy) > SLAM_RADIUS * self.sprite_scale:
            return False
        if dx == 0 and dy == 0:
            return True
        offset = (math.atan2(dy, dx) - _FACING_ANGLE[direction] + math.pi) % (2 * math.pi) - math.pi
        return abs(offset) <= SLAM_HALF_ANGLE

    def _slam_reaches(self, player):
        foot_x, foot_y = player.hitbox_center
        old_direction = self.direction
        self._face(foot_x - self.x, foot_y - self.y)
        direction = self.direction
        self.direction = old_direction
        return self._in_slam_fan(foot_x, foot_y, direction)

    def slam_hits(self, x, y):
        return self._in_slam_fan(x, y, self.direction)

    @property
    def _slam_hit_times(self):
        """내려치는 때 (기술 시간). 1페이즈 한 번, 2페이즈 '딱 딱 . 따닥' 세 번."""
        hit = self._slam_times[1]
        beats = SLAM_BEATS_P2 if self.phase == 2 else (0,)
        return [hit + SLAM_BEAT * b for b in beats]

    @property
    def _slam_end(self):
        return self._slam_hit_times[-1] + SLAM_HIT_TIME + SLAM_RECOVER_TIME

    def _slam_segment(self):
        """지금 몇 번째 내려침 뒤인지와, 다음 내려침까지 다시 들어 올리는 진행도 (0~1, 들어 올리는 중이 아니면 None)."""
        t = self.cast_elapsed
        hits = self._slam_hit_times
        done = [k for k, h in enumerate(hits) if h <= t]
        if not done:
            return -1, None
        k = done[-1]
        start = hits[k] + SLAM_HIT_TIME
        if k == len(hits) - 1 or t < start:
            return k, None
        return k, (t - start) / (hits[k + 1] - start)

    @property
    def slam_hit_active(self):
        if self.casting != "slam" or self.slam_hit_done:
            return False
        return any(h <= self.cast_elapsed < h + SLAM_HIT_TIME for h in self._slam_hit_times)

    def _start_slam_cast(self, player):
        foot_x, foot_y = player.hitbox_center
        self._face(foot_x - self.x, foot_y - self.y)   # 방향은 여기서 정하고 고정
        self.casting = "slam"
        self.cast_elapsed = 0.0
        self.slam_cooldown = SLAM_COOLDOWN * self.cooldown_rate
        self.slam_hit_done = False
        self.slam_impacted = 0           # 내려친 횟수
        self.slam_aimed = 0              # 다시 노린 횟수 (2페이즈 연타)

    def _update_slam_cast(self, player, delta_time):
        self.cast_elapsed += delta_time
        hits = self._slam_hit_times
        # 연타: 내려친 뒤 다시 들어 올릴 때 플레이어 쪽으로 다시 돌아봄
        k, _ = self._slam_segment()
        if 0 <= k < len(hits) - 1 and self.slam_aimed <= k and self.cast_elapsed >= hits[k] + SLAM_HIT_TIME:
            self.slam_aimed = k + 1
            foot_x, foot_y = player.hitbox_center
            self._face(foot_x - self.x, foot_y - self.y)
        while self.slam_impacted < len(hits) and self.cast_elapsed >= hits[self.slam_impacted]:
            self.slam_impacted += 1
            self.slam_hit_done = False   # 내려칠 때마다 새로 한 번 맞을 수 있음
            self.paw_impacts.append([*self.paw_position(), self.direction, 0.0])
        if self.cast_elapsed >= self._slam_end:
            self._end_skill()

    def _slam_frame(self):
        t = self.cast_elapsed
        warning_end = self._slam_times[0]
        hits = self._slam_hit_times
        if t < warning_end:
            return min(3, int(t / warning_end * 4))
        if t < hits[0]:
            return 4
        k, raise_progress = self._slam_segment()
        if t < hits[k] + SLAM_HIT_TIME:
            return 5
        if raise_progress is not None:                 # 연타: 앞발을 살짝 내렸다 다시 치켜듦 6 -> 2 -> 3 -> 4
            if raise_progress < 0.2:
                return 6
            if raise_progress < 0.5:
                return 2
            if raise_progress < 0.8:
                return 3
            return 4
        return min(8, 6 + int((t - hits[k] - SLAM_HIT_TIME) / SLAM_RECOVER_TIME * 3))

    def _draw_fan(self, image, frame, x, y, direction, camera_x, camera_y):
        """오른쪽을 향한 부채꼴 그림을 방향대로 돌려 그린다.
        그림은 세로로 0.62배 눌려 있으므로, 위·아래를 볼 때는 돌린 뒤에도
        화면 세로가 눌리도록 가로세로 배율을 바꿔 준다 (판정과 같은 모양)."""
        size = SLAM_CELL * self.sprite_scale
        if direction in (dirs.UP, dirs.DOWN):
            width, height = size * SLAM_SQUASH, size / SLAM_SQUASH
        else:
            width = height = size
        image.clip_composite_draw(
            frame * SLAM_CELL, 0, SLAM_CELL, SLAM_CELL,
            _FACING_ANGLE[direction], "", x - camera_x, y - camera_y, width, height,
        )

    def _draw_slam_ground(self, camera_x, camera_y):
        if self.casting == "slam":
            k, raise_progress = self._slam_segment()
            frame = None
            if self.cast_elapsed < self._slam_hit_times[0]:
                frame = int(self.cast_elapsed / SLAM_WARNING_TIME * SLAM_WARNING_FRAME_COUNT)
            elif raise_progress is not None:            # 연타: 다음 내려침 예고가 다시 차오름
                frame = int(raise_progress * SLAM_WARNING_FRAME_COUNT)
            if frame is not None:
                frame = min(SLAM_WARNING_FRAME_COUNT - 1, frame)
                self._draw_fan(self.paw_warning, frame, *self.paw_position(), self.direction, camera_x, camera_y)
        for x, y, direction, elapsed in self.paw_impacts:
            frame = min(SLAM_IMPACT_FRAME_COUNT - 1, int(elapsed * SLAM_IMPACT_FPS))
            self._draw_fan(self.paw_impact, frame, x, y, direction, camera_x, camera_y)

    # ---------- 스킬 4. 공중 브레스 ----------
    @property
    def _sky_times(self):
        """(이륙 끝, 1차 예고 끝, 1차 브레스 끝, 2차 예고 끝, 2차 브레스 끝, 착지, 끝)."""
        t1 = SKY_TAKEOFF_TIME
        t2 = t1 + SKY_WARNING_TIME
        t3 = t2 + SKY_BREATH_TIME
        t4 = t3 + SKY_WARNING_TIME
        t5 = t4 + SKY_BREATH_TIME
        landing = t5 + SKY_LAND_FALL_TIME
        return t1, t2, t3, t4, t5, landing, landing + SKY_LAND_RECOVER_TIME

    def _start_sky_cast(self, player):
        foot_x, foot_y = player.hitbox_center
        self._face(foot_x - self.x, foot_y - self.y)
        self.casting = "sky"
        self.cast_elapsed = 0.0
        self.sky_cooldown = SKY_COOLDOWN * self.cooldown_rate
        self.sky_hidden = False
        self.sky_landing_spot = None
        self.sky_landed = False
        self.sky_hit_done = [False, False]
        # 격자 위치는 매번 무작위로 밀어 둔다 (외워서 피하지 못하게)
        period = SKY_PERIOD * self.sprite_scale
        left, bottom = self.floor_bounds[:2] if self.floor_bounds else (0.0, 0.0)
        self.sky_origin = (
            left - random.uniform(0, period),
            bottom - random.uniform(0, period),
        )

    def _update_sky_cast(self, player, delta_time):
        self.cast_elapsed += delta_time
        t = self.cast_elapsed
        takeoff_end, _, _, _, breath2_end, landing, end = self._sky_times
        exit_height = SKY_EXIT_HEIGHT * self.movement_scale
        if t < DIVE_KICK_TIME:
            self.height = 0.0
        elif t < takeoff_end:
            u = (t - DIVE_KICK_TIME) / (takeoff_end - DIVE_KICK_TIME)
            self.height = exit_height * u * u
        elif t < breath2_end:
            self.height = exit_height
            self.sky_hidden = True
        elif t < landing:
            if self.sky_landing_spot is None:
                # 플레이어 근처 무작위 자리로 내려온다
                foot_x, foot_y = player.hitbox_center
                angle = random.uniform(0, 2 * math.pi)
                distance = random.uniform(SKY_LAND_MIN, SKY_LAND_MAX) * self.movement_scale
                self.sky_landing_spot = self._floor_point(
                    foot_x + math.cos(angle) * distance,
                    foot_y + math.sin(angle) * distance,
                )
                self.x, self.y = self.sky_landing_spot
                self._face(foot_x - self.x, foot_y - self.y)
                self.sky_hidden = False
            u = (t - breath2_end) / SKY_LAND_FALL_TIME
            self.height = exit_height * (1 - u * u)
        else:
            self.height = 0.0
            if not self.sky_landed:
                self.sky_landed = True
                self.bursts.append(
                    [self.landing_burst, self.x, self.y, self.landing_radius, 0.0]
                )
        if t + FIREBALL_TIME_EPSILON >= end:
            self._end_skill()

    def _sky_phase(self):
        """지금 단계: (1 또는 2, "warning" 또는 "flame", 그 단계에서 지난 시간) 또는 None."""
        if self.casting != "sky":
            return None
        t = self.cast_elapsed
        t1, t2, t3, t4, t5, _, _ = self._sky_times
        if t1 <= t < t2:
            return 1, "warning", t - t1
        if t2 <= t < t3:
            return 1, "flame", t - t2
        if t3 <= t < t4:
            return 2, "warning", t - t3
        if t4 <= t < t5:
            return 2, "flame", t - t4
        return None

    def sky_hit_phase(self):
        """불길이 붙어 있고 아직 안 맞힌 단계 (1 또는 2), 없으면 None."""
        phase = self._sky_phase()
        if phase is None or phase[1] != "flame":
            return None
        wave, _, elapsed = phase
        if self.sky_hit_done[wave - 1]:
            return None
        if SKY_FLAME_EDGE_TIME * 2 / 3 <= elapsed < SKY_BREATH_TIME - SKY_FLAME_EDGE_TIME:
            return wave
        return None

    def sky_in_cell(self, x, y):
        scale = self.sprite_scale
        local_x = (x - self.sky_origin[0]) % (SKY_PERIOD * scale)
        local_y = (y - self.sky_origin[1]) % (SKY_PERIOD * scale)
        return local_x >= SKY_BAND * scale and local_y >= SKY_BAND * scale

    def sky_hits(self, wave, x, y):
        """1차는 네모 칸 밖(띠 위), 2차는 네모 칸 안이면 맞음."""
        return self.sky_in_cell(x, y) == (wave == 2)

    @staticmethod
    def _sky_flame_frame(elapsed):
        edge = SKY_FLAME_EDGE_TIME
        if elapsed < edge:
            return min(2, int(elapsed / edge * 3))
        if elapsed < SKY_BREATH_TIME - edge:
            return 3 + int((elapsed - edge) * SKY_FLAME_LOOP_FPS) % 6
        return 9 + min(2, int((elapsed - (SKY_BREATH_TIME - edge)) / edge * 3))

    def _draw_sky_grid(self, kind, camera_x, camera_y):
        """kind "warning"은 바닥에(캐릭터보다 먼저), "flame"은 위에서(캐릭터보다 나중에)."""
        phase = self._sky_phase()
        if phase is None or phase[1] != kind:
            return
        wave, _, elapsed = phase
        if kind == "warning":
            frame = min(7, int(elapsed / SKY_WARNING_TIME * 8))
        else:
            frame = self._sky_flame_frame(elapsed)
        scale = self.sprite_scale
        band, cell, period = SKY_BAND * scale, SKY_CELL * scale, SKY_PERIOD * scale
        # 바닥과 화면이 겹치는 곳만 그린다
        view = (
            camera_x, camera_y,
            camera_x + pico2d.get_canvas_width(), camera_y + pico2d.get_canvas_height(),
        )
        floor = self.floor_bounds or view
        bounds = (
            max(view[0], floor[0]), max(view[1], floor[1]),
            min(view[2], floor[2]), min(view[3], floor[3]),
        )
        if bounds[0] >= bounds[2] or bounds[1] >= bounds[3]:
            return
        origin_x, origin_y = self.sky_origin
        first_x = math.floor((bounds[0] - origin_x) / period)
        first_y = math.floor((bounds[1] - origin_y) / period)
        last_x = math.floor((bounds[2] - origin_x) / period)
        last_y = math.floor((bounds[3] - origin_y) / period)
        images = self.grid_images
        for gx in range(first_x, last_x + 1):
            for gy in range(first_y, last_y + 1):
                x0, y0 = origin_x + gx * period, origin_y + gy * period
                if wave == 1:
                    h = images["line_h_" + kind]
                    v = images["line_v_" + kind]
                    # 가로 띠 (교차점 오른쪽), 세로 띠 (교차점 위쪽), 교차점 (가로 띠 왼쪽 절반)
                    self._draw_clipped(h, frame * 80, 0, 80, 40, x0 + band, y0, cell, band, bounds, camera_x, camera_y)
                    self._draw_clipped(v, frame * 40, 0, 40, 80, x0, y0 + band, band, cell, bounds, camera_x, camera_y)
                    self._draw_clipped(h, frame * 80, 0, 40, 40, x0, y0, band, band, bounds, camera_x, camera_y)
                else:
                    c = images["cell_" + kind]
                    self._draw_clipped(c, frame * 80, 0, 80, 80, x0 + band, y0 + band, cell, cell, bounds, camera_x, camera_y)

    @staticmethod
    def _draw_clipped(image, src_x, src_y, src_w, src_h, left, bottom, width, height, bounds, camera_x, camera_y):
        """(left, bottom, width, height) 자리에 그리되 bounds 밖은 잘라낸다 (그림도 같은 비율로 자름)."""
        x0, y0 = max(left, bounds[0]), max(bottom, bounds[1])
        x1, y1 = min(left + width, bounds[2]), min(bottom + height, bounds[3])
        if x0 >= x1 or y0 >= y1:
            return
        fx0, fx1 = (x0 - left) / width, (x1 - left) / width
        fy0, fy1 = (y0 - bottom) / height, (y1 - bottom) / height
        sx0, sx1 = int(src_x + fx0 * src_w), max(int(src_x + fx0 * src_w) + 1, round(src_x + fx1 * src_w))
        sy0, sy1 = int(src_y + fy0 * src_h), max(int(src_y + fy0 * src_h) + 1, round(src_y + fy1 * src_h))
        image.clip_draw(
            sx0, sy0, sx1 - sx0, sy1 - sy0,
            (x0 + x1) / 2 - camera_x, (y0 + y1) / 2 - camera_y, x1 - x0, y1 - y0,
        )

    def _sky_sprite_frame(self):
        """(그림, 프레임) 또는 화면 밖이면 None."""
        if self.sky_hidden:
            return None
        t = self.cast_elapsed
        takeoff_end, _, _, _, breath2_end, landing, end = self._sky_times
        if t < DIVE_KICK_TIME:
            return self.jump_sprite, min(1, int(t / DIVE_KICK_TIME * 2))
        if t < takeoff_end:
            frame = 2 + int((t - DIVE_KICK_TIME) / (takeoff_end - DIVE_KICK_TIME) * (JUMP_FRAME_COUNT - 2))
            return self.jump_sprite, min(JUMP_FRAME_COUNT - 1, frame)
        if t < landing:
            return self.dive_sprite, min(3, int((t - breath2_end) / SKY_LAND_FALL_TIME * 4))
        frame = 4 + int((t - landing) / SKY_LAND_RECOVER_TIME * 4)
        return self.dive_sprite, min(DIVE_FRAME_COUNT - 1, frame)

    # ---------- 스킬 2. 파이어 브레스 ----------
    def _breath_position(self, player):
        """(입 앞으로 얼마나 나와 있는지, 입에서의 거리, 닿는 거리). 플레이어 몸 가운데 기준."""
        foot_x, foot_y = player.hitbox_center
        old_direction = self.direction
        self._face(foot_x - self.x, foot_y - self.y)
        mouth_x, mouth_y = self.mouth_position("breath", 3)
        facing = _FACING_ANGLE[self.direction]
        self.direction = old_direction
        dx, dy = player.x - mouth_x, player.y - mouth_y
        reach = BREATH_LENGTH * self.sprite_scale * BREATH_USE_RANGE
        ahead = dx * math.cos(facing) + dy * math.sin(facing)
        return ahead, math.hypot(dx, dy), reach

    def _breath_reaches(self, player):
        """플레이어가 입 앞쪽(BREATH_ROOM 이상), 원뿔 길이의 90% 안에 있으면 True."""
        ahead, distance, reach = self._breath_position(player)
        return ahead >= BREATH_ROOM * self.sprite_scale and distance <= reach

    def _needs_breath_room(self, player):
        """브레스를 쓸 차례인데 플레이어가 가까이 붙어 입 앞에 있지 않으면 True."""
        if self.casting or self.skill_gap > 0 or self.breath_cooldown > 0:
            return False
        ahead, distance, reach = self._breath_position(player)
        return distance <= reach and ahead < BREATH_ROOM * self.sprite_scale

    def _retreat_for_breath(self, dx, dy, delta_time):
        """플레이어를 바라본 채 반대쪽으로 뒷걸음질친다. 오래 걸리거나 벽에 막히면 포기."""
        self.retreat_time += delta_time
        distance = math.hypot(dx, dy)
        moved = False
        if distance > 0:
            step = self.move_speed * self.movement_scale * delta_time
            old_x, old_y = self.x, self.y
            self.x -= dx / distance * step
            self.y -= dy / distance * step
            self._clamp_to_floor()
            moved = math.hypot(self.x - old_x, self.y - old_y) > step * 0.3
        self.moving = moved
        if moved:
            self.walk_animation_time += delta_time
        else:
            self.walk_animation_time = 0.0
        if not moved or self.retreat_time > BREATH_RETREAT_MAX_TIME:
            self.breath_cooldown = BREATH_RETRY_DELAY
            self.retreat_time = 0.0

    def _start_breath_cast(self, player):
        foot_x, foot_y = player.hitbox_center
        self._face(foot_x - self.x, foot_y - self.y)   # 몸 방향은 여기서 정하고 끝까지 고정
        self.casting = "breath"
        self.cast_elapsed = 0.0
        self.breath_cooldown = BREATH_COOLDOWN * self.cooldown_rate
        self.breath_facing = _FACING_ANGLE[self.direction]
        self.breath_origin = self.mouth_position("breath", 3)
        self.breath_angle = self._aim_breath(player)
        self.breath_next_tick = BREATH_WARNING_TIME + BREATH_TICK
        self.breath_ticks_due = 0

    def _aim_breath(self, player):
        """입(원뿔 꼭짓점)에서 플레이어 몸 가운데로 향하는 각도.
        불길은 머리 높이에서 나가므로 발이 아니라 몸 가운데(그림 중심)를 노린다.
        시작할 때 보는 방향 기준 앞쪽 180도 안에서만 노린다.
        브레스 중에는 드래곤이 몸을 돌리지 않는다: 몸을 돌리면 입 위치가 바뀌어
        원뿔이 한 번에 다른 자리로 옮겨 가서 피할 수 없게 되므로, 각도만 천천히 따라 돈다."""
        mouth_x, mouth_y = self.breath_origin
        aim = math.atan2(player.y - mouth_y, player.x - mouth_x)
        # 앞쪽 180도 밖이면 가장자리에서 멈춘다
        offset = (aim - self.breath_facing + math.pi) % (2 * math.pi) - math.pi
        offset = max(-BREATH_FRONT_HALF, min(BREATH_FRONT_HALF, offset))
        return self.breath_facing + offset

    def play_sound(self, name):
        return None if self.silent else sound.play(name)

    def stop_breath_sound(self):
        sound.stop(self.breath_channel, name=BREATH_SOUND)
        self.breath_channel = None

    def _update_breath_cast(self, player, delta_time):
        before = self.cast_elapsed
        self.cast_elapsed += delta_time
        if before < BREATH_WARNING_TIME <= self.cast_elapsed:
            self.breath_channel = self.play_sound(BREATH_SOUND)   # 불을 뿜기 시작
        fire_end = BREATH_WARNING_TIME + BREATH_FIRE_TIME
        if self.cast_elapsed < fire_end:
            # 예고·공격 동안 플레이어를 따라 돈다 (초당 BREATH_TURN_SPEED까지)
            # 앞쪽 180도 안에서 각도를 재서 돌린다 (반대쪽 끝으로 갈 때 뒤로 돌아가지 않게)
            target = self._aim_breath(player) - self.breath_facing
            current = (
                (self.breath_angle - self.breath_facing + math.pi) % (2 * math.pi)
                - math.pi
            )
            limit = BREATH_TURN_SPEED * delta_time
            current += max(-limit, min(limit, target - current))
            self.breath_angle = self.breath_facing + current
        while (
            self.breath_next_tick <= self.cast_elapsed + FIREBALL_TIME_EPSILON
            and self.breath_next_tick <= fire_end + FIREBALL_TIME_EPSILON
        ):
            self.breath_ticks_due += 1
            self.breath_next_tick += BREATH_TICK
        if (
            self.cast_elapsed + FIREBALL_TIME_EPSILON
            >= fire_end + BREATH_END_TIME
        ):
            self._end_skill()

    def consume_breath_ticks(self):
        ticks, self.breath_ticks_due = self.breath_ticks_due, 0
        return ticks

    def breath_contains(self, x, y):
        """원뿔(예고·불길 그림과 같은 모양) 안이면 True."""
        mouth_x, mouth_y = self.breath_origin
        dx, dy = x - mouth_x, y - mouth_y
        cos, sin = math.cos(self.breath_angle), math.sin(self.breath_angle)
        along = dx * cos + dy * sin
        side = -dx * sin + dy * cos
        scale = self.sprite_scale
        return (
            0 <= along <= BREATH_LENGTH * scale
            and abs(side) <= along * BREATH_HALF_TAN + scale
        )

    def _breath_frames(self):
        """(드래곤 프레임, 불길 프레임 또는 None)."""
        t = self.cast_elapsed
        if t < BREATH_WARNING_TIME:
            return min(2, int(t / BREATH_WARNING_TIME * 3)), None
        t -= BREATH_WARNING_TIME
        if t < BREATH_FIRE_TIME:
            step = int(t * BREATH_LOOP_FPS)
            flame = step if step < 3 else 3 + (step - 3) % 6
            return 3 + step % 6, flame
        t -= BREATH_FIRE_TIME
        frame = 9 + min(2, int(t / BREATH_END_TIME * 3))
        return frame, frame

    def _draw_breath_cone(self, image, frame, origin, camera_x, camera_y):
        scale = self.sprite_scale
        half = BREATH_CELL_W / 2 * scale
        center_x = origin[0] + math.cos(self.breath_angle) * half
        center_y = origin[1] + math.sin(self.breath_angle) * half
        image.clip_composite_draw(
            frame * BREATH_CELL_W, 0, BREATH_CELL_W, BREATH_CELL_H,
            self.breath_angle, "", center_x - camera_x, center_y - camera_y,
            BREATH_CELL_W * scale, BREATH_CELL_H * scale,
        )

    def mouth_position(self, animation, frame):
        """그 동작·프레임의 입 위치 (월드 좌표, 그림에서 보이는 높이)."""
        mouth_x, mouth_y = MOUTH_POSITIONS[animation][_MOUTH_KEY[self.direction]][frame]
        scale = self.sprite_scale
        return (
            self.x + (mouth_x - FRAME_WIDTH / 2) * scale,
            self.y + (FRAME_HEIGHT - FOOT_FROM_BOTTOM - mouth_y) * scale,
        )

    def draw_ground_effects(self, camera_x=0, camera_y=0):
        """구덩이 -> 착탄 예고·불 장판 (캐릭터보다 먼저)."""
        for x, y, radius_x in self.craters:
            width = 2 * radius_x / CRATER_HOLE_RATIO_W
            height = width * self.crater_image.h / self.crater_image.w
            self.crater_image.draw(x - camera_x, y - camera_y, width, height)
        self._draw_dive_ground(camera_x, camera_y)
        self._draw_sky_grid("warning", camera_x, camera_y)
        self._draw_slam_ground(camera_x, camera_y)
        for fireball in self.fireballs:
            fireball.draw_ground(camera_x, camera_y)
        if self.casting == "breath" and self.cast_elapsed < BREATH_WARNING_TIME:
            frame = min(
                BREATH_WARNING_FRAME_COUNT - 1,
                int(self.cast_elapsed / BREATH_WARNING_TIME * BREATH_WARNING_FRAME_COUNT),
            )
            self._draw_breath_cone(
                self.breath_warning, frame, self.breath_origin, camera_x, camera_y
            )

    def draw_air_effects(self, camera_x=0, camera_y=0):
        """날아가는 불덩이·폭발·브레스 불길·공중 브레스 불길 (캐릭터보다 나중에)."""
        for fireball in self.fireballs:
            fireball.draw_air(camera_x, camera_y)
        self._draw_sky_grid("flame", camera_x, camera_y)
        if self.casting == "breath":
            dragon_frame, flame_frame = self._breath_frames()
            if flame_frame is not None:
                # 판정 원뿔과 같은 꼭짓점에서 그린다 (프레임마다 입이 조금씩 움직여도 불길은 고정)
                origin = self.breath_origin
                self._draw_breath_cone(
                    self.breath_flame, flame_frame, origin, camera_x, camera_y
                )

    def _clamp_to_floor(self):
        if self.floor_bounds is None:
            return
        scale = self.sprite_scale
        box_left, box_bottom, box_right, box_top = BODY_BOX
        left, bottom, right, top = self.floor_bounds
        self.x = min(max(self.x, left - box_left * scale), right - box_right * scale)
        self.y = min(max(self.y, bottom - box_bottom * scale), top - box_top * scale)

    def _face(self, dx, dy):
        if dx == 0 and dy == 0:
            return
        facing_side = self.direction in (dirs.LEFT, dirs.RIGHT)
        side_margin = 1 if facing_side else TURN_MARGIN
        front_margin = TURN_MARGIN if facing_side else 1
        if abs(dx) * front_margin > abs(dy) * side_margin:
            self.direction = dirs.RIGHT if dx > 0 else dirs.LEFT
        else:
            self.direction = dirs.UP if dy > 0 else dirs.DOWN

    def draw(self, camera_x=0, camera_y=0):
        scale = self.sprite_scale
        if self.is_dead:
            if self.death_done:
                return
            sprite = self.death_sprites[self.phase]
            frame = min(DEATH_FRAME_COUNT - 1, int(self.death_elapsed * DEATH_FPS))
            sprite.opacify(self._death_alpha())
            sprite.clip_draw(
                frame * FRAME_WIDTH, self.direction * FRAME_HEIGHT, FRAME_WIDTH, FRAME_HEIGHT,
                self.x - camera_x,
                self.y + (FRAME_HEIGHT / 2 - FOOT_FROM_BOTTOM) * scale - camera_y,
                FRAME_WIDTH * scale, FRAME_HEIGHT * scale,
            )
            sprite.opacify(1.0)
            return
        if self.phase_shift is not None:
            self._draw_phase_shift(camera_x, camera_y)
            return
        if self.casting == "fireball":
            sprite = self.fireball_sprite
            frame = self._fireball_frame()
        elif self.casting == "breath":
            sprite = self.breath_sprite
            frame = self._breath_frames()[0]
        elif self.casting == "dive":
            sprite, frame = self._dive_sprite_frame()
        elif self.casting == "slam":
            sprite, frame = self.slam_sprite, self._slam_frame()
        elif self.casting == "sky":
            picked = self._sky_sprite_frame()
            if picked is None:
                return                 # 화면 밖으로 날아가 있음
            sprite, frame = picked
        elif self.moving:
            sprite = self.walk_sprite
            frame = (
                int(self.walk_animation_time * WALK_ANIMATION_FPS)
                % WALK_FRAME_COUNT
            )
        else:
            sprite = self.idle_sprite
            frame = (
                int(self.animation_time * IDLE_ANIMATION_FPS) % IDLE_FRAME_COUNT
            )
        sprite.clip_draw(
            frame * FRAME_WIDTH,
            self.direction * FRAME_HEIGHT,
            FRAME_WIDTH,
            FRAME_HEIGHT,
            self.x - camera_x,
            self.y + self.height + (FRAME_HEIGHT / 2 - FOOT_FROM_BOTTOM) * scale - camera_y,
            FRAME_WIDTH * scale,
            FRAME_HEIGHT * scale,
        )

    def _draw_phase_shift(self, camera_x, camera_y):
        """변신: 몸이 떨리며 1페이즈 그림 위에 2페이즈(용암) 그림이 서서히 짙어짐, 그 뒤 2페이즈 대기 그림."""
        scale = self.sprite_scale
        t = self.phase_shift
        frame = int(self.animation_time * IDLE_ANIMATION_FPS) % IDLE_FRAME_COUNT
        shake = 0
        if t < PHASE_SHIFT_FADE:
            shake = PHASE_SHIFT_SHAKE * scale * (1 if int(t * 30) % 2 else -1)
        args = (
            frame * FRAME_WIDTH,
            self.direction * FRAME_HEIGHT,
            FRAME_WIDTH,
            FRAME_HEIGHT,
            self.x - camera_x + shake,
            self.y + (FRAME_HEIGHT / 2 - FOOT_FROM_BOTTOM) * scale - camera_y,
            FRAME_WIDTH * scale,
            FRAME_HEIGHT * scale,
        )
        new = self.phase_sprites[2]["idle"]
        if t < PHASE_SHIFT_FADE:
            self.phase_sprites[1]["idle"].clip_draw(*args)
            new.opacify(t / PHASE_SHIFT_FADE)
            new.clip_draw(*args)
            new.opacify(1.0)
        else:
            new.clip_draw(*args)
