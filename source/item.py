"""필드에 떨어지는 아이템 (회복 물약, 폭탄)

- 하늘에서 떨어져 바닥에 한 번 통 튀고 놓임 (바닥 그림자는 떨어지는 동안 점점 커짐)
- 바닥에 놓인 뒤 플레이어 발이 닿으면 먹음 (효과는 ingame_mode._on_item_picked: 물약 체력 50 회복, 폭탄 +1)
- 새 아이템이 떨어지면 원래 있던 아이템은 5초 동안 천천히 흐려지다 사라짐 (흐려지는 동안은 먹을 수 있음)

그림 (sprites/item/, 24x24 도트, 아래쪽 y=22가 바닥):
    item_heal_body.png / item_bomb_body.png   그림자를 뺀 몸통
    item_shadow.png                           바닥 그림자 (공용)
위치(x, y)는 바닥(그림자 가운데) 월드 좌표.
"""
from pathlib import Path

import pico2d

IMAGE_DIR = Path(__file__).resolve().parent.parent / "sprites" / "item"
KINDS = ("heal", "bomb")

CELL = 24
PIXEL_SCALE = 2.0            # 도트 1칸을 이만큼 키움 (x 화면 배율), 플레이어 그림(1.75)과 비슷한 크기
GROUND_ROW = 22              # 그림에서 바닥 줄
DROP_HEIGHT = 320            # 이 높이에서 떨어짐 (기획 px, 화면 배율 곱함)
DROP_TIME = 0.45             # 바닥에 닿기까지 (점점 빨라짐)
BOUNCE_TIME = 0.2            # 바닥에서 한 번 통 튐
BOUNCE_HEIGHT = 14
FADE_TIME = 5.0              # 새 아이템이 오면 이만큼 동안 흐려지다 사라짐
PICKUP_RADIUS = 20           # 먹는 거리 = 플레이어 발 반지름 + 이 값 (기획 px)


class FieldItem:
    images = None

    def __init__(self, kind, x, y, scale):
        """kind: 'heal' / 'bomb', (x, y): 바닥 월드 좌표, scale: 화면 배율 (플레이어와 같음)"""
        if FieldItem.images is None:
            FieldItem.images = {
                name: pico2d.load_image(str(IMAGE_DIR / f"item_{name}_body.png")) for name in KINDS
            }
            FieldItem.images["shadow"] = pico2d.load_image(str(IMAGE_DIR / "item_shadow.png"))
        self.kind = kind
        self.x, self.y = x, y
        self.scale = scale
        self.time = 0.0              # 떨어지기 시작하고 지난 시간
        self.fade_time = None        # 흐려지기 시작하고 지난 시간 (흐려지는 중이 아니면 None)
        self.gone = False            # 다 사라졌거나 먹혔으면 True (목록에서 뺌)

    @property
    def landed(self):
        return self.time >= DROP_TIME

    @property
    def pickable(self):
        return self.landed and not self.gone

    def start_fading(self):
        if self.fade_time is None:
            self.fade_time = 0.0

    def update(self, delta_time):
        self.time += delta_time
        if self.fade_time is not None:
            self.fade_time += delta_time
            if self.fade_time >= FADE_TIME:
                self.gone = True

    def touches(self, foot_x, foot_y, foot_radius):
        reach = foot_radius + PICKUP_RADIUS * self.scale
        return (foot_x - self.x) ** 2 + (foot_y - self.y) ** 2 <= reach * reach

    def _height(self):
        """바닥에서 몸통까지 높이 (기획 px)."""
        if self.time < DROP_TIME:
            u = self.time / DROP_TIME
            return DROP_HEIGHT * (1 - u * u)          # 점점 빨라지며 떨어짐
        t = self.time - DROP_TIME
        if t < BOUNCE_TIME:
            u = t / BOUNCE_TIME
            return BOUNCE_HEIGHT * 4 * u * (1 - u)    # 한 번 통 튐
        return 0.0

    def draw(self, camera_x, camera_y):
        if self.gone:
            return
        alpha = 1.0
        if self.fade_time is not None:
            alpha = max(0.0, 1 - self.fade_time / FADE_TIME)
        px = PIXEL_SCALE * self.scale                   # 도트 1칸의 화면 크기
        size = CELL * px
        sx = self.x - camera_x
        # 그림의 바닥 줄(GROUND_ROW)이 (x, y)에 오게: 칸 가운데는 바닥보다 (CELL/2 - (CELL - GROUND_ROW)) 위
        center_up = (CELL / 2 - (CELL - GROUND_ROW)) * px
        sy = self.y - camera_y + center_up
        height = self._height()
        shadow = FieldItem.images["shadow"]
        # 그림자: 높을수록 작고 옅게
        near = 1 - min(1.0, height / DROP_HEIGHT)
        shadow.opacify(alpha * (0.35 + 0.65 * near))
        shadow_size = size * (0.5 + 0.5 * near)
        shadow.draw(sx, self.y - camera_y + center_up * (shadow_size / size), shadow_size, shadow_size)
        shadow.opacify(1.0)
        body = FieldItem.images[self.kind]
        body.opacify(alpha)
        body.draw(sx, sy + height * self.scale, size, size)
        body.opacify(1.0)
