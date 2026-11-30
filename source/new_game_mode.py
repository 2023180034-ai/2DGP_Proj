"""새 게임 저장 칸 고르기 (메인 화면 '새로운 시작')

배치
- 가운데 저장1·저장2·저장3 칸: '저장N' + 마지막 저장 시간 (비었으면 '비어 있음'), 불러오기 창과 같은 데이터
- 왼쪽 아래 '뒤로가기' (또는 ESC): 메인 화면으로
- 배경: 불러오기 창과 같은 그림

칸을 고르면 확인 창 (confirm_dialog.py)
- 저장이 있는 칸: "저장N에는 저장된 내용이 있습니다. / 여기서 시작 시 이미 저장된 내용이 사라지게 됩니다. /
  그래도 시작하시겠습니까?"  [예] [아니오]   (처음엔 '아니오'가 골라져 있음)
- 빈 칸: "저장N에서 시작하겠습니까?"  [예] [아니오]
- 예: 그 칸으로 새 게임 시작 (시작하자마자 그 칸에 처음 상태가 저장되어 이전 저장은 사라짐)
- 아니오·ESC: 창 닫기
"""
import pico2d
import pico2d.pico2d as pico2d_core

import game_framework
import sound
from confirm_dialog import ConfirmDialog
from ingame_mode import IngameMode
from load_mode import (
    BACK_BOX, BACKGROUND, BOLD_FONT, FONT, GOLD, GREY, SOFT, WHITE,
    _box, _inside, _text_width, load_slots,
)

SCREEN_W, SCREEN_H = game_framework.SCREEN_WIDTH, game_framework.SCREEN_HEIGHT

# ---------- 배치 (pico2d 아래 기준) ----------
SLOT_LEFT, SLOT_RIGHT = 610, 1310
SLOT_TOP, SLOT_H, SLOT_GAP = 987, 210, 100
SLOT_COUNT = 3


class NewGameMode(game_framework.Mode):
    def enter(self):
        self.background = pico2d.load_image(str(BACKGROUND))
        self.font_slot = pico2d.load_font(BOLD_FONT, 54)
        self.font_time = pico2d.load_font(FONT, 32)
        self.font_button = pico2d.load_font(BOLD_FONT, 38)
        self.slots = load_slots()
        self.selected = 0          # 방향키로 고른 칸
        self.hover = None          # ("slot", n) / "back"
        self.dialog = None         # 확인 창을 띄운 칸 번호
        self.confirm = None        # ConfirmDialog

    # ---------- 위치 ----------
    @staticmethod
    def slot_box(index):
        top = SLOT_TOP - index * (SLOT_H + SLOT_GAP)
        return SLOT_LEFT, top - SLOT_H, SLOT_RIGHT, top

    def _thing_at(self, x, y):
        if _inside(BACK_BOX, x, y):
            return "back"
        for index in range(SLOT_COUNT):
            if _inside(self.slot_box(index), x, y):
                return ("slot", index)
        return None

    @property
    def dialog_choice(self):
        return self.confirm.choice if self.confirm else None

    # ---------- 입력 ----------
    def handle_event(self, event):
        if self.confirm is not None:
            result = self.confirm.handle_event(event)
            if result is not None:
                self.answer(result)
            return
        if event.type == pico2d.SDL_KEYDOWN:
            if event.key == pico2d.SDLK_ESCAPE:
                game_framework.pop_mode()
            elif event.key in (pico2d.SDLK_UP, pico2d.SDLK_DOWN):
                step = -1 if event.key == pico2d.SDLK_UP else 1
                self.selected = (self.selected + step) % SLOT_COUNT
                sound.move()
            elif event.key in (pico2d.SDLK_RETURN, pico2d.SDLK_SPACE, pico2d.SDLK_z):
                self.open_dialog(self.selected)
        elif event.type in (pico2d.SDL_MOUSEMOTION, pico2d.SDL_MOUSEBUTTONDOWN):
            thing = self._thing_at(event.x, SCREEN_H - 1 - event.y)
            if thing is not None and thing != self.hover and event.type == pico2d.SDL_MOUSEMOTION:
                sound.move()                    # 마우스로 다른 칸·버튼에 올림: 방향키와 같은 소리
            self.hover = thing
            if isinstance(thing, tuple):
                self.selected = thing[1]
            if event.type == pico2d.SDL_MOUSEBUTTONDOWN:
                if thing == "back":
                    sound.click()
                    game_framework.pop_mode()
                elif isinstance(thing, tuple):
                    self.open_dialog(thing[1])

    def open_dialog(self, index):
        sound.click()
        self.dialog = index
        self.selected = index
        # 덮어쓰는 경우엔 실수로 지우지 않게 '아니오'가 먼저 골라져 있음
        default = "no" if self.slots[index] is not None else "yes"
        self.confirm = ConfirmDialog(self.dialog_lines(), default=default)

    def close_dialog(self):
        self.dialog = None
        self.confirm = None
        self.hover = None

    def answer(self, choice):
        if choice == "yes":
            slot = self.dialog
            game_framework.pop_mode()                               # 메인 화면으로 돌아간 뒤
            game_framework.change_mode(IngameMode(save_slot=slot))  # 메인 화면을 게임으로 바꿈
        else:
            self.close_dialog()

    def dialog_lines(self):
        name = f"저장{self.dialog + 1}"
        if self.slots[self.dialog] is not None:
            return (
                f"{name}에는 저장된 내용이 있습니다.",
                "여기서 시작 시 이미 저장된 내용이 사라지게 됩니다.",
                "그래도 시작하시겠습니까?",
            )
        return (f"{name}에서 시작하겠습니까?",)

    # ---------- 그리기 ----------
    def draw(self):
        self.background.draw_to_origin(0, 0, SCREEN_W, SCREEN_H)
        pico2d_core.SDL_SetRenderDrawBlendMode(
            pico2d_core.renderer, pico2d_core.SDL_BLENDMODE_BLEND
        )
        for index in range(SLOT_COUNT):
            self._draw_slot(index)
        self._draw_button(BACK_BOX, "뒤로가기", self.hover == "back" and self.confirm is None)
        if self.confirm is not None:
            self.confirm.draw()

    def _draw_slot(self, index):
        box = self.slot_box(index)
        save = self.slots[index]
        selected = index == self.selected
        color = GOLD if selected else WHITE
        _box(box, color, fill_alpha=170, thickness=5 + (2 if selected else 0))
        left, bottom, right, top = box
        self.font_slot.draw(left + 50, top - 66, f"저장{index + 1}", color)
        if save is None:
            self.font_time.draw(left + 50, bottom + 58, "비어 있음", GREY)
        else:
            self.font_time.draw(left + 50, bottom + 58, save.get("saved_at", ""), SOFT)

    def _draw_button(self, box, label, highlighted):
        color = GOLD if highlighted else WHITE
        _box(box, color, fill_alpha=170)
        left, bottom, right, top = box
        width = _text_width(self.font_button, label)
        self.font_button.draw((left + right) / 2 - width / 2, (bottom + top) / 2, label, color)
