"""보스 2 (궁수)

지금 구현된 것: 체력·피격, 이동 (플레이어를 바라보며 일정 거리를 유지하며 걷기).
공격 패턴(레인 샤워, 스프레드 애로우, 3연발 저격, 백스텝)은 아직 없음.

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

SPRITE_DIRECTORY = Path(__file__).resolve().parent.parent / "sprites" / "boss2"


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
        return dealt

    # ---------- 이동 ----------
    def update(self, player, delta_time):
        self.animation_time += delta_time
        self.moving = False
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
        if self.moving:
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
