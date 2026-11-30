"""플레이어가 D 키로 던지는 폭탄: 앞으로 포물선을 그리며 날아가 땅에 닿는 순간 터짐

- 날아가는 동안 빙글빙글 돌고, 바닥 그림자가 따라옴
- 땅에 닿으면 폭발 그림(sprites/effect/bomb_explosion/, 96x96 12프레임)을 그리고, 그 순간 한 번 피해 (판정은 ingame_mode)
위치는 모두 바닥(발) 월드 좌표.
"""
import math
from pathlib import Path

import pico2d

ROOT = Path(__file__).resolve().parent.parent
ITEM_DIR = ROOT / "sprites" / "item"
EXPLOSION_PATH = ROOT / "sprites" / "effect" / "bomb_explosion" / "bomb_explosion.png"

DAMAGE = 300                 # 기본값 (실제 피해는 능력치 "폭탄 피해", Player.bomb_damage)
THROW_DISTANCE = 300         # 던지는 거리 (기획 px)
FLIGHT_TIME = 0.5            # 날아가는 시간
ARC_HEIGHT = 110             # 포물선 가장 높은 곳 (기획 px)
START_HEIGHT = 40            # 손 높이에서 출발
SPIN_SPEED = 2.5             # 초당 바퀴 수
RADIUS = 70                  # 폭발 범위 반지름 (기획 px, 폭발 그림의 불덩이 크기쯤)
PIXEL_SCALE = 2.0            # 도트 1칸 크기 (x 화면 배율), 떨어지는 아이템과 같음
EXPLOSION_CELL = 96
EXPLOSION_FRAMES = 12
EXPLOSION_FRAME_TIME = 0.07  # 전체 약 0.84초


class ThrownBomb:
    body = shadow = explosion = None

    def __init__(self, start, target, scale):
        if ThrownBomb.body is None:
            ThrownBomb.body = pico2d.load_image(str(ITEM_DIR / "item_bomb_body.png"))
            ThrownBomb.shadow = pico2d.load_image(str(ITEM_DIR / "item_shadow.png"))
            ThrownBomb.explosion = pico2d.load_image(str(EXPLOSION_PATH))
        self.start = start
        self.target = target
        self.scale = scale
        self.time = 0.0
        self.exploded = False        # 땅에 닿아 터졌는지 (터지는 프레임에 ingame_mode가 피해를 줌)
        self.damage_done = False
        self.explode_time = 0.0
        self.gone = False
        self.spin = 1 if target[0] < start[0] else -1     # 던지는 쪽으로 굴러가듯 돔

    @property
    def position(self):
        u = min(1.0, self.time / FLIGHT_TIME)
        return (self.start[0] + (self.target[0] - self.start[0]) * u,
                self.start[1] + (self.target[1] - self.start[1]) * u)

    @property
    def radius(self):
        return RADIUS * self.scale

    def update(self, delta_time):
        if not self.exploded:
            self.time += delta_time
            if self.time >= FLIGHT_TIME:
                self.exploded = True
        else:
            self.explode_time += delta_time
            if self.explode_time >= EXPLOSION_FRAMES * EXPLOSION_FRAME_TIME:
                self.gone = True

    def draw(self, camera_x, camera_y):
        px = PIXEL_SCALE * self.scale
        if self.exploded:
            frame = min(EXPLOSION_FRAMES - 1, int(self.explode_time / EXPLOSION_FRAME_TIME))
            size = EXPLOSION_CELL * px
            ThrownBomb.explosion.clip_draw(
                frame * EXPLOSION_CELL, 0, EXPLOSION_CELL, EXPLOSION_CELL,
                self.target[0] - camera_x, self.target[1] - camera_y, size, size,
            )
            return
        x, y = self.position
        u = min(1.0, self.time / FLIGHT_TIME)
        height = START_HEIGHT * (1 - u) + ARC_HEIGHT * 4 * u * (1 - u)
        size = 24 * px
        center_up = (12 - 2) * px          # 그림 바닥 줄(22)이 바닥에 오게
        shadow = ThrownBomb.shadow
        shadow.opacify(0.5 + 0.5 * u)
        shadow.draw(x - camera_x, y - camera_y + center_up * 0.8, size * 0.8, size * 0.8)
        shadow.opacify(1.0)
        ThrownBomb.body.composite_draw(
            self.spin * self.time * SPIN_SPEED * 2 * math.pi, "",
            x - camera_x, y - camera_y + center_up + height * self.scale, size, size,
        )
