"""보스를 잡으면 보스가 쓰러진 자리에 나타나는 다음 스테이지 포털

받은 sprites/portal/portal.py를 이 게임에 맞게 옮김 (game_world·camera 대신 ingame_mode가 update·draw를 부름)
- 등장(portal_open 5프레임, 뿅) -> 반복(portal_loop 8프레임, 둥둥) -> 들어가면 사라짐(portal_close 6프레임)
- 다 나온 뒤 1초가 지나야 들어갈 수 있음 (그 전에 닿아도 아무 일 없음)
- 플레이어 발이 바닥 그림자 둘레(타원)에 닿으면 사라지는 동작 + 플레이어 숨김, 다 사라지면 done -> 다음 스테이지
위치(x, y) = 바닥 그림자 자리 (월드 좌표).
"""
from pathlib import Path

import pico2d

IMAGE_DIR = Path(__file__).resolve().parent.parent / "sprites" / "portal"
FW, FH = 64, 80                  # 한 칸
SHADOW_FROM_BOTTOM = 8           # 그림 바닥(그림자)이 칸 아래에서 이만큼 위
PIXEL_SCALE = 2.2                # 도트 1칸 = 이만큼 x 화면 배율 (플레이어보다 조금 큰 타원)
OPEN_FRAMES, LOOP_FRAMES, CLOSE_FRAMES = 5, 8, 6
OPEN_TIME = 0.07                 # 등장 한 프레임
LOOP_TIME = 0.1                  # 반복 한 프레임
CLOSE_TIME = 0.07                # 사라짐 한 프레임
ENTER_DELAY = 1.0                # 다 나온 뒤 이만큼 지나야 들어갈 수 있음
ENTER_RX, ENTER_RY = 40, 20      # 들어가는 범위: 그림자 둘레 타원 반지름 (기획 px x 화면 배율)


class Portal:
    images = None

    def __init__(self, x, y, scale):
        """scale: 화면 배율 (플레이어와 같음)"""
        if Portal.images is None:
            Portal.images = {
                name: pico2d.load_image(str(IMAGE_DIR / f"portal_{name}.png"))
                for name in ("open", "loop", "close")
            }
        self.x, self.y = x, y
        self.scale = scale
        self.time = 0.0
        self.close_time = None           # 들어간 뒤 사라지는 중이면 지난 시간

    @property
    def opened(self):
        return self.time >= OPEN_FRAMES * OPEN_TIME

    @property
    def enterable(self):
        return self.close_time is None and self.time >= OPEN_FRAMES * OPEN_TIME + ENTER_DELAY

    @property
    def entered(self):
        return self.close_time is not None

    @property
    def done(self):
        """사라지는 동작까지 끝남 -> 다음 스테이지로."""
        return self.close_time is not None and self.close_time >= CLOSE_FRAMES * CLOSE_TIME

    def touches(self, foot_x, foot_y):
        rx, ry = ENTER_RX * self.scale, ENTER_RY * self.scale
        return ((foot_x - self.x) / rx) ** 2 + ((foot_y - self.y) / ry) ** 2 <= 1

    def enter(self):
        if self.enterable:
            self.close_time = 0.0

    def update(self, delta_time):
        self.time += delta_time
        if self.close_time is not None:
            self.close_time += delta_time

    def draw(self, camera_x, camera_y):
        px = PIXEL_SCALE * self.scale
        w, h = FW * px, FH * px
        sx = self.x - camera_x
        cy = self.y - camera_y + (FH / 2 - SHADOW_FROM_BOTTOM) * px   # 그림자가 (x, y)에 오게
        if self.close_time is not None:
            image, f = Portal.images["close"], min(CLOSE_FRAMES - 1, int(self.close_time / CLOSE_TIME))
        elif not self.opened:
            image, f = Portal.images["open"], min(OPEN_FRAMES - 1, int(self.time / OPEN_TIME))
        else:
            image = Portal.images["loop"]
            f = int((self.time - OPEN_FRAMES * OPEN_TIME) / LOOP_TIME) % LOOP_FRAMES
        image.clip_draw(f * FW, 0, FW, FH, sx, cy, w, h)
