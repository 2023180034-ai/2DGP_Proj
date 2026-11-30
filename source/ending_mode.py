"""엔딩 화면: 보스3(드래곤)을 잡고 포털을 타면 뜸

    축하합니다.
    멸망한 성을 지배하던 드래곤을 처치하였습니다.
    [강화 화면으로]  [메인 화면으로]

- 왼쪽/오른쪽 방향키 + Enter(Space·Z), 또는 마우스. 기본 선택은 '메인 화면으로'
- 강화 화면으로: 능력치 강화 창(UpgradeMode)을 띄우고, 닫으면(U·ESC) 다시 이 화면
- 메인 화면으로: 저장하고 메인 화면 (IngameMode.go_to_title)
- 배경: 드래곤이 있던 자리로 카메라를 옮긴 게임 화면을 어둡게 덮고, 가운데에 열린 포털(뿅 하고 나타나 둥둥)
- 배경음은 잔잔한 메뉴 음악으로 바뀜
"""
import pico2d
import pico2d.pico2d as pico2d_core

import game_framework
import sound
from portal import Portal
from confirm_dialog import BORDER, BOLD_FONT, GOLD, WHITE, draw_box, inside, text_width

SCREEN_W, SCREEN_H = game_framework.SCREEN_WIDTH, game_framework.SCREEN_HEIGHT
TITLE_TEXT = "축하합니다."
MESSAGE_TEXT = "멸망한 성을 지배하던 드래곤을 처치하였습니다."
BUTTONS = (("upgrade", "강화 화면으로"), ("main", "메인 화면으로"))
BUTTON_W, BUTTON_H, BUTTON_GAP = 340, 84, 80
BUTTON_Y = 150                          # 버튼 가운데 y (화면 아래)
TITLE_Y = SCREEN_H - 150                # 글은 화면 위, 쓰러진 드래곤은 가운데
MESSAGE_Y = SCREEN_H - 250
MENU_MUSIC = "calm_music"
BACKGROUND_DIM = 120                    # 배경을 덮는 어둠 (0~255, 쓰러진 드래곤이 보이게)
PORTAL_FOOT_SCREEN_Y = 330              # 포털 바닥(그림자)이 화면에서 이 높이 (글과 버튼 사이)
PORTAL_SIZE = 1.4                       # 게임 속 포털보다 이만큼 크게
PORTAL_DELAY = 0.5                      # 화면이 어두워진 뒤 이만큼 지나서 포털이 열림


def _button_box(index):
    total = BUTTON_W * len(BUTTONS) + BUTTON_GAP * (len(BUTTONS) - 1)
    left = SCREEN_W / 2 - total / 2 + index * (BUTTON_W + BUTTON_GAP)
    return left, BUTTON_Y - BUTTON_H / 2, left + BUTTON_W, BUTTON_Y + BUTTON_H / 2


class EndingMode(game_framework.Mode):
    def __init__(self, ingame_mode):
        self.ingame_mode = ingame_mode
        self.selected = 1               # '메인 화면으로'
        self.time = 0.0

    def enter(self):
        self.title_font = pico2d.load_font(BOLD_FONT, 96)
        self.message_font = pico2d.load_font(BOLD_FONT, 40)
        self.button_font = pico2d.load_font(BOLD_FONT, 38)
        sound.stop_all()
        sound.ensure_music(MENU_MUSIC, fade_in=2.0)   # 전투 음악 -> 잔잔한 음악
        ingame = self.ingame_mode
        ingame.portal = None                          # 들어간(다 닫힌) 포털은 치움
        dragon = ingame.boss3
        if dragon is not None:                        # 드래곤이 있던 자리로 카메라를 옮김
            ingame.camera.reset(dragon.x, dragon.y + SCREEN_H / 2 - PORTAL_FOOT_SCREEN_Y)
        scale = ingame.player.collision_radius / 24 * PORTAL_SIZE
        self.portal = Portal(ingame.camera.x + SCREEN_W / 2, ingame.camera.y + PORTAL_FOOT_SCREEN_Y, scale)

    def handle_event(self, event):
        if event.type == pico2d.SDL_KEYDOWN:
            if event.key in (pico2d.SDLK_LEFT, pico2d.SDLK_RIGHT):
                self.selected = 1 - self.selected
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
        sound.click()
        if action == "upgrade":
            from window_modes import UpgradeMode   # 서로 불러오는 고리를 피하려고 여기서
            game_framework.push_mode(UpgradeMode(self.ingame_mode))
        else:
            self.ingame_mode.go_to_title()

    def update(self, delta_time):
        self.time += delta_time
        if self.time >= PORTAL_DELAY:
            self.portal.update(delta_time)          # 열림 -> 둥둥        self.ingame_mode.gold_ui.update()

    def draw(self):
        ingame = self.ingame_mode
        ingame.draw()
        pico2d_core.SDL_SetRenderDrawBlendMode(pico2d_core.renderer, pico2d_core.SDL_BLENDMODE_BLEND)
        fade = min(1.0, self.time / 0.8)                 # 0.8초 동안 어두워지며 글이 나타남
        pico2d.draw_rectangle(0, 0, SCREEN_W, SCREEN_H, 0, 0, 0, round(BACKGROUND_DIM * fade), True)
        if self.time >= PORTAL_DELAY:
            self.portal.draw(ingame.camera.x, ingame.camera.y)   # 어둠 위에 밝게 열린 포털
        if fade < 0.3:
            return
        for text, font, y, color in ((TITLE_TEXT, self.title_font, TITLE_Y, GOLD),
                                     (MESSAGE_TEXT, self.message_font, MESSAGE_Y, WHITE)):
            x = SCREEN_W / 2 - text_width(font, text) / 2
            font.draw(x + 4, y - 4, text, (0, 0, 0))
            font.draw(x, y, text, color)
        for index, (_, label) in enumerate(BUTTONS):
            box = _button_box(index)
            color = GOLD if index == self.selected else WHITE
            draw_box(box, color, fill_alpha=200, thickness=BORDER + (2 if index == self.selected else 0))
            left, bottom, right, top = box
            self.button_font.draw((left + right) / 2 - text_width(self.button_font, label) / 2,
                                  (bottom + top) / 2, label, color)
