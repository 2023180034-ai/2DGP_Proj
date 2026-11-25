"""보스 3 (드래곤)

지금 구현된 것: 대기 모션(플레이어 쪽을 바라봄), 체력과 피격, 몸 충돌.
아직 없는 것: 이동, 공격, 2페이즈.

스프라이트 규칙 (sprites/boss3/, 1페이즈와 2페이즈 시트의 규칙이 같음):
- 한 칸 256x200, 8프레임, 발 기준점 = 칸 아래에서 46px 위, 가로 가운데
- 방향 줄 (pico2d 아래 기준): down 0, left 1, right 2, up 3 = direction.py 값과 같음
- 화면에는 3배 x 캐릭터 배율로 그림 (보스 1, 2와 같음)

좌표: self.x, self.y = 드래곤 **발** 위치 (월드 좌표).
"""
from pathlib import Path

import pico2d

import direction as dirs

FRAME_WIDTH, FRAME_HEIGHT = 256, 200
FOOT_FROM_BOTTOM = 46
IDLE_FRAME_COUNT = 8
IDLE_ANIMATION_FPS = 7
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
    ):
        self.idle_sprite = pico2d.load_image(
            str(SPRITE_DIRECTORY / "phase1" / "dragon_idle.png")
        )
        self.x = foot_x
        self.y = foot_y
        self.direction = direction
        self.world_scale = world_scale
        self.max_hp = max_hp
        self.hp = max_hp
        self.animation_time = 0.0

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

    def update(self, player, delta_time):
        self.animation_time += delta_time
        foot_x, foot_y = player.hitbox_center
        self._face(foot_x - self.x, foot_y - self.y)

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
        frame = int(self.animation_time * IDLE_ANIMATION_FPS) % IDLE_FRAME_COUNT
        self.idle_sprite.clip_draw(
            frame * FRAME_WIDTH,
            self.direction * FRAME_HEIGHT,
            FRAME_WIDTH,
            FRAME_HEIGHT,
            self.x - camera_x,
            self.y + (FRAME_HEIGHT / 2 - FOOT_FROM_BOTTOM) * scale - camera_y,
            FRAME_WIDTH * scale,
            FRAME_HEIGHT * scale,
        )
