"""물약 회복 이펙트: 캐릭터 주변에 초록 + 가 3개 차례로 떠올랐다 사라진다.

사용:
    from objects.heal_effect import HealEffect
    game_world.add_object(HealEffect(player), 6)      # 6 = EFFECT 레이어
"""
import random
from pico2d import load_image
import game_framework
import game_world
import camera

PLUS_SIZE = 18          # 9 x 9 그림을 2배로
COUNT = 3               # + 개수
GAP = 0.12              # + 사이 등장 간격 (초)
LIFE = 0.8              # + 하나가 떠 있는 시간 (초)
RISE = 48               # 떠오르는 높이 (px)
POP = 0.12              # 처음 커지는 시간 (초)


class HealEffect:
    image = None

    def __init__(self, owner):
        if HealEffect.image is None:
            HealEffect.image = load_image('resource/image/heal_plus.png')
        self.owner = owner              # 캐릭터를 따라다님
        self.time = 0.0
        # 캐릭터 기준 위치: 좌·우·가운데 위로 겹치지 않게 흩어 놓음
        # 왼쪽 몸 옆, 오른쪽 몸 옆, 머리 위 (얼굴을 가리지 않게)
        spots = [(-38, 0), (36, 8), (-2, 46)]
        random.shuffle(spots)
        self.plus = []
        for i in range(COUNT):
            dx, dy = spots[i % 3]
            self.plus.append({
                'dx': dx + random.randint(-5, 5),
                'dy': dy + random.randint(-6, 6),
                'start': i * GAP,
                'scale': random.uniform(0.8, 1.1),
            })

    def update(self):
        self.time += game_framework.frame_time
        if self.time >= GAP * (COUNT - 1) + LIFE:
            game_world.remove_object(self)

    def draw(self):
        for p in self.plus:
            t = self.time - p['start']
            if t < 0 or t > LIFE:
                continue
            k = t / LIFE
            # 처음엔 톡 튀어나오며 커지고 (0 -> 1.2 -> 1), 위로 떠오르며 감속
            if t < POP:
                s = 1.2 * (t / POP)
            elif t < POP * 2:
                s = 1.2 - 0.2 * ((t - POP) / POP)
            else:
                s = 1.0
            rise = RISE * (1 - (1 - k) ** 2)
            # 마지막 40% 동안 투명해짐
            alpha = 1.0 if k < 0.6 else 1 - (k - 0.6) / 0.4
            size = PLUS_SIZE * s * p['scale']
            sx, sy = camera.to_screen(self.owner.x + p['dx'], self.owner.y + p['dy'] + rise)
            HealEffect.image.opacify(alpha)
            HealEffect.image.draw(sx, sy, size, size)
        HealEffect.image.opacify(1.0)
