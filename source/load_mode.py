"""불러오기 창 (메인 화면 '모험 이어하기')

배치
- 왼쪽 큰 칸: 고른 저장의 캐릭터 정보 (아무것도 안 골랐으면 테두리만)
    클리어 보스 / 캐릭터 레벨(강화 횟수) / 캐릭터 스탯 / 보유 스킬
- 오른쪽 위에서부터 저장1·저장2·저장3 칸: '저장N' + 저장 시간 (비었으면 '비어 있음')
- 오른쪽 아래 '시작'·'삭제': 처음엔 어둡게(누를 수 없음), 저장이 있는 칸을 고르면 밝아지고 누를 수 있음
    시작(또는 Enter): 그 저장으로 이어서 게임 시작 (골드·강화·깬 보스·마지막 맵)
    삭제(또는 Delete): "저장N을 삭제하시겠습니까?" 확인 창 (기본 아니오) -> 예면 지움
- 왼쪽 아래 "뒤로가기" (또는 ESC): 메인 화면으로

저장 칸은 load_slots() -> save_data.read_slots() (칸 하나 = 아래 형식의 dict, 비었으면 None)
    {
        "saved_at": "2026-11-28 21:30",          # 저장 시간 (보여 줄 글자 그대로)
        "cleared_bosses": ["보스 1"],             # 깬 보스 이름, 없으면 []
        "levels": {"hp": 3, "atk": 2},            # 능력치 강화 레벨 (status_window.STAT_RULES 키)
        "skills": ["combo_slash"],                # 가진 스킬 (SKILL_NAMES 키)
    }
- 능력치는 STAT_LABELS 순서대로, 모르는 키도 키 이름 그대로 보여 줌 -> 능력치가 늘어나도 표만 길어짐
- 스킬도 SKILL_NAMES에 없으면 키 이름 그대로
"""
from pathlib import Path

import pico2d
import pico2d.pico2d as pico2d_core

import game_framework
import save_data
import sound
from confirm_dialog import ConfirmDialog
from status_window import RULE, stat_value

SCREEN_W, SCREEN_H = game_framework.SCREEN_WIDTH, game_framework.SCREEN_HEIGHT
BACKGROUND = Path(__file__).resolve().parent.parent / "sprites" / "ui" / "load_background.png"
BOLD_FONT = r"C:\Windows\Fonts\malgunbd.ttf"
FONT = r"C:\Windows\Fonts\malgun.ttf"

WHITE = (255, 255, 255)
GOLD = (255, 214, 110)
GREY = (120, 120, 120)
DISABLED_TEXT = (95, 95, 100)          # 누를 수 없는 버튼 글자
SOFT = (200, 200, 205)
BORDER = 5

# ---------- 배치 (pico2d 아래 기준 left, bottom, right, top) ----------
INFO_BOX = (82, 143, 1208, 1001)
SLOT_LEFT, SLOT_RIGHT = 1355, 1808
SLOT_TOP, SLOT_H, SLOT_GAP = 1001, 160, 40
SLOT_COUNT = 3
START_BOX = (1403, 143, 1593, 217)
DELETE_BOX = (1618, 143, 1808, 217)
BACK_BOX = (82, 36, 302, 110)            # 왼쪽 큰 칸 아래, 왼쪽 끝 맞춤

# ---------- 보여 줄 이름 ----------
STAT_LABELS = {
    "hp": "체력",
    "atk": "공격력",
    "atk_speed": "공격 속도",
    "stamina": "스태미나",
    "move_speed": "이동 속도",
    "gold_rate": "골드 획득",
    "bomb_max": "폭탄 개수",
    "dash_cd": "대쉬 쿨타임",
    "bomb_dmg": "폭탄 피해",
    "heal": "물약 회복량",
}
SKILL_NAMES = {
    "combo_slash": "연속 베기",
    "guard": "막기",
    "spread": "스프레드 에로우",
    "breath": "브레스",
}

# 정보 칸 안 배치
INFO_PAD = 60                  # 칸 안쪽 여백
SECTION_GAP = 34               # 항목 사이 (최소)
MAX_SECTION_GAP = 90           # 내용이 적을 때 칸을 채우려고 벌어지는 최대 간격
HEADER_SIZE, VALUE_SIZE = 40, 34
STAT_COLUMNS = 2
STAT_ROW_H = 54


def load_slots():
    """저장 칸 3개 (saves/slot1~3.json, 없으면 None). 형식은 save_data.py 설명."""
    return save_data.read_slots()


def _text_width(font, text):
    width, height = pico2d_core.c_int(), pico2d_core.c_int()
    pico2d_core.TTF_SizeUTF8(font.font, text.encode("utf-8"), width, height)
    return width.value


def _box(box, color, fill_alpha=0, thickness=BORDER):
    left, bottom, right, top = box
    if fill_alpha:
        pico2d.draw_rectangle(left, bottom, right, top, 0, 0, 0, fill_alpha, True)
    for i in range(thickness):
        pico2d.draw_rectangle(left + i, bottom + i, right - i, top - i, *color, 255, False)


def _object_particle(number):
    """숫자를 읽었을 때 받침이 있으면 '을', 없으면 '를' (1 일을, 2 이를, 3 삼을 ...)."""
    return "를" if number % 10 in (2, 4, 5, 9) and number % 100 not in (10,) else "을"


def _inside(box, x, y):
    left, bottom, right, top = box
    return left <= x <= right and bottom <= y <= top


def stat_lines(levels):
    """[(이름, 값 글자)]: 알려진 능력치는 정해진 순서, 그 밖의 키는 뒤에 키 이름 그대로."""
    keys = [key for key in STAT_LABELS if key in RULE]
    keys += [key for key in RULE if key not in keys]
    keys += [key for key in levels if key not in keys]
    lines = []
    for key in keys:
        level = levels.get(key, 0)
        if key in RULE:
            digits = RULE[key][4]
            value = f"{stat_value(key, level):.{digits}f}"
        else:
            value = str(level)
        label = STAT_LABELS.get(key, key)
        lines.append((label, f"{value}  (Lv.{level})" if level else value))
    return lines


class LoadMode(game_framework.Mode):
    def enter(self):
        self.background = pico2d.load_image(str(BACKGROUND))
        self.font_slot = pico2d.load_font(BOLD_FONT, 44)
        self.font_time = pico2d.load_font(FONT, 28)
        self.font_header = pico2d.load_font(BOLD_FONT, HEADER_SIZE)
        self.font_value = pico2d.load_font(FONT, VALUE_SIZE)
        self.font_button = pico2d.load_font(BOLD_FONT, 38)
        self.slots = load_slots()
        self.selected = None     # 고른 저장 칸 번호
        self.confirm = None      # 삭제 확인 창
        self.hover = None        # 마우스가 올라간 것 ("slot", n) / "start" / "delete"

    # ---------- 위치 ----------
    @staticmethod
    def slot_box(index):
        top = SLOT_TOP - index * (SLOT_H + SLOT_GAP)
        return SLOT_LEFT, top - SLOT_H, SLOT_RIGHT, top

    @property
    def buttons_enabled(self):
        return self.selected is not None and self.slots[self.selected] is not None

    def _thing_at(self, x, y):
        if _inside(BACK_BOX, x, y):
            return "back"
        for index in range(SLOT_COUNT):
            if _inside(self.slot_box(index), x, y):
                return ("slot", index)
        if self.buttons_enabled:
            if _inside(START_BOX, x, y):
                return "start"
            if _inside(DELETE_BOX, x, y):
                return "delete"
        return None

    # ---------- 입력 ----------
    def handle_event(self, event):
        if self.confirm is not None:
            result = self.confirm.handle_event(event)
            if result == "yes":
                save_data.delete_slot(self.selected)
                self.slots = load_slots()
                self.confirm = None
                self.selected = None
            elif result is not None:
                self.confirm = None
            return
        if event.type == pico2d.SDL_KEYDOWN:
            if event.key == pico2d.SDLK_ESCAPE:
                game_framework.pop_mode()
            elif event.key in (pico2d.SDLK_RETURN, pico2d.SDLK_SPACE, pico2d.SDLK_z):
                self.start()
            elif event.key == pico2d.SDLK_DELETE:
                self.ask_delete()
            elif event.key in (pico2d.SDLK_UP, pico2d.SDLK_DOWN):
                step = -1 if event.key == pico2d.SDLK_UP else 1
                if self.selected is None:
                    self.selected = 0 if step > 0 else SLOT_COUNT - 1
                else:
                    self.selected = (self.selected + step) % SLOT_COUNT
                sound.move()
        elif event.type in (pico2d.SDL_MOUSEMOTION, pico2d.SDL_MOUSEBUTTONDOWN):
            thing = self._thing_at(event.x, SCREEN_H - 1 - event.y)
            if thing is not None and thing != self.hover and event.type == pico2d.SDL_MOUSEMOTION:
                sound.move()                    # 마우스로 다른 칸·버튼에 올림: 방향키와 같은 소리
            self.hover = thing
            if event.type == pico2d.SDL_MOUSEBUTTONDOWN:
                if thing == "back":
                    sound.click()
                    game_framework.pop_mode()
                elif isinstance(thing, tuple):
                    sound.click()
                    self.selected = thing[1]
                elif thing == "start":
                    self.start()
                elif thing == "delete":
                    self.ask_delete()

    def start(self):
        """고른 저장으로 이어서 게임 시작."""
        if not self.buttons_enabled:
            return
        sound.click()
        from ingame_mode import IngameMode  # 서로 불러오는 고리를 피하려고 여기서
        slot, data = self.selected, self.slots[self.selected]
        game_framework.pop_mode()                                       # 메인 화면으로 돌아간 뒤
        game_framework.change_mode(IngameMode(save_slot=slot, load=data))  # 메인 화면을 게임으로

    def ask_delete(self):
        if not self.buttons_enabled:
            return
        sound.click()
        self.confirm = ConfirmDialog(
            [f"저장{self.selected + 1}{_object_particle(self.selected + 1)} 삭제하시겠습니까?",
             "삭제한 저장은 되돌릴 수 없습니다."],
            default="no", escape_result="no",
        )

    # ---------- 그리기 ----------
    def draw(self):
        self.background.draw_to_origin(0, 0, SCREEN_W, SCREEN_H)
        pico2d_core.SDL_SetRenderDrawBlendMode(
            pico2d_core.renderer, pico2d_core.SDL_BLENDMODE_BLEND
        )
        _box(INFO_BOX, WHITE, fill_alpha=120)
        if self.selected is not None:
            self._draw_info(self.slots[self.selected])
        for index in range(SLOT_COUNT):
            self._draw_slot(index)
        self._draw_button(START_BOX, "시작", "start")
        self._draw_button(DELETE_BOX, "삭제", "delete")
        self._draw_back_button()
        if self.confirm is not None:
            self.confirm.draw()

    def _draw_back_button(self):
        color = GOLD if self.hover == "back" else WHITE
        _box(BACK_BOX, color, fill_alpha=170)
        left, bottom, right, top = BACK_BOX
        label = "뒤로가기"
        width = _text_width(self.font_button, label)
        self.font_button.draw((left + right) / 2 - width / 2, (bottom + top) / 2, label, color)

    def _draw_slot(self, index):
        box = self.slot_box(index)
        save = self.slots[index]
        if index == self.selected:
            color = GOLD
        elif self.hover == ("slot", index):
            color = (235, 225, 200)
        else:
            color = WHITE
        _box(box, color, fill_alpha=170, thickness=BORDER + (2 if index == self.selected else 0))
        left, bottom, right, top = box
        self.font_slot.draw(left + 36, top - 52, f"저장{index + 1}", color)
        if save is None:
            self.font_time.draw(left + 36, bottom + 46, "비어 있음", GREY)
        else:
            self.font_time.draw(left + 36, bottom + 46, save.get("saved_at", ""), SOFT)

    def _draw_button(self, box, label, name):
        if not self.buttons_enabled:
            color = DISABLED_TEXT              # 비활성화: 어둡게, 무슨 버튼인지만 보이게
            _box(box, GREY, fill_alpha=150)
        else:
            color = GOLD if self.hover == name else WHITE
            _box(box, color, fill_alpha=170)
        left, bottom, right, top = box
        width = _text_width(self.font_button, label)
        self.font_button.draw((left + right) / 2 - width / 2, (bottom + top) / 2, label, color)

    def _draw_info(self, save):
        left, bottom, right, top = INFO_BOX
        if save is None:
            text = "비어 있는 저장 칸"
            width = _text_width(self.font_header, text)
            self.font_header.draw((left + right) / 2 - width / 2, (bottom + top) / 2, text, GREY)
            return
        # 한 번 재 보고 남는 높이를 항목 사이에 고르게 나눠서 칸을 채운다 (항목이 늘면 간격이 줄어듦)
        end_y = self._layout_info(save, SECTION_GAP, draw=False)
        spare = end_y - (bottom + INFO_PAD)
        gap = SECTION_GAP + max(0.0, min(MAX_SECTION_GAP - SECTION_GAP, spare / 3))
        self._layout_info(save, gap, draw=True)

    def _layout_info(self, save, gap, draw):
        """정보 칸 내용을 위에서부터 배치하고, 마지막 줄 아래 y를 돌려준다."""
        left, bottom, right, top = INFO_BOX
        x = left + INFO_PAD
        inner_right = right - INFO_PAD
        y = top - INFO_PAD - HEADER_SIZE / 2

        def header(title):
            nonlocal y
            if draw:
                self.font_header.draw(x, y, title, GOLD)
            y -= HEADER_SIZE / 2 + 12
            if draw:
                pico2d.draw_rectangle(x, y, inner_right, y + 1, *GOLD, 90, True)
            y -= 16 + VALUE_SIZE / 2

        def line(text, color=WHITE):
            nonlocal y
            if draw:
                self.font_value.draw(x + 6, y, text, color)
            y -= VALUE_SIZE / 2 + gap + HEADER_SIZE / 2

        bosses = save.get("cleared_bosses") or []
        header("클리어 보스")
        line(", ".join(bosses) if bosses else "없음", WHITE if bosses else SOFT)

        levels = save.get("levels", {})
        upgrades = sum(levels.values())
        header("캐릭터 레벨")
        line(f"Lv. {upgrades}   (강화 {upgrades}회)")

        header("캐릭터 스탯")
        stats = stat_lines(levels)
        column_w = (inner_right - x) / STAT_COLUMNS
        if draw:
            for i, (label, value) in enumerate(stats):
                column, row = i % STAT_COLUMNS, i // STAT_COLUMNS
                cx = x + 6 + column * column_w
                cy = y - row * STAT_ROW_H
                self.font_value.draw(cx, cy, label, SOFT)
                width = _text_width(self.font_value, value)
                self.font_value.draw(cx + column_w - 40 - width, cy, value, WHITE)
        rows = (len(stats) + STAT_COLUMNS - 1) // STAT_COLUMNS
        y -= (rows - 1) * STAT_ROW_H + VALUE_SIZE / 2 + gap + HEADER_SIZE / 2

        header("보유 스킬")
        skills = [SKILL_NAMES.get(key, key) for key in save.get("skills", [])]
        line(", ".join(skills) if skills else "없음", WHITE if skills else SOFT)
        return y + gap + HEADER_SIZE / 2 - VALUE_SIZE / 2
