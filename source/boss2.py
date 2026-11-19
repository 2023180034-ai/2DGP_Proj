"""보스 2 (궁수)

지금 구현된 것: 체력·피격, 이동 (플레이어를 바라보며 일정 거리를 유지하며 걷기),
               스킬 1. 레인 샤워
아직 없는 것: 스프레드 애로우, 스나이핑, 백스텝, 기둥 위 공격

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
RAIN_FIRST_DELAY = 3.0           # 보스2 맵에 들어오고 첫 사용까지 (임시)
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
RAIN_ARROW_FPS = 16
RAIN_ARROW_IMPACT = (8, 40 - 37)  # 칸 안 박히는 지점 (pico2d 아래 기준)
RAIN_ARROWS_PER_SECOND = 14 * (RAIN_RADIUS / RAIN_ZONE_ART_RADIUS) ** 2  # 넓이에 비례 (밀도 유지)

SPRITE_DIRECTORY = Path(__file__).resolve().parent.parent / "sprites" / "boss2"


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

    def update(self, delta_time):
        self.elapsed += delta_time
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
        life = RAIN_ARROW_FRAME_COUNT / RAIN_ARROW_FPS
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
        scale = EFFECT_SCALE * self.map_scale
        impact_x, impact_y = RAIN_ARROW_IMPACT
        for x, y, age in self.arrows:
            frame = min(RAIN_ARROW_FRAME_COUNT - 1, int(age * RAIN_ARROW_FPS))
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

    # ---------- 기술 사용 (이동 금지) ----------
    def start_skill(self):
        """기술(공격 패턴)을 시작할 때 호출: 끝날 때까지 보스가 멈춘다."""
        self.using_skill = True
        self.moving = False

    def end_skill(self):
        self.using_skill = False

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
    def foot_position(self):
        """피격·충돌 판정 기준점 (발)."""
        return self.x, self.y

    # ---------- 체력 ----------
    @property
    def is_dead(self):
        return self.hp <= 0

    @property
    def is_airborne(self):
        return False  # 보스2는 아직 공중 상태가 없음

    def take_damage(self, amount):
        """피해를 주고, 실제로 깎인 체력을 돌려준다 (이미 죽었으면 0)."""
        if self.is_dead:
            return 0
        dealt = min(self.hp, amount)
        self.hp -= dealt
        if self.is_dead:
            # 쓰러지면 시전·화살비를 모두 멈춤
            self.casting = None
            self.end_skill()
            self.rain_zones.clear()
        return dealt

    # ---------- 스킬 ----------
    def _update_skills(self, player, delta_time):
        self.rain_cooldown = max(0.0, self.rain_cooldown - delta_time)
        for zone in self.rain_zones:
            zone.update(delta_time)
        self.rain_zones = [
            zone for zone in self.rain_zones if not zone.done or zone.ticks_due
        ]

        if self.casting == "rain":
            self._update_rain_cast(player, delta_time)
        elif not self.using_skill and self.rain_cooldown == 0:
            self._start_rain_cast()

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
            self.rain_zones.append(RainZone(foot_x, foot_y, self.map_scale))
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
        if self.casting == "rain":
            sprite = self.rain_shot_sprite
            frame = self._rain_shot_frame()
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
        center_y = self.y + (FOOT_Y - FRAME_HEIGHT / 2) * scale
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

    def draw_air_effects(self, camera_x=0, camera_y=0):
        for zone in self.rain_zones:
            zone.draw_arrows(camera_x, camera_y)
