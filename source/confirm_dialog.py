"""예/아니오를 묻는 확인 창 (새 게임 저장 칸, 인게임 ESC 등에서 같이 씀)

    dialog = ConfirmDialog(["메인 화면으로 가시겠습니까?"], default="no")
    result = dialog.handle_event(event)   # "yes" / "no" / None
    dialog.draw()                         # 뒤 화면을 어둡게 덮고 가운데에 창

- 왼쪽/오른쪽 방향키 + Enter(Space·Z), 또는 마우스. ESC = 아니오 (escape_result로 바꿀 수 있음, 예: "cancel")
"""
import pico2d
import pico2d.pico2d as pico2d_core

import game_framework
import sound

SCREEN_W, SCREEN_H = game_framework.SCREEN_WIDTH, game_framework.SCREEN_HEIGHT
BOLD_FONT = r"C:\Windows\Fonts\malgunbd.ttf"
WHITE = (255, 255, 255)
GOLD = (255, 214, 110)

DIALOG_BOX = (500, 330, 1420, 750)
YES_BOX = (700, 380, 900, 456)
NO_BOX = (1020, 380, 1220, 456)
LINE_H = 56
BORDER = 5


def text_width(font, text):
    width, height = pico2d_core.c_int(), pico2d_core.c_int()
    pico2d_core.TTF_SizeUTF8(font.font, text.encode("utf-8"), width, height)
    return width.value


def draw_box(box, color, fill_alpha=0, thickness=BORDER):
    left, bottom, right, top = box
    if fill_alpha:
        pico2d.draw_rectangle(left, bottom, right, top, 0, 0, 0, fill_alpha, True)
    for i in range(thickness):
        pico2d.draw_rectangle(left + i, bottom + i, right - i, top - i, *color, 255, False)


def inside(box, x, y):
    left, bottom, right, top = box
    return left <= x <= right and bottom <= y <= top


class ConfirmDialog:
    message_font = button_font = None

    def __init__(self, lines, default="no", escape_result="no"):
        if ConfirmDialog.message_font is None:
            ConfirmDialog.message_font = pico2d.load_font(BOLD_FONT, 34)
            ConfirmDialog.button_font = pico2d.load_font(BOLD_FONT, 38)
        self.lines = list(lines)
        self.choice = default
        self.escape_result = escape_result

    def handle_event(self, event):
        if event.type == pico2d.SDL_KEYDOWN:
            if event.key == pico2d.SDLK_ESCAPE:
                return self.escape_result
            if event.key in (pico2d.SDLK_LEFT, pico2d.SDLK_RIGHT):
                self.choice = "no" if self.choice == "yes" else "yes"
                sound.move()
            elif event.key in (pico2d.SDLK_RETURN, pico2d.SDLK_SPACE, pico2d.SDLK_z):
                sound.click()
                return self.choice
        elif event.type in (pico2d.SDL_MOUSEMOTION, pico2d.SDL_MOUSEBUTTONDOWN):
            x, y = event.x, SCREEN_H - 1 - event.y
            for name, box in (("yes", YES_BOX), ("no", NO_BOX)):
                if inside(box, x, y):
                    if name != self.choice:
                        sound.move()            # 마우스로 다른 버튼에 올림
                    self.choice = name
                    if event.type == pico2d.SDL_MOUSEBUTTONDOWN:
                        sound.click()
                        return name
        return None

    def draw(self):
        pico2d_core.SDL_SetRenderDrawBlendMode(
            pico2d_core.renderer, pico2d_core.SDL_BLENDMODE_BLEND
        )
        pico2d.draw_rectangle(0, 0, SCREEN_W, SCREEN_H, 0, 0, 0, 150, True)   # 뒤를 어둡게
        draw_box(DIALOG_BOX, WHITE, fill_alpha=235)
        left, bottom, right, top = DIALOG_BOX
        # 글 줄들을 버튼 위쪽 가운데에 모음
        middle = (top - 40 + YES_BOX[3] + 40) / 2
        first_y = middle + (len(self.lines) - 1) * LINE_H / 2
        for i, line in enumerate(self.lines):
            width = text_width(self.message_font, line)
            self.message_font.draw(
                (left + right) / 2 - width / 2, first_y - i * LINE_H, line, WHITE
            )
        for name, box, label in (("yes", YES_BOX, "예"), ("no", NO_BOX, "아니오")):
            color = GOLD if self.choice == name else WHITE
            draw_box(box, color, fill_alpha=170)
            b_left, b_bottom, b_right, b_top = box
            width = text_width(self.button_font, label)
            self.button_font.draw(
                (b_left + b_right) / 2 - width / 2, (b_bottom + b_top) / 2, label, color
            )
