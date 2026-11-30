"""설정 창 (메인 화면 '설정'): 화면(전체 화면·해상도), 소리(전체 볼륨·음악·일반 효과음), 개발(디버그 모드)

- 맨 위 '설정', 그 아래 구역(화면 / 소리 / 개발)마다 테두리 칸
- 디버그 모드: 체크 상자, 켜야만 개발용 키(F1~F7, M, 1·2·3)가 동작
- 전체 화면: 체크 상자 / 해상도: 누르면 아래로 목록이 펼쳐지고, 고르면 닫힘
- 볼륨: 왼쪽 이름, 가운데 막대(마우스로 끌기·누르기), 오른쪽 숫자(누르면 키보드로 직접 입력, Enter로 확정)
- 내용이 화면보다 길어지면 마우스 휠로 위아래 이동 (오른쪽에 스크롤 막대)
- 오른쪽 아래 '적용'은 휠과 상관없이 고정. 바뀐 게 없으면 어둡게(누를 수 없음)
- 왼쪽 아래 '뒤로가기'(또는 ESC): 바뀐 게 없으면 바로 메인 화면으로.
  바뀐 게 있으면 "변경사항이 있습니다. / 적용하시겠습니까?" [예] [아니오]
  (예: 적용하고 메인 / 아니오: 적용하지 않고 메인 / 창에서 ESC: 닫고 설정 창에 남음)
- 전체 볼륨·일반 효과음 볼륨을 바꿀 때마다 그 볼륨(전체 볼륨 x 일반 효과음)으로 검 효과음을 들려줌.
  너무 시끄럽지 않게 0.5초에 한 번까지, 그 사이에 바뀐 마지막 값은 0.5초가 지나면 들려줌
- 값은 settings.py가 저장(saves/settings.json)하고 적용함
"""
import pico2d
import pico2d.pico2d as pico2d_core

import game_framework
import settings
import sound
from confirm_dialog import ConfirmDialog
from load_mode import (
    BACK_BOX, BACKGROUND, BOLD_FONT, DISABLED_TEXT, FONT, GOLD, GREY, SOFT, WHITE,
    _box, _inside, _text_width,
)

SCREEN_W, SCREEN_H = game_framework.SCREEN_WIDTH, game_framework.SCREEN_HEIGHT

TITLE_Y = 990
VIEW = (300, 170, 1620, 910)            # 휠로 움직이는 내용이 보이는 범위
SECTION_LEFT, SECTION_RIGHT = 360, 1560
SECTION_HEADER_H = 88
ROW_H = 92
SECTION_GAP = 44
SECTION_BOTTOM_PAD = 20
LABEL_X = 430
CONTROL_LEFT = 780                      # 체크 상자·해상도 칸 왼쪽
CHECK_SIZE = 46
DROPDOWN_W, DROPDOWN_H = 400, 62
OPTION_H = 60
BAR_LEFT, BAR_RIGHT = 780, 1300         # 볼륨 막대
BAR_H = 14
KNOB_W, KNOB_H = 26, 48
NUMBER_LEFT, NUMBER_RIGHT = 1350, 1490  # 볼륨 숫자 칸
NUMBER_H = 60
APPLY_BOX = (1618, 36, 1838, 110)       # 오른쪽 아래 고정
WHEEL_STEP = 70
PREVIEW_SOUND = "knife_swish"           # 일반 효과음을 바꿀 때 들려줄 소리 (지금은 검 효과음뿐)
PREVIEW_COOLDOWN = 0.5

# (종류, 키, 이름) — 항목을 늘리려면 여기에 줄만 더하면 됨
ITEMS = [
    ("section", None, "화면"),
    ("checkbox", "fullscreen", "전체 화면"),
    ("dropdown", "resolution", "해상도"),
    ("section", None, "소리"),
    ("slider", "master", "전체 볼륨"),
    ("slider", "music", "음악"),
    ("slider", "sfx", "일반 효과음"),
    ("section", None, "개발"),
    ("checkbox", "debug", "디버그 모드"),
]


def _resolution_text(resolution):
    width, height = resolution
    return f"{width} x {height}"


class SettingsMode(game_framework.Mode):
    def enter(self):
        self.background = pico2d.load_image(str(BACKGROUND))
        self.font_title = pico2d.load_font(BOLD_FONT, 72)
        self.font_section = pico2d.load_font(BOLD_FONT, 42)
        self.font_label = pico2d.load_font(FONT, 36)
        self.font_value = pico2d.load_font(BOLD_FONT, 34)
        self.font_button = pico2d.load_font(BOLD_FONT, 38)
        self.applied = settings.current()
        self.pending = settings.current()
        self.scroll = 0.0
        self.mouse = (0, 0)
        self.hover = None
        self.dropdown_open = False
        self.dragging = None             # 끌고 있는 볼륨 키
        self.editing = None              # 숫자를 입력 중인 볼륨 키
        self.edit_text = ""
        self.confirm = None              # 뒤로 갈 때 '변경사항이 있습니다' 확인 창
        self.clock = 0.0
        self.last_preview = -PREVIEW_COOLDOWN
        self.preview_due = False         # 쿨타임 동안 바뀌어서 아직 못 들려준 효과음

    # ---------- 배치 ----------
    def layout(self):
        """[(종류, 키, 이름, 줄 위치(left, bottom, right, top))] + 구역 칸 목록. 스크롤 반영."""
        rows, sections = [], []
        y = VIEW[3] + self.scroll
        section = None
        for kind, key, label in ITEMS:
            if kind == "section":
                if section is not None:
                    section[1] = y - SECTION_BOTTOM_PAD
                    sections.append(section)
                    y -= SECTION_BOTTOM_PAD + SECTION_GAP
                section = [y, None, label]
                rows.append((kind, key, label, (SECTION_LEFT, y - SECTION_HEADER_H, SECTION_RIGHT, y)))
                y -= SECTION_HEADER_H
            else:
                rows.append((kind, key, label, (SECTION_LEFT, y - ROW_H, SECTION_RIGHT, y)))
                y -= ROW_H
        if section is not None:
            section[1] = y - SECTION_BOTTOM_PAD
            sections.append(section)
            y -= SECTION_BOTTOM_PAD
        content_h = VIEW[3] + self.scroll - y
        return rows, sections, content_h

    @property
    def max_scroll(self):
        content_h = self.layout()[2]
        return max(0.0, content_h - (VIEW[3] - VIEW[1]))

    @staticmethod
    def _visible(box):
        return box[1] >= VIEW[1] - 1 and box[3] <= VIEW[3] + 1

    @staticmethod
    def _middle(box):
        return (box[1] + box[3]) / 2

    def _checkbox_box(self, row):
        y = self._middle(row)
        return (CONTROL_LEFT, y - CHECK_SIZE / 2, CONTROL_LEFT + CHECK_SIZE, y + CHECK_SIZE / 2)

    def _dropdown_box(self, row):
        y = self._middle(row)
        return (CONTROL_LEFT, y - DROPDOWN_H / 2, CONTROL_LEFT + DROPDOWN_W, y + DROPDOWN_H / 2)

    def _option_boxes(self, row):
        left, bottom, right, top = self._dropdown_box(row)
        return [
            (left, bottom - (i + 1) * OPTION_H, right, bottom - i * OPTION_H)
            for i in range(len(settings.RESOLUTIONS))
        ]

    def _bar_box(self, row):
        y = self._middle(row)
        return (BAR_LEFT - KNOB_W / 2, y - KNOB_H / 2, BAR_RIGHT + KNOB_W / 2, y + KNOB_H / 2)

    def _number_box(self, row):
        y = self._middle(row)
        return (NUMBER_LEFT, y - NUMBER_H / 2, NUMBER_RIGHT, y + NUMBER_H / 2)

    def _row(self, key):
        for kind, item_key, label, box in self.layout()[0]:
            if item_key == key:
                return box
        return None

    @property
    def changed(self):
        return self.pending != self.applied

    # ---------- 입력 ----------
    def handle_event(self, event):
        if self.confirm is not None:
            result = self.confirm.handle_event(event)
            if result == "yes":
                settings.apply_and_save(self.pending)
                game_framework.pop_mode()
            elif result == "no":
                game_framework.pop_mode()        # 적용하지 않고 나감
            elif result == "cancel":
                self.confirm = None              # 설정 창에 남음
            return
        if event.type == pico2d.SDL_KEYDOWN:
            self._handle_key(event.key)
        elif event.type == pico2d.SDL_MOUSEWHEEL:
            if not self.dropdown_open:
                self.scroll = max(0.0, min(self.max_scroll, self.scroll - event.y * WHEEL_STEP))
        elif event.type == pico2d.SDL_MOUSEMOTION:
            self.mouse = (event.x, SCREEN_H - 1 - event.y)
            if self.dragging:
                self._set_volume_from_x(self.dragging, self.mouse[0])
            hover = self._thing_at(*self.mouse)
            if hover is not None and hover != self.hover and not self.dragging:
                sound.move()                    # 마우스로 다른 항목에 올림: 방향키와 같은 소리
            self.hover = hover
        elif event.type == pico2d.SDL_MOUSEBUTTONDOWN:
            self.mouse = (event.x, SCREEN_H - 1 - event.y)
            self._click(*self.mouse)
        elif event.type == pico2d.SDL_MOUSEBUTTONUP:
            self.dragging = None

    def _handle_key(self, key):
        if self.editing is not None:
            digits = {getattr(pico2d, f"SDLK_{n}"): str(n) for n in range(10)}
            digits.update({getattr(pico2d, f"SDLK_KP_{n}"): str(n) for n in range(10) if hasattr(pico2d, f"SDLK_KP_{n}")})
            if key in digits and len(self.edit_text) < 3:
                self.edit_text += digits[key]
            elif key == pico2d.SDLK_BACKSPACE:
                self.edit_text = self.edit_text[:-1]
            elif key in (pico2d.SDLK_RETURN, getattr(pico2d, "SDLK_KP_ENTER", -1)):
                self._finish_edit()
            elif key == pico2d.SDLK_ESCAPE:
                self.editing = None          # 입력만 취소
            return
        if key == pico2d.SDLK_ESCAPE:
            if self.dropdown_open:
                self.dropdown_open = False
            else:
                self.go_back()

    def go_back(self):
        """바뀐 게 있으면 적용할지 묻고, 없으면 바로 메인 화면으로."""
        if self.changed:
            self.confirm = ConfirmDialog(
                ["변경사항이 있습니다.", "적용하시겠습니까?"], default="yes", escape_result="cancel"
            )
        else:
            game_framework.pop_mode()

    def _finish_edit(self):
        if self.editing is not None and self.edit_text:
            self._set_value(self.editing, max(0, min(100, int(self.edit_text))))
        self.editing = None

    def _thing_at(self, x, y):
        if _inside(APPLY_BOX, x, y):
            return "apply" if self.changed else None
        if _inside(BACK_BOX, x, y):
            return "back"
        rows = self.layout()[0]
        if self.dropdown_open:
            row = self._row("resolution")
            for i, box in enumerate(self._option_boxes(row)):
                if _inside(box, x, y):
                    return ("option", i)
            return None
        if not _inside(VIEW, x, y):
            return None
        for kind, key, label, row in rows:
            if not self._visible(row):
                continue
            if kind == "checkbox" and (_inside(self._checkbox_box(row), x, y) or _inside(
                    (LABEL_X, row[1], CONTROL_LEFT, row[3]), x, y)):
                return ("checkbox", key)
            if kind == "dropdown" and _inside(self._dropdown_box(row), x, y):
                return ("dropdown", key)
            if kind == "slider":
                if _inside(self._bar_box(row), x, y):
                    return ("bar", key)
                if _inside(self._number_box(row), x, y):
                    return ("number", key)
        return None

    def _click(self, x, y):
        thing = self._thing_at(x, y)
        if self.editing is not None and thing != ("number", self.editing):
            self._finish_edit()               # 다른 곳을 누르면 입력 확정
        if self.dropdown_open:
            if isinstance(thing, tuple) and thing[0] == "option":
                sound.click()
                self.pending["resolution"] = list(settings.RESOLUTIONS[thing[1]])
            self.dropdown_open = False        # 목록 밖을 눌러도 닫힘
            if thing in ("apply", "back"):
                self._click_button(thing)
            return
        if thing in ("apply", "back"):
            self._click_button(thing)
        elif isinstance(thing, tuple):
            kind, key = thing
            if kind == "checkbox":
                sound.click()
                self.pending[key] = not self.pending[key]
            elif kind == "dropdown":
                sound.click()
                self.dropdown_open = True
            elif kind == "bar":
                self.dragging = key
                self._set_volume_from_x(key, x)
            elif kind == "number":
                self.editing = key
                self.edit_text = ""

    def _click_button(self, name):
        if name == "back":
            sound.click()
            self.go_back()
        elif name == "apply" and self.changed:
            sound.click()
            settings.apply_and_save(self.pending)
            self.applied = settings.current()
            self.pending = settings.current()

    def _set_volume_from_x(self, key, x):
        ratio = (x - BAR_LEFT) / (BAR_RIGHT - BAR_LEFT)
        self._set_value(key, round(max(0.0, min(1.0, ratio)) * 100))

    def _set_value(self, key, value):
        if self.pending[key] == value:
            return
        self.pending[key] = value
        if key in ("master", "sfx"):
            self.preview_due = True              # 바뀐 볼륨으로 들려주기 (쿨타임 지나면)

    def update(self, delta_time):
        self.clock += delta_time
        if self.preview_due and self.clock - self.last_preview >= PREVIEW_COOLDOWN:
            self.preview_due = False
            self.last_preview = self.clock
            sound.preview(
                PREVIEW_SOUND, self.pending["master"] / 100, self.pending["sfx"] / 100
            )

    # ---------- 그리기 ----------
    def draw(self):
        self.background.draw_to_origin(0, 0, SCREEN_W, SCREEN_H)
        pico2d_core.SDL_SetRenderDrawBlendMode(
            pico2d_core.renderer, pico2d_core.SDL_BLENDMODE_BLEND
        )
        width = _text_width(self.font_title, "설정")
        self.font_title.draw(SCREEN_W / 2 - width / 2, TITLE_Y, "설정", WHITE)
        pico2d.draw_rectangle(SCREEN_W / 2 - 300, TITLE_Y - 58, SCREEN_W / 2 + 300, TITLE_Y - 57, *GOLD, 120, True)

        rows, sections, _ = self.layout()
        for top, bottom, _label in sections:
            box = (SECTION_LEFT, max(bottom, VIEW[1]), SECTION_RIGHT, min(top, VIEW[3]))
            if box[1] < box[3]:
                _box(box, (150, 150, 160), fill_alpha=150, thickness=2)
        resolution_row = None
        for kind, key, label, row in rows:
            if not self._visible(row):
                continue
            y = self._middle(row)
            if kind == "section":
                self.font_section.draw(LABEL_X - 30, y, label, GOLD)
                pico2d.draw_rectangle(LABEL_X - 30, row[1] + 8, SECTION_RIGHT - 40, row[1] + 9, *GOLD, 80, True)
                continue
            self.font_label.draw(LABEL_X, y, label, SOFT)
            if kind == "checkbox":
                self._draw_checkbox(key, row)
            elif kind == "dropdown":
                resolution_row = row
                self._draw_dropdown(key, row)
            elif kind == "slider":
                self._draw_slider(key, row)
        self._draw_scrollbar()
        if self.dropdown_open and resolution_row is not None:
            self._draw_options(resolution_row)
        self._draw_button(BACK_BOX, "뒤로가기", enabled=True, highlighted=self.hover == "back")
        self._draw_button(APPLY_BOX, "적용", enabled=self.changed, highlighted=self.hover == "apply")
        if self.confirm is not None:
            self.confirm.draw()

    def _draw_checkbox(self, key, row):
        box = self._checkbox_box(row)
        hovered = self.hover == ("checkbox", key)
        _box(box, GOLD if hovered else WHITE, fill_alpha=170, thickness=4)
        if self.pending[key]:
            left, bottom, right, top = box
            pico2d.draw_rectangle(left + 11, bottom + 11, right - 11, top - 11, *GOLD, 255, True)
        state = "켜짐" if self.pending[key] else "꺼짐"
        self.font_value.draw(box[2] + 24, self._middle(row), state, WHITE if self.pending[key] else GREY)

    def _draw_dropdown(self, key, row):
        box = self._dropdown_box(row)
        hovered = self.hover == ("dropdown", key) or self.dropdown_open
        color = GOLD if hovered else WHITE
        _box(box, color, fill_alpha=190, thickness=4)
        left, bottom, right, top = box
        self.font_value.draw(left + 24, self._middle(row), _resolution_text(self.pending[key]), color)
        # 아래 화살표 (작은 역삼각형)
        cx, cy = right - 36, self._middle(row)
        for i in range(10):
            pico2d.draw_rectangle(cx - 10 + i, cy + 5 - i, cx + 10 - i, cy + 5 - i, *color, 255, True)

    def _draw_options(self, row):
        boxes = self._option_boxes(row)
        outer = (boxes[-1][0], boxes[-1][1], boxes[0][2], boxes[0][3])
        _box(outer, GOLD, fill_alpha=240, thickness=3)
        for i, box in enumerate(boxes):
            resolution = list(settings.RESOLUTIONS[i])
            hovered = self.hover == ("option", i)
            chosen = resolution == self.pending["resolution"]
            if hovered:
                pico2d.draw_rectangle(box[0] + 3, box[1] + 1, box[2] - 3, box[3] - 1, *GOLD, 60, True)
            color = GOLD if chosen else WHITE
            self.font_value.draw(box[0] + 24, self._middle(box), _resolution_text(resolution), color)

    def _draw_slider(self, key, row):
        y = self._middle(row)
        value = self.pending[key]
        active = self.dragging == key or self.hover == ("bar", key)
        pico2d.draw_rectangle(BAR_LEFT, y - BAR_H / 2, BAR_RIGHT, y + BAR_H / 2, 70, 70, 78, 255, True)
        fill_right = BAR_LEFT + (BAR_RIGHT - BAR_LEFT) * value / 100
        pico2d.draw_rectangle(BAR_LEFT, y - BAR_H / 2, fill_right, y + BAR_H / 2, *GOLD, 255, True)
        knob = (fill_right - KNOB_W / 2, y - KNOB_H / 2, fill_right + KNOB_W / 2, y + KNOB_H / 2)
        pico2d.draw_rectangle(*knob, *(GOLD if active else WHITE), 255, True)
        pico2d.draw_rectangle(*knob, 30, 30, 36, 255, False)
        box = self._number_box(row)
        editing = self.editing == key
        hovered = self.hover == ("number", key)
        _box(box, GOLD if (editing or hovered) else WHITE, fill_alpha=190, thickness=3)
        if editing:
            text = self.edit_text + ("|" if int(pico2d.get_time() * 2) % 2 == 0 else " ")
        else:
            text = str(value)
        width = _text_width(self.font_value, text)
        self.font_value.draw((box[0] + box[2]) / 2 - width / 2, y, text, GOLD if editing else WHITE)

    def _draw_scrollbar(self):
        max_scroll = self.max_scroll
        if max_scroll <= 0:
            return
        track = (SECTION_RIGHT + 24, VIEW[1], SECTION_RIGHT + 34, VIEW[3])
        pico2d.draw_rectangle(*track, 70, 70, 78, 200, True)
        view_h = VIEW[3] - VIEW[1]
        thumb_h = view_h * view_h / (view_h + max_scroll)
        top = VIEW[3] - (view_h - thumb_h) * self.scroll / max_scroll
        pico2d.draw_rectangle(track[0], top - thumb_h, track[2], top, *GOLD, 220, True)

    def _draw_button(self, box, label, enabled, highlighted):
        if not enabled:
            color = DISABLED_TEXT
            _box(box, GREY, fill_alpha=150)
        else:
            color = GOLD if highlighted else WHITE
            _box(box, color, fill_alpha=170)
        left, bottom, right, top = box
        width = _text_width(self.font_button, label)
        self.font_button.draw((left + right) / 2 - width / 2, (bottom + top) / 2, label, color)
