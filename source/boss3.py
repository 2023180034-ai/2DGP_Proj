"""보스 3 (드래곤)

지금 구현된 것: 대기·걷기(플레이어 쪽으로 다가감, 바라봄), 체력과 피격, 몸 충돌,
               스킬 1. 파이어 볼, 스킬 2. 파이어 브레스 (기술을 쓰는 동안은 멈춤)
아직 없는 것: 스킬 3~5, 2페이즈.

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
BOSS3_SKILL_GAP = 4.0            # 기술이 끝나고 다음 기술까지 최소 간격 (보스2와 같음)

with open(SPRITE_DIRECTORY / "mouth_positions.json", encoding="utf-8") as _file:
    MOUTH_POSITIONS = json.load(_file)   # 칸 안 입 위치 (그림 위 기준)
_MOUTH_KEY = {dirs.DOWN: "down", dirs.LEFT: "left", dirs.RIGHT: "right", dirs.UP: "up"}


class Fireball:
    """날아가는 불덩이 -> 폭발 -> 불 장판. 착탄 지점 (tx, ty) 바닥 좌표."""

    images = {}

    def __init__(self, start_x, start_y, target_x, target_y, map_scale):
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
        self.elapsed = 0.0
        self.exploded_at = None
        self.explosion_hit_done = False
        self.next_tick = None
        self.ticks_due = 0
        self.crater_made = False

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
            < FIRE_FLOOR_DURATION - FIREBALL_TIME_EPSILON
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
            end = self.exploded_at + FIRE_FLOOR_DURATION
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
        return False  # 아직 나는 상태가 없음

    def take_damage(self, amount):
        """피해를 받고, 실제로 깎인 체력을 돌려준다 (이미 죽었으면 0)."""
        if self.is_dead:
            return 0
        dealt = min(self.hp, amount)
        self.hp -= dealt
        if self.is_dead:
            self.casting = None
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
        if not self.casting:
            self.skill_gap = max(0.0, self.skill_gap - delta_time)
        if self.casting == "fireball":
            self._update_fireball_cast(player, delta_time)
        elif self.casting == "breath":
            self._update_breath_cast(player, delta_time)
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
                BOSS3_MOVE_SPEED * self.movement_scale * delta_time, gap - stop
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
            if fireball.exploded_at is not None and not fireball.crater_made:
                fireball.crater_made = True
                self.craters.append((fireball.x, fireball.y))
                del self.craters[:-MAX_CRATERS]
        self.fireballs = [
            f for f in self.fireballs if not f.done or f.ticks_due
        ]

    def _start_fireball_cast(self, player):
        foot_x, foot_y = player.hitbox_center
        self._face(foot_x - self.x, foot_y - self.y)
        self.casting = "fireball"
        self.cast_elapsed = 0.0
        self.fireball_fired = False
        self.fireball_cooldown = FIREBALL_COOLDOWN

    def _update_fireball_cast(self, player, delta_time):
        self.cast_elapsed += delta_time
        frame = int(self.cast_elapsed * FIREBALL_CAST_FPS)
        if not self.fireball_fired and frame >= FIREBALL_FIRE_FRAME:
            self.fireball_fired = True
            mouth_x, mouth_y = self.mouth_position("fireball", FIREBALL_FIRE_FRAME)
            target_x, target_y = player.hitbox_center   # 쏘는 순간 플레이어 발밑
            self.fireballs.append(
                Fireball(mouth_x, mouth_y, target_x, target_y, self.map_scale)
            )
        if frame >= FIREBALL_CAST_FRAME_COUNT:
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
        if len(ready) > 1 and self.last_skill in ready:
            ready.remove(self.last_skill)
        if not ready:
            return
        skill = random.choice(ready)
        if skill == "fireball":
            self._start_fireball_cast(player)
        else:
            self._start_breath_cast(player)
        self.last_skill = skill

    def _end_skill(self):
        self.casting = None
        self.skill_gap = BOSS3_SKILL_GAP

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
            step = BOSS3_MOVE_SPEED * self.movement_scale * delta_time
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
        self.breath_cooldown = BREATH_COOLDOWN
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

    def _update_breath_cast(self, player, delta_time):
        self.cast_elapsed += delta_time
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
        width = 2 * FIREBALL_RADIUS_X * self.map_scale / CRATER_HOLE_RATIO_W
        height = width * self.crater_image.h / self.crater_image.w
        for x, y in self.craters:
            self.crater_image.draw(x - camera_x, y - camera_y, width, height)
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
        """날아가는 불덩이·폭발·브레스 불길 (캐릭터보다 나중에)."""
        for fireball in self.fireballs:
            fireball.draw_air(camera_x, camera_y)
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
        if self.casting == "fireball":
            sprite = self.fireball_sprite
            frame = min(
                FIREBALL_CAST_FRAME_COUNT - 1,
                int(self.cast_elapsed * FIREBALL_CAST_FPS),
            )
        elif self.casting == "breath":
            sprite = self.breath_sprite
            frame = self._breath_frames()[0]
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
            self.y + (FRAME_HEIGHT / 2 - FOOT_FROM_BOTTOM) * scale - camera_y,
            FRAME_WIDTH * scale,
            FRAME_HEIGHT * scale,
        )
