"""게임을 멈추고 띄우는 창 모드: 캐릭터 정보 창(N 키), 강화 창(능력치 탭 · 스킬 탭)

둘 다 맵 선택 패널(M 키)처럼 game_framework.push_mode()로 띄워서,
창이 열린 동안 뒤의 게임(IngameMode)은 update되지 않고 화면만 그대로 보인다.
"""
import pico2d

import game_framework
import player_skills as ps
import sound
from confirm_dialog import BOLD_FONT, GOLD, WHITE, ConfirmDialog, draw_box, text_width
from upgrade_window import WIN_H, WINDOW_POS

TABS = (("stat", "능력치"), ("skill", "스킬"))
TAB_W, TAB_H, TAB_GAP = 220, 64, 16
TAB_GRAY = (140, 134, 128)


class StatusMode(game_framework.Mode):
    """N 키: 현재 능력치·보유 골드·특수 재화(보스 재화 합계)를 보여 주는 정보 창. N 또는 ESC로 닫기."""

    def __init__(self, ingame_mode):
        self.ingame_mode = ingame_mode

    def enter(self):
        self.ingame_mode.status_window.visible = True

    def exit(self):
        self.ingame_mode.status_window.visible = False

    def handle_event(self, event):
        if event.type == pico2d.SDL_KEYDOWN and event.key in (
            pico2d.SDLK_n,
            pico2d.SDLK_ESCAPE,
        ):
            game_framework.pop_mode()

    def draw(self):
        ingame = self.ingame_mode
        ingame.draw()
        ingame.status_window.draw(
            ingame.levels,
            ingame.gold_ui.gold,
            sum(ingame.materials.values()),
        )


class UpgradeMode(game_framework.Mode):
    """강화 창: 사망 화면 '강화' 버튼 · 포털을 탄 뒤 · 엔딩에서 엶.

    위에 탭 두 개: [능력치] 골드로 능력치 강화 / [스킬] 보스 재화 + 골드로 스킬 해방, X·C 칸에 넣기 (skill_tab.py)
    ← → 또는 Tab으로 탭을 바꿈. U 또는 ESC로 닫는다.
    """

    HOLD_DELAY = 0.4        # Enter를 이만큼 누르고 있으면
    HOLD_INTERVAL = 0.08    # 이 간격으로 계속 강화

    def __init__(self, ingame_mode, on_close=None):
        """on_close: 창을 닫은 뒤 부를 함수 (보스를 잡고 포털을 타고 왔으면 다음 스테이지로)"""
        self.ingame_mode = ingame_mode
        self.on_close = on_close
        self.enter_held = None  # Enter를 누르고 있는 시간 (안 누르면 None)
        self.next_repeat = 0.0
        self.tab = "stat"

    def enter(self):
        from skill_tab import SkillTab
        self.ingame_mode.upgrade_window.visible = True
        self.ingame_mode.material_message = None   # '○○ 획득!'이 창 뒤로 비치지 않게
        self.skill_tab = SkillTab()
        self.tab_font = pico2d.load_font(BOLD_FONT, 34)

    def exit(self):
        self.ingame_mode.upgrade_window.visible = False

    def handle_event(self, event):
        if event.type == pico2d.SDL_KEYDOWN and event.key in (
            pico2d.SDLK_u,
            pico2d.SDLK_ESCAPE,
        ):
            game_framework.pop_mode()
            if self.on_close is not None:
                self.on_close()
            return
        ingame = self.ingame_mode
        if event.type == pico2d.SDL_KEYDOWN and event.key == pico2d.SDLK_F3:
            ingame.add_cheat_gold()     # 개발용: 골드 10만 추가
            return
        if event.type == pico2d.SDL_KEYDOWN and event.key == pico2d.SDLK_F7:
            for key in ps.MATERIALS:    # 개발용: 보스 재화 1개씩
                ingame.materials[key] += 1
            ingame.save_game()
            return
        if event.type == pico2d.SDL_KEYDOWN and event.key in (pico2d.SDLK_LEFT, pico2d.SDLK_RIGHT, pico2d.SDLK_TAB):
            names = [name for name, _ in TABS]
            step = -1 if event.key == pico2d.SDLK_LEFT else 1
            self.tab = names[(names.index(self.tab) + step) % len(names)]
            sound.move()
            self.enter_held = None
            return
        if self.tab == "skill":
            if self.skill_tab.handle_event(event, ingame):
                ingame.save_game()      # 해방·칸 바꾸기마다 저장
            return
        if event.type == pico2d.SDL_KEYUP and event.key == pico2d.SDLK_RETURN:
            self.enter_held = None
        elif event.type == pico2d.SDL_KEYDOWN and event.key == pico2d.SDLK_RETURN:
            self.enter_held = 0.0
            self.next_repeat = self.HOLD_DELAY
        elif event.type == pico2d.SDL_KEYDOWN and event.key in (pico2d.SDLK_UP, pico2d.SDLK_DOWN):
            self.enter_held = None      # 다른 줄로 옮기면 꾹 누르기는 멈춤 (다시 눌러야 함)
        upgraded = ingame.upgrade_window.handle_event(
            event,
            ingame.levels,
            ingame.gold_ui,
        )
        if upgraded:
            self._upgraded()

    def _upgraded(self):
        ingame = self.ingame_mode
        ingame.apply_upgrades()
        ingame.save_game()              # 능력치를 찍을 때마다 저장

    def update(self, delta_time):
        if self.enter_held is not None:     # Enter를 꾹 누르고 있으면 계속 강화 (골드가 모자라면 흔들림)
            self.enter_held += delta_time
            ingame = self.ingame_mode
            while self.enter_held >= self.next_repeat:
                self.next_repeat += self.HOLD_INTERVAL
                if ingame.upgrade_window.try_upgrade(ingame.levels, ingame.gold_ui):
                    self._upgraded()
                else:
                    self.enter_held = None  # 더 못 올리면 멈춤
                    break
        self.ingame_mode.upgrade_window.update()
        self.skill_tab.update()
        self.ingame_mode.gold_ui.update()

    def draw(self):
        ingame = self.ingame_mode
        ingame.draw()
        if self.tab == "stat":
            ingame.upgrade_window.draw(ingame.levels, ingame.gold_ui.gold)
        else:
            self.skill_tab.draw(ingame)
        self._draw_tabs()

    def _draw_tabs(self):
        """창 위쪽 탭: [능력치] [스킬]"""
        cx, cy = WINDOW_POS
        bottom = cy + WIN_H // 2 + 12
        total = TAB_W * len(TABS) + TAB_GAP * (len(TABS) - 1)
        left = cx - total / 2
        for name, label in TABS:
            active = name == self.tab
            box = (left, bottom, left + TAB_W, bottom + TAB_H)
            color = GOLD if active else TAB_GRAY
            draw_box(box, color, fill_alpha=235 if active else 190, thickness=5 if active else 3)
            self.tab_font.draw(left + TAB_W / 2 - text_width(self.tab_font, label) / 2,
                               bottom + TAB_H / 2, label, color if active else WHITE)
            left += TAB_W + TAB_GAP


class ExitConfirmMode(game_framework.Mode):
    """인게임 ESC: '메인 화면으로 가시겠습니까?' [예] [아니오] (기본 아니오).

    창이 떠 있는 동안 게임은 멈춘다. 예 -> 저장하고 메인 화면으로, 아니오·ESC -> 닫고 계속.
    """

    def __init__(self, ingame_mode):
        self.ingame_mode = ingame_mode
        self.dialog = ConfirmDialog(["메인 화면으로 가시겠습니까?"], default="no")

    def handle_event(self, event):
        result = self.dialog.handle_event(event)
        if result == "yes":
            self.ingame_mode.go_to_title()               # 저장하고 메인 화면으로
        elif result == "no":
            game_framework.pop_mode()

    def draw(self):
        self.ingame_mode.draw()
        self.dialog.draw()
