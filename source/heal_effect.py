"""물약 회복 이펙트: 캐릭터 왼쪽 옆·오른쪽 옆·머리 위에 초록 + 3개가 차례로 톡 튀어나와 떠오르다 사라짐

받은 sprites/effect/heal/heal_effect.py를 이 게임에 맞게 옮김
- game_world·camera 대신 ingame_mode가 update(delta_time)·draw(camera_x, camera_y)를 부르고, done이면 목록에서 뺌
- 위치·크기는 플레이어 화면 배율(scale)을 곱함
- 캐릭터가 움직이면 같이 따라감
"""
import random
from pathlib import Path

import pico2d

IMAGE_PATH = Path(__file__).resolve().parent.parent / "sprites" / "effect" / "heal" / "heal_plus.png"

PLUS_SIZE = 18          # 9 x 9 그림 (x 화면 배율)
COUNT = 3               # + 개수
GAP = 0.12              # + 사이 등장 간격 (초)
LIFE = 0.8              # + 하나가 떠 있는 시간 (초)
RISE = 48               # 떠오르는 높이 (기획 px)
POP = 0.12              # 처음 커지는 시간 (초)
SPOTS = [(-38, 0), (36, 8), (-2, 46)]   # 몸 가운데 기준: 왼쪽 옆, 오른쪽 옆, 머리 위 (얼굴을 가리지 않게)
BODY_DROP = 15          # 플레이어 y(그림 가운데)보다 몸 가운데가 이만큼 아래 (기획 px)


class HealEffect:
    image = None

    def __init__(self, owner, scale):
        if HealEffect.image is None:
            HealEffect.image = pico2d.load_image(str(IMAGE_PATH))
        self.owner = owner
        self.scale = scale
        self.time = 0.0
        spots = SPOTS[:]
        random.shuffle(spots)
        self.plus = []
        for i in range(COUNT):
            dx, dy = spots[i % len(spots)]
            self.plus.append({
                'dx': dx + random.randint(-5, 5),
                'dy': dy + random.randint(-6, 6),
                'start': i * GAP,
                'scale': random.uniform(0.8, 1.1),
            })

    @property
    def done(self):
        return self.time >= GAP * (COUNT - 1) + LIFE

    def update(self, delta_time):
        self.time += delta_time

    def draw(self, camera_x, camera_y):
        image = HealEffect.image
        for p in self.plus:
            t = self.time - p['start']
            if t < 0 or t > LIFE:
                continue
            k = t / LIFE
            # 처음엔 톡 튀어나오며 커지고 (0 -> 1.2 -> 1), 위로 떠오르며 느려짐
            if t < POP:
                s = 1.2 * (t / POP)
            elif t < POP * 2:
                s = 1.2 - 0.2 * ((t - POP) / POP)
            else:
                s = 1.0
            rise = RISE * (1 - (1 - k) ** 2)
            alpha = 1.0 if k < 0.6 else 1 - (k - 0.6) / 0.4     # 마지막 40% 동안 투명해짐
            size = PLUS_SIZE * s * p['scale'] * self.scale
            image.opacify(alpha)
            image.draw(
                self.owner.x + p['dx'] * self.scale - camera_x,
                self.owner.y + (p['dy'] + rise - BODY_DROP) * self.scale - camera_y,
                size, size,
            )
        image.opacify(1.0)
