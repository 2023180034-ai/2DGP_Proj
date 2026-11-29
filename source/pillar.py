"""보스 2 맵 기둥: 폭탄으로 부술 수 있고, 보스가 위로 텔레포트해서 올라설 수 있음

그림 (도트 원본, 화면에는 SCALE배):
    pillar.png        96x128 칸 3개: 멀쩡함 / 금 감 / 크게 금 감
    pillar_break.png  96x128 칸 10개: 부서지는 애니메이션
    pillar_broken.png 96x128 1개: 부서진 뒤 남는 밑동 + 돌무더기
    pillar_summon.png 96x128 칸 14개: 소환 (0~3 땅이 붉게 갈라짐 / 4~9 솟아오름 / 10~13 먼지)
칸 안 기준점 = (48, 116) = 기둥 바닥 가운데 (그림 위 기준)

사용법:
    from pillar import Pillar, PILLAR_POSITIONS
    pillars = [Pillar(x, y) for x, y in PILLAR_POSITIONS]
    for p in pillars: game_world.add_object(p, 1)

    p.hit(damage)           # 피해를 받음 -> 금 -> 더 큰 금 -> 부서짐
    p.alive                 # 서 있는지 (보스가 올라설 수 있는지)
    p.top()                 # 보스가 올라설 위치 (발 좌표)
    Pillar(x, y, summon=True)  # 땅에서 솟아오르며 등장 (보스가 새로 소환할 때)
"""
from pathlib import Path

from pico2d import draw_rectangle, load_image

import game_framework

IMAGE_DIR = str(Path(__file__).resolve().parent.parent / 'sprites' / 'map') + '/'
SCALE = 3
HP = 10                          # 기둥 내구: 맞은 횟수로 셈 (공격 10번에 부서짐, 폭탄은 한 방에 HP만큼). 1/3씩 잃을 때마다 금이 커짐
HP_BAR_TIME = 7.0                 # 마지막으로 맞은 뒤 체력바가 보이는 시간 (초)
HP_BAR_WIDTH, HP_BAR_HEIGHT = 132, 14  # 체력바 크기 (기획 px, 기둥 머리 폭과 비슷하게)
HP_BAR_BOTTOM = 96 * SCALE        # 바닥에서 체력바 아래까지 높이 (기둥 머리 바로 위)
BREAK_FPS = 14                    # 부서지는 애니메이션 속도 (10프레임 약 0.7초)
SUMMON_FPS = 14                   # 소환 애니메이션 속도 (14프레임 약 1초, 앞 4프레임이 예고)
SUMMON_SOLID = 8                  # 소환 중 이 프레임부터 충돌이 생김
TOP_HEIGHT = 78 * SCALE           # 바닥에서 머리 윗면까지 높이 (234px)

# 맵 위 기둥 위치 (기둥 바닥 가운데, 월드 좌표 / pico2d 아래 기준). boss2_map.png 기준
PILLAR_POSITIONS = [
    (4182, 1752), (3420, 1185), (2340, 1185), (1578, 1752),     # 가운데 원을 둘러싼 8개
    (1578, 2556), (2340, 3123), (3420, 3123), (4182, 2556),
    (990, 3420), (4770, 3420), (990, 810), (4770, 810),         # 네 귀퉁이
]

CW, CH = 96, 128
AX, AY = 48, 128 - 116            # 기준점 (pico2d 아래 기준)


class Pillar:
    image = image_break = image_broken = image_summon = None
    to_screen = staticmethod(lambda x, y: (x, y))     # 카메라: 예) Pillar.to_screen = camera.to_screen
    # 이 파일의 px 값(맵 5760 기준) -> 실제 게임 화면 px 배율. 위치는 만들 때 이미 곱해서 넘긴다.
    zoom = 1.0

    def __init__(self, x, y, summon=False):
        if Pillar.image is None:
            Pillar.image = load_image(IMAGE_DIR + 'pillar.png')
            Pillar.image_break = load_image(IMAGE_DIR + 'pillar_break.png')
            Pillar.image_broken = load_image(IMAGE_DIR + 'pillar_broken.png')
            Pillar.image_summon = load_image(IMAGE_DIR + 'pillar_summon.png')
        self.x, self.y = x, y
        self.hp = HP
        self.state = 'summon' if summon else 'stand'     # (summon ->) stand -> breaking -> broken
        self.frame = 0.0
        self.hp_bar_time = 0.0             # 체력바가 보일 남은 시간 (처음엔 안 보임)
        self.last_attack_id = 0            # 마지막으로 맞은 휘두르기 번호 (한 번 휘두를 때 한 번만 맞음)

    @property
    def alive(self):
        return self.state == 'stand'

    def top(self):
        """보스가 올라설 발 위치. 보스는 기둥보다 나중에 그려야 위에 서 있는 것처럼 보임"""
        return self.x, self.y + TOP_HEIGHT * Pillar.zoom

    def hit(self, damage=1):
        """맞음 (damage = 맞은 횟수, 공격 한 번 = 1, 폭탄 = HP). 부서지기 시작하면 True"""
        if self.state != 'stand':
            return False
        self.hp = max(0, self.hp - damage)
        self.hp_bar_time = HP_BAR_TIME
        if self.hp <= 0:
            self.state = 'breaking'
            self.frame = 0.0
            return True
        return False

    def update(self):
        self.hp_bar_time = max(0.0, self.hp_bar_time - game_framework.frame_time)
        if self.state == 'summon':
            self.frame += SUMMON_FPS * game_framework.frame_time
            if self.frame >= 14:
                self.state = 'stand'
        elif self.state == 'breaking':
            self.frame += BREAK_FPS * game_framework.frame_time
            if self.frame >= 10:
                self.state = 'broken'

    def draw(self):
        sx, sy = Pillar.to_screen(self.x, self.y)
        s = SCALE * Pillar.zoom
        left, bottom = sx - AX * s, sy - AY * s
        if self.state == 'summon':
            f = min(13, int(self.frame))
            Pillar.image_summon.clip_draw_to_origin(f * CW, 0, CW, CH, left, bottom, CW * s, CH * s)
        elif self.state == 'stand':
            stage = min(2, (HP - self.hp) * 3 // HP)          # 맞을수록 금이 커짐 (그림 3단계)
            Pillar.image.clip_draw_to_origin(stage * CW, 0, CW, CH, left, bottom, CW * s, CH * s)
        elif self.state == 'breaking':
            f = min(9, int(self.frame))
            Pillar.image_break.clip_draw_to_origin(f * CW, 0, CW, CH, left, bottom, CW * s, CH * s)
        else:
            Pillar.image_broken.draw_to_origin(left, bottom, CW * s, CH * s)

    def draw_hp_bar(self):
        """맞은 뒤 HP_BAR_TIME 동안 기둥 머리 위에 빨간 체력바 (캐릭터보다 나중에 그림)"""
        if not self.alive or self.hp_bar_time <= 0:
            return
        sx, sy = Pillar.to_screen(self.x, self.y)
        z = Pillar.zoom
        left = round(sx - HP_BAR_WIDTH * z / 2)
        right = round(sx + HP_BAR_WIDTH * z / 2)
        bottom = round(sy + HP_BAR_BOTTOM * z)
        top = round(bottom + HP_BAR_HEIGHT * z)
        draw_rectangle(left - 3, bottom - 3, right + 3, top + 3, 16, 14, 20, 255, True)
        draw_rectangle(left, bottom, right, top, 62, 22, 26, 255, True)
        fill = left + round((right - left) * self.hp / HP)
        if fill > left:
            draw_rectangle(left, bottom, fill, top, 210, 40, 40, 255, True)

    def get_arrow_bb(self):
        """화살을 막는 범위. 무너지기 시작하면 화살은 그대로 지나감"""
        if self.state in ('breaking', 'broken'):
            return 0, 0, 0, 0
        return self.get_bb()

    def get_bb(self):
        """걸어서 못 지나가는 범위 (받침 크기). 부서진 뒤에도 잔해가 남아 계속 막힘"""
        z = Pillar.zoom
        if self.state == 'summon' and self.frame < SUMMON_SOLID:
            return 0, 0, 0, 0
        return self.x - 60 * z, self.y, self.x + 60 * z, self.y + 54 * z
