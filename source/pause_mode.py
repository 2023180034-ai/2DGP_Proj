"""인게임 ESC: 일시 정지 메뉴

    [게임 재개]  [설정]  [포기]  [메인 화면으로]
    오른쪽: 이번 도전 (입힌 피해 -> 받을 골드) + 조작법

- 위/아래 방향키 + Enter(Space·Z), 또는 마우스. ESC = 게임 재개
- 설정: 설정 창(SettingsMode), 뒤로가기·ESC로 돌아오면 다시 이 메뉴
- 포기: 확인 창 -> 예면 이번 도전을 그만둠 (플레이어가 쓰러진 것과 같음: 입힌 피해만큼 골드 적립, 사망 화면에서 다시 시작·강화·메인으로)
         플레이어가 이미 쓰러졌거나 보스를 이미 잡았으면 흐리게 (고를 수 없음)
- 메인 화면으로: 확인 창 -> 예면 저장하고 메인 화면
"""
import pico2d
import pico2d.pico2d as pico2d_core

import game_framework
import sound
from confirm_dialog import BOLD_FONT, GOLD, WHITE, ConfirmDialog, draw_box, inside, text_width

SCREEN_W, SCREEN_H = game_framework.SCREEN_WIDTH, game_framework.SCREEN_HEIGHT
FONT = r"C:\Windows\Fonts\malgun.ttf"
GRAY = (120, 116, 112)
DIM = (170, 160, 150)

PANEL = (440, 110, 1480, 930)
BUTTONS = (("resume", "게임 재개"), ("settings", "설정"), ("give_up", "포기"), ("main", "메인 화면으로"))
BUTTON_LEFT, BUTTON_RIGHT = 500, 900
BUTTON_TOP, BUTTON_H, BUTTON_GAP = 700, 84, 30
INFO_LEFT = 970
CONTROLS = [
    ("방향키", "이동"),
    ("Shift", "달리기 (스태미나 소모)"),
    ("Z", "공격 (꾹 누르면 계속)"),
    ("X", "스킬 칸 1"),
    ("C", "스킬 칸 2"),
    ("Space", "대쉬 (무적)"),
    ("D", "폭탄 던지기"),
    ("N", "캐릭터 정보"),
]
STAGE_NAMES = {"boss1": "보스 1 · 방패병", "boss2": "보스 2 · 궁수", "boss3": "보스 3 · 드래곤", "test": "테스트 맵"}


def _button_box(index):
    top = BUTTON_TOP - index * (BUTTON_H + BUTTON_GAP)
    return BUTTON_LEFT, top - BUTTON_H, BUTTON_RIGHT, top


class PauseMode(game_framework.Mode):
    def __init__(self, ingame_mode):
        self.ingame_mode = ingame_mode
        self.selected = 0
        self.confirm = None              # (확인 창, 예일 때 할 일)

    def enter(self):
        self.title_font = pico2d.load_font(BOLD_FONT, 64)
        self.sub_font = pico2d.load_font(BOLD_FONT, 30)
        self.button_font = pico2d.load_font(BOLD_FONT, 38)
        self.head_font = pico2d.load_font(BOLD_FONT, 30)
        self.info_font = pico2d.load_font(FONT, 26)
        self.key_font = pico2d.load_font(BOLD_FONT, 24)

    # ---------- 고를 수 있는지 ----------
    def _enabled(self, action):
        if action != "give_up":
            return True
        ingame = self.ingame_mode
        boss = ingame.boss or ingame.boss2 or ingame.boss3
        return (not ingame.player.is_dead and not ingame.game_over.active
                and boss is not None and not boss.is_dead)

    # ---------- 입력 ----------
    def handle_event(self, event):
        if self.confirm is not None:
            dialog, on_yes = self.confirm
            result = dialog.handle_event(event)
            if result == "yes":
                self.confirm = None
                on_yes()
            elif result == "no":
                self.confirm = None
            return
        if event.type == pico2d.SDL_KEYDOWN:
            if event.key == pico2d.SDLK_ESCAPE:
                game_framework.pop_mode()               # 게임 재개
            elif event.key in (pico2d.SDLK_UP, pico2d.SDLK_DOWN):
                step = -1 if event.key == pico2d.SDLK_UP else 1
                self.selected = (self.selected + step) % len(BUTTONS)
                sound.move()
            elif event.key in (pico2d.SDLK_RETURN, pico2d.SDLK_SPACE, pico2d.SDLK_z):
                self._choose(BUTTONS[self.selected][0])
        elif event.type in (pico2d.SDL_MOUSEMOTION, pico2d.SDL_MOUSEBUTTONDOWN):
            x, y = event.x, SCREEN_H - 1 - event.y
            for index in range(len(BUTTONS)):
                if inside(_button_box(index), x, y):
                    if index != self.selected:
                        sound.move()            # 마우스로 다른 버튼에 올림: 방향키와 같은 소리
                    self.selected = index
                    if event.type == pico2d.SDL_MOUSEBUTTONDOWN:
                        self._choose(BUTTONS[index][0])

    def _choose(self, action):
        if not self._enabled(action):
            return
        sound.click()
        ingame = self.ingame_mode
        if action == "resume":
            game_framework.pop_mode()
        elif action == "settings":
            from settings_mode import SettingsMode       # 서로 불러오는 고리를 피하려고 여기서
            game_framework.push_mode(SettingsMode())
        elif action == "give_up":
            gold = int(ingame.run_damage * ingame.player.gold_rate)
            self.confirm = (ConfirmDialog(["포기하시겠습니까?", f"지금까지 입힌 피해만큼 골드 {gold:,}은 받습니다."], default="no"),
                            self._give_up)
        elif action == "main":
            self.confirm = (ConfirmDialog(["메인 화면으로 가시겠습니까?", "진행 상황은 저장됩니다."], default="no"),
                            ingame.go_to_title)

    def _give_up(self):
        game_framework.pop_mode()                       # 메뉴를 닫고
        self.ingame_mode.give_up()                      # 쓰러진 것과 같은 흐름 (골드 적립 -> 사망 화면)

    def update(self, delta_time):
        self.ingame_mode.gold_ui.update()

    # ---------- 그리기 ----------
    def draw(self):
        ingame = self.ingame_mode
        ingame.draw()
        pico2d_core.SDL_SetRenderDrawBlendMode(pico2d_core.renderer, pico2d_core.SDL_BLENDMODE_BLEND)
        pico2d.draw_rectangle(0, 0, SCREEN_W, SCREEN_H, 0, 0, 0, 150, True)
        draw_box(PANEL, WHITE, fill_alpha=225)
        left, bottom, right, top = PANEL
        title = "일시 정지"
        self.title_font.draw(SCREEN_W / 2 - text_width(self.title_font, title) / 2, top - 70, title, GOLD)
        stage = STAGE_NAMES.get(ingame.current_map_id, ingame.current_map_id)
        self.sub_font.draw(SCREEN_W / 2 - text_width(self.sub_font, stage) / 2, top - 130, stage, DIM)
        pico2d.draw_rectangle(left + 40, top - 162, right - 40, top - 160, *GOLD, 120, True)
        # 버튼
        for index, (action, label) in enumerate(BUTTONS):
            box = _button_box(index)
            enabled = self._enabled(action)
            selected = index == self.selected
            color = GRAY if not enabled else GOLD if selected else WHITE
            draw_box(box, color, fill_alpha=200, thickness=5 + (2 if selected and enabled else 0))
            b_left, b_bottom, b_right, b_top = box
            self.button_font.draw((b_left + b_right) / 2 - text_width(self.button_font, label) / 2,
                                  (b_bottom + b_top) / 2, label, color)
        # 오른쪽: 이번 도전
        y = BUTTON_TOP + 40
        self.head_font.draw(INFO_LEFT, y, "이번 도전", GOLD)
        y -= 48
        gold = int(ingame.run_damage * ingame.player.gold_rate)
        for name, value in (("입힌 피해", f"{int(ingame.run_damage):,}"), ("받을 골드", f"+{gold:,}"),
                            ("보유 골드", f"{int(ingame.gold_ui.gold):,}")):
            self.info_font.draw(INFO_LEFT, y, name, DIM)
            self.info_font.draw(INFO_LEFT + 170, y, value, WHITE)
            y -= 38
        # 조작법
        y -= 18
        self.head_font.draw(INFO_LEFT, y, "조작법", GOLD)
        y -= 46
        for key, text in CONTROLS:
            kw = max(56, text_width(self.key_font, key) + 20)
            pico2d.draw_rectangle(INFO_LEFT, y - 16, INFO_LEFT + kw, y + 16, 40, 36, 48, 255, True)
            pico2d.draw_rectangle(INFO_LEFT, y - 16, INFO_LEFT + kw, y + 16, 214, 196, 150, 255, False)
            self.key_font.draw(INFO_LEFT + kw / 2 - text_width(self.key_font, key) / 2, y, key, (240, 232, 214))
            self.info_font.draw(INFO_LEFT + 130, y, text, WHITE)
            y -= 37
        hint = "ESC: 게임 재개"
        self.info_font.draw(SCREEN_W / 2 - text_width(self.info_font, hint) / 2, bottom + 34, hint, DIM)
        if self.confirm is not None:
            self.confirm[0].draw()
