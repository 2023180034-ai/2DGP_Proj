"""강화 창 '스킬' 탭: 보스 재화 + 골드로 스킬을 해방하고, X·C 스킬 칸에 넣는다

    [연속 베기]       처음부터 가짐
    [막기]            방패병의 방패 1 + 2,000 골드
    [스프레드 에로우]  궁수의 화살 1 + 5,000 골드
    [브레스]          드래곤의 숨결 1 + 10,000 골드

조작: 위/아래 = 고르기, Enter = 해방, X / C = 그 칸에 넣기 (이미 그 칸에 있으면 빼기, 다른 칸에 있으면 서로 바꿈)
마우스: 줄에 올리면 고르기, 해방 전 줄을 누르면 해방, 해방한 줄 오른쪽 [X] [C] 버튼을 누르면 그 칸에 넣기(빼기)
창 크기·위치는 능력치 탭(upgrade_window.py) 그림과 같게 맞춤.
"""
import pico2d
import pico2d.pico2d as pico2d_core
from confirm_dialog import inside

import game_framework
import sound
import player_skills as ps
from confirm_dialog import BOLD_FONT, GOLD, WHITE, draw_box, text_width
from skill_icon import IMAGE_DIR
from upgrade_window import WIN_H, WIN_W, WINDOW_POS

FONT = r"C:\Windows\Fonts\malgun.ttf"
GRAY = (130, 126, 122)
DIM = (175, 166, 156)
RED = (235, 90, 80)
GREEN = (120, 220, 130)
PURPLE = (200, 150, 255)
PANEL_FILL = 235

ROW_TOP = 96                 # 창 위에서 첫 줄 위쪽까지
ROW_H, ROW_GAP = 100, 10
ICON = 76                    # 아이콘 그리는 크기
FLASH_TIME = 0.3
SLOT_W, SLOT_H, SLOT_GAP = 48, 44, 10   # 해방한 줄 오른쪽 [X] [C] 버튼
FAIL_TIME = 0.35


def _with_subject(word):
    """'방패' -> '방패가', '화살' -> '화살이' (받침에 따라 이/가)."""
    code = ord(word[-1]) - 0xAC00
    return word + ("이" if 0 <= code < 11172 and code % 28 else "가")


class SkillTab:
    def __init__(self):
        self.title_font = pico2d.load_font(BOLD_FONT, 40)
        self.name_font = pico2d.load_font(BOLD_FONT, 32)
        self.info_font = pico2d.load_font(FONT, 24)
        self.cost_font = pico2d.load_font(BOLD_FONT, 24)
        self.badge_font = pico2d.load_font(BOLD_FONT, 26)
        self.icons = {
            name: (pico2d.load_image(IMAGE_DIR + f"skill_{icon}_icon.png"),
                   pico2d.load_image(IMAGE_DIR + f"skill_{icon}_icon_cd.png"))
            for name, icon in ps.SKILL_ICONS.items()
        }
        self.sel = 0
        self.flash_t = 0.0
        self.fail_t = 0.0
        self.message = ""            # 아래쪽 안내 (돈이 모자라요 등)
        self.message_t = 0.0

    # ---------- 상태 ----------
    @staticmethod
    def can_unlock(name, ingame):
        material, count, gold = ps.UNLOCK_COSTS[name]
        return ingame.materials.get(material, 0) >= count and ingame.gold_ui.gold >= gold

    def _fail(self, text):
        self.fail_t = FAIL_TIME
        sound.deny()
        self.message, self.message_t = text, 1.6

    def _unlock(self, name, ingame):
        if name in ingame.unlocked_skills:
            self._fail("이미 해방한 스킬입니다. X 또는 C로 칸에 넣으세요")
            return False
        material, count, gold = ps.UNLOCK_COSTS[name]
        if ingame.materials.get(material, 0) < count:
            self._fail(f"{_with_subject(ps.MATERIAL_NAMES[material])} 없습니다")
            return False
        if not ingame.gold_ui.spend(gold):
            self._fail("골드가 모자랍니다")
            return False
        ingame.materials[material] -= count
        ingame.unlocked_skills.append(name)
        for slot in ("x", "c"):              # 빈 칸이 있으면 바로 넣어 줌
            if ingame.slots.get(slot) is None:
                ingame.slots[slot] = name
                break
        self.flash_t = FLASH_TIME
        self.fail_t = 0.0
        sound.play("unlock")
        self.message, self.message_t = f"{ps.SKILL_NAMES[name]} 해방!", 1.6
        return True

    @staticmethod
    def _assign(name, slot, ingame):
        slots = ingame.slots
        other = "c" if slot == "x" else "x"
        if slots.get(slot) == name:
            slots[slot] = None               # 같은 칸을 한 번 더 누르면 뺌
        elif slots.get(other) == name:
            slots[other], slots[slot] = slots.get(slot), name   # 다른 칸에 있으면 서로 바꿈
        else:
            slots[slot] = name

    # ---------- 배치 ----------
    @staticmethod
    def row_box(index):
        cx, cy = WINDOW_POS
        left, right = cx - WIN_W // 2, cx + WIN_W // 2
        top = cy + WIN_H // 2
        row_top = top - ROW_TOP - index * (ROW_H + ROW_GAP)
        return left + 24, row_top - ROW_H, right - 24, row_top

    @classmethod
    def slot_box(cls, index, slot):
        """해방한 줄 오른쪽 [X] [C] 버튼 (C가 가장 오른쪽)."""
        left, bottom, right, top = cls.row_box(index)
        mid = (bottom + top) / 2
        r = right - 24 - (0 if slot == "c" else SLOT_W + SLOT_GAP)
        return r - SLOT_W, mid - SLOT_H / 2, r, mid + SLOT_H / 2

    # ---------- 입력 ----------
    def handle_event(self, event, ingame):
        """바뀐 것이 있으면 True (저장)."""
        if event.type in (pico2d.SDL_MOUSEMOTION, pico2d.SDL_MOUSEBUTTONDOWN):
            return self._mouse(event, ingame)
        if event.type != pico2d.SDL_KEYDOWN:
            return False
        name = ps.SKILL_ORDER[self.sel]
        if event.key == pico2d.SDLK_UP:
            self.sel = (self.sel - 1) % len(ps.SKILL_ORDER)
            sound.move()
        elif event.key == pico2d.SDLK_DOWN:
            self.sel = (self.sel + 1) % len(ps.SKILL_ORDER)
            sound.move()
        elif event.key in (pico2d.SDLK_RETURN, pico2d.SDLK_SPACE):
            if name == "combo_slash":
                self._fail("처음부터 가진 스킬입니다. X 또는 C로 칸에 넣으세요")
                return False
            return self._unlock(name, ingame)
        elif event.key in ps.SLOT_KEYS:
            if name not in ingame.unlocked_skills:
                self._fail("먼저 해방해야 칸에 넣을 수 있습니다 (Enter)")
                return False
            self._assign(name, ps.SLOT_KEYS[event.key], ingame)
            sound.click()
            return True
        return False

    def _mouse(self, event, ingame):
        x, y = event.x, game_framework.SCREEN_HEIGHT - 1 - event.y
        index = next((i for i in range(len(ps.SKILL_ORDER)) if inside(self.row_box(i), x, y)), None)
        if index is None:
            return False
        if index != self.sel:
            sound.move()                        # 다른 줄에 올림: 방향키와 같은 소리
            self.sel = index
        if event.type != pico2d.SDL_MOUSEBUTTONDOWN:
            return False
        name = ps.SKILL_ORDER[index]
        if name in ingame.unlocked_skills:
            for slot in ("x", "c"):
                if inside(self.slot_box(index, slot), x, y):
                    self._assign(name, slot, ingame)
                    sound.click()
                    return True
            return False
        return self._unlock(name, ingame)       # 해방 전 줄을 누르면 해방 (Enter와 같음)

    def update(self):
        dt = game_framework.frame_time
        self.flash_t = max(0.0, self.flash_t - dt)
        self.fail_t = max(0.0, self.fail_t - dt)
        self.message_t = max(0.0, self.message_t - dt)

    # ---------- 그리기 ----------
    def draw(self, ingame):
        pico2d_core.SDL_SetRenderDrawBlendMode(pico2d_core.renderer, pico2d_core.SDL_BLENDMODE_BLEND)
        cx, cy = WINDOW_POS
        left, right = cx - WIN_W // 2, cx + WIN_W // 2
        bottom, top = cy - WIN_H // 2, cy + WIN_H // 2
        draw_box((left, bottom, right, top), WHITE, fill_alpha=PANEL_FILL)
        title = "스킬 해방 · 장착"
        self.title_font.draw(cx - text_width(self.title_font, title) / 2, top - 48, title, GOLD)
        for index, name in enumerate(ps.SKILL_ORDER):
            box = list(self.row_box(index))
            row_top = box[3]
            selected = index == self.sel
            if selected and self.fail_t > 0:
                dx = int(6 * self.fail_t / FAIL_TIME) * (1 if int(self.fail_t * 40) % 2 else -1)
                box[0] += dx
                box[2] += dx
            unlocked = name in ingame.unlocked_skills
            color = GOLD if selected else WHITE if unlocked else GRAY
            draw_box(tuple(box), color, fill_alpha=0, thickness=5 if selected else 3)
            if selected and self.flash_t > 0:
                pico2d.draw_rectangle(*box, 255, 240, 200, round(90 * self.flash_t / FLASH_TIME), True)
            mid = row_top - ROW_H / 2
            icon, icon_cd = self.icons[name]
            (icon if unlocked else icon_cd).draw(box[0] + 20 + ICON / 2, mid, ICON, ICON)
            text_x = box[0] + 40 + ICON
            self.name_font.draw(text_x, mid + 22, ps.SKILL_NAMES[name], WHITE if unlocked else DIM)
            self.info_font.draw(text_x, mid - 20, ps.SKILL_INFO[name], DIM)
            self._draw_state(name, ingame, unlocked, box[2] - 24, mid, index)
        # 아래: 가진 재화
        y = bottom + 118
        gold = f"골드 {int(ingame.gold_ui.gold):,}"
        self.cost_font.draw(left + 40, y, gold, GOLD)
        x = left + 40
        y -= 38
        for material in ps.MATERIALS:
            text = f"{ps.MATERIAL_NAMES[material]} {ingame.materials.get(material, 0)}"
            self.cost_font.draw(x, y, text, PURPLE)
            x += text_width(self.cost_font, text) + 34
        hint = self.message if self.message_t > 0 else "↑↓ 고르기 · Enter(클릭) 해방 · X / C 칸에 넣기(빼기) · ← → 탭"
        self.info_font.draw(cx - text_width(self.info_font, hint) / 2, bottom + 34, hint,
                            (RED if self.fail_t > 0 else GREEN) if self.message_t > 0 else DIM)

    def _draw_state(self, name, ingame, unlocked, right, mid, index):
        """오른쪽: 해방했으면 [X] [C] 버튼 (넣은 칸은 밝게, 누르면 넣기·빼기), 아니면 해방 비용."""
        if unlocked:
            for slot in ("x", "c"):
                left, bottom, r, top = self.slot_box(index, slot)
                label = ps.SLOT_LABELS[slot]
                on = ingame.slots.get(slot) == name
                pico2d.draw_rectangle(left, bottom, r, top, *((40, 36, 48) if on else (24, 22, 28)), 255, True)
                draw_box((left, bottom, r, top), (214, 196, 150) if on else (90, 86, 96), thickness=2)
                self.badge_font.draw((left + r) / 2 - text_width(self.badge_font, label) / 2, mid, label,
                                     (240, 232, 214) if on else GRAY)
            text = "칸"
            left = self.slot_box(index, "x")[0]
            self.info_font.draw(left - 12 - text_width(self.info_font, text), mid, text, DIM)
            return
        material, count, gold = ps.UNLOCK_COSTS[name]
        have = ingame.materials.get(material, 0) >= count
        line1 = f"{ps.MATERIAL_NAMES[material]} {count}"
        line2 = f"{gold:,} 골드"
        self.cost_font.draw(right - text_width(self.cost_font, line1), mid + 16, line1, PURPLE if have else RED)
        self.cost_font.draw(right - text_width(self.cost_font, line2), mid - 18, line2,
                            GOLD if ingame.gold_ui.gold >= gold else RED)
