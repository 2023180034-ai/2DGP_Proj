"""게임을 멈추고 띄우는 창 모드: 캐릭터 정보 창(C 키), 능력치 강화 창

둘 다 맵 선택 패널(M 키)처럼 game_framework.push_mode()로 띄워서,
창이 열린 동안 뒤의 게임(IngameMode)은 update되지 않고 화면만 그대로 보인다.
"""
import pico2d

import game_framework
from confirm_dialog import ConfirmDialog


class StatusMode(game_framework.Mode):
    """C 키: 현재 능력치·보유 골드·특수 재화를 보여 주는 정보 창. C 또는 ESC로 닫기."""

    def __init__(self, ingame_mode):
        self.ingame_mode = ingame_mode

    def enter(self):
        self.ingame_mode.status_window.visible = True

    def exit(self):
        self.ingame_mode.status_window.visible = False

    def handle_event(self, event):
        if event.type == pico2d.SDL_KEYDOWN and event.key in (
            pico2d.SDLK_c,
            pico2d.SDLK_ESCAPE,
        ):
            game_framework.pop_mode()

    def draw(self):
        ingame = self.ingame_mode
        ingame.draw()
        ingame.status_window.draw(
            ingame.levels,
            ingame.gold_ui.gold,
            ingame.special,
        )


class UpgradeMode(game_framework.Mode):
    """사망 화면의 '강화' 버튼으로만 여는 능력치 강화 창.

    U 또는 ESC로 닫으면 사망 화면으로 돌아간다.
    """

    HOLD_DELAY = 0.4        # Enter를 이만큼 누르고 있으면
    HOLD_INTERVAL = 0.08    # 이 간격으로 계속 강화

    def __init__(self, ingame_mode, on_close=None):
        """on_close: 창을 닫은 뒤 부를 함수 (보스를 잡고 포털을 타고 왔으면 다음 스테이지로)"""
        self.ingame_mode = ingame_mode
        self.on_close = on_close
        self.enter_held = None  # Enter를 누르고 있는 시간 (안 누르면 None)
        self.next_repeat = 0.0

    def enter(self):
        self.ingame_mode.upgrade_window.visible = True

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
        self.ingame_mode.gold_ui.update()

    def draw(self):
        ingame = self.ingame_mode
        ingame.draw()
        ingame.upgrade_window.draw(ingame.levels, ingame.gold_ui.gold)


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
