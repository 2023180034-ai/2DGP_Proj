"""보스 3 (드래곤)

지금 구현된 것: 대기·걷기(플레이어 쪽으로 다가감, 바라봄), 체력과 피격, 몸 충돌.
아직 없는 것: 공격, 2페이즈.

스프라이트 규칙 (sprites/boss3/, 1페이즈와 2페이즈 시트의 규칙이 같음):
- 한 칸 256x200, 8프레임, 발 기준점 = 칸 아래에서 46px 위, 가로 가운데
- 방향 줄 (pico2d 아래 기준): down 0, left 1, right 2, up 3 = direction.py 값과 같음
- 화면에는 3배 x 캐릭터 배율로 그림 (보스 1, 2와 같음)

좌표: self.x, self.y = 드래곤 **발** 위치 (월드 좌표).
"""
import math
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


class Boss3:
    def __init__(
        self,
        foot_x,
        foot_y,
        direction=dirs.DOWN,
        world_scale=1.0,
        max_hp=BOSS3_MAX_HP,
        floor_bounds=None,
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
        self.floor_bounds = floor_bounds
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
        foot_x, foot_y = player.hitbox_center
        dx, dy = foot_x - self.x, foot_y - self.y
        self._face(dx, dy)
        self.moving = False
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
        if self.moving:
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
