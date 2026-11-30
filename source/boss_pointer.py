"""보스2 2페이즈 기둥 패턴: 보스가 어느 기둥 위에 있는지 화살표로, 그 기둥에 지금까지 있은 시간을 숫자로 보여 줌

- 보스가 화면 밖이면: 화면 가장자리에서 보스 쪽을 가리키는 화살표 + 옆에 시간
- 화면 안이면: 보스 머리 위에서 아래를 가리키는 화살표 + 그 위에 시간
- 시간 = 지금 기둥에 올라선 뒤 지난 시간 (0초부터, PILLAR_HOP_INTERVAL 12초가 되면 다른 기둥으로)
그림: sprites/ui/boss_pointer.png (24x24 도트, 오른쪽을 가리킴, sprites/boss2/phase2/make_boss_pointer.py)
"""
import math
from pathlib import Path

import pico2d

import game_framework

IMAGE = Path(__file__).resolve().parent.parent / "sprites" / "ui" / "boss_pointer.png"
FONT = r"C:\Windows\Fonts\malgunbd.ttf"
SCREEN_W, SCREEN_H = game_framework.SCREEN_WIDTH, game_framework.SCREEN_HEIGHT
ARROW_SIZE = 72              # 화면에 그리는 크기 (도트 3배)
EDGE_MARGIN = (110, 150, 110, 190)   # 왼쪽, 아래, 오른쪽, 위 (아래는 HUD, 위는 보스 체력 바를 피함)
HEAD_HEIGHT = 84             # 보스2 발에서 머리 위까지 (도트 원본 px, × 보스 그림 배율)
TEXT = (245, 238, 226)


class BossPointer:
    image = font = None

    def __init__(self):
        if BossPointer.image is None:
            BossPointer.image = pico2d.load_image(str(IMAGE))
            BossPointer.font = pico2d.load_font(FONT, 30)

    def draw(self, boss2, camera_x, camera_y, hop_interval):
        if boss2 is None or boss2.is_dead or boss2.pillar_state != "on" or boss2.pillar is None:
            return
        head_x = boss2.x - camera_x
        head_y = boss2.y + boss2.height + HEAD_HEIGHT * boss2.sprite_scale - camera_y
        body_y = boss2.y + boss2.height + HEAD_HEIGHT / 2 * boss2.sprite_scale - camera_y
        stayed = max(0.0, hop_interval - boss2.hop_timer)
        left, bottom = EDGE_MARGIN[0], EDGE_MARGIN[1]
        right, top = SCREEN_W - EDGE_MARGIN[2], SCREEN_H - EDGE_MARGIN[3]
        if left <= head_x <= right and bottom <= body_y <= SCREEN_H - 40:
            # 몸이 화면 안: 머리 위에서 아래를 가리킴 (머리가 화면 위로 나가면 위 여백 안에서 멈춤)
            y = min(head_y + ARROW_SIZE / 2 + 10, top)
            self._arrow(head_x, y, -math.pi / 2)
            self._time(head_x, y + ARROW_SIZE / 2 + 24, stayed)
            return
        # 화면 밖: 화면 가운데에서 보스 쪽으로 그은 선이 가장자리 칸과 만나는 곳
        cx, cy = SCREEN_W / 2, SCREEN_H / 2
        dx, dy = head_x - cx, head_y - cy
        scale = min(
            (right - cx) / dx if dx > 0 else (left - cx) / dx if dx < 0 else float("inf"),
            (top - cy) / dy if dy > 0 else (bottom - cy) / dy if dy < 0 else float("inf"),
        )
        x, y = cx + dx * scale, cy + dy * scale
        angle = math.atan2(dy, dx)
        self._arrow(x, y, angle)
        back = ARROW_SIZE * 0.95                     # 시간은 화살표에서 화면 안쪽으로 조금 들어온 자리
        self._time(x - math.cos(angle) * back, y - math.sin(angle) * back, stayed)

    def _arrow(self, x, y, angle):
        BossPointer.image.composite_draw(angle, "", x, y, ARROW_SIZE, ARROW_SIZE)

    def _time(self, x, y, stayed):
        text = f"{stayed:.1f}초"
        width, height = pico2d.pico2d.c_int(), pico2d.pico2d.c_int()
        pico2d.pico2d.TTF_SizeUTF8(BossPointer.font.font, text.encode("utf-8"), width, height)
        tx = x - width.value / 2
        for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
            BossPointer.font.draw(tx + ox, y + oy, text, (12, 10, 14))
        BossPointer.font.draw(tx, y, text, TEXT)
