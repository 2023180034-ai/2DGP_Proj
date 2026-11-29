"""왼쪽 아래(플레이어 체력 바 바로 위) 스킬 표시: 스킬 아이콘 + 쿨타임 + 사용 키(X, Space)

- 스킬(X) 아이콘 오른쪽에 대쉬(Space) 아이콘 (SkillHud를 x 위치만 바꿔 하나 더 만듦)

- 아이콘·쿨타임 그림은 팀원 코드 skill_icon.py(SkillIcon)를 그대로 사용
- 쿨타임 값은 Player가 가지고 있고, 여기서는 그 값을 읽어 표시만 한다 (체력 바와 같은 방식)
- 아이콘 오른쪽 아래 모서리에 키 이름(X)을 작은 키캡 모양으로 그린다
"""
import os

import pico2d
import pico2d.pico2d as pico2d_core

from skill_icon import N as ICON_SIZE, SCALE as ICON_SCALE, SkillIcon

# 플레이어 체력 바(가운데 (215, 38), 화면 390x36) 왼쪽 끝에 맞추고 그 위에 올림
HP_BAR_LEFT = 215 - 130 * 3 // 2
HP_BAR_TOP = 38 + 12 * 3 // 2
ICON_GAP = 32                        # 체력 바와 아이콘 사이 (스태미나 바가 들어감)
ICON_HALF = ICON_SIZE * ICON_SCALE // 2
SKILL_ICON_POS = (HP_BAR_LEFT + ICON_HALF, HP_BAR_TOP + ICON_GAP + ICON_HALF)
ICON_SPACING = 34                    # 아이콘 사이 빈칸 (키캡이 모서리 밖으로 튀어나와도 겹치지 않게)
SLOT2_ICON_X = SKILL_ICON_POS[0] + ICON_HALF * 2 + ICON_SPACING  # 두 번째 스킬 칸(C) 가운데 x
DASH_ICON_X = SLOT2_ICON_X + ICON_HALF * 2 + ICON_SPACING         # 대쉬 아이콘 가운데 x
BOMB_ICON_X = DASH_ICON_X + ICON_HALF * 2 + ICON_SPACING           # 폭탄 칸 가운데 x
COUNT_GAP = 16                       # 폭탄 칸 위 '가진 수/최대' 글자까지
COUNT_TEXT = (240, 232, 214)
COUNT_FULL = (255, 214, 110)         # 꽉 찼을 때 글자 색

KEY_SIZE = 34                        # 키캡 높이, 한 글자일 때 폭 (화면 px)
KEY_PADDING = 8                      # 글자가 길면(Space) 양옆 여백만큼 키캡을 넓힘
KEY_OVERHANG = 6                     # 아이콘 모서리 밖으로 튀어나오는 정도
KEY_FONT_SIZE = 22
KEY_FONT_PATHS = (
    r"C:\Windows\Fonts\malgunbd.ttf",
    r"C:\Windows\Fonts\malgun.ttf",
)
KEY_FILL = (28, 26, 34)
KEY_BORDER = (214, 196, 150)
KEY_TEXT = (240, 232, 214)


def _load_key_font():
    for path in KEY_FONT_PATHS:
        if os.path.exists(path):
            return pico2d.load_font(path, KEY_FONT_SIZE)
    return None


class SkillHud:
    def __init__(self, skill_name="slash", cooldown=8.0, key_label="X", x=SKILL_ICON_POS[0]):
        self.x = x
        self.icon = SkillIcon(
            skill_name,
            cooldown=cooldown,
            x=x,
            y=SKILL_ICON_POS[1],
        )
        self.key_label = key_label
        self.font = _load_key_font()

    def reset(self):
        """다시 시작할 때: 번쩍임 없이 쿨타임 표시를 비운다."""
        self.icon.reset()
        self.icon.flash_t = 0.0

    def deny(self):
        """쿨타임 중에 스킬 키를 눌렀을 때 아이콘을 흔든다."""
        self.icon.deny_t = 0.2

    def update(self, cooldown_remaining):
        self.icon.update(cooldown_remaining)

    def draw(self):
        self.icon.draw()
        self._draw_key()

    def _text_width(self, text=None):
        if not self.font:
            return 0
        width, height = pico2d_core.c_int(), pico2d_core.c_int()
        label = self.key_label if text is None else text
        pico2d_core.TTF_SizeUTF8(self.font.font, label.encode("utf-8"), width, height)
        return width.value

    def _draw_key(self):
        text_w = self._text_width()
        right = self.x + ICON_HALF + KEY_OVERHANG
        bottom = SKILL_ICON_POS[1] - ICON_HALF - KEY_OVERHANG
        left = right - max(KEY_SIZE, text_w + KEY_PADDING * 2)
        top = bottom + KEY_SIZE
        pico2d.draw_rectangle(left, bottom, right, top, *KEY_FILL, 255, True)
        pico2d.draw_rectangle(left, bottom, right, top, *KEY_BORDER, 255, False)
        pico2d.draw_rectangle(
            left + 1, bottom + 1, right - 1, top - 1, *KEY_BORDER, 255, False
        )
        if self.font:
            text_x = (left + right) / 2 - text_w / 2      # 글자 폭을 재서 가운데 정렬
            self.font.draw(text_x, (bottom + top) / 2, self.key_label, KEY_TEXT)


class SlotHud:
    """스킬 칸 (X·C): 칸에 넣은 스킬 아이콘 + 쿨타임 + 키. 스킬을 바꾸면 그 스킬 아이콘으로, 빈 칸은 어두운 네모."""

    EMPTY_FILL = (24, 22, 30)
    EMPTY_BORDER = (90, 86, 96)

    def __init__(self, key_label, x, icon_names, cooldowns):
        """icon_names: {스킬: 아이콘 그림 이름}, cooldowns: {스킬: 쿨타임(초)}"""
        self.key_label = key_label
        self.x = x
        self.huds = {
            name: SkillHud(icon, cooldown=cooldowns[name], key_label=key_label, x=x)
            for name, icon in icon_names.items()
        }
        self.name = None
        self.key_hud = next(iter(self.huds.values()))   # 빈 칸일 때 키캡만 그리는 데 씀

    def reset(self):
        for hud in self.huds.values():
            hud.reset()

    def deny(self):
        if self.name in self.huds:
            self.huds[self.name].deny()

    def update(self, name, cooldown_remaining):
        if name != self.name and name in self.huds:
            self.huds[name].reset()             # 칸을 바꿔 끼운 순간 번쩍이지 않게
            self.huds[name].icon.remain = cooldown_remaining
        self.name = name
        if name in self.huds:
            self.huds[name].update(cooldown_remaining)

    def draw(self):
        if self.name in self.huds:
            self.huds[self.name].draw()
            return
        half = ICON_HALF
        y = SKILL_ICON_POS[1]
        pico2d.draw_rectangle(self.x - half, y - half, self.x + half, y + half, *self.EMPTY_FILL, 200, True)
        for i in range(3):
            pico2d.draw_rectangle(self.x - half + i, y - half + i, self.x + half - i, y + half - i,
                                  *self.EMPTY_BORDER, 255, False)
        self.key_hud._draw_key()


class BombHud(SkillHud):
    """폭탄 칸: 폭탄 그림 + 위에 '가진 수/최대' + 키(D). 폭탄이 없으면 회백색, 없는데 누르면 흔들림."""

    def __init__(self, key_label="D", x=BOMB_ICON_X):
        super().__init__("bomb", cooldown=1.0, key_label=key_label, x=x)
        self.count = 0
        self.max_count = 1

    def update(self, count, max_count):
        self.count, self.max_count = count, max_count
        self.icon.update(0.0)        # 흔들림 시간만 줄임 (쿨타임 없음)

    def draw(self):
        icon = self.icon
        x = self.x
        if icon.deny_t > 0:
            x += 4 * (1 if int(icon.deny_t * 50) % 2 else -1)
        size = ICON_HALF * 2
        (icon.icon if self.count > 0 else icon.icon_cd).draw(x, SKILL_ICON_POS[1], size, size)
        self._draw_key()
        if self.font:
            text = f"{self.count}/{self.max_count}"
            color = COUNT_FULL if self.count >= self.max_count else COUNT_TEXT
            tx = self.x - self._text_width(text) / 2
            ty = SKILL_ICON_POS[1] + ICON_HALF + COUNT_GAP
            self.font.draw(tx + 2, ty - 2, text, (10, 9, 12))      # 그림자
            self.font.draw(tx, ty, text, color)
