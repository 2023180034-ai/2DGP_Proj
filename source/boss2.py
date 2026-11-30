"""보스 2 (궁수)

지금 구현된 것: 체력·피격, 이동 (플레이어를 바라보며 일정 거리를 유지하며 걷기),
               스킬 1. 레인 샤워, 스킬 2. 스프레드 애로우, 스킬 3. 스나이핑, 스킬 4. 백스텝, 패턴 고르기
아직 없는 것: 기둥 위 공격

[규칙] 기술(공격 패턴)을 쓰는 동안 보스는 반드시 멈춘다.
       -> 패턴을 시작할 때 start_skill(), 끝날 때 end_skill()을 부르면 그동안 걷기를 하지 않는다.
       (원거리 보스가 움직이면서 쏘면 근접 플레이어가 따라잡을 수 없기 때문)
       예외: 백스텝은 그 자체가 뒤로 뛰는 이동 기술이라 이 규칙에서 제외 (패턴 코드에서 직접 이동).

스프라이트 규칙 (sprites/boss2/README.txt):
- 한 칸 128x128, 발 위치 = 칸 안 (64, 118) (그림 위 기준)
- 방향 줄 (pico2d 아래 기준): down 0, left 1, right 2, up 3 = direction.py 값과 같음
- 화면에는 3배 x 캐릭터 배율로 그림 (보스 1과 같은 규칙)

좌표: self.x, self.y = 보스 **발** 위치 (월드 좌표). 기둥·플레이어와 발 y로 그리는 순서를 정한다.
거리 값(BOSS2_KEEP_*, BOSS2_MOVE_SPEED)은 보스2 맵 기획 px 기준 -> map_scale을 곱해서 쓴다.
"""
import math
from pathlib import Path
import random

import pico2d

import sound

from collision import push_circle_out_of_box
import direction as dirs

FRAME_WIDTH = 128
FRAME_HEIGHT = 128
FOOT_Y = 118                     # 칸 안 발 위치 (그림 위 기준)
IDLE_FRAME_COUNT = 6
IDLE_ANIMATION_FPS = 6
WALK_FRAME_COUNT = 8
WALK_ANIMATION_FPS = 8
SPRITE_SCALE = 3                 # 도트 원본 -> 기준 화면 배율 (보스 1과 같음)
BASE_SCREEN_HEIGHT = 600
BOSS2_COLLISION_RADIUS = 12      # 발 쪽 충돌 원 반지름 (도트 원본 px, 몸 폭 약 30px)
BOSS2_MAX_HP = 50_000            # 개발 문서: 보스 2 체력 50K

# 거리 유지 이동 (보스2 맵 기획 px, 발과 발 사이 거리)
BOSS2_KEEP_MIN = 600             # 이보다 가까우면 뒷걸음질
BOSS2_KEEP_MAX = 800             # 이보다 멀면 다가감 (사이에서는 멈춰서 바라봄)
BOSS2_MOVE_SPEED = 240           # 다가갈 때 초당 이동 거리 (플레이어 걷기의 약 절반)
BOSS2_RETREAT_SPEED = 120        # 뒷걸음질할 때 초당 이동 거리 (플레이어 걷기의 약 1/4)

# ---------------- 스킬 1. 레인 샤워 (보스 2 스킬 기획.pdf) ----------------
# 시전 1.0초(멈춤) -> 첫 발사 순간 플레이어 자리에 붉은 원 -> 예고 1.0초 -> 화살비 4초 (원 위치 고정)
RAIN_SHOT_FRAME_COUNT = 10       # boss2_rain_shot.png: 0 대기 / 1~3 당김 / 4,6,8 발사 / 9 내림
RAIN_SHOT_ANIMATION_FPS = 10     # 10프레임 = 시전 1.0초
RAIN_SHOT_ZONE_FRAME = 4         # 첫 발사 프레임에 원 생성
# 화살비가 끝날 때까지 보스는 멈춰서 하늘로 계속 쏨: 0~3 당김(한 번) -> 4~8 발사 반복 -> 9 내림
RAIN_SHOT_LOOP_START = 4
RAIN_SHOT_LOOP_END = 8           # 4~8 반복 (4, 6, 8이 발사 프레임)
RAIN_SHOT_LOWER_FRAME = 9
RAIN_FIRST_DELAY = 3.0           # 보스2 맵에 들어오고 첫 사용까지 (임시, 스프레드와 같게 -> 첫 패턴은 무작위)
RAIN_COOLDOWN = 15.0
RAIN_ZONE_ART_RADIUS = 200       # 원 그림을 3배로 그렸을 때 반지름 (66.5px x 3, 기획서 값)
RAIN_RADIUS = 400                # 실제 원 반지름 (기획 px). 그림도 이 크기에 맞춰 늘려 그림
RAIN_WARNING_DURATION = 1.0
RAIN_DURATION = 4.0
RAIN_TICK_INTERVAL = 0.5         # 원 안에 있으면 0.5초마다
RAIN_TICK_DAMAGE = 15            # 15 피해 (= 초당 30)
RAIN_TIME_EPSILON = 1e-9
EFFECT_SCALE = 3                 # 이펙트 도트 원본 -> 기획 px (x map_scale = 화면 px)
RAIN_ZONE_CELL = 144             # boss2_rain_zone.png 한 칸
RAIN_ZONE_FRAME_COUNT = 8
RAIN_ZONE_LOOP_FPS = 8
RAIN_ARROW_WIDTH, RAIN_ARROW_HEIGHT = 16, 40
RAIN_ARROW_FRAME_COUNT = 8       # 0~3 떨어짐 / 4 박힘 / 5~7 사라짐
RAIN_ARROW_FPS = 16              # 박힌 뒤(4~7 프레임) 속도
RAIN_ARROW_FALL_FPS = 32         # 떨어지는 0~3 프레임은 2배 빨리 (꽂히듯 빠르게)
RAIN_ARROW_FALL_FRAMES = 4
RAIN_ARROW_DRAW_SCALE = 1.8      # 떨어지는 화살 그림을 이만큼 크게
RAIN_ARROW_LIFE = (RAIN_ARROW_FALL_FRAMES / RAIN_ARROW_FALL_FPS
                   + (RAIN_ARROW_FRAME_COUNT - RAIN_ARROW_FALL_FRAMES) / RAIN_ARROW_FPS)
RAIN_ARROW_IMPACT = (8, 40 - 37)  # 칸 안 박히는 지점 (pico2d 아래 기준)
RAIN_ARROWS_PER_SECOND = 14 * (RAIN_RADIUS / RAIN_ZONE_ART_RADIUS) ** 2  # 넓이에 비례 (밀도 유지)

# ---------------- 스킬 2. 스프레드 애로우 (보스 2 스킬 기획.pdf) ----------------
# 예고 0.6초(멈춤, 부채꼴 붉은 선 10줄) -> 화살 10발 동시 발사 (전체 60도, 사이 약 6.7도)
SPREAD_FRAME_COUNT = 8           # boss2_shoot.png: 0~3 당김 (3에서 예고 동안 멈춤) / 4 발사 / 5~7 돌아옴
SPREAD_FIRE_FRAME = 4
SPREAD_RECOVER_FPS = 12          # 4~7 프레임 속도
SPREAD_WARNING_DURATION = 0.6
SPREAD_LOCK_DURATION = 0.15      # 발사 직전 0.15초는 예고선이 밝아짐 ("이제 쏜다")
SPREAD_ARROW_COUNT = 10
SPREAD_TOTAL_ANGLE = 60          # 도
SPREAD_COOLDOWN = 13.0
SPREAD_FIRST_DELAY = 3.0         # 보스2 맵에 들어오고 첫 사용 가능까지 (임시, 레인 샤워와 같게)
SPREAD_DAMAGE = 50               # 한 발에

# ---------------- 스킬 3. 스나이핑 (보스 2 스킬 기획.pdf) ----------------
# 차징 1.2초(붉은 직선이 플레이어를 따라다님) -> 고정 0.3초(선이 멈추고 밝아짐)
# -> 1발(고정선) -> 0.25초 2발(같은 선) -> 0.75초 3발(그 순간 플레이어 위치로 다시 조준)
SNIPE_CHARGE_DURATION = 1.2
SNIPE_LOCK_DURATION = 0.3
SNIPE_SHOT_TIMES = (0.0, 0.25, 0.75)   # 고정이 끝난 뒤 각 발 발사 시각
SNIPE_DAMAGES = (60, 60, 120)
SNIPE_COOLDOWN = 9.0
SNIPE_FIRST_DELAY = 3.0          # 보스2 맵에 들어오고 첫 사용 가능까지 (임시, 다른 기술과 같게)
SNIPE_ARROW_SPEED = 3000         # 기획 px / 초 (스프레드 화살의 2배)
SNIPE_ARROW_RANGE = 2400         # 기획 px (조준선 길이와 같음)
SNIPE_CHARGE_INTRO_FRAMES = 2    # boss2_snipe_charge.png: 0~1 당기며 자세 낮춤 (한 번)
SNIPE_CHARGE_INTRO_FPS = 6
SNIPE_CHARGE_LOOP_START = 2      # 2~5 반복 (화살촉이 붉게 빛남)
SNIPE_CHARGE_LOOP_COUNT = 4
SNIPE_CHARGE_LOOP_FPS = 8
SNIPE_FIRE_FRAME_COUNT = 4       # boss2_snipe_fire.png: 0 발사 / 1 반동 / 2~3 다음 화살 당김 (한 발마다)
SNIPE_FIRE_FPS = 16              # 4프레임 = 0.25초

# ---------------- 스킬 4. 백스텝 (보스 2 스킬 기획.pdf) ----------------
# 플레이어가 가까이 오면: 웅크림 0.2초(예고) -> 플레이어 반대쪽으로 도약 0.4초(200px) -> 착지 0.2초
# 이동 기술이라 "기술 중 멈춤" 규칙의 예외이고, 패턴 사이 4초 공백과 상관없이 발동한다.
BACKSTEP_TRIGGER_RANGE = 400     # 발 <-> 발 거리가 이보다 가까우면 발동 (기획 px, 임시)
BACKSTEP_DISTANCE = 400          # 도약 거리 (기획 px, 기획서 200의 2배)
BACKSTEP_COOLDOWN = 15.0
BACKSTEP_FIRST_DELAY = 3.0       # 보스2 맵에 들어오고 첫 사용 가능까지 (임시)
BACKSTEP_FRAME_COUNT = 8         # boss2_backstep.png: 0~1 웅크림 / 2~5 공중 / 6~7 착지
BACKSTEP_FPS = 10                # 2프레임 0.2초 / 4프레임 0.4초 / 2프레임 0.2초
BACKSTEP_AIR_START = 2
BACKSTEP_AIR_END = 6             # 이 프레임 전까지 이동
BACKSTEP_SIDE_ANGLES = (0, 45, -45, 90, -90)   # 뒤가 막히면 비스듬히 -> 옆으로 순서로 시도 (도)
DUST_WIDTH, DUST_HEIGHT = 48, 24  # boss2_dust.png 6프레임 (마지막 칸은 비어 있음)
DUST_FRAME_COUNT = 6
DUST_FPS = 15
DUST_ANCHOR_X = 17               # 칸 안 먼지 가운데 x (아래쪽이 바닥)

# ---------------- 화살 (스킬 2 스프레드, 스킬 3 스나이핑) ----------------
ARROW_SPEED = 1500               # 기획 px / 초
ARROW_RANGE = 1800               # 기획 px (예고선 길이와 같음)
ARROW_WIDTH, ARROW_HEIGHT = 32, 8  # boss2_arrow.png (오른쪽을 향함)
ARROW_TIP_X = 31                 # 그림 안 화살촉 x
ARROW_HIT_HALF_WIDTH = 3         # 화살 두께 절반 (도트 원본 px)
BOW_HEIGHT = 56                  # 활 높이 (발에서 위로, 도트 원본 px) - 화살이 여기서 나감
AIM_LINE_WIDTH, AIM_LINE_HEIGHT = 64, 6
AIM_LINE_WARNING_BOTTOM = 6      # boss2_aim_line.png 위 줄 (흐림)
AIM_LINE_LOCKED_BOTTOM = 0       # 아래 줄 (밝음)

# ---------------- 패턴 고르기 (기획서 '패턴 운용') ----------------
BOSS2_SKILL_GAP = 4.0            # 기술이 끝나고 다음 기술까지 최소 간격 (초)

SPRITE_DIRECTORY = Path(__file__).resolve().parent.parent / "sprites" / "boss2"

# ---------------- 2페이즈 (체력 절반 이하) ----------------
# 체력이 절반 이하가 되면, 쓰던 기술이 끝나는 대로 바로 2페이즈 그림으로 바뀜 (변신 동작·소리 없음, _enter_phase2)
#   (예전엔 이때 boss2_summon_p2.png 소환 동작 + '쾅'이 나왔음. 하늘로 쏘는 동작과 '쾅'은 이제 기둥 스킬에서만)
# 그 뒤로는 모든 동작이 2페이즈 그림 (sprites/boss2/phase2/*_p2.png, 색만 바뀐 같은 칸 배치)
PHASE2_HP_RATIO = 0.5
SUMMON_FRAME_COUNT = 12
SUMMON_FPS = 8                   # 1.5초
SUMMON_CALL_FRAME = 7            # 하늘로 쏘는 프레임 = 기둥이 솟아오르는 때
PHASE2_SPRITES = ("idle", "walk", "rain_shot", "shoot", "snipe_charge", "snipe_fire", "backstep")
PHASE2_SOUND = "boss2_phase"     # 하늘로 쏘고 기둥이 솟아오르는 순간 '쾅' (sounds/boss2_phase.wav)
# 2페이즈 패턴 (보스3 2페이즈와 같은 피해 배율)
PHASE2_DAMAGE_RATE = 1.4         # 모든 기술 피해 (레인 샤워 틱, 스프레드·스나이핑 화살)
RAIN_FOLLOW_RATE = 0.7           # 레인 샤워 원이 플레이어를 따라오는 속도 = 플레이어 기본(0레벨) 걷기의 0.7배
                                 # -> 원 가운데서 걷기 시작해도 약 2.7초(예고 1초 + 비 1.7초)면 원 밖으로 벗어남 (0.85배면 원이 끝날 때까지 못 벗어남)
SPREAD_VOLLEYS_P2 = 3            # 스프레드 애로우를 연달아 세 번 (매번 다시 조준, 예고 0.6초씩)
SNIPE_FINAL_CHARGE = 1.7         # 스나이핑 3발 뒤 4발째: 1.7초 차징(선이 따라다님) + 0.3초 고정 = 약 2초
SNIPE_FINAL_DAMAGE = int(SNIPE_DAMAGES[-1] * 1.5)   # 3발째 피해의 1.5배 (180, 여기에 2페이즈 1.4배)
BACKSTEP_COOLDOWN_P2 = 7.5

# ---------------- 스킬 5. 기둥 (2페이즈만) ----------------
# 기둥 부르기 동작(boss2_pillar_call_p2.png 12프레임, 7프레임에 하늘로 쏘면 맵의 기둥 12개가 솟아오름, 부서진 기둥은 새로)
# -> 기둥이 다 솟으면 무작위 기둥 위로 텔레포트 -> 기둥 위에서 레인 샤워를 계속 씀 (끝나면 1초 뒤 다시)
# -> 7초마다 남은 다른 기둥으로 텔레포트 (남은 기둥이 없으면 그대로)
# -> 서 있던 기둥이 부서지면(공격 5번 또는 폭탄) 넘어지며 떨어짐(boss2_fall_p2.png) -> 땅에 닿을 때 2000 피해 -> 누워 있다 일어남
# 기둥 위에 있는 동안은 공중 판정(플레이어 공격·폭탄·몸 충돌 없음). 쿨타임 60초 (시작할 때부터)
PILLAR_COOLDOWN = 60.0
PILLAR_FIRST_DELAY_P2 = 5.0      # 2페이즈가 되고 첫 사용까지
PILLAR_CALL_FRAME_COUNT = 12
PILLAR_CALL_FPS = 8              # 1.5초
PILLAR_CALL_FRAME = 7            # 하늘로 쏘는 프레임 = 기둥이 솟아오르는 때
PILLAR_RISE_WAIT = 1.1           # 기둥이 다 솟을 때까지 기다렸다가 텔레포트 (기둥 소환 애니메이션 약 1초)
PILLAR_HOP_INTERVAL = 12.0       # 기둥 위에서 이만큼마다 다른 기둥으로 (기둥에 있은 시간은 화면에 표시, boss_pointer.py)
PILLAR_RAIN_GAP = 1.0            # 기둥 위 레인 샤워가 끝나고 다음까지
PILLAR_TOP_FORWARD = 2           # 기둥 위 보스의 정렬용 y를 기둥보다 이만큼 앞으로 (기둥 위에 그려지게)
FALL_FRAME_COUNT = 10            # boss2_fall_p2.png: 0~3 넘어지며 떨어짐 / 4~7 누움 / 8~9 일어남
FALL_DROP_TIME = 0.45
FALL_LIE_TIME = 1.2
FALL_GETUP_TIME = 0.3
FALL_LIE_FPS = 4
FALL_DAMAGE = 2000
FALL_LAND_FORWARD = 50           # 떨어지면 기둥 앞쪽(아래)으로 이만큼 (기획 px, 잔해에 끼지 않게)
FALL_SOUND = "heavy_land"
TELEPORT_SOUND = "teleport"
# 쓰러짐 = 가루가 되어 사라짐 (boss2_death.png / phase2/boss2_death_p2.png 128x128 14프레임, 보스1과 같은 방식):
# 0 맞고 하얗게 번쩍 / 1~12 위에서부터 잿빛 가루로 부서져 위로 흩날림 / 13 빈칸
DEATH_FRAME_COUNT = 14
DEATH_FPS = 12                   # 약 1.2초
DEATH_FADE_TIME = 0.05           # 그림 안에서 이미 사라지므로 흐려지기는 거의 없음
DEATH_TOTAL_TIME = DEATH_FRAME_COUNT / DEATH_FPS + DEATH_FADE_TIME
DEATH_SOUND = "boss_dust"        # 가루가 되어 부서지는 소리 (쓰러지는 순간 한 번)


SNIPE_ARROW_DRAW_SCALE = 2.5     # 스나이핑 화살을 이만큼 크게 그림: 대궁 화살 (판정 두께도 같이, 1·2페이즈 모두, 4배는 너무 커서 줄임)
SNIPE_THIRD_LOCK = 0.15          # 3발째 예고선: 2발째 뒤 플레이어를 따라다니다 쏘기 이만큼 전에 멈추고 밝아짐

ARROW_KINDS = {
    # 이름: (그림 파일, 칸 가로, 칸 세로, 화살촉 x, 프레임 수(세로로 쌓임), 깜빡임 fps)
    "normal": ("boss2_arrow.png", 32, 8, 31, 1, 0),
    "snipe": ("boss2_snipe_arrow.png", 48, 12, 47, 3, 20),   # 붉은 꼬리가 깜빡이는 빠른 화살
}


class Arrow:
    """곧게 날아가는 화살 (바닥 좌표로 이동·판정, 그릴 때만 높이를 더함)."""

    images = {}

    def __init__(self, x, y, angle, damage, map_scale, start_height, end_height,
                 obstacles=(), floor_bounds=None, speed=ARROW_SPEED, max_distance=ARROW_RANGE,
                 kind="normal"):
        if kind not in Arrow.images:
            Arrow.images[kind] = pico2d.load_image(str(SPRITE_DIRECTORY / ARROW_KINDS[kind][0]))
        self.kind = kind
        self.age = 0.0
        self.x, self.y = x, y
        self.angle = angle
        self.direction_x, self.direction_y = math.cos(angle), math.sin(angle)
        self.damage = damage
        self.map_scale = map_scale
        self.speed = speed * map_scale
        self.max_distance = max_distance * map_scale
        self.start_height = start_height
        self.end_height = end_height
        self.obstacles = obstacles
        self.floor_bounds = floor_bounds
        self.traveled = 0.0
        self.alive = True

    def update(self, delta_time):
        if not self.alive:
            return
        self.age += delta_time
        step = self.speed * delta_time
        self.x += self.direction_x * step
        self.y += self.direction_y * step
        self.traveled += step
        if self.traveled >= self.max_distance:
            self.alive = False
            return
        if self.floor_bounds is not None:
            left, bottom, right, top = self.floor_bounds
            if not (left <= self.x <= right and bottom <= self.y <= top):
                self.alive = False          # 성벽에 막힘
                return
        for obstacle in self.obstacles:
            left, bottom, right, top = obstacle.get_arrow_bb()
            if left < self.x < right and bottom < self.y < top:
                self.alive = False          # 기둥에 막힘
                return

    def hits(self, x, y, radius):
        half_width = ARROW_HIT_HALF_WIDTH * EFFECT_SCALE * self.map_scale
        if self.kind == "snipe":
            half_width *= SNIPE_ARROW_DRAW_SCALE    # 크게 그린 만큼 두께도
        return self.alive and math.hypot(x - self.x, y - self.y) <= radius + half_width

    def draw(self, camera_x, camera_y):
        if not self.alive:
            return
        scale = EFFECT_SCALE * self.map_scale
        if self.kind == "snipe":
            scale *= SNIPE_ARROW_DRAW_SCALE
        _, width, height_px, tip_x, frame_count, blink_fps = ARROW_KINDS[self.kind]
        frame = int(self.age * blink_fps) % frame_count if blink_fps else 0
        # 활 높이에서 나가서, 날아가며 플레이어 몸 높이로 내려옴 (보이는 것만, 판정은 바닥)
        blend = min(1.0, self.traveled / (300 * self.map_scale))
        height = self.start_height + (self.end_height - self.start_height) * blend
        tip_to_center = (tip_x - width / 2) * scale
        Arrow.images[self.kind].clip_composite_draw(
            0, (frame_count - 1 - frame) * height_px, width, height_px,
            self.angle, "",
            self.x - self.direction_x * tip_to_center - camera_x,
            self.y + height - self.direction_y * tip_to_center - camera_y,
            width * scale, height_px * scale,
        )


class RainZone:
    """레인 샤워 원 하나. 위치는 생길 때 고정 (1페이즈). 피해는 원 중심과 플레이어 발 거리로 판정."""

    zone_image = arrow_image = None

    def __init__(self, x, y, map_scale):
        if RainZone.zone_image is None:
            RainZone.zone_image = pico2d.load_image(
                str(SPRITE_DIRECTORY / "boss2_rain_zone.png")
            )
            RainZone.arrow_image = pico2d.load_image(
                str(SPRITE_DIRECTORY / "boss2_rain_arrow.png")
            )
        self.x, self.y = x, y
        self.map_scale = map_scale
        self.elapsed = 0.0
        self.arrows = []               # [x, y, age]
        self.spawn_carry = 0.0
        self.next_tick = RAIN_WARNING_DURATION + RAIN_TICK_INTERVAL
        self.ticks_due = 0
        self.follow_speed = 0.0        # 2페이즈: 플레이어를 따라오는 속도 (화면 px/초, 0이면 고정)

    @property
    def radius(self):
        return RAIN_RADIUS * self.map_scale

    @property
    def raining(self):
        return (
            RAIN_WARNING_DURATION
            <= self.elapsed
            < RAIN_WARNING_DURATION + RAIN_DURATION
        )

    @property
    def done(self):
        return (
            self.elapsed + RAIN_TIME_EPSILON
            >= RAIN_WARNING_DURATION + RAIN_DURATION
        )

    def contains(self, x, y):
        return math.hypot(x - self.x, y - self.y) <= self.radius

    def consume_ticks(self):
        """지난번 이후로 돌아온 피해 시점 수 (비가 내리는 동안 0.5초마다 1)."""
        ticks, self.ticks_due = self.ticks_due, 0
        return ticks

    def update(self, delta_time, target=None):
        """target: 따라갈 자리 (플레이어 발). follow_speed가 0이면 고정."""
        self.elapsed += delta_time
        if target is not None and self.follow_speed > 0 and not self.done:
            dx, dy = target[0] - self.x, target[1] - self.y
            distance = math.hypot(dx, dy)
            step = min(distance, self.follow_speed * delta_time)
            if distance > 0:
                self.x += dx / distance * step
                self.y += dy / distance * step
        end = RAIN_WARNING_DURATION + RAIN_DURATION
        while (
            self.next_tick <= self.elapsed + RAIN_TIME_EPSILON
            and self.next_tick <= end + RAIN_TIME_EPSILON
        ):
            self.ticks_due += 1
            self.next_tick += RAIN_TICK_INTERVAL
        if self.raining:
            self.spawn_carry += RAIN_ARROWS_PER_SECOND * delta_time
            while self.spawn_carry >= 1:
                self.spawn_carry -= 1
                distance = self.radius * math.sqrt(random.random())
                angle = random.uniform(0, 2 * math.pi)
                self.arrows.append([
                    self.x + math.cos(angle) * distance,
                    self.y + math.sin(angle) * distance,
                    0.0,
                ])
        life = RAIN_ARROW_LIFE
        for arrow in self.arrows:
            arrow[2] += delta_time
        self.arrows = [arrow for arrow in self.arrows if arrow[2] < life]

    def draw_ground(self, camera_x, camera_y):
        """바닥의 붉은 원 (캐릭터보다 먼저 그림). 그림 반지름 = 피해 반지름이 되게 늘려 그림."""
        scale = (
            EFFECT_SCALE
            * self.map_scale
            * RAIN_RADIUS
            / RAIN_ZONE_ART_RADIUS
        )
        if self.elapsed < RAIN_WARNING_DURATION:
            row = 1                    # 예고: 점점 진해짐
            frame = min(
                RAIN_ZONE_FRAME_COUNT - 1,
                int(self.elapsed / RAIN_WARNING_DURATION * RAIN_ZONE_FRAME_COUNT),
            )
        else:
            row = 0                    # 비 오는 동안 반복
            frame = int(
                (self.elapsed - RAIN_WARNING_DURATION) * RAIN_ZONE_LOOP_FPS
            ) % RAIN_ZONE_FRAME_COUNT
        size = RAIN_ZONE_CELL * scale
        RainZone.zone_image.clip_draw(
            frame * RAIN_ZONE_CELL,
            row * RAIN_ZONE_CELL,
            RAIN_ZONE_CELL,
            RAIN_ZONE_CELL,
            self.x - camera_x,
            self.y - camera_y,
            size,
            size,
        )

    def draw_arrows(self, camera_x, camera_y):
        """떨어지는 화살 (캐릭터보다 나중에 그림)."""
        scale = EFFECT_SCALE * self.map_scale * RAIN_ARROW_DRAW_SCALE
        impact_x, impact_y = RAIN_ARROW_IMPACT
        fall = RAIN_ARROW_FALL_FRAMES / RAIN_ARROW_FALL_FPS
        for x, y, age in self.arrows:
            if age < fall:                 # 떨어짐 (빠르게)
                frame = int(age * RAIN_ARROW_FALL_FPS)
            else:                          # 박힘 -> 사라짐
                frame = min(RAIN_ARROW_FRAME_COUNT - 1,
                            RAIN_ARROW_FALL_FRAMES + int((age - fall) * RAIN_ARROW_FPS))
            RainZone.arrow_image.clip_draw_to_origin(
                frame * RAIN_ARROW_WIDTH,
                0,
                RAIN_ARROW_WIDTH,
                RAIN_ARROW_HEIGHT,
                x - impact_x * scale - camera_x,
                y - impact_y * scale - camera_y,
                RAIN_ARROW_WIDTH * scale,
                RAIN_ARROW_HEIGHT * scale,
            )


class Boss2:
    def __init__(
        self,
        foot_x,
        foot_y,
        direction=dirs.DOWN,
        world_scale=1.0,
        map_scale=1.0,
        floor_bounds=None,
        obstacles=(),
        max_hp=BOSS2_MAX_HP,
    ):
        """world_scale: 캐릭터 배율 / map_scale: 맵 기획 px -> 화면 px 배율
        floor_bounds: 발이 디딜 수 있는 바닥 (left, bottom, right, top)
        obstacles: get_bb()를 가진 장애물 목록 (기둥)"""
        self.idle_sprite = pico2d.load_image(
            str(SPRITE_DIRECTORY / "boss2_idle.png")
        )
        self.walk_sprite = pico2d.load_image(
            str(SPRITE_DIRECTORY / "boss2_walk.png")
        )
        self.rain_shot_sprite = pico2d.load_image(
            str(SPRITE_DIRECTORY / "boss2_rain_shot.png")
        )
        self.shoot_sprite = pico2d.load_image(
            str(SPRITE_DIRECTORY / "boss2_shoot.png")
        )
        self.snipe_charge_sprite = pico2d.load_image(
            str(SPRITE_DIRECTORY / "boss2_snipe_charge.png")
        )
        self.snipe_fire_sprite = pico2d.load_image(
            str(SPRITE_DIRECTORY / "boss2_snipe_fire.png")
        )
        self.backstep_sprite = pico2d.load_image(
            str(SPRITE_DIRECTORY / "boss2_backstep.png")
        )
        self.dust_image = pico2d.load_image(
            str(SPRITE_DIRECTORY / "boss2_dust.png")
        )
        self.aim_line_image = pico2d.load_image(
            str(SPRITE_DIRECTORY / "boss2_aim_line.png")
        )
        self.x = foot_x
        self.y = foot_y
        self.direction = direction
        self.world_scale = world_scale
        self.map_scale = map_scale
        self.floor_bounds = floor_bounds
        self.obstacles = obstacles
        self.max_hp = max_hp
        self.hp = max_hp
        self.animation_time = 0.0
        self.walk_animation_time = 0.0
        self.moving = False
        self.using_skill = False   # 기술 사용 중이면 이동하지 않음
        self.casting = None        # 지금 시전 중인 기술 이름 ("rain")
        self.cast_elapsed = 0.0
        self.rain_zone_spawned = False
        self.rain_lower_time = None
        self.rain_cooldown = RAIN_FIRST_DELAY
        self.rain_zones = []
        self.spread_cooldown = SPREAD_FIRST_DELAY
        self.spread_angle = 0.0
        self.spread_fired_at = None
        self.snipe_cooldown = SNIPE_FIRST_DELAY
        self.snipe_angle = 0.0
        self.snipe_shots_fired = 0
        self.snipe_last_shot_at = 0.0
        self.backstep_cooldown = BACKSTEP_FIRST_DELAY
        self.backstep_from = (foot_x, foot_y)
        self.backstep_to = (foot_x, foot_y)
        self.dusts = []               # [x, y, 나이]
        self._dust_flag = 0           # 백스텝 먼지: 0 아직 / 1 도약 먼지 냄 / 2 착지 먼지 냄
        self.arrows = []
        self.skill_gap = 0.0          # 다음 기술까지 남은 최소 간격
        self.last_skill = None        # 같은 패턴을 연달아 쓰지 않기 위해 기억
        # 2페이즈
        self.phase = 1
        self.pillars_called = False   # 기둥을 불렀는지 (ingame_mode가 보고 기둥을 솟아오르게 함)
        self.spread_volleys = 0
        self.snipe_final_start = None
        # 스킬 5. 기둥
        self.pillar_call_sprite = pico2d.load_image(str(SPRITE_DIRECTORY / "phase2" / "boss2_pillar_call_p2.png"))
        self.fall_sprite = pico2d.load_image(str(SPRITE_DIRECTORY / "phase2" / "boss2_fall_p2.png"))
        self.pillar_cooldown = float("inf")   # 2페이즈가 되면 PILLAR_FIRST_DELAY_P2
        self.pillar_state = None      # None / "call" / "wait" / "on" / "fall"
        self.pillar_elapsed = 0.0
        self.pillar = None            # 지금 올라서 있는 기둥
        self.pillar_requests = 0      # ingame_mode가 기둥을 솟아오르게 할 횟수 (consume_pillar_request)
        self.height = 0.0             # 기둥 위 높이 (그림만 위로)
        self.hop_timer = 0.0
        self.rain_gap = 0.0
        self.fall_from = 0.0          # 떨어지기 시작한 높이
        self.fall_damage_due = 0
        self.death_elapsed = 0.0
        self.death_sprites = {
            1: pico2d.load_image(str(SPRITE_DIRECTORY / "boss2_death.png")),
            2: pico2d.load_image(str(SPRITE_DIRECTORY / "phase2" / "boss2_death_p2.png")),
        }
        self.summon_sprite = pico2d.load_image(str(SPRITE_DIRECTORY / "phase2" / "boss2_summon_p2.png"))
        self.phase2_sprites = {
            name: pico2d.load_image(str(SPRITE_DIRECTORY / "phase2" / f"boss2_{name}_p2.png"))
            for name in PHASE2_SPRITES
        }

    # ---------- 기술 사용 (이동 금지) ----------
    def start_skill(self):
        """기술(공격 패턴)을 시작할 때 호출: 끝날 때까지 보스가 멈춘다."""
        self.using_skill = True
        self.moving = False

    def end_skill(self, start_gap=True):
        """start_gap=False: 백스텝처럼 '패턴 사이 공백'을 새로 시작하지 않는 이동 기술."""
        self.using_skill = False
        if start_gap:
            self.skill_gap = BOSS2_SKILL_GAP

    # ---------- 크기 ----------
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
    def collision_radius(self):
        return BOSS2_COLLISION_RADIUS * self.sprite_scale

    @property
    def damage_rate(self):
        """플레이어가 받는 피해 배율 (2페이즈 1.4배)."""
        return PHASE2_DAMAGE_RATE if self.phase == 2 else 1.0

    @property
    def foot_position(self):
        """피격·충돌 판정 기준점 (발)."""
        return self.x, self.y

    # ---------- 체력 ----------
    @property
    def is_dead(self):
        return self.hp <= 0

    @property
    def is_airborne(self):
        """기둥 위에 있거나 떨어지는 중이면 공중 (플레이어 공격·폭탄·몸 충돌 없음)."""
        return self.height > 0

    @property
    def sort_y(self):
        """그릴 때 정렬용 y: 기둥 위에 있으면 기둥보다 조금 앞 (기둥 위에 그려지게)."""
        return self.y - (PILLAR_TOP_FORWARD if self.height > 0 else 0)

    # ---------- 쓰러짐 (죽은 뒤 ingame_mode가 update_death를 부름) ----------
    @property
    def death_done(self):
        """쓰러지는 동작과 흐려지기까지 끝남 -> 화면에서 사라지고 포털이 나옴."""
        return self.death_elapsed >= DEATH_TOTAL_TIME

    def _death_alpha(self):
        fade_start = DEATH_TOTAL_TIME - DEATH_FADE_TIME
        return max(0.0, min(1.0, 1 - (self.death_elapsed - fade_start) / DEATH_FADE_TIME))

    def update_death(self, delta_time):
        if self.death_elapsed == 0:
            sound.play(DEATH_SOUND)
        self.death_elapsed += delta_time
        for dust in self.dusts:
            dust[2] += delta_time
        self.dusts = [d for d in self.dusts if d[2] < DUST_FRAME_COUNT / DUST_FPS]
        for zone in self.rain_zones:
            zone.update(delta_time)

    def _death_frame(self):
        return min(DEATH_FRAME_COUNT - 1, int(self.death_elapsed * DEATH_FPS))

    def consume_pillar_request(self):
        requests, self.pillar_requests = self.pillar_requests, 0
        return requests

    def consume_fall_damage(self):
        damage, self.fall_damage_due = self.fall_damage_due, 0
        return damage

    def take_damage(self, amount):
        """피해를 주고, 실제로 깎인 체력을 돌려준다 (이미 죽었거나 기둥 소환 중이면 0)."""
        if self.is_dead or self.casting == "summon":
            return 0
        dealt = min(self.hp, amount)
        self.hp -= dealt
        if self.is_dead:
            # 쓰러지면 시전·화살비를 모두 멈춤 (기둥 위였으면 바닥으로)
            self.pillar_state = None
            self.pillar = None
            self.height = 0.0
            self.casting = None
            self.end_skill()
            self.rain_zones.clear()
            self.arrows.clear()
        return dealt

    # ---------- 스킬 ----------
    def _update_skills(self, player, delta_time):
        self.rain_cooldown = max(0.0, self.rain_cooldown - delta_time)
        self.spread_cooldown = max(0.0, self.spread_cooldown - delta_time)
        self.snipe_cooldown = max(0.0, self.snipe_cooldown - delta_time)
        self.backstep_cooldown = max(0.0, self.backstep_cooldown - delta_time)
        self.pillar_cooldown = max(0.0, self.pillar_cooldown - delta_time)
        for dust in self.dusts:
            dust[2] += delta_time
        self.dusts = [d for d in self.dusts if d[2] < DUST_FRAME_COUNT / DUST_FPS]
        self.skill_gap = max(0.0, self.skill_gap - delta_time)
        for zone in self.rain_zones:
            zone.update(delta_time, player.hitbox_center)
        self.rain_zones = [
            zone for zone in self.rain_zones if not zone.done or zone.ticks_due
        ]
        for arrow in self.arrows:
            arrow.update(delta_time)
        self.arrows = [arrow for arrow in self.arrows if arrow.alive]

        if self.casting == "summon":
            self._update_summon(delta_time)
        elif (
            self.phase == 1
            and not self.using_skill
            and self.hp <= self.max_hp * PHASE2_HP_RATIO
        ):
            self._enter_phase2()          # 쓰던 기술이 끝나면 바로 2페이즈 (하늘로 쏘는 동작·'쾅' 소리 없이)
        elif self.pillar_state is not None:
            self._update_pillar_skill(player, delta_time)
        elif self.casting == "rain":
            self._update_rain_cast(player, delta_time)
        elif self.casting == "spread":
            self._update_spread_cast(player, delta_time)
        elif self.casting == "snipe":
            self._update_snipe_cast(player, delta_time)
        elif self.casting == "backstep":
            self._update_backstep(delta_time)
        elif not self.using_skill and self._backstep_wanted(player):
            # 백스텝은 패턴 사이 공백과 상관없이 발동 (거리 유지용 이동 기술)
            self._start_backstep(player)
        elif not self.using_skill and self.skill_gap == 0:
            self._choose_skill(player)

    # ---------- 스킬 5. 기둥 ----------
    def _start_pillar_skill(self, player):
        foot_x, foot_y = player.hitbox_center
        self._face(foot_x - self.x, foot_y - self.y)
        self.start_skill()
        self.pillar_state = "call"
        self.pillar_elapsed = 0.0
        self.pillar_cooldown = PILLAR_COOLDOWN
        self.pillar_called = False

    def _standing_pillars(self, exclude=None):
        return [p for p in self.obstacles if getattr(p, "alive", False) and p is not exclude]

    def _teleport_to(self, pillar):
        """기둥 위로 순간 이동: 떠난 자리와 도착한 기둥 위에 먼지."""
        if self.height == 0:
            self.dusts.append([self.x, self.y, 0.0])
        self.pillar = pillar
        self.x, self.y = pillar.x, pillar.y
        self.height = pillar.top()[1] - pillar.y
        self.dusts.append([self.x, self.y + self.height, 0.0])
        self.hop_timer = PILLAR_HOP_INTERVAL
        sound.play(TELEPORT_SOUND)

    def _update_pillar_skill(self, player, delta_time):
        self.start_skill()                 # 기둥 스킬 내내 걷지 않음
        self.pillar_elapsed += delta_time
        foot_x, foot_y = player.hitbox_center
        if self.pillar_state == "call":
            frame = self.pillar_elapsed * PILLAR_CALL_FPS
            if not self.pillar_called and frame >= PILLAR_CALL_FRAME:
                self.pillar_called = True
                self.pillar_requests += 1      # ingame_mode가 기둥을 솟아오르게 함
                sound.play(PHASE2_SOUND)
            if frame >= PILLAR_CALL_FRAME_COUNT:
                self.pillar_state = "wait"
                self.pillar_elapsed = 0.0
        elif self.pillar_state == "wait":
            if self.pillar_elapsed >= PILLAR_RISE_WAIT:
                pillars = self._standing_pillars()
                if not pillars:                # 솟을 자리가 없었으면 그냥 끝
                    self._end_pillar_skill()
                    return
                self._teleport_to(random.choice(pillars))
                self.pillar_state = "on"
                self.pillar_elapsed = 0.0
                self.rain_gap = 0.0
        elif self.pillar_state == "on":
            if self.pillar is None or not self.pillar.alive:
                self._start_fall()             # 서 있던 기둥이 부서짐
                return
            self._face(foot_x - self.x, foot_y - self.y)
            self.hop_timer -= delta_time
            if self.hop_timer <= 0:
                others = self._standing_pillars(exclude=self.pillar)
                if others:
                    self._teleport_to(random.choice(others))
                else:
                    self.hop_timer = PILLAR_HOP_INTERVAL   # 남은 기둥이 없으면 그대로
            if self.casting == "rain":
                self._update_rain_cast(player, delta_time)
                if self.casting is None:
                    self.rain_gap = PILLAR_RAIN_GAP
            else:
                self.rain_gap = max(0.0, self.rain_gap - delta_time)
                if self.rain_gap == 0 and not self.rain_zones:
                    self._start_rain_cast()    # 기둥 위에서 레인 샤워 (쿨타임과 상관없이 계속)
        elif self.pillar_state == "fall":
            self._update_fall(delta_time)

    def _start_fall(self):
        self.casting = None                    # 쏘던 레인 샤워 동작은 멈춤 (이미 내리는 비는 계속)
        self.pillar_state = "fall"
        self.pillar_elapsed = 0.0
        self.fall_from = self.height
        self.fall_landed = False
        self.pillar = None
        self.y -= FALL_LAND_FORWARD * self.map_scale + self.collision_radius   # 기둥 앞쪽으로 떨어짐

    def _update_fall(self, delta_time):
        t = self.pillar_elapsed
        if t < FALL_DROP_TIME:
            u = t / FALL_DROP_TIME
            self.height = self.fall_from * (1 - u * u)       # 점점 빨라지며 떨어짐
            return
        if not self.fall_landed:
            self.fall_landed = True
            self.height = 0.0
            self.fall_damage_due += FALL_DAMAGE              # 땅에 닿는 순간 2000 (ingame_mode가 적용)
            self.dusts.append([self.x, self.y, 0.0])
            sound.play(FALL_SOUND)
            self._resolve_world_collision()
        if t >= FALL_DROP_TIME + FALL_LIE_TIME + FALL_GETUP_TIME:
            self._end_pillar_skill()

    def _end_pillar_skill(self):
        self.pillar_state = None
        self.pillar = None
        self.height = 0.0
        self.casting = None
        self.end_skill()

    def _fall_frame(self):
        t = self.pillar_elapsed
        if t < FALL_DROP_TIME:
            return min(3, int(t / FALL_DROP_TIME * 4))
        t -= FALL_DROP_TIME
        if t < FALL_LIE_TIME:
            return 4 + int(t * FALL_LIE_FPS) % 4
        t -= FALL_LIE_TIME
        return min(FALL_FRAME_COUNT - 1, 8 + int(t / FALL_GETUP_TIME * 2))

    # ---------- 2페이즈: 기둥 소환 ----------
    def _enter_phase2(self):
        """2페이즈로: 그림만 2페이즈로 바꾸고 기둥 스킬 쿨타임 시작 (하늘로 쏘는 소환 동작과 '쾅' 소리는 기둥 스킬에서만)."""
        self.phase = 2
        self.pillars_called = True
        self.pillar_cooldown = PILLAR_FIRST_DELAY_P2
        for name, image in self.phase2_sprites.items():
            setattr(self, f"{name}_sprite", image)

    def _start_summon(self, player):
        foot_x, foot_y = player.hitbox_center
        self._face(foot_x - self.x, foot_y - self.y)
        self.start_skill()
        self.casting = "summon"
        self.cast_elapsed = 0.0

    def _update_summon(self, delta_time):
        self.cast_elapsed += delta_time
        frame = self.cast_elapsed * SUMMON_FPS
        if not self.pillars_called and frame >= SUMMON_CALL_FRAME:
            self.pillars_called = True     # 변신 완료 (기둥은 기둥 스킬에서)
            sound.play(PHASE2_SOUND)
            self.phase = 2
            self.pillar_cooldown = PILLAR_FIRST_DELAY_P2
            for name, image in self.phase2_sprites.items():
                setattr(self, f"{name}_sprite", image)
        if frame >= SUMMON_FRAME_COUNT:
            self.casting = None
            self.end_skill()

    # ---------- 스킬 4. 백스텝 ----------
    def _backstep_wanted(self, player):
        if self.backstep_cooldown > 0:
            return False
        foot_x, foot_y = player.hitbox_center
        distance = math.hypot(foot_x - self.x, foot_y - self.y)
        return distance < BACKSTEP_TRIGGER_RANGE * self.map_scale

    def _backstep_landing_ok(self, x, y):
        radius = self.collision_radius
        if self.floor_bounds is not None:
            left, bottom, right, top = self.floor_bounds
            if not (left + radius <= x <= right - radius and bottom + radius <= y <= top - radius):
                return False
        for obstacle in self.obstacles:
            push_x, push_y = push_circle_out_of_box(x, y, radius, obstacle.get_bb())
            if push_x or push_y:
                return False
        return True

    def _start_backstep(self, player):
        foot_x, foot_y = player.hitbox_center
        away = math.atan2(self.y - foot_y, self.x - foot_x)   # 플레이어 반대쪽
        distance = BACKSTEP_DISTANCE * self.map_scale
        target = None
        for side in BACKSTEP_SIDE_ANGLES:                      # 뒤가 막히면 비스듬히, 그다음 옆으로
            angle = away + math.radians(side)
            x = self.x + math.cos(angle) * distance
            y = self.y + math.sin(angle) * distance
            if self._backstep_landing_ok(x, y):
                target = (x, y)
                break
        self.backstep_cooldown = BACKSTEP_COOLDOWN_P2 if self.phase == 2 else BACKSTEP_COOLDOWN
        if target is None:
            # 물러날 곳이 없으면 바로 스프레드 애로우 (쿨타임이 돌았으면)
            if self.spread_cooldown == 0 and self.skill_gap == 0:
                self._start_spread_cast(player)
                self.last_skill = "spread"
            return
        self.start_skill()
        self.casting = "backstep"
        self.cast_elapsed = 0.0
        self.backstep_from = (self.x, self.y)
        self.backstep_to = target
        self._face(foot_x - self.x, foot_y - self.y)           # 플레이어를 바라본 채 뒤로 뜀
        self._dust_flag = 0

    def _update_backstep(self, delta_time):
        self.cast_elapsed += delta_time
        frame = self.cast_elapsed * BACKSTEP_FPS
        air = (frame - BACKSTEP_AIR_START) / (BACKSTEP_AIR_END - BACKSTEP_AIR_START)
        air = min(1.0, max(0.0, air))
        from_x, from_y = self.backstep_from
        to_x, to_y = self.backstep_to
        self.x = from_x + (to_x - from_x) * air
        self.y = from_y + (to_y - from_y) * air
        if self._dust_flag == 0 and frame >= BACKSTEP_AIR_START:
            self.dusts.append([from_x, from_y, 0.0])          # 도약 먼지
            self._dust_flag = 1
        if self._dust_flag == 1 and frame >= BACKSTEP_AIR_END:
            self.dusts.append([to_x, to_y, 0.0])              # 착지 먼지
            self._dust_flag = 2
        if frame >= BACKSTEP_FRAME_COUNT:
            self.casting = None
            self.end_skill(start_gap=False)

    def _choose_skill(self, player):
        """쿨타임이 끝난 기술 중에서 무작위로 고른다. 같은 패턴은 연달아 쓰지 않는다
        (쓸 수 있는 게 그것뿐이면 예외)."""
        ready = []
        if self.rain_cooldown == 0:
            ready.append("rain")
        if self.spread_cooldown == 0:
            ready.append("spread")
        if self.snipe_cooldown == 0:
            ready.append("snipe")
        if self.phase == 2 and self.pillar_cooldown == 0:
            ready.append("pillar")
        if len(ready) > 1 and self.last_skill in ready:
            ready.remove(self.last_skill)
        if not ready:
            return
        skill = random.choice(ready)
        if skill == "rain":
            self._start_rain_cast()
        elif skill == "pillar":
            self._start_pillar_skill(player)
        elif skill == "spread":
            self._start_spread_cast(player)
        else:
            self._start_snipe_cast(player)
        self.last_skill = skill

    def _start_spread_cast(self, player):
        self.start_skill()             # 쏘는 동안 멈춤
        self.casting = "spread"
        self.cast_elapsed = 0.0
        self.spread_fired_at = None
        self.spread_volleys = 0        # 쏜 횟수 (2페이즈 세 번)
        self.spread_cooldown = SPREAD_COOLDOWN
        foot_x, foot_y = player.hitbox_center
        dx, dy = foot_x - self.x, foot_y - self.y
        self.spread_angle = math.atan2(dy, dx)   # 예고 시작 순간 방향으로 고정
        self._face(dx, dy)

    def _spread_angles(self):
        step = math.radians(SPREAD_TOTAL_ANGLE) / (SPREAD_ARROW_COUNT - 1)
        middle = (SPREAD_ARROW_COUNT - 1) / 2
        return [self.spread_angle + (i - middle) * step for i in range(SPREAD_ARROW_COUNT)]

    def _update_spread_cast(self, player, delta_time):
        self.cast_elapsed += delta_time
        if self.spread_fired_at is None and self.cast_elapsed >= SPREAD_WARNING_DURATION:
            self._fire_spread(player)
            self.spread_fired_at = self.cast_elapsed
            self.spread_volleys += 1
        if self.spread_fired_at is not None:
            recover_frames = (self.cast_elapsed - self.spread_fired_at) * SPREAD_RECOVER_FPS
            if recover_frames >= SPREAD_FRAME_COUNT - SPREAD_FIRE_FRAME:
                volleys = SPREAD_VOLLEYS_P2 if self.phase == 2 else 1
                if self.spread_volleys < volleys:
                    # 2페이즈: 다시 플레이어 쪽으로 예고선을 띄우고 한 번 더
                    self.cast_elapsed = 0.0
                    self.spread_fired_at = None
                    foot_x, foot_y = player.hitbox_center
                    dx, dy = foot_x - self.x, foot_y - self.y
                    self.spread_angle = math.atan2(dy, dx)
                    self._face(dx, dy)
                    return
                self.casting = None
                self.end_skill()

    def _fire_spread(self, player):
        start_height = BOW_HEIGHT * self.sprite_scale
        end_height = player.y - player.hitbox_center[1]   # 플레이어 몸 가운데 높이
        for angle in self._spread_angles():
            self.arrows.append(Arrow(
                self.x, self.y, angle, round(SPREAD_DAMAGE * self.damage_rate), self.map_scale,
                start_height, end_height,
                obstacles=self.obstacles, floor_bounds=self.floor_bounds,
            ))

    def _aim_at(self, player):
        foot_x, foot_y = player.hitbox_center
        dx, dy = foot_x - self.x, foot_y - self.y
        self.snipe_angle = math.atan2(dy, dx)
        self._face(dx, dy)

    def _start_snipe_cast(self, player):
        self.start_skill()             # 쏘는 동안 멈춤
        self.casting = "snipe"
        self.cast_elapsed = 0.0
        self.snipe_shots_fired = 0
        self.snipe_final_start = None  # 2페이즈 4발째 차징을 시작한 때
        self.snipe_cooldown = SNIPE_COOLDOWN
        self._aim_at(player)

    def _update_snipe_cast(self, player, delta_time):
        self.cast_elapsed += delta_time
        if self.cast_elapsed < SNIPE_CHARGE_DURATION:
            self._aim_at(player)       # 차징 동안 조준선이 플레이어를 따라다님
        first_shot_at = SNIPE_CHARGE_DURATION + SNIPE_LOCK_DURATION
        if self.snipe_shots_fired == 2 and self.cast_elapsed < first_shot_at + SNIPE_SHOT_TIMES[2] - SNIPE_THIRD_LOCK:
            self._aim_at(player)       # 3발째: 2발째 뒤 예고선이 플레이어를 따라다니다 쏘기 직전 고정
        while self.snipe_shots_fired < len(SNIPE_SHOT_TIMES):
            index = self.snipe_shots_fired
            if self.cast_elapsed < first_shot_at + SNIPE_SHOT_TIMES[index]:
                break
            self._fire_snipe(player, SNIPE_DAMAGES[index])
            self.snipe_shots_fired += 1
            self.snipe_last_shot_at = self.cast_elapsed
        fire_done = (
            self.cast_elapsed - self.snipe_last_shot_at
            >= SNIPE_FIRE_FRAME_COUNT / SNIPE_FIRE_FPS
        )
        if self.phase == 2 and self.snipe_shots_fired == len(SNIPE_SHOT_TIMES) and fire_done:
            # 2페이즈: 3발 뒤 다시 약 2초 차징해 4발째 (3발째 피해의 1.5배)
            if self.snipe_final_start is None:
                self.snipe_final_start = self.cast_elapsed
            t = self.cast_elapsed - self.snipe_final_start
            if t < SNIPE_FINAL_CHARGE:
                self._aim_at(player)       # 차징 동안 선이 다시 따라다님
            elif t >= SNIPE_FINAL_CHARGE + SNIPE_LOCK_DURATION:
                self._fire_snipe(player, SNIPE_FINAL_DAMAGE)
                self.snipe_shots_fired += 1
                self.snipe_last_shot_at = self.cast_elapsed
            return
        shots = len(SNIPE_SHOT_TIMES) + (1 if self.phase == 2 else 0)
        if self.snipe_shots_fired >= shots and fire_done:
            self.casting = None
            self.end_skill()

    def _fire_snipe(self, player, damage):
        self.arrows.append(Arrow(
            self.x, self.y, self.snipe_angle, round(damage * self.damage_rate), self.map_scale,
            BOW_HEIGHT * self.sprite_scale,
            player.y - player.hitbox_center[1],
            obstacles=self.obstacles, floor_bounds=self.floor_bounds,
            speed=SNIPE_ARROW_SPEED, max_distance=SNIPE_ARROW_RANGE,
            kind="snipe",
        ))

    @property
    def _snipe_final_charging(self):
        return self.snipe_final_start is not None and self.snipe_shots_fired == len(SNIPE_SHOT_TIMES)

    def _snipe_sprite_and_frame(self):
        charging = self.snipe_shots_fired == 0 or self._snipe_final_charging
        if charging:
            t = self.cast_elapsed - (self.snipe_final_start if self._snipe_final_charging else 0.0)
            intro = SNIPE_CHARGE_INTRO_FRAMES / SNIPE_CHARGE_INTRO_FPS
            if t < intro:
                frame = int(t * SNIPE_CHARGE_INTRO_FPS)
            else:
                frame = SNIPE_CHARGE_LOOP_START + int(
                    (t - intro) * SNIPE_CHARGE_LOOP_FPS
                ) % SNIPE_CHARGE_LOOP_COUNT
            return self.snipe_charge_sprite, frame
        frame = min(
            SNIPE_FIRE_FRAME_COUNT - 1,
            int((self.cast_elapsed - self.snipe_last_shot_at) * SNIPE_FIRE_FPS),
        )
        return self.snipe_fire_sprite, frame

    def _spread_frame(self):
        if self.spread_fired_at is None:
            # 예고 동안 0~3 당기고 3에서 멈춤
            return min(3, int(self.cast_elapsed / SPREAD_WARNING_DURATION * 4))
        recover = int((self.cast_elapsed - self.spread_fired_at) * SPREAD_RECOVER_FPS)
        return min(SPREAD_FRAME_COUNT - 1, SPREAD_FIRE_FRAME + recover)

    def _start_rain_cast(self):
        self.start_skill()             # 시전하는 동안 멈춤
        self.casting = "rain"
        self.cast_elapsed = 0.0
        self.rain_zone_spawned = False
        self.rain_lower_time = None
        self.rain_cooldown = RAIN_COOLDOWN

    def _update_rain_cast(self, player, delta_time):
        self.cast_elapsed += delta_time
        frame = int(self.cast_elapsed * RAIN_SHOT_ANIMATION_FPS)
        if not self.rain_zone_spawned and frame >= RAIN_SHOT_ZONE_FRAME:
            # 쏘는 순간 플레이어가 있던 자리에 원 고정
            foot_x, foot_y = player.hitbox_center
            zone = RainZone(foot_x, foot_y, self.map_scale)
            if self.phase == 2:
                zone.follow_speed = player.base_walk_speed * RAIN_FOLLOW_RATE
            self.rain_zones.append(zone)
            self.rain_zone_spawned = True
            self.rain_lower_time = None
        if self.rain_zone_spawned and self.rain_lower_time is None and not self.rain_zones:
            # 화살비가 끝남 -> 활을 내리는 프레임 한 번 보여 주고 시전 끝
            self.rain_lower_time = self.cast_elapsed
        if (
            self.rain_lower_time is not None
            and self.cast_elapsed - self.rain_lower_time
            >= 1 / RAIN_SHOT_ANIMATION_FPS
        ):
            self.casting = None
            self.end_skill()           # 비가 다 내린 뒤에야 다시 걸음

    def _rain_shot_frame(self):
        """시전 모션 프레임: 당김 0~3 -> 비가 끝날 때까지 발사 4~8 반복 -> 내림 9."""
        if self.rain_lower_time is not None:
            return RAIN_SHOT_LOWER_FRAME
        frame = int(self.cast_elapsed * RAIN_SHOT_ANIMATION_FPS)
        if frame < RAIN_SHOT_LOOP_START:
            return frame
        loop_length = RAIN_SHOT_LOOP_END - RAIN_SHOT_LOOP_START + 1
        return RAIN_SHOT_LOOP_START + (frame - RAIN_SHOT_LOOP_START) % loop_length

    # ---------- 이동 ----------
    def update(self, player, delta_time):
        self.animation_time += delta_time
        self.moving = False
        self._update_skills(player, delta_time)
        target_x, target_y = player.hitbox_center
        dx, dy = target_x - self.x, target_y - self.y
        distance = math.hypot(dx, dy)
        if distance > 0 and not self.using_skill:
            self._face(dx, dy)
            keep_min = BOSS2_KEEP_MIN * self.map_scale
            keep_max = BOSS2_KEEP_MAX * self.map_scale
            if distance < keep_min:
                step_sign = -1           # 뒷걸음질 (플레이어를 바라본 채)
                limit = keep_min - distance
            elif distance > keep_max:
                step_sign = 1            # 다가감
                limit = distance - keep_max
            else:
                step_sign = 0
                limit = 0
            if step_sign:
                speed = BOSS2_RETREAT_SPEED if step_sign < 0 else BOSS2_MOVE_SPEED
                step = min(speed * self.map_scale * delta_time, limit)
                old_x, old_y = self.x, self.y
                self.x += dx / distance * step * step_sign
                self.y += dy / distance * step * step_sign
                self._resolve_world_collision()
                self.moving = math.hypot(self.x - old_x, self.y - old_y) > 0.01
        if self.moving:
            self.walk_animation_time += delta_time
        else:
            self.walk_animation_time = 0.0

    def _face(self, dx, dy):
        if abs(dx) > abs(dy):
            self.direction = dirs.RIGHT if dx > 0 else dirs.LEFT
        else:
            self.direction = dirs.UP if dy > 0 else dirs.DOWN

    def _resolve_world_collision(self):
        radius = self.collision_radius
        for obstacle in self.obstacles:
            push_x, push_y = push_circle_out_of_box(
                self.x, self.y, radius, obstacle.get_bb()
            )
            self.x += push_x
            self.y += push_y
        if self.floor_bounds is not None:
            left, bottom, right, top = self.floor_bounds
            self.x = min(max(self.x, left + radius), right - radius)
            self.y = min(max(self.y, bottom + radius), top - radius)

    # ---------- 그리기 ----------
    def draw(self, camera_x=0, camera_y=0):
        scale = self.sprite_scale
        if self.is_dead:
            if self.death_done:
                return
            sprite = self.death_sprites[self.phase]
            sprite.opacify(self._death_alpha())
            sprite.clip_draw(
                self._death_frame() * FRAME_WIDTH, dirs.DOWN * FRAME_HEIGHT,   # 보던 방향과 상관없이 정면
                FRAME_WIDTH, FRAME_HEIGHT,
                self.x - camera_x, self.y + (FOOT_Y - FRAME_HEIGHT / 2) * scale - camera_y,
                FRAME_WIDTH * scale, FRAME_HEIGHT * scale,
            )
            sprite.opacify(1.0)
            return
        if self.casting == "summon":
            sprite = self.summon_sprite
            frame = min(SUMMON_FRAME_COUNT - 1, int(self.cast_elapsed * SUMMON_FPS))
        elif self.pillar_state == "fall":
            sprite, frame = self.fall_sprite, self._fall_frame()
        elif self.pillar_state == "call":
            sprite = self.pillar_call_sprite
            frame = min(PILLAR_CALL_FRAME_COUNT - 1, int(self.pillar_elapsed * PILLAR_CALL_FPS))
        elif self.casting == "rain":
            sprite = self.rain_shot_sprite
            frame = self._rain_shot_frame()
        elif self.casting == "spread":
            sprite = self.shoot_sprite
            frame = self._spread_frame()
        elif self.casting == "snipe":
            sprite, frame = self._snipe_sprite_and_frame()
        elif self.casting == "backstep":
            sprite = self.backstep_sprite
            frame = min(BACKSTEP_FRAME_COUNT - 1, int(self.cast_elapsed * BACKSTEP_FPS))
        elif self.moving:
            sprite = self.walk_sprite
            frame = (
                int(self.walk_animation_time * WALK_ANIMATION_FPS)
                % WALK_FRAME_COUNT
            )
        else:
            sprite = self.idle_sprite
            frame = (
                int(self.animation_time * IDLE_ANIMATION_FPS)
                % IDLE_FRAME_COUNT
            )
        # 칸 가운데는 발보다 (118 - 64)px 위
        center_y = self.y + self.height + (FOOT_Y - FRAME_HEIGHT / 2) * scale
        sprite.clip_draw(
            frame * FRAME_WIDTH,
            self.direction * FRAME_HEIGHT,
            FRAME_WIDTH,
            FRAME_HEIGHT,
            self.x - camera_x,
            center_y - camera_y,
            FRAME_WIDTH * scale,
            FRAME_HEIGHT * scale,
        )

    def draw_ground_effects(self, camera_x=0, camera_y=0):
        for zone in self.rain_zones:
            zone.draw_ground(camera_x, camera_y)
        scale = self.sprite_scale
        for x, y, age in self.dusts:
            frame = min(DUST_FRAME_COUNT - 1, int(age * DUST_FPS))
            self.dust_image.clip_draw_to_origin(
                frame * DUST_WIDTH, 0, DUST_WIDTH, DUST_HEIGHT,
                x - DUST_ANCHOR_X * scale - camera_x,
                y - scale - camera_y,
                DUST_WIDTH * scale, DUST_HEIGHT * scale,
            )
        if self.casting == "spread" and self.spread_fired_at is None:
            self._draw_spread_warning(camera_x, camera_y)
        if self.casting == "snipe" and (self.snipe_shots_fired < 3 or self._snipe_final_charging):
            self._draw_snipe_line(camera_x, camera_y)

    def _draw_snipe_line(self, camera_x, camera_y):
        """스나이핑 조준선 (바닥, 보스 발에서 시작). 차징 동안 흐리게 따라다니고, 고정되면 밝아짐.
        1·2발은 같은 선, 2발째를 쏜 뒤에는 3발째 예고선이 다시 흐리게 플레이어를 따라다니다 쏘기 0.15초 전에 밝아짐."""
        locked = self.cast_elapsed >= SNIPE_CHARGE_DURATION
        if self.snipe_shots_fired == 2:   # 3발째 예고: 따라다니다 쏘기 0.15초 전에 밝아짐
            third_at = SNIPE_CHARGE_DURATION + SNIPE_LOCK_DURATION + SNIPE_SHOT_TIMES[2]
            locked = self.cast_elapsed >= third_at - SNIPE_THIRD_LOCK
        if self._snipe_final_charging:    # 4발째: 다시 흐린 선 -> 고정되면 밝아짐
            locked = self.cast_elapsed - self.snipe_final_start >= SNIPE_FINAL_CHARGE
        bottom = AIM_LINE_LOCKED_BOTTOM if locked else AIM_LINE_WARNING_BOTTOM
        length = SNIPE_ARROW_RANGE * self.map_scale
        thickness = AIM_LINE_HEIGHT * EFFECT_SCALE * self.map_scale
        self.aim_line_image.clip_composite_draw(
            0, bottom, AIM_LINE_WIDTH, AIM_LINE_HEIGHT,
            self.snipe_angle, "",
            self.x + math.cos(self.snipe_angle) * length / 2 - camera_x,
            self.y + math.sin(self.snipe_angle) * length / 2 - camera_y,
            length, thickness,
        )

    def _draw_spread_warning(self, camera_x, camera_y):
        """바닥에 부채꼴 예고선 10줄 (보스 발에서 시작, 화살이 실제로 지나갈 선)."""
        locked = self.cast_elapsed >= SPREAD_WARNING_DURATION - SPREAD_LOCK_DURATION
        bottom = AIM_LINE_LOCKED_BOTTOM if locked else AIM_LINE_WARNING_BOTTOM
        length = ARROW_RANGE * self.map_scale
        thickness = AIM_LINE_HEIGHT * EFFECT_SCALE * self.map_scale
        for angle in self._spread_angles():
            self.aim_line_image.clip_composite_draw(
                0, bottom, AIM_LINE_WIDTH, AIM_LINE_HEIGHT,
                angle, "",
                self.x + math.cos(angle) * length / 2 - camera_x,
                self.y + math.sin(angle) * length / 2 - camera_y,
                length, thickness,
            )

    def draw_air_effects(self, camera_x=0, camera_y=0):
        for zone in self.rain_zones:
            zone.draw_arrows(camera_x, camera_y)
        for arrow in self.arrows:
            arrow.draw(camera_x, camera_y)
