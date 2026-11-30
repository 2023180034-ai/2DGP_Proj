"""능력치 강화 창: 골드를 써서 능력치 레벨을 올린다

- 캐릭터 정보 창(status_window.py, N 키)과 따로 쓰는 별도 창, 강화 창의 '능력치' 탭 ('스킬' 탭은 skill_tab.py)
- 능력치 규칙(STAT_RULES, stat_value, is_max)은 status_window.py 것을 그대로 가져와 씀
  -> 두 창의 숫자가 항상 같음
- 글자(제목·이름·머리말)는 창 그림에 들어 있고, 숫자만 코드에서 그림 -> 폰트 파일 필요 없음

조작: 위/아래 방향키로 능력치 선택, Enter로 강화 / 마우스: 줄에 올리면 선택, 누르면 강화
화면 위치는 아직 정하지 않음 -> WINDOW_POS 값만 바꾸면 됨
"""
from pathlib import Path

from pico2d import load_image, SDL_KEYDOWN, SDL_MOUSEBUTTONDOWN, SDL_MOUSEMOTION, SDLK_UP, SDLK_DOWN, SDLK_RETURN

import game_framework
import sound
from status_window import STAT_RULES, stat_value, is_max

IMAGE_DIR = str(Path(__file__).resolve().parent.parent / 'sprites' / 'ui') + '/'
WINDOW_POS = (game_framework.SCREEN_WIDTH // 2, game_framework.SCREEN_HEIGHT // 2)  # 화면 가운데


# ---------------- 강화 비용 (임시) ----------------
BOMB_MAX_COSTS = (2000, 5000)      # 폭탄 개수 1->2, 2->3
# 나머지: 한 단계 비용 x (현재 레벨 + 1) 골드 -> 레벨 L까지 누적 = 한 단계 x L(L+1)/2 (밸런스 문서 1장)
COST_STEPS = {
    'hp': 300,          # 20레벨(500)까지 63,000
    'atk': 200,         # 최대 없음 (10레벨 11,000 / 20레벨 42,000)
    'atk_speed': 300,   # 10레벨(4.0회/초)까지 16,500 - 초당 피해에 곱해져서 비쌈
    'stamina': 100,     # 10레벨(150)까지 5,500
    'move_speed': 150,  # 10레벨(10)까지 8,250
    'gold_rate': 400,   # 10레벨(2.0배)까지 22,000 - 골드를 늘려 주므로 비쌈
    'dash_cd': 200,     # 10레벨(2초)까지 11,000
    'bomb_dmg': 200,    # 10레벨(1,300)까지 11,000
    'heal': 150,        # 10레벨(150)까지 8,250
}


def upgrade_cost(key, level):
    """level -> level+1 로 올리는 데 드는 골드 (폭탄 개수는 2,000 / 5,000, 나머지는 COST_STEPS x (현재 레벨 + 1))."""
    if key == 'bomb_max':
        return BOMB_MAX_COSTS[min(level, len(BOMB_MAX_COSTS) - 1)]
    return COST_STEPS.get(key, 100) * (level + 1)


# ---------------- 창 그림 안 배치 (창 왼쪽 위 기준 px) ----------------
WIN_W, WIN_H = 760, 872            # 7번째 줄(폭탄 개수) + 8~10번째 줄(대쉬 쿨타임·폭탄 피해·물약 회복량)을 끼워 넣어 늘어남 (sprites/ui/make_stat_rows.py)
ROW0, ROW_H = 168, 58              # 첫 줄 가운데 y, 줄 간격
ROW_LEFT = 24                      # 선택 표시(712x52) 왼쪽 x
ROW_W = 712                        # 줄 폭 (마우스 판정)
LV_X = 284                         # 레벨 숫자 왼쪽 x
CUR_RIGHT = 430                    # 현재 값 오른쪽 끝 x
NEXT_RIGHT = 566                   # 강화 후 값 오른쪽 끝 x
MAX_X = 494                        # MAX 표시 왼쪽 x (강화 후 + 비용 칸을 덮음)
COST_RIGHT = 728                   # 비용 오른쪽 끝 x
GOLD_Y = 788                       # 보유 골드 줄 가운데 y

GLYPHS = '0123456789.,'
GW, GH = 22, 32
ADVANCE = {'.': 10, ',': 10}       # 나머지(숫자)는 18
WHITE, GOLD, RED, GREEN = 3, 2, 1, 0   # 글자 줄 (pico2d 아래 기준 행 번호)

FLASH_TIME = 0.25                  # 강화 성공 시 줄이 번쩍이는 시간
FAIL_TIME = 0.35                   # 골드 부족/최대 레벨일 때 흔들리는 시간


class UpgradeWindow:
    window = glyphs = cursor = flash = max_badge = None

    def __init__(self, x=None, y=None):
        if UpgradeWindow.window is None:
            UpgradeWindow.window = load_image(IMAGE_DIR + 'upgrade_window.png')
            UpgradeWindow.glyphs = load_image(IMAGE_DIR + 'upgrade_glyphs.png')
            UpgradeWindow.cursor = load_image(IMAGE_DIR + 'upgrade_cursor.png')
            UpgradeWindow.flash = load_image(IMAGE_DIR + 'upgrade_flash.png')
            UpgradeWindow.max_badge = load_image(IMAGE_DIR + 'upgrade_max.png')
        self.x = x if x is not None else WINDOW_POS[0]
        self.y = y if y is not None else WINDOW_POS[1]
        self.visible = False
        self.sel = 0                   # 선택한 줄 (0 ~ 6)
        self.flash_t = 0.0
        self.fail_t = 0.0

    def toggle(self):
        self.visible = not self.visible

    # ---------- 입력 ----------
    def row_at(self, x, y):
        """화면 좌표 (x, y)가 몇 번째 능력치 줄 위인지 (아니면 None)."""
        for i in range(len(STAT_RULES)):
            left, cy = self._at(ROW_LEFT, ROW0 + i * ROW_H)
            if left <= x <= left + ROW_W and cy - ROW_H / 2 <= y <= cy + ROW_H / 2:
                return i
        return None

    def handle_event(self, e, levels, wallet):
        """창이 열려 있을 때만 처리. 강화에 성공하면 능력치 키('hp' 등)를 돌려줌, 아니면 None
        levels: {'hp': 3, ...} -> 성공하면 이 딕셔너리의 레벨을 1 올림
        wallet: .gold 와 .spend(amount) 가 있는 객체 (GoldDisplay 그대로 넘기면 됨)"""
        if not self.visible:
            return None
        if e.type in (SDL_MOUSEMOTION, SDL_MOUSEBUTTONDOWN):
            row = self.row_at(e.x, game_framework.SCREEN_HEIGHT - 1 - e.y)
            if row is None:
                return None
            if row != self.sel:
                sound.move()                   # 다른 줄에 올림: 방향키와 같은 소리
                self.sel = row
            if e.type == SDL_MOUSEBUTTONDOWN:
                return self.try_upgrade(levels, wallet)   # 누르면 그 줄 강화 (Enter와 같음)
            return None
        if e.type != SDL_KEYDOWN:
            return None
        if e.key == SDLK_UP:
            self.sel = (self.sel - 1) % len(STAT_RULES)
            sound.move()
        elif e.key == SDLK_DOWN:
            self.sel = (self.sel + 1) % len(STAT_RULES)
            sound.move()
        elif e.key == SDLK_RETURN:
            return self.try_upgrade(levels, wallet)
        return None

    def try_upgrade(self, levels, wallet):
        key = STAT_RULES[self.sel][0]
        lv = levels.get(key, 0)
        if is_max(key, lv) or not wallet.spend(upgrade_cost(key, lv)):
            self.fail_t = FAIL_TIME
            sound.deny()
            return None
        levels[key] = lv + 1
        self.flash_t = FLASH_TIME
        sound.play("upgrade")
        return key

    def update(self):
        dt = game_framework.frame_time
        self.flash_t = max(0.0, self.flash_t - dt)
        self.fail_t = max(0.0, self.fail_t - dt)

    # ---------- 숫자 그리기 ----------
    def _width(self, text):
        return sum(ADVANCE.get(ch, 18) for ch in text)

    def _text(self, text, right, center_y, row):
        x = right - self._width(text)
        for ch in text:
            adv = ADVANCE.get(ch, 18)
            self.glyphs.clip_draw(GLYPHS.index(ch) * GW, row * GH, GW, GH, x + adv / 2, center_y)
            x += adv

    def _at(self, wx, wy):
        """창 그림 좌표(왼쪽 위 기준) -> 화면 좌표"""
        return self.x - WIN_W // 2 + wx, self.y + WIN_H // 2 - wy

    @staticmethod
    def _fmt(val, digits):
        return f'{val:.{digits}f}' if digits else f'{int(val):,}'

    # ---------- 그리기 ----------
    def draw(self, levels, gold):
        """levels: 강화 레벨 딕셔너리 / gold: 보유 골드"""
        if not self.visible:
            return
        self.window.draw(self.x, self.y)

        for i, (key, _, _, _, digits) in enumerate(STAT_RULES):
            lv = levels.get(key, 0)
            cy = ROW0 + i * ROW_H
            shake = 0
            if i == self.sel and self.fail_t > 0:              # 실패: 좌우로 흔들림
                shake = int(6 * (self.fail_t / FAIL_TIME)) * (1 if int(self.fail_t * 40) % 2 else -1)

            if i == self.sel:
                rx, ry = self._at(ROW_LEFT, cy)
                self.cursor.draw_to_origin(rx, ry - 26)
                if self.flash_t > 0:
                    self.flash.opacify(self.flash_t / FLASH_TIME)
                    self.flash.draw_to_origin(rx, ry - 26)
                    self.flash.opacify(1.0)

            x, y = self._at(LV_X, cy)
            self._text(str(lv), x + self._width(str(lv)), y, WHITE)
            x, y = self._at(CUR_RIGHT, cy)
            self._text(self._fmt(stat_value(key, lv), digits), x, y, WHITE)

            if is_max(key, lv):
                x, y = self._at(MAX_X, cy)
                self.max_badge.draw_to_origin(x + shake, y - 20)
                continue
            x, y = self._at(NEXT_RIGHT, cy)
            self._text(self._fmt(stat_value(key, lv + 1), digits), x, y, GREEN)
            cost = upgrade_cost(key, lv)
            x, y = self._at(COST_RIGHT, cy)
            self._text(f'{cost:,}', x + shake, y, GOLD if gold >= cost else RED)

        x, y = self._at(COST_RIGHT, GOLD_Y)
        self._text(f'{int(gold):,}', x, y, GOLD)
