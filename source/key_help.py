"""F1: 개발용 키 설명 창 (메인 화면·게임 중 어디서나 F1로 열고 닫음, 설정의 디버그 모드를 켜야만)

지금 화면에서 쓸 수 없는 키는 흐리게 + 어디서 쓰는지 표시.
"""
import pico2d
import pico2d.pico2d as pico2d_core

import game_framework
import settings

FONT = r"C:\Windows\Fonts\malgunbd.ttf"
TITLE_SIZE, ROW_SIZE = 34, 26
ROW_H = 46
PANEL_W = 1080
KEY_COL_W = 170
PAD = 36

# (키, 설명, 쓰는 화면: "title" 메인 화면 / "game" 게임 중 / "both")
KEYS = [
    ("F1", "이 키 설명 열기 / 닫기", "both"),
    ("F2", "사운드 테스트 룸 (모든 소리 듣기)", "title"),
    ("F3", "골드 10만 추가 (바로 저장, 강화 창에서도)", "game"),
    ("F4", "무적 모드 켜기 / 끄기 (왼쪽 위에 표시)", "game"),
    ("F5", "보스 체력을 2페이즈 직전(절반 + 100)으로", "game"),
    ("F6", "보스 체력을 100만 남김 (한 대 치면 쓰러짐)", "game"),
    ("F7", "보스 재화 3종 1개씩 추가 (강화 창에서도)", "game"),
    ("M", "맵 선택 패널", "game"),
    ("1 · 2 · 3", "보스 1 · 2 · 3 맵으로 바로 이동", "game"),
]
WHERE_LABEL = {"title": "메인 화면에서", "game": "게임 중에"}


def _text_width(font, text):
    width, height = pico2d_core.c_int(), pico2d_core.c_int()
    pico2d_core.TTF_SizeUTF8(font.font, text.encode("utf-8"), width, height)
    return width.value


class KeyHelp:
    def __init__(self, where):
        """where: 지금 화면 ("title" / "game")"""
        self.where = where
        self.visible = False
        self.title_font = pico2d.load_font(FONT, TITLE_SIZE)
        self.font = pico2d.load_font(FONT, ROW_SIZE)
        self.small = pico2d.load_font(FONT, 20)

    def handle_event(self, event):
        """F1이면 열고 닫고 True. 디버그 모드가 꺼져 있으면 열리지 않음."""
        if not settings.debug_mode():
            self.visible = False
            return False
        if event.type == pico2d.SDL_KEYDOWN and event.key == pico2d.SDLK_F1:
            self.visible = not self.visible
            return True
        return False

    def draw(self):
        if not self.visible:
            return
        pico2d_core.SDL_SetRenderDrawBlendMode(pico2d_core.renderer, pico2d_core.SDL_BLENDMODE_BLEND)
        sw, sh = game_framework.SCREEN_WIDTH, game_framework.SCREEN_HEIGHT
        height = PAD * 2 + 70 + ROW_H * len(KEYS)
        left, right = sw / 2 - PANEL_W / 2, sw / 2 + PANEL_W / 2
        bottom, top = sh / 2 - height / 2, sh / 2 + height / 2
        pico2d.draw_rectangle(0, 0, sw, sh, 0, 0, 0, 110, True)
        pico2d.draw_rectangle(left, bottom, right, top, 20, 18, 26, 235, True)
        for i in range(3):
            pico2d.draw_rectangle(left + i, bottom + i, right - i, top - i, 214, 196, 150, 255, False)
        title = "개발용 키"
        self.title_font.draw(sw / 2 - _text_width(self.title_font, title) / 2, top - PAD - 14, title, (255, 214, 110))
        hint = "F1로 닫기"
        self.small.draw(right - PAD - _text_width(self.small, hint), top - PAD - 14, hint, (170, 160, 150))
        y = top - PAD - 70 - ROW_H / 2 + 10
        for key, text, where in KEYS:
            usable = where in ("both", self.where)
            key_color = (255, 232, 170) if usable else (120, 114, 108)
            text_color = (240, 232, 214) if usable else (120, 114, 108)
            # 키캡
            kw = max(56, _text_width(self.font, key) + 24)
            kx = left + PAD
            pico2d.draw_rectangle(kx, y - 18, kx + kw, y + 18, 40, 36, 48, 255, True)
            pico2d.draw_rectangle(kx, y - 18, kx + kw, y + 18, *key_color, 255, False)
            self.font.draw(kx + kw / 2 - _text_width(self.font, key) / 2, y, key, key_color)
            self.font.draw(left + PAD + KEY_COL_W, y, text, text_color)
            if not usable:
                label = f"({WHERE_LABEL[where]})"
                self.small.draw(right - PAD - _text_width(self.small, label), y, label, (150, 140, 130))
            y -= ROW_H
