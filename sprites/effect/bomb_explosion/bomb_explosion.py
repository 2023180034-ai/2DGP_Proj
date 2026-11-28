"""폭탄 폭발 이펙트 (그림만 담당, 피해 판정은 폭탄 쪽에서)

사용:
    from objects.bomb_explosion import BombExplosion
    game_world.add_object(BombExplosion(x, y), 6)      # 6 = EFFECT 레이어
"""
from pico2d import load_image
import game_framework
import game_world
import camera

FRAME_W = 96            # 한 칸 크기
FRAMES = 12
FRAME_TIME = 0.07       # 한 프레임 시간 (초) -> 전체 약 0.84초
SCALE = 3               # 3배 = 288 x 288


class BombExplosion:
    image = None

    def __init__(self, x, y):
        if BombExplosion.image is None:
            BombExplosion.image = load_image('resource/image/bomb_explosion.png')
        self.x, self.y = x, y           # 폭탄이 떨어진 자리 (월드 좌표)
        self.time = 0.0

    def update(self):
        self.time += game_framework.frame_time
        if self.time >= FRAMES * FRAME_TIME:
            game_world.remove_object(self)

    def draw(self):
        frame = min(FRAMES - 1, int(self.time / FRAME_TIME))
        sx, sy = camera.to_screen(self.x, self.y)
        size = FRAME_W * SCALE
        BombExplosion.image.clip_draw(frame * FRAME_W, 0, FRAME_W, FRAME_W, sx, sy, size, size)
