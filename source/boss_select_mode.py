"""보스 선택 화면 (사망 화면 '다시 시작')

- 큰 네모 칸 3개: 보스 1 · 2 · 3. 열린 보스는 정면 대기 그림 + 이름, 아직 안 열린 보스는 가운데 '???'
- 보스 1은 처음부터 열림. 보스를 잡고 포털을 타고 다음 스테이지로 가야 다음 보스가 열림 (IngameMode.unlocked, 저장됨)
- 배경: 열린 보스 중 가장 뒤 보스의 맵 그림 (보스1만 -> 보스1 맵, 보스2까지 -> 보스2 맵, 보스3까지 -> 보스3 맵), 어둡게 덮음
- 왼쪽/오른쪽 방향키(열린 칸만) 또는 마우스를 올려 고름, Enter(Space·Z)·칸 클릭 = 그 보스와 처음부터, ESC·[뒤로가기] = 사망 화면으로
"""
from pathlib import Path

import pico2d
import pico2d.pico2d as pico2d_core

import game_framework
import sound
from confirm_dialog import BOLD_FONT, GOLD, WHITE, draw_box, inside, text_width

SCREEN_W, SCREEN_H = game_framework.SCREEN_WIDTH, game_framework.SCREEN_HEIGHT
SPRITES = Path(__file__).resolve().parent.parent / "sprites"
GRAY = (110, 106, 104)
BACKGROUND_DIM = 110                     # 배경 맵을 덮는 어둠 (0~255)
DIM = (170, 160, 150)

# 맵, 이름, (그림, 칸 가로, 칸 세로, 정면 줄(pico2d 아래 기준), 그릴 배율, 칸 가운데를 네모 가운데보다 올리는 양)
BOSSES = [
    ("boss1", "방패병", ("boss1/boss1_idle.png", 64, 64, 0, 5.6, 20)),
    ("boss2", "궁수", ("boss2/boss2_idle.png", 128, 128, 0, 3.4, 40)),
    ("boss3", "드래곤", ("boss3/phase1/dragon_idle.png", 256, 200, 0, 2.3, 50)),
]
BOX_W, BOX_H, BOX_GAP = 460, 600, 70
BOX_BOTTOM = 230
NAME_Y = BOX_BOTTOM + 60                 # 네모 안 아래쪽 이름
TITLE_Y = SCREEN_H - 110
BACK_BOX = (60, 50, 360, 140)
HINT_TEXT = "← → 고르기 · Enter 또는 클릭으로 시작"


def _box(index):
    total = BOX_W * len(BOSSES) + BOX_GAP * (len(BOSSES) - 1)
    left = SCREEN_W / 2 - total / 2 + index * (BOX_W + BOX_GAP)
    return left, BOX_BOTTOM, left + BOX_W, BOX_BOTTOM + BOX_H


class BossSelectMode(game_framework.Mode):
    def __init__(self, ingame_mode):
        self.ingame_mode = ingame_mode
        unlocked = self._unlocked()
        current = ingame_mode.current_map_id
        self.selected = next((i for i, b in enumerate(BOSSES) if b[0] == current and i in unlocked), 0)
        self.hover = None                 # 마우스가 '뒤로가기'에 올라가 있으면 "back"
        self.shake = 0.0                  # 잠긴 칸을 누르면 흔들림
        self.shake_index = None

    def enter(self):
        self.ingame_mode.ui_hidden = True    # 뒤의 체력바('보스 1' 등)·HUD는 숨김
        self.title_font = pico2d.load_font(BOLD_FONT, 64)
        self.name_font = pico2d.load_font(BOLD_FONT, 38)
        self.lock_font = pico2d.load_font(BOLD_FONT, 150)
        self.button_font = pico2d.load_font(BOLD_FONT, 40)
        self.hint_font = pico2d.load_font(BOLD_FONT, 28)
        self.images = [pico2d.load_image(str(SPRITES / art[0])) for _, _, art in BOSSES]
        from ingame_mode import MAP_IMAGE_PATHS        # 서로 불러오는 고리를 피하려고 여기서
        latest = max(self._unlocked())                 # 열린 보스 중 가장 뒤
        self.background = pico2d.load_image(str(MAP_IMAGE_PATHS[BOSSES[latest][0]]))

    def exit(self):
        self.ingame_mode.ui_hidden = False

    def _unlocked(self):
        return {i for i, (map_id, _, _) in enumerate(BOSSES) if map_id in self.ingame_mode.unlocked}

    # ---------- 입력 ----------
    def handle_event(self, event):
        unlocked = sorted(self._unlocked())
        if event.type == pico2d.SDL_KEYDOWN:
            if event.key == pico2d.SDLK_ESCAPE:
                self._back()
            elif event.key in (pico2d.SDLK_LEFT, pico2d.SDLK_RIGHT):
                step = -1 if event.key == pico2d.SDLK_LEFT else 1
                k = unlocked.index(self.selected) if self.selected in unlocked else 0
                self.selected = unlocked[(k + step) % len(unlocked)]   # 열린 칸만 오감
                sound.move()
            elif event.key in (pico2d.SDLK_RETURN, pico2d.SDLK_SPACE, pico2d.SDLK_z):
                self._start()
        elif event.type in (pico2d.SDL_MOUSEMOTION, pico2d.SDL_MOUSEBUTTONDOWN):
            x, y = event.x, SCREEN_H - 1 - event.y
            click = event.type == pico2d.SDL_MOUSEBUTTONDOWN
            hover = "back" if inside(BACK_BOX, x, y) else None
            if hover is not None and hover != self.hover:
                sound.move()                    # 마우스로 뒤로가기에 올림
            self.hover = hover
            if click and self.hover == "back":
                self._back()
                return
            for index in range(len(BOSSES)):
                if inside(_box(index), x, y):
                    if index in unlocked:
                        if index != self.selected:
                            sound.move()           # 마우스로 다른 칸에 올림: 방향키와 같은 소리
                        self.selected = index      # 마우스를 올리면 고름
                        if click:
                            self._start()          # 누르면 그 보스와 시작
                            return
                    elif click:
                        self.shake, self.shake_index = 0.3, index   # 잠긴 칸: 흔들림

    def _back(self):
        sound.click()
        game_framework.pop_mode()            # 사망 화면으로

    def _start(self):
        sound.click()
        map_id = BOSSES[self.selected][0]
        game_framework.pop_mode()
        self.ingame_mode.reset_map(map_id)   # 그 보스와 처음부터

    def update(self, delta_time):
        self.shake = max(0.0, self.shake - delta_time)

    # ---------- 그리기 ----------
    def draw(self):
        bg = self.background                           # 화면을 꽉 채우게 (가운데 맞춤)
        scale = max(SCREEN_W / bg.w, SCREEN_H / bg.h)
        bg.draw(SCREEN_W / 2, SCREEN_H / 2, bg.w * scale, bg.h * scale)
        pico2d_core.SDL_SetRenderDrawBlendMode(pico2d_core.renderer, pico2d_core.SDL_BLENDMODE_BLEND)
        pico2d.draw_rectangle(0, 0, SCREEN_W, SCREEN_H, 0, 0, 0, BACKGROUND_DIM, True)
        title = "도전할 보스를 선택"
        self.title_font.draw(SCREEN_W / 2 - text_width(self.title_font, title) / 2, TITLE_Y, title, GOLD)
        unlocked = self._unlocked()
        for index, (map_id, name, (path, cw, ch, row, scale, up)) in enumerate(BOSSES):
            left, bottom, right, top = _box(index)
            if self.shake > 0 and index == self.shake_index:
                dx = 8 * (1 if int(self.shake * 40) % 2 else -1)
                left, right = left + dx, right + dx
            box = (left, bottom, right, top)
            cx, cy = (left + right) / 2, (bottom + top) / 2
            if index in unlocked:
                selected = index == self.selected
                color = GOLD if selected else WHITE
                draw_box(box, color, fill_alpha=200, thickness=6 + (3 if selected else 0))
                self.images[index].clip_draw(0, row * ch, cw, ch, cx, cy + up, cw * scale, ch * scale)
                self.name_font.draw(cx - text_width(self.name_font, name) / 2, NAME_Y, name, color)
            else:
                draw_box(box, GRAY, fill_alpha=200, thickness=6)
                mark = "???"
                self.lock_font.draw(cx - text_width(self.lock_font, mark) / 2, cy, mark, GRAY)
        color = GOLD if self.hover == "back" else WHITE
        draw_box(BACK_BOX, color, fill_alpha=200)
        left, bottom, right, top = BACK_BOX
        label = "뒤로가기"
        self.button_font.draw((left + right) / 2 - text_width(self.button_font, label) / 2,
                              (bottom + top) / 2, label, color)
        self.hint_font.draw(SCREEN_W / 2 - text_width(self.hint_font, HINT_TEXT) / 2, (bottom + top) / 2,
                            HINT_TEXT, DIM)
