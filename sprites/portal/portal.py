"""보스를 잡으면 나타나는 다음 스테이지 포털

사용 (보스 체력이 0이 됐을 때):
    from objects.portal import Portal
    portal = Portal(x, y)
    game_world.add_object(portal, 3)                      # 캐릭터보다 아래 레이어
    game_world.add_collision_pair('player:portal', None, portal)
"""
from pico2d import load_image
import game_framework
import game_world
import camera

FW, FH = 64, 80         # 한 칸
SCALE = 3               # 192 x 240
OPEN_FRAMES, LOOP_FRAMES, CLOSE_FRAMES = 5, 8, 6
OPEN_TIME = 0.07        # 등장 한 프레임 (초)
LOOP_TIME = 0.1         # 반복 한 프레임 (초)
CLOSE_TIME = 0.07       # 사라짐 한 프레임 (초)


class Portal:
    img_open = None
    img_loop = None
    img_close = None

    def __init__(self, x, y):
        if Portal.img_open is None:
            Portal.img_open = load_image('resource/image/portal_open.png')
            Portal.img_loop = load_image('resource/image/portal_loop.png')
            Portal.img_close = load_image('resource/image/portal_close.png')
        self.x, self.y = x, y           # 바닥 그림자 위치 (월드 좌표)
        self.time = 0.0
        self.opened = False             # 다 열리기 전에는 들어갈 수 없음
        self.close_time = None          # 플레이어가 들어간 뒤 사라지는 중이면 경과 시간

    def update(self):
        self.time += game_framework.frame_time
        if self.close_time is not None:
            self.close_time += game_framework.frame_time
            if self.close_time >= CLOSE_FRAMES * CLOSE_TIME:   # 다 사라지면 다음 스테이지로
                game_world.remove_object(self)
                import modes.play_mode as play_mode
                play_mode.go_next_stage()                    # 실제 함수 이름에 맞게 바꾸기
            return
        if not self.opened and self.time >= OPEN_FRAMES * OPEN_TIME:
            self.opened = True

    def draw(self):
        sx, sy = camera.to_screen(self.x, self.y)
        # 그림의 바닥(그림자) 높이가 칸 아래에서 8px 위 -> 그만큼 올려서 그림
        cy = sy + (FH / 2 - 8) * SCALE
        if self.close_time is not None:
            f = min(CLOSE_FRAMES - 1, int(self.close_time / CLOSE_TIME))
            Portal.img_close.clip_draw(f * FW, 0, FW, FH, sx, cy, FW * SCALE, FH * SCALE)
        elif not self.opened:
            f = min(OPEN_FRAMES - 1, int(self.time / OPEN_TIME))
            Portal.img_open.clip_draw(f * FW, 0, FW, FH, sx, cy, FW * SCALE, FH * SCALE)
        else:
            f = int((self.time - OPEN_FRAMES * OPEN_TIME) / LOOP_TIME) % LOOP_FRAMES
            Portal.img_loop.clip_draw(f * FW, 0, FW, FH, sx, cy, FW * SCALE, FH * SCALE)

    def get_bb(self):
        # 바닥 그림자 둘레만 판정 (공중의 원 아래로 걸어 들어가는 느낌)
        return self.x - 40, self.y - 20, self.x + 40, self.y + 20

    def handle_collision(self, group, other):
        if group == 'player:portal' and self.opened and self.close_time is None:
            # 플레이어가 들어감 -> 포털이 사라지는 동작 시작 (끝나면 update에서 다음 스테이지로)
            self.close_time = 0.0
            other.visible = False       # 플레이어를 숨기고 싶을 때 (player.draw에서 visible 확인)
