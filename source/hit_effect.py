"""타격 이펙트 3종

kind='boss'   : 플레이어가 보스를 때림. 흰·금색 베기 섬광 (기존 이펙트 그대로)
                hit_effect.png      3종(베인 방향) x 7프레임, 32x32
                hit_effect_big.png  큰 타격 (스킬 마지막 일격 등) 8프레임, 48x48
kind='stone'  : 플레이어가 기둥을 때림. 회백색 섬광 + 돌 조각 + 먼지
                hit_stone.png       3종(베인 방향) x 7프레임, 32x32
kind='player' : 보스가 플레이어를 때림. 붉은 충격 별 + 고리 + 파편 + 불씨
                hit_player.png      8프레임, 48x48
화면에는 3배로 그림

사용법:
    from hit_effect import HitEffect
    effects.append(HitEffect(x, y))                    # 보스 타격
    effects.append(HitEffect(x, y, big=True))          # 보스 큰 타격
    effects.append(HitEffect(x, y, kind='stone'))      # 기둥 타격
    effects.append(HitEffect(x, y, kind='player'))     # 플레이어 피격
    -> 재생이 끝나면 done이 True (IngameMode가 목록에서 뺌)

x, y는 월드 좌표(맞은 지점). 카메라를 쓰면 HitEffect.to_screen에 변환 함수를 넣어 둔다.
"""
from pathlib import Path
import random

from pico2d import load_image

import game_framework

IMAGE_DIR = str(Path(__file__).resolve().parent.parent / 'sprites' / 'effect') + '/'
SCALE = 3

# kind: (그림 파일, 한 칸 크기, 프레임 수, 종류 줄 수, 초당 프레임)
KINDS = {
    'boss':     ('hit_effect.png', 32, 7, 3, 22),
    'boss_big': ('hit_effect_big.png', 48, 8, 1, 22),
    'stone':    ('hit_stone.png', 32, 7, 3, 20),
    'player':   ('hit_player.png', 48, 8, 1, 20),
}

# 종류별 그리는 크기 비율 (없으면 1). 플레이어 피격은 캐릭터를 다 가리지 않게 줄임
DRAW_RATIO = {'player': 0.55}


class HitEffect:
    images = {}
    zoom = 1.0                                        # 캐릭터 배율 (맵을 열 때 정함)
    to_screen = staticmethod(lambda x, y: (x, y))     # 카메라 변환: 예) HitEffect.to_screen = camera.to_screen

    def __init__(self, x, y, big=False, kind='boss'):
        if kind == 'boss' and big:
            kind = 'boss_big'
        if kind not in HitEffect.images:
            HitEffect.images[kind] = load_image(IMAGE_DIR + KINDS[kind][0])
        self.kind = kind
        _, self.size, self.count, rows, self.fps = KINDS[kind]
        self.image = HitEffect.images[kind]
        self.x, self.y = x, y
        self.frame = 0.0
        self.row = random.randint(0, rows - 1)        # 여러 종류면 하나 고름 (pico2d 아래 기준 행 번호)
        if rows > 1:
            self.x += random.randint(-6, 6) * HitEffect.zoom   # 같은 자리 연타도 조금씩 어긋나게
            self.y += random.randint(-6, 6) * HitEffect.zoom

    def update(self):
        self.frame += self.fps * game_framework.frame_time

    @property
    def done(self):
        return self.frame >= self.count

    def draw(self):
        f = min(int(self.frame), self.count - 1)
        sx, sy = HitEffect.to_screen(self.x, self.y)
        s = self.size
        drawn = s * SCALE * HitEffect.zoom * DRAW_RATIO.get(self.kind, 1)
        self.image.clip_draw(f * s, self.row * s, s, s, sx, sy, drawn, drawn)
