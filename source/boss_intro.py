"""보스 등장 연출: 보스 맵을 시작할 때마다 카메라가 보스 쪽으로 갔다가, 화면 오른쪽 가운데에 보스 이름 + 밑줄, 다시 플레이어 쪽으로

순서 (초): 카메라가 보스 쪽으로 PAN_IN -> 이름이 나타나고 밑줄이 왼쪽에서 오른쪽으로 그어짐, HOLD 동안 보여 줌
          -> 이름이 흐려지며 카메라가 플레이어 쪽으로 PAN_OUT -> 전투 시작
연출 동안 플레이어·보스는 움직이지 않음 (ingame_mode가 update를 멈춤). 처음 도전·다시 도전·다음 스테이지 모두.
"""
import pico2d
import pico2d.pico2d as core

import game_framework
from damage_text import _render

FONT = r"C:\Windows\Fonts\malgunbd.ttf"
PAN_IN = 1.0
HOLD = 2.2
PAN_OUT = 0.8
NAME_FADE = 0.3              # 이름이 나타나는·사라지는 시간
LINE_TIME = 0.5              # 밑줄이 다 그어지는 시간
NAME_SIZE = 96
NAME_RIGHT = game_framework.SCREEN_WIDTH - 200     # 이름 오른쪽 끝 (화면 오른쪽 가운데)
NAME_Y = game_framework.SCREEN_HEIGHT // 2
LINE_GAP, LINE_H, LINE_OVER = 22, 6, 24            # 밑줄: 글자 아래 간격, 두께, 글자보다 양옆으로 더 긴 길이
NAME_COLOR = (245, 238, 226)
LINE_COLOR = (194, 154, 85)
OUTLINE = (12, 10, 14)


def _ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


class BossIntro:
    font = None

    def __init__(self, name, start, focus):
        """start: 카메라가 처음 보던 곳(플레이어), focus: 보스를 비출 곳 (둘 다 월드 좌표)."""
        if BossIntro.font is None:
            BossIntro.font = pico2d.load_font(FONT, NAME_SIZE)
        self.image = _render(BossIntro.font, name, NAME_COLOR)
        self.outline = _render(BossIntro.font, name, OUTLINE)
        self.start = start
        self.focus = focus
        self.time = 0.0

    @property
    def done(self):
        return self.time >= PAN_IN + HOLD + PAN_OUT

    def update(self, delta_time, back_to):
        """back_to: 돌아갈 곳 (지금 플레이어 자리)."""
        self.time += delta_time
        self.back_to = back_to

    def camera_target(self):
        t = self.time
        if t < PAN_IN:
            u = _ease(t / PAN_IN)
            a, b = self.start, self.focus
        elif t < PAN_IN + HOLD:
            return self.focus
        else:
            u = _ease((t - PAN_IN - HOLD) / PAN_OUT)
            a, b = self.focus, getattr(self, "back_to", self.start)
        return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u

    def draw(self):
        t = self.time - PAN_IN
        if t < 0:
            return
        if t < HOLD:
            alpha = min(1.0, t / NAME_FADE)
        else:
            alpha = max(0.0, 1 - (t - HOLD) / NAME_FADE)
        if alpha <= 0:
            return
        w = self.image.w
        x = NAME_RIGHT - w / 2
        y = NAME_Y
        self.outline.opacify(alpha)
        for ox, oy in ((-3, 0), (3, 0), (0, -3), (0, 3)):
            self.outline.draw(x + ox, y + oy)
        self.image.opacify(alpha)
        self.image.draw(x, y)
        # 밑줄: 이름 아래, 왼쪽에서 오른쪽으로 그어짐
        grow = _ease(t / LINE_TIME) if t < HOLD else 1.0
        left = NAME_RIGHT - w - LINE_OVER
        right = left + (w + 2 * LINE_OVER) * grow
        top = y - self.image.h / 2 - LINE_GAP + 8
        if right > left:
            core.SDL_SetRenderDrawBlendMode(core.renderer, core.SDL_BLENDMODE_BLEND)
            a = round(255 * alpha)
            pico2d.draw_rectangle(left - 2, top - LINE_H - 2, right + 2, top + 2, *OUTLINE, a, True)
            pico2d.draw_rectangle(left, top - LINE_H, right, top, *LINE_COLOR, a, True)
