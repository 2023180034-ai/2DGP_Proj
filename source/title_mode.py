"""메인 화면: 왼쪽 위 게임 이름, 오른쪽 아래 버튼 4개, 배경은 드래곤이 공격하는 실제 인게임 장면

버튼 (위에서부터): 새로운 시작 / 모험 이어하기 / 설정 / 게임 종료
- 위/아래 방향키 + Enter(또는 Z·Space), 또는 마우스로 선택
- F2 키: 사운드 테스트 룸 (sound_test_mode.py, 메뉴 버튼은 없음)
- 새로운 시작: 저장 칸 고르기(new_game_mode.py), 모험 이어하기: 불러오기 창(load_mode.py), 설정: 설정 창(settings_mode.py)
"""
import pico2d
import pico2d.pico2d as pico2d_core

import game_framework
import settings
import sound
from ingame_mode import IngameMode
from key_help import KeyHelp
from load_mode import LoadMode
from new_game_mode import NewGameMode
from settings_mode import SettingsMode
from sound_test_mode import SoundTestMode

SCREEN_W, SCREEN_H = game_framework.SCREEN_WIDTH, game_framework.SCREEN_HEIGHT
BOLD_FONT = r"C:\Windows\Fonts\malgunbd.ttf"

MENU_MUSIC = "calm_music"              # 메뉴 배경음 (불러오기·새 게임·설정 창에서도 이어서 나옴)
GAME_TITLE = ("보스", "러시")          # 두 줄, 두 번째 줄은 오른쪽 아래로 비켜서
TITLE_FONT_SIZE = 150
TITLE_LINES = ((185, 937), (523, 709))  # 각 줄 왼쪽 x, 가운데 y
TITLE_SHADOW = 6

BUTTONS = (
    ("new", "새로운 시작"),
    ("continue", "모험 이어하기"),
    ("settings", "설정"),
    ("quit", "게임 종료"),
)
BUTTON_LEFT, BUTTON_RIGHT = 1320, 1845
BUTTON_TOP = 638                         # 첫 버튼 위쪽 y (pico2d 아래 기준)
BUTTON_H, BUTTON_GAP = 125, 39
BUTTON_BORDER = 5
BUTTON_FONT_SIZE = 46
DISABLED = set()                         # 아직 기능이 없는 버튼 (흐리게)

SCENE_DIM = 110                          # 배경 장면을 덮는 검은 막 (0~255)
TOAST_TIME = 1.6


def _text_width(font, text):
    width, height = pico2d_core.c_int(), pico2d_core.c_int()
    pico2d_core.TTF_SizeUTF8(font.font, text.encode("utf-8"), width, height)
    return width.value


def _rect(left, bottom, right, top, color, alpha=255, filled=True):
    pico2d.draw_rectangle(left, bottom, right, top, *color, alpha, filled)


class TitleMode(game_framework.Mode):
    def enter(self):
        self.scene = IngameMode(demo=True)
        self.scene.enter()
        sound.ensure_music(MENU_MUSIC)        # 사망 후 '메인으로'면 이미 나오던 곡이 그대로 이어짐
        self.title_font = pico2d.load_font(BOLD_FONT, TITLE_FONT_SIZE)
        self.button_font = pico2d.load_font(BOLD_FONT, BUTTON_FONT_SIZE)
        self.toast_font = pico2d.load_font(BOLD_FONT, 30)
        self.key_help = KeyHelp("title")   # F1: 개발용 키 설명
        self.selected = 0
        self.toast = None
        self.toast_time = 0.0

    # ---------- 버튼 위치 ----------
    @staticmethod
    def button_box(index):
        top = BUTTON_TOP - index * (BUTTON_H + BUTTON_GAP)
        return BUTTON_LEFT, top - BUTTON_H, BUTTON_RIGHT, top

    def _button_at(self, x, y):
        for index in range(len(BUTTONS)):
            left, bottom, right, top = self.button_box(index)
            if left <= x <= right and bottom <= y <= top:
                return index
        return None

    # ---------- 입력 ----------
    def handle_event(self, event):
        if self.key_help.handle_event(event):
            return                              # F1: 개발용 키 설명 열기/닫기
        if event.type == pico2d.SDL_KEYDOWN:
            if event.key == pico2d.SDLK_UP:
                self.selected = (self.selected - 1) % len(BUTTONS)
                sound.move()
            elif event.key == pico2d.SDLK_DOWN:
                self.selected = (self.selected + 1) % len(BUTTONS)
                sound.move()
            elif event.key in (pico2d.SDLK_RETURN, pico2d.SDLK_SPACE, pico2d.SDLK_z):
                self.choose(BUTTONS[self.selected][0])
            elif event.key == pico2d.SDLK_ESCAPE:
                game_framework.quit()
            elif event.key == pico2d.SDLK_F2 and settings.debug_mode():
                sound.click()
                game_framework.push_mode(SoundTestMode())   # 사운드 테스트 룸 (메뉴에는 없는 개발용)
        elif event.type in (pico2d.SDL_MOUSEMOTION, pico2d.SDL_MOUSEBUTTONDOWN):
            index = self._button_at(event.x, SCREEN_H - 1 - event.y)
            if index is not None:
                if index != self.selected:
                    sound.move()                # 마우스로 다른 버튼에 올림: 방향키와 같은 소리
                self.selected = index
                if event.type == pico2d.SDL_MOUSEBUTTONDOWN:
                    self.choose(BUTTONS[index][0])

    def choose(self, action):
        sound.click()
        if action == "new":
            game_framework.push_mode(NewGameMode())   # 저장 칸 고르기 (뒤로가기·ESC로 돌아옴)
        elif action == "continue":
            game_framework.push_mode(LoadMode())   # 불러오기 창 (ESC로 돌아옴)
        elif action == "settings":
            game_framework.push_mode(SettingsMode())   # 설정 창 (뒤로가기·ESC로 돌아옴)
        elif action == "quit":
            game_framework.quit()

    def resume(self):
        sound.ensure_music(MENU_MUSIC)        # 사운드 테스트 룸에서 돌아올 때 다시 켬

    def _show_toast(self, text):
        self.toast = text
        self.toast_time = TOAST_TIME

    # ---------- 진행 ----------
    def update(self, delta_time):
        self.scene.update(delta_time)
        self.toast_time = max(0.0, self.toast_time - delta_time)

    # ---------- 그리기 ----------
    def draw(self):
        self.scene.draw()
        pico2d_core.SDL_SetRenderDrawBlendMode(
            pico2d_core.renderer, pico2d_core.SDL_BLENDMODE_BLEND
        )
        _rect(0, 0, SCREEN_W, SCREEN_H, (0, 0, 0), SCENE_DIM)
        for text, (x, y) in zip(GAME_TITLE, TITLE_LINES):
            self.title_font.draw(x + TITLE_SHADOW, y - TITLE_SHADOW, text, (0, 0, 0))
            self.title_font.draw(x, y, text, (255, 255, 255))
        for index, (action, label) in enumerate(BUTTONS):
            self._draw_button(index, action, label)
        if self.toast_time > 0:
            width = _text_width(self.toast_font, self.toast)
            x = (BUTTON_LEFT + BUTTON_RIGHT) / 2 - width / 2
            y = BUTTON_TOP + 50
            _rect(x - 24, y - 28, x + width + 24, y + 28, (0, 0, 0), 200)
            self.toast_font.draw(x, y, self.toast, (255, 230, 160))
        self.key_help.draw()                    # F1 개발용 키 설명 (맨 위)

    def _draw_button(self, index, action, label):
        left, bottom, right, top = self.button_box(index)
        selected = index == self.selected
        disabled = action in DISABLED
        fill_alpha = 215 if selected else 170
        _rect(left, bottom, right, top, (0, 0, 0), fill_alpha)
        if disabled:
            color = (120, 120, 120)
        elif selected:
            color = (255, 214, 110)
        else:
            color = (255, 255, 255)
        border = BUTTON_BORDER + (2 if selected else 0)
        for i in range(border):
            _rect(left + i, bottom + i, right - i, top - i, color, 255, False)
        width = _text_width(self.button_font, label)
        self.button_font.draw(
            (left + right) / 2 - width / 2, (bottom + top) / 2, label, color
        )
        if selected and not disabled:
            # 선택 표시: 버튼 왼쪽 작은 삼각형
            cx, cy = left - 28, (bottom + top) / 2
            for i in range(14):
                _rect(cx - 14 + i, cy - 14 + i, cx - 14 + i, cy + 14 - i, color)
