"""보스 2 (궁수)

지금은 생성만: 맵 가운데에 서서 대기 모션만 재생한다 (공격·이동·체력 바는 아직 없음).

스프라이트 규칙 (sprites/boss2/README.txt):
- 한 칸 128x128, 발 위치 = 칸 안 (64, 118) (그림 위 기준)
- 방향 줄 (pico2d 아래 기준): down 0, left 1, right 2, up 3 = direction.py 값과 같음
- 화면에는 3배 x 캐릭터 배율로 그림 (보스 1과 같은 규칙)

좌표: self.x, self.y = 보스 **발** 위치 (월드 좌표). 기둥·플레이어와 발 y로 그리는 순서를 정한다.
"""
from pathlib import Path

import pico2d

import direction as dirs

FRAME_WIDTH = 128
FRAME_HEIGHT = 128
FOOT_Y = 118                     # 칸 안 발 위치 (그림 위 기준)
IDLE_FRAME_COUNT = 6
IDLE_ANIMATION_FPS = 6
SPRITE_SCALE = 3                 # 도트 원본 -> 기준 화면 배율 (보스 1과 같음)
BASE_SCREEN_HEIGHT = 600
BOSS2_COLLISION_RADIUS = 12      # 발 쪽 충돌 원 반지름 (도트 원본 px, 몸 폭 약 30px)
BOSS2_MAX_HP = 50_000            # 개발 문서: 보스 2 체력 50K

SPRITE_DIRECTORY = Path(__file__).resolve().parent.parent / "sprites" / "boss2"


class Boss2:
    def __init__(
        self,
        foot_x,
        foot_y,
        direction=dirs.DOWN,
        world_scale=1.0,
        max_hp=BOSS2_MAX_HP,
    ):
        self.idle_sprite = pico2d.load_image(
            str(SPRITE_DIRECTORY / "boss2_idle.png")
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
    def collision_radius(self):
        return BOSS2_COLLISION_RADIUS * self.sprite_scale

    @property
    def is_dead(self):
        return self.hp <= 0

    def update(self, delta_time):
        self.animation_time += delta_time

    def draw(self, camera_x=0, camera_y=0):
        scale = self.sprite_scale
        frame = int(self.animation_time * IDLE_ANIMATION_FPS) % IDLE_FRAME_COUNT
        # 칸 가운데는 발보다 (118 - 64)px 위
        center_y = self.y + (FOOT_Y - FRAME_HEIGHT / 2) * scale
        self.idle_sprite.clip_draw(
            frame * FRAME_WIDTH,
            self.direction * FRAME_HEIGHT,
            FRAME_WIDTH,
            FRAME_HEIGHT,
            self.x - camera_x,
            center_y - camera_y,
            FRAME_WIDTH * scale,
            FRAME_HEIGHT * scale,
        )
