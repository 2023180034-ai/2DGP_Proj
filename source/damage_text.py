"""피해 숫자: 보스에게 입힌 피해(맞은 자리)와 플레이어가 받은 피해(머리 위)를 숫자로 띄움

- 위로 떠오르며 끝 무렵 흐려져 사라짐 (0.8초)
- 입힌 피해는 밝은 크림색, 큰 타격(연속 베기 마지막 타·폭탄 등)은 금색으로 조금 크게, 받은 피해는 빨간색
- 숫자 그림은 만들 때 한 번만 그려 두고(검은 테두리 포함) 매 프레임 다시 그리지 않음
위치는 월드 좌표 (그릴 때 카메라를 뺌). ingame_mode가 만들고 지움.
"""
import random

import pico2d
import pico2d.pico2d as core

FONT = r"C:\Windows\Fonts\malgunbd.ttf"
LIFE = 0.8                  # 떠 있는 시간
RISE = 70                   # 떠오르는 높이 (화면 px)
FADE_FROM = 0.6             # 수명의 이 비율부터 흐려짐
JITTER = 22                 # 같은 자리에 겹치지 않게 좌우로 흩는 폭
SIZES = {"deal": 30, "big": 38, "hurt": 34}
COLORS = {"deal": (255, 244, 220), "big": (255, 210, 100), "hurt": (255, 86, 76)}
OUTLINE = (14, 10, 14)


def _render(font, text, color):
    surface = core.TTF_RenderUTF8_Blended(font.font, text.encode("utf-8"), core.SDL_Color(*color))
    texture = core.SDL_CreateTextureFromSurface(core.renderer, surface)
    core.SDL_FreeSurface(surface)
    return core.Image(texture)


class DamageText:
    fonts = {}

    def __init__(self, x, y, amount, kind="deal"):
        size = SIZES[kind]
        if size not in DamageText.fonts:
            DamageText.fonts[size] = pico2d.load_font(FONT, size)
        font = DamageText.fonts[size]
        text = f"{int(amount):,}"
        self.image = _render(font, text, COLORS[kind])
        self.outline = _render(font, text, OUTLINE)
        self.x = x + random.uniform(-JITTER, JITTER)
        self.y = y
        self.age = 0.0

    @property
    def done(self):
        return self.age >= LIFE

    def update(self, delta_time):
        self.age += delta_time

    def draw(self, camera_x, camera_y):
        u = min(1.0, self.age / LIFE)
        x = self.x - camera_x
        y = self.y - camera_y + RISE * (1 - (1 - u) ** 2)      # 처음엔 빨리, 점점 느리게 떠오름
        alpha = 1.0 if u < FADE_FROM else max(0.0, 1 - (u - FADE_FROM) / (1 - FADE_FROM))
        self.outline.opacify(alpha)
        for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
            self.outline.draw(x + ox, y + oy)
        self.image.opacify(alpha)
        self.image.draw(x, y)
