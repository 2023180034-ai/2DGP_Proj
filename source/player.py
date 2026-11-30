import math
from pathlib import Path
import pico2d

import sound

import direction as dirs
from status_window import stat_value
import player_skills as ps


FRAME_WIDTH = 128  # 화면에서 차지하는 칸 크기 (맵 끝 위치 제한 계산용)
FRAME_HEIGHT = 128
# 도트 스프라이트: 64x64 칸, 줄은 아래에서부터 아래·왼쪽·오른쪽·위 (direction 값과 같음)
SPRITE_CELL = 64
SPRITE_SCALE = 1.75  # 64칸을 이만큼 키워 그림 (예전 128칸 그림과 캐릭터 키를 맞춤)
SPRITE_FOOT_SHIFT = 13  # 발 위치를 예전 그림과 맞추려고 아래로 내리는 양
IDLE_FRAME_COUNT = 8
IDLE_ANIMATION_FPS = 8
WALK_FRAME_COUNT = 8
WALK_ANIMATION_FPS = 10
RUN_FRAME_COUNT = 8
RUN_ANIMATION_FPS = 20
# 대쉬 (스페이스): 순간이동처럼 0.1초 만에 거의 다 가고, 잠깐 멈춰 서며 지나온 자리에 잔상이 남음
DASH_DISTANCE = 200  # 가는 거리 (예전 구르기 300의 2/3)
DASH_BURST_TIME = 0.1  # 이 시간 안에 거의 다 감 (처음이 가장 빠름)
DASH_DURATION = 0.35  # 대쉬 동작 전체 (이 동안 다른 행동 못 함)
DASH_INVULNERABLE_TIME = 0.5  # 무적 시간 (예전 구르기와 같아서 보스 공격 피하기는 그대로)
DASH_COOLDOWN = 5.0  # 대쉬 쿨타임 기본값 (초, 시작할 때부터 셈, 강화하면 줄어듦: status_window의 'dash_cd')
DASH_BURST_FRAMES = (3, 4)  # 대쉬 그림에서 쓰는 프레임: 튀어 나갈 때(질주)
DASH_STOP_FRAMES = (7, 8, 9)  # 멈춰 설 때(제동 -> 대기)
DASH_GHOST_COUNT = 4  # 출발점부터 지나온 길에 남는 잔상 수
DASH_GHOST_COLOR = (150, 140, 235)  # 잔상 색 (보랏빛 그림자)
DASH_GHOST_FRAME = 2  # 잔상은 달리기 그림의 이 프레임
ATTACK_FRAME_COUNT = 12
ATTACK_ANIMATION_FPS = 12
SKILL_FRAME_COUNT = 18
SKILL_ANIMATION_FPS = 15
SKILL_HIT_FRAMES = (3, 6, 9, 12, 15)
SKILL_COOLDOWN = 8.0  # 스킬(X) 쿨타임, 임시 값
HURT_FRAME_COUNT = 6
HURT_ANIMATION_FPS = 12
HURT_DURATION = HURT_FRAME_COUNT / HURT_ANIMATION_FPS
DEATH_FRAME_COUNT = 14  # 검을 떨어뜨리고 쓰러짐, 마지막 프레임에서 멈춤
DEATH_ANIMATION_FPS = 10
DEATH_ANIMATION_DURATION = DEATH_FRAME_COUNT / DEATH_ANIMATION_FPS
MOVE_SPEED = 300
RUN_SPEED_MULTIPLIER = 1.3
# 스태미나: 달리는 동안(Shift + 이동) 줄고, 안 달리면 잠깐 뒤부터 다시 참. 최대치 = 스태미나 능력치 (기본 50, 강화 +5)
STAMINA_RUN_COST = 20.0  # 달릴 때 초당 소모 (기본 50이면 2.5초)
STAMINA_REGEN = 15.0  # 초당 회복
STAMINA_REGEN_DELAY = 0.6  # 달리기를 멈추고 이만큼 뒤부터 회복
STAMINA_EXHAUST_RATIO = 0.3  # 다 쓰면 지쳐서 최대치의 이 비율만큼 찰 때까지 달릴 수 없음
ATTACK_MOVE_SPEED_MULTIPLIER = 0.7
ATTACK_DURATION = ATTACK_FRAME_COUNT / ATTACK_ANIMATION_FPS
PLAYER_MAX_HP = 100
PLAYER_GOLD_RATE = 1.0  # 획득 골드 = 보스에게 입힌 피해 x 배율
PLAYER_ATTACK_DAMAGE = 40  # 기본 공격력 (실제 값은 status_window.STAT_RULES의 'atk')
PLAYER_SKILL_DAMAGE_RATIO = 1.0  # 연속 베기 한 타 = 공격력 x 1.0 (5타면 x 5)
PLAYER_SKILL_DAMAGE_PER_HIT = int(PLAYER_ATTACK_DAMAGE * PLAYER_SKILL_DAMAGE_RATIO)
PLAYER_ATTACK_ACTIVE_FRAME_START = 4
PLAYER_ATTACK_ACTIVE_FRAME_END = 6
PLAYER_ATTACK_EXTRA_RANGE = 64
PLAYER_SKILL_EXTRA_RANGE = 64
BASE_SCREEN_HEIGHT = 600
WALL_COLLISION_CLEARANCE = 32
PLAYER_COLLISION_RADIUS = 24
PLAYER_HITBOX_FOOT_OFFSET = 44

SPRITE_DIRECTORY = Path(__file__).resolve().parent.parent / "sprites" / "player_new"
SLASH_SOUND = "knife_swish"  # sounds/ 폴더의 칼 휘두르는 소리 (볼륨은 sound.py에서)

_RUN_KEYS = {pico2d.SDLK_LSHIFT, pico2d.SDLK_RSHIFT}
_ROLL_KEY = pico2d.SDLK_SPACE
_ATTACK_KEY = pico2d.SDLK_z
_DIRECTION_KEYS = {
    pico2d.SDLK_DOWN: (0, -1, dirs.DOWN),
    pico2d.SDLK_RIGHT: (1, 0, dirs.RIGHT),
    pico2d.SDLK_LEFT: (-1, 0, dirs.LEFT),
    pico2d.SDLK_UP: (0, 1, dirs.UP),
}


class Player:
    def __init__(
        self,
        world_width=None,
        world_height=None,
        spawn_x=None,
        spawn_y=None,
        direction=dirs.DOWN,
        world_scale=1.0,
        north_boundary=None,
        floor_bounds=None,
    ):
        """floor_bounds: (left, bottom, right, top) 발이 디딜 수 있는 바닥 범위 (사방이 벽인 맵)"""
        self.floor_bounds = floor_bounds
        self.idle_sprite = pico2d.load_image(
            str(SPRITE_DIRECTORY / "player_idle.png")
        )
        self.walk_sprite = pico2d.load_image(
            str(SPRITE_DIRECTORY / "player_walk.png")
        )
        self.run_sprite = pico2d.load_image(
            str(SPRITE_DIRECTORY / "player_run.png")
        )
        self.roll_sprite = pico2d.load_image(  # 구르기 대신 대쉬
            str(SPRITE_DIRECTORY / "player_dash.png")
        )
        self.attack_sprite = pico2d.load_image(
            str(SPRITE_DIRECTORY / "player_attack.png")
        )
        self.walk_attack_sprite = pico2d.load_image(
            str(SPRITE_DIRECTORY / "player_walk_attack.png")
        )
        self.skill_sprite = pico2d.load_image(
            str(SPRITE_DIRECTORY / "player_skill1.png")
        )
        self.hurt_sprite = pico2d.load_image(
            str(SPRITE_DIRECTORY / "player_hit.png")
        )
        self.death_sprite = pico2d.load_image(
            str(SPRITE_DIRECTORY / "player_death.png")
        )
        # 스킬 3종 (막기 · 스프레드 에로우 · 브레스, player_skills.py) - 강화 창에서 해방해 X·C 칸에 넣어 씀
        self.cast_sprites = {
            name: pico2d.load_image(str(SPRITE_DIRECTORY / f"player_{name}.png"))
            for name in ("guard", "spread", "breath")
        }
        ps.SkillEffects.load()
        sound.load(ps.BREATH_SOUND)
        # 칼 휘두르는 소리: Z는 판정이 시작되는 프레임에 한 번, X 연속베기는 베는 프레임마다
        sound.load(SLASH_SOUND)  # 미리 읽어 둠 (첫 공격 때 끊기지 않게)
        self.attack_sound_played = False
        self.skill_sound_count = 0

        self.world_width = (
            pico2d.get_canvas_width() if world_width is None else world_width
        )
        self.world_height = (
            pico2d.get_canvas_height() if world_height is None else world_height
        )
        self.world_scale = world_scale
        self.north_boundary = north_boundary
        self.x = self.world_width / 2 if spawn_x is None else spawn_x
        self.y = self.world_height / 2 if spawn_y is None else spawn_y
        self.direction = direction
        self.bombs = 0  # 가진 폭탄 수 (전투마다 0개로 시작, 필드에서 주움)
        self.god_mode = False  # 개발용 F4 무적 모드 (피해를 받지 않음)
        self.visible = True  # 포털에 들어가면 숨김
        self.apply_stats({})
        self.attack_id = 0  # 기본 공격을 휘두를 때마다 1씩 증가
        self.pressed_keys = []
        self.roll_key_held = False
        self.attack_key_held = False
        self.skill_key_held = False
        self.run_pressed = False
        self.running = False  # 지금 실제로 달리는 중 (Shift + 이동, 스태미나가 있을 때)
        self.stamina_rest = STAMINA_REGEN_DELAY  # 마지막으로 달린 뒤 지난 시간
        self.exhausted = False  # 스태미나를 다 써서 지친 상태 (어느 정도 찰 때까지 못 달림)
        self.slots = dict(ps.DEFAULT_SLOTS)  # 스킬 칸 {"x": 이름, "c": 이름 또는 None} (ingame_mode가 저장된 칸으로 바꿔 끼움)
        self.animation_time = 0
        self.moving = False
        self.rolling = False
        self.roll_elapsed = 0
        self.roll_dx = 0
        self.roll_dy = 0
        self.dash_start = (0.0, 0.0)  # 대쉬를 시작한 자리 (잔상)
        self.dash_age = DASH_INVULNERABLE_TIME  # 대쉬를 시작하고 지난 시간 (무적 판정)
        self.dash_cooldown = 0.0  # 남은 대쉬 쿨타임 (초)
        self.dash_denied = False  # 쿨타임 중에 대쉬 키를 눌렀는지 (UI 흔들기용)
        self.attacking = False
        self.attack_elapsed = 0
        self.attack_hit_applied = False
        self.skill_attacking = False
        self.skill_elapsed = 0
        self.skill_hit_count = 0
        self.skill_cooldown = 0.0  # 남은 스킬 쿨타임 (초)
        self.skill_denied = False  # 쿨타임 중에 스킬 키를 눌렀는지 (UI 흔들기용)
        self.casting = None  # 쓰는 중인 스킬 ("guard" / "spread" / "breath"), 그동안 못 움직임
        self.cast_elapsed = 0.0
        self.cast_cooldowns = {"guard": 0.0, "spread": 0.0, "breath": 0.0}  # 남은 쿨타임 (초)
        self.cast_denied = set()  # 쿨타임 중에 누른 스킬 (UI 흔들기용)
        self.cast_keys_held = set()
        self.guard_age = ps.GUARD_INVULNERABLE_TIME  # 막기를 쓰고 지난 시간 (무적·막)
        self.spread_shots = 0  # 아직 쏘지 않은 스프레드 에로우 (ingame_mode가 화살을 만듦)
        self.spread_fired = False
        self.breath_ticks_done = 0  # 브레스 피해를 준 횟수
        self.breath_ticks_due = 0  # 아직 처리하지 않은 브레스 피해 횟수 (ingame_mode가 가져감)
        self.breath_channel = None
        self.breath_stream = ps.BreathStream()  # 브레스 불길 (불꽃 덩어리들)
        self.breath_angle = 0.0  # 불길 방향 (바라보는 쪽으로 천천히 돌아감)
        self.hurt_elapsed = HURT_DURATION  # 피격 모션이 지난 시간 (끝났으면 HURT_DURATION)
        self.death_elapsed = 0.0  # 사망 모션이 지난 시간

    def handle_event(self, event):
        if event.type == pico2d.SDL_KEYDOWN and event.key == _ROLL_KEY:
            if not self.roll_key_held:
                self.roll_key_held = True
                self._start_roll()
        elif event.type == pico2d.SDL_KEYUP and event.key == _ROLL_KEY:
            self.roll_key_held = False
        elif event.type == pico2d.SDL_KEYDOWN and event.key == _ATTACK_KEY:
            if not self.attack_key_held:
                self.attack_key_held = True
                self._start_attack()
        elif event.type == pico2d.SDL_KEYUP and event.key == _ATTACK_KEY:
            self.attack_key_held = False
        elif event.type == pico2d.SDL_KEYDOWN and event.key in ps.SLOT_KEYS:
            if event.key not in self.cast_keys_held:
                self.cast_keys_held.add(event.key)
                self._use_slot(ps.SLOT_KEYS[event.key])
        elif event.type == pico2d.SDL_KEYUP and event.key in ps.SLOT_KEYS:
            self.cast_keys_held.discard(event.key)
        elif event.type == pico2d.SDL_KEYDOWN and event.key in _RUN_KEYS:
            self.run_pressed = True
        elif event.type == pico2d.SDL_KEYUP and event.key in _RUN_KEYS:
            self.run_pressed = False
        elif event.type == pico2d.SDL_KEYDOWN and event.key in _DIRECTION_KEYS:
            if event.key not in self.pressed_keys:
                self.pressed_keys.append(event.key)
        elif event.type == pico2d.SDL_KEYUP and event.key in _DIRECTION_KEYS:
            if event.key in self.pressed_keys:
                self.pressed_keys.remove(event.key)

    def clear_input(self):
        self.pressed_keys.clear()
        self.roll_key_held = False
        self.attack_key_held = False
        self.skill_key_held = False
        self.cast_keys_held.clear()
        self.run_pressed = False

    def apply_stats(self, levels, refill=True):
        """강화 레벨({'hp': 3, ...})로 능력치를 다시 계산한다. 빠진 키는 0레벨.

        이동 속도·공격 속도는 개발 문서 값(기본 5, 기본 초당 1회) 대비 배율로 적용한다.
        """
        def value(key):
            return stat_value(key, levels.get(key, 0))

        self.max_hp = int(value('hp'))
        self.hp = self.max_hp if refill else min(self.hp, self.max_hp)
        self.attack_damage = value('atk')
        self.attack_speed = value('atk_speed') / stat_value('atk_speed', 0)
        self.max_stamina = value('stamina')  # 달리면 줄어듦 (STAMINA_*)
        self.stamina = self.max_stamina if refill else min(getattr(self, 'stamina', self.max_stamina), self.max_stamina)
        self.move_speed_multiplier = (
            value('move_speed') / stat_value('move_speed', 0)
        )
        self.gold_rate = value('gold_rate')
        self.bomb_max = int(value('bomb_max'))  # 들 수 있는 폭탄 수
        self.dash_cooldown_max = value('dash_cd')  # 대쉬 쿨타임 (강화하면 줄어듦)
        self.bomb_damage = int(value('bomb_dmg'))  # 폭탄 한 방 피해
        self.heal_amount = int(value('heal'))  # 물약 회복량
        self.bombs = min(self.bombs, self.bomb_max)

    @property
    def base_walk_speed(self):
        """이동 속도 강화 0레벨일 때 걷기 속도 (화면 px/초). 보스2 2페이즈 레인 샤워 원이 이보다 조금 느리게 따라옴."""
        return MOVE_SPEED * pico2d.get_canvas_height() / BASE_SCREEN_HEIGHT * self.world_scale

    @property
    def skill_damage_per_hit(self):
        return int(self.attack_damage * PLAYER_SKILL_DAMAGE_RATIO)

    @property
    def is_invulnerable(self):
        return (
            self.rolling
            or self.dash_age < DASH_INVULNERABLE_TIME
            or self.guard_age < ps.GUARD_INVULNERABLE_TIME  # 막기
        )

    @property
    def is_dead(self):
        return self.hp <= 0

    def take_damage(self, amount):
        """피해를 입으면 True. 무적(대쉬·F4 무적 모드)이거나 이미 죽었으면 False."""
        if self.is_invulnerable or self.is_dead or self.god_mode:
            return False
        self.hp = max(0, self.hp - amount)
        if amount > 0 and self.hurt_elapsed >= HURT_DURATION:
            self.hurt_elapsed = 0.0  # 피격 모션 (계속 맞는 중엔 끝날 때마다 다시)
        return True

    @property
    def collision_radius(self):
        screen_scale = (
            pico2d.get_canvas_height() / BASE_SCREEN_HEIGHT * self.world_scale
        )
        return PLAYER_COLLISION_RADIUS * screen_scale

    @property
    def hitbox_center(self):
        screen_scale = (
            pico2d.get_canvas_height() / BASE_SCREEN_HEIGHT * self.world_scale
        )
        return self.x, self.y - PLAYER_HITBOX_FOOT_OFFSET * screen_scale

    @property
    def attack_hit_active(self):
        return self.attack_frame_active and not self.attack_hit_applied

    @property
    def attack_frame_active(self):
        """보스를 이미 맞혔는지와 상관없이, 지금이 판정 프레임인지."""
        if not self.attacking:
            return False
        frame = int(self.attack_elapsed * ATTACK_ANIMATION_FPS)
        return (
            PLAYER_ATTACK_ACTIVE_FRAME_START
            <= frame
            <= PLAYER_ATTACK_ACTIVE_FRAME_END
        )

    def attack_hits(self, target):
        if not self.attack_hit_active:
            return False

        return self._hits_in_front(target, PLAYER_ATTACK_EXTRA_RANGE)

    def _hits_in_front(self, target, extra_range):
        if hasattr(target, "hurt_box"):
            return self.attack_reaches_box(target.hurt_box())
        direction_x, direction_y = dirs.VECTORS[self.direction]
        if hasattr(target, "foot_position"):
            # 발 위치로 판정하는 대상(보스2): 플레이어 발과 대상 발 사이 거리
            origin_x, origin_y = self.hitbox_center
            target_x, target_y = target.foot_position
        else:
            origin_x, origin_y = self.x, self.y
            target_x, target_y = target.x, target.y
        dx = target_x - origin_x
        dy = target_y - origin_y
        distance = math.hypot(dx, dy)
        max_distance = (
            self.collision_radius
            + target.collision_radius
            + extra_range
            * pico2d.get_canvas_height()
            / BASE_SCREEN_HEIGHT
            * self.world_scale
        )
        return (
            0 < distance <= max_distance
            and dx * direction_x + dy * direction_y >= distance * 0.5
        )

    def attack_reaches_box(self, box):
        """기본 공격·스킬 범위가 사각형(기둥 받침, 드래곤 몸)에 닿는지: 발에서 가장 가까운 점으로 판정."""
        left, bottom, right, top = box
        if left == right:
            return False
        direction_x, direction_y = dirs.VECTORS[self.direction]
        foot_x, foot_y = self.hitbox_center
        dx = min(max(foot_x, left), right) - foot_x
        dy = min(max(foot_y, bottom), top) - foot_y
        distance = math.hypot(dx, dy)
        if distance == 0:
            # 사각형 안(드래곤 머리·꼬리 밑): 가운데를 등지고 있지만 않으면 맞는다.
            dx = (left + right) / 2 - foot_x
            dy = (bottom + top) / 2 - foot_y
            return (
                dx * direction_x + dy * direction_y
                >= -0.5 * math.hypot(dx, dy)
            )
        screen_scale = (
            pico2d.get_canvas_height() / BASE_SCREEN_HEIGHT * self.world_scale
        )
        reach = self.collision_radius + PLAYER_ATTACK_EXTRA_RANGE * screen_scale
        return (
            0 < distance <= reach
            and dx * direction_x + dy * direction_y >= distance * 0.5
        )

    def consume_skill_hit_events(self):
        if not self.skill_attacking:
            return 0

        frame = int(self.skill_elapsed * SKILL_ANIMATION_FPS)
        hit_events = 0
        while (
            self.skill_hit_count < len(SKILL_HIT_FRAMES)
            and frame >= SKILL_HIT_FRAMES[self.skill_hit_count]
        ):
            self.skill_hit_count += 1
            hit_events += 1
        return hit_events

    def skill_hits(self, target):
        return self.skill_attacking and self._hits_in_front(
            target,
            PLAYER_SKILL_EXTRA_RANGE,
        )

    def register_attack_hit(self):
        self.attack_hit_applied = True

    def _start_roll(self):
        if self.rolling or self.attacking or self.skill_attacking or self.casting:
            return
        if self.dash_cooldown > 0:
            self.dash_denied = True
            return

        dx = 0
        dy = 0
        for key in self.pressed_keys:
            key_dx, key_dy, direction = _DIRECTION_KEYS[key]
            dx += key_dx
            dy += key_dy
            if key_dx or key_dy:
                self.direction = direction

        if dx == 0 and dy == 0:
            dx, dy = dirs.VECTORS[self.direction]

        distance = math.hypot(dx, dy)
        self.roll_dx = dx / distance
        self.roll_dy = dy / distance
        self.rolling = True
        self.roll_elapsed = 0
        self.dash_age = 0.0
        self.dash_start = (self.x, self.y)
        self.dash_cooldown = self.dash_cooldown_max

    def _start_attack(self):
        if self.rolling or self.attacking or self.skill_attacking or self.casting:
            return

        for key in self.pressed_keys:
            key_dx, key_dy, direction = _DIRECTION_KEYS[key]
            if key_dx or key_dy:
                self.direction = direction

        self.attacking = True
        self.attack_id += 1
        self.attack_elapsed = 0
        self.attack_hit_applied = False
        self.attack_sound_played = False

    def _use_slot(self, slot):
        """X·C: 그 칸에 넣은 스킬을 씀 (빈 칸이면 아무 일 없음)."""
        name = self.slots.get(slot)
        if name == "combo_slash":
            self._start_skill()
        elif name is not None:
            self._start_cast(name)

    def cooldown_of(self, name):
        """스킬 남은 쿨타임 (연속 베기는 따로)."""
        return self.skill_cooldown if name == "combo_slash" else self.cast_cooldowns.get(name, 0.0)

    def _start_skill(self):
        """연속 베기."""
        if self.skill_cooldown > 0:
            self.skill_denied = True
            return
        if (
            self.rolling
            or self.attacking
            or self.skill_attacking
            or self.casting
        ):
            return

        for key in self.pressed_keys:
            key_dx, key_dy, direction = _DIRECTION_KEYS[key]
            if key_dx or key_dy:
                self.direction = direction

        self.skill_attacking = True
        self.skill_elapsed = 0
        self.skill_hit_count = 0
        self.skill_sound_count = 0
        self.skill_cooldown = SKILL_COOLDOWN

    def _start_cast(self, name):
        """막기 · 스프레드 에로우 · 브레스 (X·C 칸). 쿨타임 중이면 아이콘만 흔듦, 다른 행동 중엔 무시."""
        if self.cast_cooldowns[name] > 0:
            self.cast_denied.add(name)
            return
        if self.rolling or self.attacking or self.skill_attacking or self.casting:
            return
        for key in self.pressed_keys:
            key_dx, key_dy, direction = _DIRECTION_KEYS[key]
            if key_dx or key_dy:
                self.direction = direction
        self.casting = name
        self.cast_elapsed = 0.0
        self.moving = False
        self.cast_cooldowns[name] = {
            "guard": ps.GUARD_COOLDOWN,
            "spread": ps.SPREAD_COOLDOWN,
            "breath": ps.BREATH_COOLDOWN,
        }[name]
        if name == "guard":
            self.guard_age = 0.0
        elif name == "spread":
            self.spread_fired = False
        elif name == "breath":
            self.breath_ticks_done = 0
            dx, dy = dirs.VECTORS[self.direction]
            self.breath_angle = math.atan2(dy, dx)

    def consume_cast_denied(self):
        denied = self.cast_denied
        self.cast_denied = set()
        return denied

    def consume_spread_shots(self):
        shots, self.spread_shots = self.spread_shots, 0
        return shots

    def consume_breath_ticks(self):
        """(처리할 브레스 피해 횟수, 그중 기둥을 때리는 횟수)."""
        due, self.breath_ticks_due = self.breath_ticks_due, 0
        pillar = 0
        for k in range(self.breath_ticks_done - due + 1, self.breath_ticks_done + 1):
            if k % ps.BREATH_PILLAR_EVERY == 0:
                pillar += 1
        return due, pillar

    @property
    def spread_damage(self):
        return max(1, int(self.attack_damage * ps.SPREAD_DAMAGE_RATIO))

    @property
    def breath_damage(self):
        return max(1, int(self.attack_damage * ps.BREATH_DAMAGE_RATIO))

    @property
    def screen_scale(self):
        return pico2d.get_canvas_height() / BASE_SCREEN_HEIGHT * self.world_scale

    @property
    def breathing_fire(self):
        if self.casting != "breath":
            return False
        return 0 <= ps.breath_fire_time(self.cast_elapsed) < ps.BREATH_FIRE_TIME

    def breath_cone(self):
        """판정용 불길 원뿔 (바닥 좌표): (꼭짓점, 각도, 길이). 발 앞에서 바라보는 쪽으로."""
        foot_x, foot_y = self.hitbox_center
        dx, dy = dirs.VECTORS[self.direction]
        origin = foot_x + dx * self.collision_radius * 0.5, foot_y + dy * self.collision_radius * 0.5
        length = ps.FLAME_LENGTH * ps.FLAME_SCALE * self.screen_scale
        return origin, self.breath_angle, length   # 그려지는 불길과 같은 방향 (돌 때 조금 늦게 따라감)

    def mouth_position(self):
        """그림에서 보이는 입 위치 (월드 좌표, 불길을 그리는 자리)."""
        pixel = SPRITE_SCALE * self.screen_scale
        mouth_x, mouth_y = ps.MOUTH[self.direction]
        center_y = self.y - SPRITE_FOOT_SHIFT * self.screen_scale
        return (
            self.x + (mouth_x - SPRITE_CELL / 2) * pixel,
            center_y + (SPRITE_CELL / 2 - mouth_y) * pixel,
        )

    def stop_breath_sound(self):
        sound.stop(self.breath_channel, name=ps.BREATH_SOUND)
        self.breath_channel = None

    def _update_cast(self, delta_time):
        name = self.casting
        before = self.cast_elapsed
        if name == "spread":
            # 공격 속도가 오르면 스프레드 에로우도 빨라짐 (쿨타임은 그대로)
            self.cast_elapsed += delta_time * self.attack_speed
            if not self.spread_fired and self.cast_elapsed * ps.SPREAD_FPS >= ps.SPREAD_FIRE_FRAME:
                self.spread_fired = True
                self.spread_shots += 1
                sound.play("bow_release")
            if self.cast_elapsed >= ps.SPREAD_FRAME_COUNT / ps.SPREAD_FPS:
                self.casting = None
        elif name == "guard":
            self.cast_elapsed += delta_time
            if self.cast_elapsed >= ps.GUARD_ROOT_TIME:
                self.casting = None
        elif name == "breath":
            self.cast_elapsed += delta_time
            fire_before = ps.breath_fire_time(before)
            fire_now = ps.breath_fire_time(self.cast_elapsed)
            if fire_before < 0 <= fire_now:
                self.breath_channel = sound.play(ps.BREATH_SOUND)   # 불을 뿜기 시작
            if fire_before < ps.BREATH_FIRE_TIME <= fire_now:
                self.stop_breath_sound()
            ticks = min(ps.BREATH_TICK_COUNT, max(0, int(fire_now / ps.BREATH_TICK + 1e-9)))
            if ticks > self.breath_ticks_done:
                self.breath_ticks_due += ticks - self.breath_ticks_done
                self.breath_ticks_done = ticks
            if self.cast_elapsed >= ps.BREATH_TOTAL_TIME:
                self.casting = None

    def consume_dash_denied(self):
        denied = self.dash_denied
        self.dash_denied = False
        return denied

    def consume_skill_denied(self):
        denied = self.skill_denied
        self.skill_denied = False
        return denied

    def update(self, delta_time):
        if self.is_dead:
            if self.casting is not None:
                self.casting = None          # 쓰던 스킬은 끊김 (브레스 소리도)
                self.stop_breath_sound()
            # 쓰러지는 모션만 진행 (움직이지 않음)
            self.death_elapsed = min(
                self.death_elapsed + delta_time, DEATH_ANIMATION_DURATION
            )
            self.breath_stream.update(delta_time, False, (0, 0), 0, self.screen_scale, (0, 0))
            return
        start_x, start_y = self.x, self.y
        self.hurt_elapsed = min(self.hurt_elapsed + delta_time, HURT_DURATION)
        self.skill_cooldown = max(0.0, self.skill_cooldown - delta_time)
        self.dash_cooldown = max(0.0, self.dash_cooldown - delta_time)
        for name in self.cast_cooldowns:
            self.cast_cooldowns[name] = max(0.0, self.cast_cooldowns[name] - delta_time)
        self.guard_age = min(self.guard_age + delta_time, ps.GUARD_INVULNERABLE_TIME)
        screen_scale = (
            pico2d.get_canvas_height() / BASE_SCREEN_HEIGHT * self.world_scale
        )

        self.dash_age = min(self.dash_age + delta_time, DASH_INVULNERABLE_TIME)
        if self.rolling:
            before = _dash_progress(self.roll_elapsed)
            self.roll_elapsed = min(self.roll_elapsed + delta_time, DASH_DURATION)
            step = (_dash_progress(self.roll_elapsed) - before) * DASH_DISTANCE * screen_scale
            self.x += self.roll_dx * step
            self.y += self.roll_dy * step
            if self.roll_elapsed >= DASH_DURATION - 1e-9:
                self.rolling = False
        elif self.skill_attacking or self.casting == "spread":
            self.moving = False  # 연속 베기·스프레드 에로우 동안은 경직: 움직이지도, 방향을 바꾸지도 못함
        else:
            dx = 0
            dy = 0
            for key in self.pressed_keys:
                key_dx, key_dy, direction = _DIRECTION_KEYS[key]
                dx += key_dx
                dy += key_dy
                if key_dx or key_dy:
                    self.direction = direction

            self.moving = dx != 0 or dy != 0
            self.running = False
            if self.moving:
                if self.attacking:
                    speed_multiplier = ATTACK_MOVE_SPEED_MULTIPLIER
                elif self.casting:
                    speed_multiplier = 1  # 막기·브레스: 걸으며 씀 (달리기는 안 됨), 브레스 불은 보는 쪽으로
                else:
                    self.running = self.run_pressed and self.can_run
                    speed_multiplier = (
                        RUN_SPEED_MULTIPLIER if self.running else 1
                    )
                speed = (
                    MOVE_SPEED
                    * speed_multiplier
                    * self.move_speed_multiplier
                    * screen_scale
                )
                distance = speed * delta_time / math.hypot(dx, dy)
                self.x += dx * distance
                self.y += dy * distance

        if self.rolling or self.skill_attacking or self.casting == "spread":
            self.running = False
        self._update_stamina(delta_time)

        if self.attacking:
            # 공격 속도가 오르면 공격 모션(과 판정 프레임)이 그만큼 빨리 진행된다.
            self.attack_elapsed += delta_time * self.attack_speed
            if self.attack_elapsed >= ATTACK_DURATION - 1e-9:
                self.attack_elapsed = ATTACK_DURATION
                self.attacking = False
        if self.attack_key_held and not self.attacking:
            self._start_attack()  # Z를 꾹 누르고 있으면 한 번 휘두른 뒤 바로 다시 (대쉬·스킬 중엔 끝난 뒤)
        if self.skill_attacking:
            # 공격 속도가 오르면 X 연속베기도 그만큼 빨리 진행 (베는 프레임·경직 시간도 같이 짧아짐, 쿨타임은 그대로)
            self.skill_elapsed += delta_time * self.attack_speed
            if self.skill_elapsed >= SKILL_FRAME_COUNT / SKILL_ANIMATION_FPS:
                self.skill_elapsed = SKILL_FRAME_COUNT / SKILL_ANIMATION_FPS
                self.skill_attacking = False
        if self.casting:
            self._update_cast(delta_time)
        self._play_slash_sounds()

        self.clamp_to_world()
        self.animation_time += delta_time
        self._update_breath_stream(delta_time, start_x, start_y)

    @property
    def can_run(self):
        return not self.exhausted and self.stamina > 0

    def _update_stamina(self, delta_time):
        """달리면 줄고, 멈추고 잠깐 뒤부터 다시 참. 다 쓰면 지쳐서 30% 찰 때까지 걷기만."""
        if self.running:
            self.stamina = max(0.0, self.stamina - STAMINA_RUN_COST * delta_time)
            self.stamina_rest = 0.0
            if self.stamina <= 0:
                self.exhausted = True
        else:
            self.stamina_rest += delta_time
            if self.stamina_rest >= STAMINA_REGEN_DELAY:
                self.stamina = min(self.max_stamina, self.stamina + STAMINA_REGEN * delta_time)
        if self.exhausted and self.stamina >= self.max_stamina * STAMINA_EXHAUST_RATIO:
            self.exhausted = False

    def _update_breath_stream(self, delta_time, start_x, start_y):
        """불길 방향을 바라보는 쪽으로 돌리고, 입에서 불꽃 덩어리를 뿜음 (다 뿜은 뒤에도 남은 덩어리는 날아가며 사라짐)."""
        dx, dy = dirs.VECTORS[self.direction]
        if self.casting == "breath":
            self.breath_angle = ps.turn_toward(
                self.breath_angle, math.atan2(dy, dx), ps.FLAME_TURN_SPEED * delta_time
            )
        if delta_time > 0:
            velocity = ((self.x - start_x) / delta_time, (self.y - start_y) / delta_time)
        else:
            velocity = (0, 0)
        self.breath_stream.update(
            delta_time, self.breathing_fire, self.mouth_position(), self.breath_angle,
            self.screen_scale, velocity,
        )

    def _play_slash_sounds(self):
        """베는 프레임에 맞춰 휘두르는 소리를 낸다 (보스를 맞혔는지와 상관없이)."""
        # 공격이 끝나는 프레임에 판정 프레임을 건너뛰어도 소리는 한 번 낸다
        if not self.attack_sound_played:
            frame = int(self.attack_elapsed * ATTACK_ANIMATION_FPS)
            if frame >= PLAYER_ATTACK_ACTIVE_FRAME_START:
                self.attack_sound_played = True
                self._play_slash()
        if self.skill_sound_count < len(SKILL_HIT_FRAMES):
            frame = int(self.skill_elapsed * SKILL_ANIMATION_FPS)
            while (
                self.skill_sound_count < len(SKILL_HIT_FRAMES)
                and frame >= SKILL_HIT_FRAMES[self.skill_sound_count]
            ):
                self.skill_sound_count += 1
                self._play_slash()

    def _play_slash(self):
        sound.play(SLASH_SOUND)

    def clamp_to_world(self):
        """맵 경계·벽 안으로 위치를 되돌린다."""
        screen_scale = (
            pico2d.get_canvas_height() / BASE_SCREEN_HEIGHT * self.world_scale
        )
        player_width = FRAME_WIDTH * screen_scale
        player_height = FRAME_HEIGHT * screen_scale
        max_y = self.world_height - player_height / 2
        if self.north_boundary is not None:
            wall_clearance = WALL_COLLISION_CLEARANCE * screen_scale
            max_y = min(max_y, self.north_boundary - wall_clearance)
        self.x = min(
            max(self.x, player_width / 2),
            self.world_width - player_width / 2,
        )
        self.y = min(
            max(self.y, player_height / 2),
            max_y,
        )
        if self.floor_bounds is not None:
            self._clamp_to_floor(screen_scale)

    def _clamp_to_floor(self, screen_scale):
        """발(히트박스 원)이 바닥 범위 밖(벽)으로 나가지 않게 한다."""
        left, bottom, right, top = self.floor_bounds
        radius = self.collision_radius
        foot_offset = PLAYER_HITBOX_FOOT_OFFSET * screen_scale
        self.x = min(max(self.x, left + radius), right - radius)
        foot_y = min(max(self.y - foot_offset, bottom + radius), top - radius)
        self.y = foot_y + foot_offset

    def draw(self, camera_x=0, camera_y=0):
        if not self.visible:
            return
        screen_scale = (
            pico2d.get_canvas_height() / BASE_SCREEN_HEIGHT * self.world_scale
        )
        if self.is_dead:
            sprite = self.death_sprite
            frame = min(
                int(self.death_elapsed * DEATH_ANIMATION_FPS),
                DEATH_FRAME_COUNT - 1,
            )
        elif self.rolling:
            sprite = self.roll_sprite
            if self.roll_elapsed < DASH_BURST_TIME:
                frames, part = DASH_BURST_FRAMES, self.roll_elapsed / DASH_BURST_TIME
            else:
                frames = DASH_STOP_FRAMES
                part = (self.roll_elapsed - DASH_BURST_TIME) / (DASH_DURATION - DASH_BURST_TIME)
            frame = frames[min(int(part * len(frames)), len(frames) - 1)]
        elif self.skill_attacking:
            sprite = self.skill_sprite
            frame = min(
                int(self.skill_elapsed * SKILL_ANIMATION_FPS),
                SKILL_FRAME_COUNT - 1,
            )
        elif self.casting is not None and not (self.casting == "guard" and self.moving):
            sprite = self.cast_sprites[self.casting]
            if self.casting == "guard":
                frame = ps.guard_frame(self.cast_elapsed)
            elif self.casting == "spread":
                frame = min(int(self.cast_elapsed * ps.SPREAD_FPS), ps.SPREAD_FRAME_COUNT - 1)
            else:
                frame, flame_frame = ps.breath_frames(self.cast_elapsed)
        elif self.attacking:
            sprite = self.walk_attack_sprite if self.moving else self.attack_sprite
            frame = min(
                int(self.attack_elapsed * ATTACK_ANIMATION_FPS),
                ATTACK_FRAME_COUNT - 1,
            )
        elif self.hurt_elapsed < HURT_DURATION:
            sprite = self.hurt_sprite
            frame = min(
                int(self.hurt_elapsed * HURT_ANIMATION_FPS),
                HURT_FRAME_COUNT - 1,
            )
        elif self.moving and self.running:
            sprite = self.run_sprite
            frame = int(self.animation_time * RUN_ANIMATION_FPS) % RUN_FRAME_COUNT
        elif self.moving:
            sprite = self.walk_sprite
            frame = int(self.animation_time * WALK_ANIMATION_FPS) % WALK_FRAME_COUNT
        else:
            sprite = self.idle_sprite
            frame = int(self.animation_time * IDLE_ANIMATION_FPS) % IDLE_FRAME_COUNT
        # 방향 값이 곧 스프라이트 시트 행 번호 (direction.py 참고)
        size = SPRITE_CELL * SPRITE_SCALE * screen_scale
        if self.rolling and not self.is_dead:
            self._draw_dash_ghosts(camera_x, camera_y, size, screen_scale)
        pixel = SPRITE_SCALE * screen_scale
        flame_behind = math.sin(self.breath_angle) > 0.5   # 위쪽으로 뿜으면 불길이 몸 뒤로
        if flame_behind:
            self.breath_stream.draw(pixel, camera_x, camera_y)
        sprite.clip_draw(
            frame * SPRITE_CELL,
            self.direction * SPRITE_CELL,
            SPRITE_CELL,
            SPRITE_CELL,
            self.x - camera_x,
            self.y - camera_y - SPRITE_FOOT_SHIFT * screen_scale,
            size,
            size,
        )
        if not flame_behind:
            self.breath_stream.draw(pixel, camera_x, camera_y)
        barrier = None if self.is_dead else ps.barrier_frame(self.guard_age)
        if barrier is not None:
            ps.draw_barrier(
                barrier, self.x, self.y - SPRITE_FOOT_SHIFT * screen_scale,
                SPRITE_SCALE * screen_scale, camera_x, camera_y,
            )

    def _draw_dash_ghosts(self, camera_x, camera_y, size, screen_scale):
        """대쉬 잔상: 출발점부터 지금 자리까지 보랏빛 그림자, 멈춰 서는 동안 옅어지며 사라짐."""
        if self.roll_elapsed < DASH_BURST_TIME:
            fade = 1.0
        else:
            fade = 1 - (self.roll_elapsed - DASH_BURST_TIME) / (DASH_DURATION - DASH_BURST_TIME)
        if fade <= 0:
            return
        sprite = self.run_sprite  # 몸을 숙인 달리기 자세 (대쉬 그림은 자체 잔상·속도선이 있어 겹치면 지저분함)
        start_x, start_y = self.dash_start
        pico2d.pico2d.SDL_SetTextureColorMod(sprite.texture, *DASH_GHOST_COLOR)
        for k in range(DASH_GHOST_COUNT):
            t = k / DASH_GHOST_COUNT  # 0 = 출발점 (가장 옅음)
            sprite.opacify(fade * (0.2 + 0.4 * t))
            sprite.clip_draw(
                DASH_GHOST_FRAME * SPRITE_CELL,
                self.direction * SPRITE_CELL,
                SPRITE_CELL,
                SPRITE_CELL,
                start_x + (self.x - start_x) * t - camera_x,
                start_y + (self.y - start_y) * t - camera_y - SPRITE_FOOT_SHIFT * screen_scale,
                size,
                size,
            )
        pico2d.pico2d.SDL_SetTextureColorMod(sprite.texture, 255, 255, 255)
        sprite.opacify(1.0)


def _dash_progress(elapsed):
    """대쉬 시작부터 elapsed초 동안 간 비율 (0~1): 처음이 가장 빠르고 DASH_BURST_TIME에 끝."""
    u = min(1.0, elapsed / DASH_BURST_TIME)
    return 1 - (1 - u) ** 3
