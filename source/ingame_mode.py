import math
import random
import json
from pathlib import Path

import pico2d

from boss import (
    BOSS1_CHARGE_DAMAGE,
    BOSS1_JUMP_DAMAGE,
    BOSS1_SHIELD_SWEEP_DAMAGE,
    BOSS1_SLAM_DAMAGE,
    Boss,
)
from boss2 import PILLAR_HOP_INTERVAL, RAIN_TICK_DAMAGE, Arrow, Boss2
from boss_pointer import BossPointer
from damage_text import DamageText
from boss_intro import BossIntro
import boss3 as boss3_module
from boss3 import (
    BREATH_TICK_DAMAGE,
    DIVE_LANDING_DAMAGE,
    DIVE_TAKEOFF_DAMAGE,
    FIRE_FLOOR_TICK_DAMAGE,
    FIREBALL_DAMAGE,
    SKY_DAMAGE,
    SLAM_DAMAGE,
    Boss3,
)
from camera import Camera
from collision import push_circle_out_of_box, push_circle_out_of_circle
import direction as dirs
import game_framework
import save_data
import settings
import sound
from game_over import GameOverUI
from gold_display import GoldDisplay
from hit_effect import HitEffect
from hp_bar import BossHpBar, PlayerHpBar, StaminaBar
from map_select_mode import MapSelectMode
from pillar import HP as PILLAR_HITS, PILLAR_POSITIONS, Pillar
from player import (
    BASE_SCREEN_HEIGHT,
    DASH_COOLDOWN,
    PLAYER_COLLISION_RADIUS,
    SKILL_COOLDOWN,
    SKILL_HIT_FRAMES,
    Player,
)
from bomb import THROW_DISTANCE as BOMB_THROW_DISTANCE, ThrownBomb
from heal_effect import HealEffect
from item import KINDS as ITEM_KINDS, FieldItem
from key_help import KeyHelp
from portal import Portal
from skill_hud import DASH_ICON_X, SKILL_ICON_POS, SLOT2_ICON_X, BombHud, SkillHud, SlotHud
import player_skills as ps
from status_window import StatusWindow
from upgrade_window import UpgradeWindow
from pause_mode import PauseMode
from sfx_watch import SfxWatch
from window_modes import StatusMode, UpgradeMode


START_MAP = "boss1"  # 새로 시작하면 이 맵부터 (이어하기는 저장된 맵부터). 다른 맵은 M 키로
CAMERA_ZOOM = 1.15
# 보스2 맵은 경기장이 넓어서 맵(카메라)과 캐릭터 배율을 따로 둔다.
# - BOSS2_CAMERA_ZOOM: 맵·기둥·바닥 범위·보스2 기획 거리 수치 배율 (작을수록 경기장이 더 넓게 보임)
# - BOSS2_CHARACTER_ZOOM: 플레이어(·보스2) 크기·이동 속도·충돌 반경 배율
# 캐릭터를 맵보다 크게 두어서, 넓게 보이면서도 캐릭터가 너무 작아지지 않게 한다.
BOSS2_CAMERA_ZOOM = 0.6      # 화면에 경기장 가로의 약 1/3이 보임
BOSS2_CHARACTER_ZOOM = 1.0   # 보스1(1.15)의 약 87% 크기
BOSS1_WALL_BOTTOM_RATIO = 0.20
BOSS1_BOSS_POSITION_RATIO = 0.72

MAP_IMAGE_PATHS = {
    "test": Path(__file__).resolve().parent.parent
    / "sprites"
    / "map"
    / "test_map.png",
    "boss1": Path(__file__).resolve().parent.parent
    / "sprites"
    / "map"
    / "boss1_map.png",
    "boss2": Path(__file__).resolve().parent.parent
    / "sprites"
    / "map"
    / "boss2_map.png",
    "boss3": Path(__file__).resolve().parent.parent
    / "sprites"
    / "map"
    / "stage3_map.png",
}
# 보스3 맵의 돌무더기·쓰러진 기둥 충돌 상자 (기획 px, 그림 모양에 맞춘 작은 사각형들)
BOSS3_COLLISION_PATH = (
    Path(__file__).resolve().parent.parent
    / "sprites"
    / "map"
    / "stage3_collision.json"
)
# 넓은 경기장 맵: 그림 크기(5760x4680)·바닥 범위·시작 위치·카메라/캐릭터 배율이 보스2 맵과 같다
ARENA_MAPS = ("boss2", "boss3")

# 보스2 맵: 팀원 기획 px(맵 그림 5760x4680 기준) x 배율 = 게임 화면 px.
# 배율은 캐릭터가 보스1 맵과 같은 크기로 보이도록 캐릭터 배율과 똑같이 맞춘다 (약 2.07).
BOSS2_FLOOR = (168, 156, 5592, 4152)   # 걸을 수 있는 바닥 (left, bottom, right, top)
BOSS2_SPAWN = (2880, 620)              # 아래 문(x 2880)으로 들어온 자리, 플레이어 발 위치
BOSS2_BOSS_POSITION = (2880, 2154)     # 가운데 원 중심, 보스2 발 위치
BOSS3_BOSS_POSITION = (2880, 2154)     # 가운데 원 중심, 보스3 발 위치

# 숫자 키로 바로 이동하는 보스 맵
MAP_KEYS = {
    pico2d.SDLK_1: "boss1",
    pico2d.SDLK_2: "boss2",
    pico2d.SDLK_3: "boss3",
}


# 메인 화면 배경용 데모: 보이지 않는 플레이어가 드래곤 주변을 돌아다니고 드래곤은 계속 기술을 씀
DEMO_MAP = "boss3"
DEMO_MOVE_INTERVAL = 1.4                 # 이만큼마다 새 목적지
DEMO_DISTANCE = (450, 950)               # 드래곤 발에서 목적지까지 (월드 px)
DEMO_CAMERA_OFFSET = (280, 330)          # 드래곤이 화면 왼쪽 아래쯤 오게 (왼쪽 위 제목, 오른쪽 메뉴를 덜 가림)


BOSS_HIT_SOUND = "boss_hit"        # 보스가 맞을 때 효과음 (sounds/boss_hit.mp3)
PLAYER_HIT_SOUND = "player_hit"      # 플레이어가 맞을 때 (sounds/player_hit.wav)
MENU_MUSIC = "calm_music"            # 전투 밖 배경음 (메뉴·사망 후·강화 창)
BOSS_MUSIC = {"boss1": "boss1_music", "boss2": "boss2_music", "boss3": "boss3_music"}   # 맵마다 전투 배경음
BOSS_MUSIC_FADE_IN = 1.0
BOSS_MUSIC_FADE_OUT = 1.5            # 플레이어가 쓰러지면 전투 배경음을 이만큼 동안 줄여 끔
DEATH_MUSIC_DELAY = 2.0              # 사망음이 어느 정도 나온 뒤 배경음을 켬 (초)
DEATH_MUSIC_FADE_IN = 2.5
DEATH_SCREEN_DELAY = 2.0  # 플레이어가 쓰러지는 모션(1.4초)을 보고 사망 화면이 뜨기까지
PLAYER_DEATH_SOUND = "player_death"  # 플레이어가 죽을 때 (sounds/player_death.wav)

# 필드 아이템 (회복 물약, 폭탄): 전투 중 무작위로 떨어짐, 먹으면 물약은 체력 회복, 폭탄은 가진 폭탄 +1
ITEM_DROP_INTERVAL = (20.0, 40.0)    # 다음 아이템이 떨어지기까지 (초, 이 사이에서 무작위)
ITEM_DROP_DISTANCE = (150, 450)      # 플레이어 발에서 떨어지는 자리까지 (기획 px, 이 사이에서 무작위)
ITEM_SPOT_TRIES = 40                 # 벽·장애물이 아닌 자리를 찾을 때 시도 횟수
# 회복 물약 회복량은 능력치 '물약 회복량' (Player.heal_amount, 기본 50), 폭탄 피해는 '폭탄 피해' (Player.bomb_damage, 기본 300)
BOMB_KEY = pico2d.SDLK_d             # 폭탄 던지기
STATUS_KEY = pico2d.SDLK_n           # 캐릭터 정보 창 (C는 두 번째 스킬 칸)
PILLAR_HINT_TEXT = "보스가 올라탄 기둥을 부숴 떨어뜨리세요!"   # 보스2가 기둥 위에 있는 동안 화면 가운데 조금 위
PILLAR_HINT_Y = 160
DAMAGE_TEXT_HEAD = 40               # 받은 피해 숫자: 플레이어 그림 가운데에서 이만큼 위 (기준 화면 px)
DAMAGE_TEXT_ABOVE = 20              # 입힌 피해 숫자: 맞은 자리에서 이만큼 위
INTRO_BOSS2_BODY = 45               # 등장 연출: 궁수 발에서 이만큼(도트 원본 px x 보스 배율) 위를 비춤
MATERIAL_MESSAGE_TIME = 3.0          # 보스를 잡으면 '○○ 획득!'을 보여 주는 시간
BOMB_EXPLOSION_SOUND = "bomb_explode"   # 폭탄이 터질 때 (파이어 볼 쾅 + 방패 내려찍기 + 땅울림)
NO_BOMB_TEXT = "폭탄이 없습니다!"
NO_BOMB_TIME = 1.2                   # 화면 가운데 안내가 보이는 시간 (마지막 0.4초 동안 흐려짐)
NO_BOMB_FONT_SIZE = 44
CHEAT_GOLD_KEY = pico2d.SDLK_F3      # 개발용: 골드 10만 추가 (강화 창에서도)
CHEAT_GOLD_AMOUNT = 100_000
GOD_MODE_KEY = pico2d.SDLK_F4        # 개발용: 무적 모드 켜기/끄기 (맵을 바꿔도 유지, 저장 안 됨)
GOD_MODE_TEXT = "무적 모드 (F4)"
PHASE2_TEST_KEY = pico2d.SDLK_F5     # 개발용: 보스 체력을 2페이즈 시작 체력(절반)보다 100 높게
PHASE2_TEST_MARGIN = 100
LOW_HP_TEST_KEY = pico2d.SDLK_F6     # 개발용: 보스 체력을 100만 남김 (한 대 치면 쓰러짐)
LOW_HP_TEST_VALUE = 100


# 보스를 잡으면 쓰러진 자리에 포털 -> 다 나오고 1초 뒤 들어가면 다음 스테이지 (보스3 다음은 엔딩 화면)
NEXT_STAGE = {"boss1": "boss2", "boss2": "boss3", "boss3": None}
PORTAL_SPOT_STEP = 24                # 쓰러진 자리가 막혀 있으면(드래곤 몸·기둥 등) 이만큼씩 넓혀 가며 빈 바닥을 찾음 (기획 px)

# 보스를 깨면 저장되는 이름 (맵 -> 보스 이름)
BOSS_NAMES = {"boss1": "보스 1", "boss2": "보스 2", "boss3": "보스 3"}
INTRO_NAMES = {"boss1": "방패병", "boss2": "궁수", "boss3": "드래곤"}   # 등장 연출에 띄우는 이름 (boss_intro.py)


class IngameMode(game_framework.Mode):
    def __init__(self, demo=False, save_slot=None, load=None):
        """demo=True: 메인 화면 배경. 플레이어·UI를 그리지 않고, 죽지 않으며, 입력을 받지 않는다.
        save_slot: 이 게임을 저장하는 칸 번호 (0~2). None이면 저장하지 않음 (데모 등).
        load: 이어서 할 저장 내용 (save_data 형식 dict). None이면 새 게임.
        저장하는 때: 새 게임을 시작할 때(이전 저장을 덮어씀), ESC로 메인 화면에 갈 때,
        도전이 끝날 때(사망·보스 처치), 능력치 강화 때"""
        self.demo = demo
        self.save_slot = save_slot
        self.load = load

    def enter(self):
        # 골드·능력치 강화 레벨·특수 재화·깬 보스는 맵을 바꿔도 유지되고 저장 칸에 저장된다
        saved = self.load or {}
        self.gold_ui = GoldDisplay(gold=int(saved.get("gold", 0)))
        self.levels = {key: int(level) for key, level in saved.get("levels", {}).items()}
        # 보스 재화 (보스를 잡을 때마다 1개) · 해방한 스킬 · 스킬 칸 (X·C) - 모두 저장됨
        saved_materials = saved.get("materials", {})
        self.materials = {key: int(saved_materials.get(key, 0)) for key in ps.MATERIALS}
        self.unlocked_skills = ["combo_slash"] + [
            name for name in saved.get("skills", []) if name in ps.UNLOCK_COSTS
        ]
        saved_slots = saved.get("slots", ps.DEFAULT_SLOTS)
        self.slots = {
            slot: saved_slots.get(slot) if saved_slots.get(slot) in self.unlocked_skills else None
            for slot in ("x", "c")
        }
        self.material_message = None    # (글자, 남은 시간): 보스를 잡으면 '방패병의 방패 획득!'
        self.status_window = StatusWindow()
        self.upgrade_window = UpgradeWindow()
        self.game_over = GameOverUI()
        slot_cooldowns = {"combo_slash": SKILL_COOLDOWN, "guard": ps.GUARD_COOLDOWN,
                          "spread": ps.SPREAD_COOLDOWN, "breath": ps.BREATH_COOLDOWN}
        self.slot_huds = {
            slot: SlotHud(ps.SLOT_LABELS[slot], x, ps.SKILL_ICONS, slot_cooldowns)
            for slot, x in (("x", SKILL_ICON_POS[0]), ("c", SLOT2_ICON_X))
        }
        self.dash_hud = SkillHud("dash", cooldown=DASH_COOLDOWN, key_label="Space", x=DASH_ICON_X)
        self.bomb_hud = BombHud()
        self.boss_pointer = BossPointer()   # 보스2 기둥 패턴: 보스 위치 화살표 + 기둥에 있은 시간
        self.message_font = pico2d.load_font(r"C:\Windows\Fonts\malgunbd.ttf", NO_BOMB_FONT_SIZE)
        self.god_mode = False
        self.key_help = KeyHelp("game")   # F1: 개발용 키 설명
        self.god_font = pico2d.load_font(r"C:\Windows\Fonts\malgunbd.ttf", 26)
        self.held_map_keys = set()  # 누르고 있는 동안 맵이 반복해서 열리지 않게 기억
        self.cleared_bosses = list(saved.get("cleared_bosses", []))   # 깬 보스 이름 (저장됨)
        # 보스 선택 화면에서 고를 수 있는 맵 (저장됨): 보스 1은 처음부터, 포털을 타고 넘어가면 다음 보스가 열림
        self.unlocked = ["boss1"] + [m for m in saved.get("unlocked", []) if m != "boss1"]
        if self.demo:
            first_map = DEMO_MAP
        elif saved.get("map") in MAP_IMAGE_PATHS:
            first_map = saved["map"]          # 이어하기: 마지막에 있던 맵부터
        else:
            first_map = START_MAP
        self.reset_map(first_map)
        if self.load is None:
            self.save_game()        # 새 게임: 고른 칸을 처음 상태로 덮어씀
        if self.demo:
            self.demo_timer = 0.0
            self.demo_target = None
            # 바로 볼거리가 나오게 첫 기술을 앞당김
            self.boss3.silent = True   # 메인 화면 배경은 소리 없이
            self.boss3.fireball_cooldown = 0.8
            self.boss3.slam_cooldown = 4.0

    def reset_map(self, map_id):
        if not self.demo:
            sound.stop_all()            # 이전 맵에서 나던 소리(브레스 등)를 끊음
            music = BOSS_MUSIC.get(map_id)
            if music is not None:       # 전투가 시작되면 그 맵의 보스 배경음 (새 게임·이어하기·다시 시작·맵 바꾸기, 처음부터)
                sound.play_music(music, fade_in=BOSS_MUSIC_FADE_IN)
            else:
                sound.fade_out_music(1.0)
        self.death_music_wait = None    # 사망 뒤 배경음을 켜기까지 남은 시간
        self.death_screen_wait = None   # 쓰러지는 모션을 보여 준 뒤 사망 화면을 띄우기까지 남은 시간
        background = pico2d.load_image(str(MAP_IMAGE_PATHS[map_id]))
        canvas_width = pico2d.get_canvas_width()
        canvas_height = pico2d.get_canvas_height()
        # 기획 px -> 화면 px 배율 (캐릭터 배율과 같음)
        camera_zoom = BOSS2_CAMERA_ZOOM if map_id in ARENA_MAPS else CAMERA_ZOOM
        character_zoom = (
            BOSS2_CHARACTER_ZOOM if map_id in ARENA_MAPS else CAMERA_ZOOM
        )
        unit = canvas_height / BASE_SCREEN_HEIGHT * camera_zoom
        if map_id in ARENA_MAPS:
            self.background_scale = unit
        else:
            self.background_scale = max(
                canvas_width / background.w,
                canvas_height / background.h,
            ) * CAMERA_ZOOM
        world_width = background.w * self.background_scale
        world_height = background.h * self.background_scale
        spawn_x = world_width / 2
        spawn_y = world_height / 2
        spawn_direction = dirs.DOWN
        north_boundary = None
        floor_bounds = None
        boss = None
        self.pillars = []
        self.pending_pillars = []       # 보스2 2페이즈에 솟아오를 기둥 자리 (월드 좌표, 아직 안 나온 것)
        self.hit_effects = []
        self.damage_texts = []          # 피해 숫자 (입힌 피해·받은 피해, DamageText)
        self.items = []                 # 필드에 떨어진 아이템 (FieldItem)
        self.portal = None              # 보스를 잡으면 나타나는 다음 스테이지 포털
        self.ending_shown = False       # 보스3 포털을 타고 엔딩 화면을 띄웠는지
        self.ui_hidden = False          # 보스 선택 화면이 떠 있는 동안 뒤의 게임 UI를 숨김
        self.upgrade_after_portal = False   # 보스1·2 포털을 타고 강화 창을 띄웠는지
        self.bombs = []                 # 던진 폭탄 (날아가는 중·터지는 중, ThrownBomb)
        self.player_arrows = []         # 플레이어 스프레드 에로우 화살 (boss2.Arrow)
        self.sfx_watch = SfxWatch()     # 보스 기술·기둥·포털·아이템·대쉬·막기 효과음 (상태가 바뀌는 순간)
        self.heal_effects = []          # 물약 회복 이펙트 (HealEffect)
        self.no_bomb_time = 0.0         # '폭탄이 없습니다!' 남은 시간
        self.item_timer = random.uniform(*ITEM_DROP_INTERVAL)   # 다음 아이템까지 남은 시간
        HitEffect.zoom = canvas_height / BASE_SCREEN_HEIGHT * character_zoom
        self.boss2 = None
        self.boss3 = None
        # 플레이어만 막는 장애물. 보스와 보스 공격에는 넘기지 않는다.
        self.obstacles = []
        if map_id in ARENA_MAPS:
            floor_bounds = tuple(value * unit for value in BOSS2_FLOOR)
            spawn_direction = dirs.UP
        if map_id == "boss3":
            boss_foot_x, boss_foot_y = BOSS3_BOSS_POSITION
            self.boss3 = Boss3(
                boss_foot_x * unit,
                boss_foot_y * unit,
                direction=dirs.DOWN,
                world_scale=character_zoom,
                floor_bounds=floor_bounds,
                map_scale=unit,
            )
            collision = json.loads(
                BOSS3_COLLISION_PATH.read_text(encoding="utf-8")
            )
            self.obstacles = [
                tuple(value * unit for value in box)
                for box in collision["obstacles"]
                + collision["fallen_pillars"]
            ]
        if map_id == "boss2":
            Pillar.zoom = unit
            # 처음엔 기둥 없음 -> 2페이즈 기둥 스킬에서 솟아오름 (보스2는 이 목록을 장애물로 같이 봄)
            self.pending_pillars = []
            boss_foot_x, boss_foot_y = BOSS2_BOSS_POSITION
            self.boss2 = Boss2(
                boss_foot_x * unit,
                boss_foot_y * unit,
                direction=dirs.DOWN,
                world_scale=character_zoom,
                map_scale=unit,
                floor_bounds=floor_bounds,
                obstacles=self.pillars,
            )
        if map_id == "boss1":
            spawn_y = world_height * 0.15
            spawn_direction = dirs.UP
            north_boundary = world_height * (1 - BOSS1_WALL_BOTTOM_RATIO)
            boss = Boss(
                world_width / 2,
                world_height * BOSS1_BOSS_POSITION_RATIO,
                direction=dirs.DOWN,
                world_scale=CAMERA_ZOOM,
                world_width=world_width,
                world_height=world_height,
                north_boundary=north_boundary,
            )

        self.player = Player(
            world_width,
            world_height,
            spawn_x=spawn_x,
            spawn_y=spawn_y,
            direction=spawn_direction,
            world_scale=character_zoom,
            north_boundary=north_boundary,
            floor_bounds=floor_bounds,
        )
        if map_id in ARENA_MAPS:
            # 스폰 위치는 발 기준 -> 플레이어 중심으로 바꿔서 둔다
            foot_x, foot_y = BOSS2_SPAWN
            self.player.x = foot_x * unit
            self.player.y = foot_y * unit + (
                self.player.y - self.player.hitbox_center[1]
            )
        self.player.apply_stats(self.levels)
        self.player.god_mode = getattr(self, "god_mode", False)
        self.player.slots = self.slots      # 강화 창에서 칸을 바꾸면 바로 반영
        self.camera = Camera(
            world_width,
            world_height,
            canvas_width,
            canvas_height,
        )
        self.camera.reset(self.player.x, self.player.y)
        self.current_map_id = map_id
        self.intro = None               # 보스 등장 연출 (보스 맵을 시작할 때마다)
        self.background = background
        self.boss = boss
        self.player_hp_bar = PlayerHpBar(self.player)
        self.stamina_bar = StaminaBar(self.player)
        if boss is not None:
            self.boss_hp_bar = BossHpBar(boss, name="보스 1")
        elif self.boss2 is not None:
            self.boss_hp_bar = BossHpBar(self.boss2, name="보스 2")
        elif self.boss3 is not None:
            self.boss_hp_bar = BossHpBar(self.boss3, name="보스 3")
        else:
            self.boss_hp_bar = None
        # 이번 도전에서 보스에게 입힌 피해. 플레이어나 보스가 죽으면 골드로 정산
        self.run_damage = 0
        self.run_settled = False
        self.death_screen_wait = None
        self.game_over.stop()
        for slot, hud in self.slot_huds.items():
            hud.reset()
            hud.update(self.slots.get(slot), 0.0)   # 첫 화면부터 칸에 넣은 스킬 아이콘
        self.material_message = None
        self.dash_hud.reset()
        self.bomb_hud.reset()
        self._start_intro()             # 보스 등장 연출 (처음 도전·다시 도전 모두)

    def handle_event(self, event):
        if event.type == pico2d.SDL_KEYUP:
            self.held_map_keys.discard(event.key)
        debug = settings.debug_mode()   # 개발용 키(F1~F7, M, 1·2·3)는 설정의 디버그 모드를 켜야만
        if not self.demo and self.key_help.handle_event(event):
            pass                        # F1: 개발용 키 설명 열기/닫기
        elif debug and event.type == pico2d.SDL_KEYDOWN and event.key == CHEAT_GOLD_KEY:
            self.add_cheat_gold()
        elif debug and event.type == pico2d.SDL_KEYDOWN and event.key == pico2d.SDLK_F7:
            if not self.demo:               # 개발용: 보스 재화 1개씩
                for key in ps.MATERIALS:
                    self.materials[key] += 1
                self.save_game()
        elif debug and event.type == pico2d.SDL_KEYDOWN and event.key == PHASE2_TEST_KEY:
            self._set_boss_near_phase2()
        elif debug and event.type == pico2d.SDL_KEYDOWN and event.key == LOW_HP_TEST_KEY:
            boss = self.boss or self.boss2 or self.boss3
            if not self.demo and boss is not None and not boss.is_dead:
                boss.hp = min(boss.hp, LOW_HP_TEST_VALUE)   # 이미 100보다 적으면 그대로
        elif debug and event.type == pico2d.SDL_KEYDOWN and event.key == GOD_MODE_KEY:
            if not self.demo:
                self.god_mode = not self.god_mode
                self.player.god_mode = self.god_mode
        elif event.type == pico2d.SDL_KEYDOWN and event.key == pico2d.SDLK_ESCAPE:
            game_framework.push_mode(PauseMode(self))   # 일시 정지 메뉴 (재개·설정·포기·메인 화면으로)
        elif event.type == pico2d.SDL_KEYDOWN and event.key == STATUS_KEY:
            game_framework.push_mode(StatusMode(self))
        elif self.game_over.active:
            self._handle_game_over_event(event)
        elif debug and event.type == pico2d.SDL_KEYDOWN and event.key in MAP_KEYS:
            if event.key not in self.held_map_keys:
                self.held_map_keys.add(event.key)
                self.reset_map(MAP_KEYS[event.key])
        elif debug and event.type == pico2d.SDL_KEYDOWN and event.key == pico2d.SDLK_m:
            game_framework.push_mode(MapSelectMode(self))
        elif self.intro is not None and event.type != pico2d.SDL_KEYUP:
            pass                        # 보스 등장 연출 중엔 조작 없음 (키를 뗀 것만 받아서 눌린 채로 남지 않게)
        elif (
            not self.player.is_dead
            and event.type == pico2d.SDL_KEYDOWN
            and event.key == BOMB_KEY
        ):
            self._throw_bomb()
        elif self.portal is not None and self.portal.entered:
            pass                        # 포털에 들어가는 중엔 조작 없음
        elif not self.player.is_dead:
            self.player.handle_event(event)
            denied = self.player.consume_cast_denied()
            if self.player.consume_skill_denied():
                denied.add("combo_slash")
            for slot, hud in self.slot_huds.items():
                if self.slots.get(slot) in denied:
                    hud.deny()
                    sound.deny()
            if self.player.consume_dash_denied():
                self.dash_hud.deny()
                sound.deny()

    def _handle_game_over_event(self, event):
        """사망 화면 버튼. 사망 중에는 플레이어 조작과 맵 선택(M)을 막는다."""
        result = self.game_over.handle_event(event)
        if result == "restart":
            from boss_select_mode import BossSelectMode   # 서로 불러오는 고리를 피하려고 여기서
            game_framework.push_mode(BossSelectMode(self))   # 보스를 골라 처음부터 (열린 보스만)
        elif result == "upgrade":
            game_framework.push_mode(UpgradeMode(self))
        elif result == "main":
            self.go_to_title()

    def _set_boss_near_phase2(self):
        """개발용 F5: 지금 보스 체력 = 2페이즈 시작 체력(최대 체력의 절반) + 100. 한두 대 치면 2페이즈."""
        boss = self.boss or self.boss2 or self.boss3
        if self.demo or boss is None or boss.is_dead:
            return
        ratio = getattr(boss3_module, "PHASE2_HP_RATIO", 0.5) if boss is self.boss3 else 0.5
        boss.hp = min(boss.max_hp, int(boss.max_hp * ratio) + PHASE2_TEST_MARGIN)

    def give_up(self):
        """일시 정지 메뉴 '포기': 이번 도전을 그만둠. 플레이어가 쓰러진 것과 같은 흐름
        (쓰러지는 모션 -> 입힌 피해만큼 골드 적립·저장 -> 사망 화면에서 다시 시작·강화·메인으로)."""
        self.player.hp = 0

    def add_cheat_gold(self):
        """개발용 F3: 골드 10만 추가하고 저장 (오른쪽 아래 골드가 올라가는 애니메이션)."""
        if self.demo:
            return
        self.gold_ui.add(CHEAT_GOLD_AMOUNT)
        self.save_game()

    def go_to_title(self):
        """저장하고 메인 화면으로 (사망 화면 '메인으로', ESC 확인 창 '예')."""
        from title_mode import TitleMode  # 서로 불러오는 고리를 피하려고 여기서
        self.save_game()
        sound.stop_all()
        sound.resume_all()
        while len(game_framework._mode_stack) > 1:   # 위에 떠 있는 창들을 닫고
            game_framework.pop_mode()
        game_framework.change_mode(TitleMode())      # 게임을 메인 화면으로 바꿈

    def apply_upgrades(self):
        """강화 직후: 지금 플레이어 능력치에도 반영 (체력은 다시 시작할 때 가득 참)."""
        self.player.apply_stats(self.levels, refill=False)

    def pause(self):
        self.player.clear_input()
        self.held_map_keys.clear()
        sound.pause_all()               # 창이 떠서 게임이 멈추면 소리도 멈춤

    def resume(self):
        sound.resume_all()

    def update(self, delta_time):
        if self.god_mode and not settings.debug_mode():
            self.god_mode = False       # 설정에서 디버그 모드를 끄면 무적 모드도 꺼짐
            self.player.god_mode = False
        if self.game_over.active:
            # 사망 화면 동안 게임은 멈추고, 사망 화면과 골드 표시만 움직인다.
            if self.death_music_wait is not None:
                self.death_music_wait -= delta_time
                if self.death_music_wait <= 0:
                    self.death_music_wait = None
                    sound.ensure_music(MENU_MUSIC, fade_in=DEATH_MUSIC_FADE_IN)   # 강화 창에서도 이어짐
            self.game_over.update()
            self.gold_ui.update()
            self._update_hit_effects()
            return
        if self.intro is not None:
            self._update_intro(delta_time)
            return

        player = self.player
        boss = self.boss
        if self.demo:
            self._drive_demo_player(delta_time)
        previous_player_x = player.x
        previous_player_y = player.y
        previous_player_hp = player.hp
        player.update(delta_time)       # 죽었으면 쓰러지는 모션만 진행
        self._move_through_obstacles(
            player, previous_player_x, previous_player_y
        )
        for pillar in self.pillars:
            pillar.update()
            self._resolve_pillar_collision(player, pillar)
        if self.boss3 is not None and not self.boss3.is_dead:
            self._update_boss3(player, delta_time)
            self._apply_boss3_attacks(self.boss3, player)
            self._apply_player_attacks(
                player, self.boss3, player.consume_skill_hit_events()
            )
        boss2 = self.boss2
        if boss2 is not None:
            if not boss2.is_dead:
                boss2.update(player, delta_time)
                self._summon_boss2_pillars(boss2)
                fall_damage = boss2.consume_fall_damage()
                if fall_damage:                 # 기둥이 부서져 떨어진 보스2: 2000 피해
                    self._damage_boss(boss2, fall_damage, big_effect=True)
            if not boss2.is_airborne and not boss2.is_dead:   # 기둥 위·떨어지는 중·죽은 뒤엔 몸 충돌 없음
                self._resolve_boss2_collision(player, boss2)
            skill_hit_events = player.consume_skill_hit_events()
            self._apply_player_attacks(player, boss2, skill_hit_events)
            self._apply_player_attacks_to_pillars(player, skill_hit_events)
            if not boss2.is_dead:
                self._apply_boss2_attacks(boss2, player)

        if boss is not None:
            if not boss.is_dead:
                boss.update(player, delta_time)
            # 공중에 뜬 보스와는 부딪히지 않고,
            # 돌진 중인 보스는 구르기(무적)로 뚫고 지나갈 수 있다.
            if not boss.is_airborne and not boss.is_dead and not (
                boss.charging and player.is_invulnerable
            ):
                boss.resolve_player_collision(
                    player,
                    previous_player_x,
                    previous_player_y,
                )
            self._apply_player_attacks(
                player, boss, player.consume_skill_hit_events()
            )
            if not boss.is_dead:
                self._apply_boss_attacks(boss, player)
        self._update_player_skills(player, delta_time)
        self.sfx_watch.update(self)

        if self.demo:
            # 데모: 플레이어는 보이지 않고 죽지 않는다. 카메라는 드래곤을 따라감
            player.hp = player.max_hp
            self._update_hit_effects()
            dragon = self.boss3
            self.camera.follow(
                dragon.x + DEMO_CAMERA_OFFSET[0],
                dragon.y + DEMO_CAMERA_OFFSET[1],
                delta_time,
            )
            return
        if player.hp < previous_player_hp:
            # 어떤 공격이든 체력이 깎이면 플레이어 몸 가운데에 피격 이펙트
            self.hit_effects.append(HitEffect(player.x, player.y, kind="player"))
            head = player.y + DAMAGE_TEXT_HEAD * player.screen_scale
            self.damage_texts.append(DamageText(player.x, head, previous_player_hp - player.hp, "hurt"))   # 받은 피해
            if not player.is_dead:
                sound.play(PLAYER_HIT_SOUND)    # 죽는 한 방은 사망음만
        self._update_hit_effects()

        active_boss = boss or boss2 or self.boss3
        if active_boss is not None:
            self.boss_hp_bar.update(delta_time)
            if player.is_dead or active_boss.is_dead:
                self._settle_run()
            if player.is_dead:
                if self.death_screen_wait is None:
                    sound.play(PLAYER_DEATH_SOUND)   # 쓰러지는 순간 한 번
                    sound.fade_out_music(BOSS_MUSIC_FADE_OUT)   # 전투 배경음은 줄여 끔
                    self.death_screen_wait = DEATH_SCREEN_DELAY
                else:
                    self.death_screen_wait -= delta_time
                if self.death_screen_wait <= 0:  # 다 쓰러진 뒤 사망 화면 (뜬 뒤엔 update가 여기까지 안 옴)
                    self.game_over.start()
                    self.death_music_wait = DEATH_MUSIC_DELAY

        self._update_items(player, active_boss, delta_time)
        for dead in (boss, boss2, self.boss3):
            if dead is not None and dead.is_dead:
                dead.update_death(delta_time)   # 쓰러지는 동작 -> 흐려지며 사라짐
        if self._update_portal(player, active_boss, delta_time):
            return                          # 포털로 다음 스테이지로 넘어감
        self._update_bombs(player, delta_time)
        for effect in self.heal_effects:
            effect.update(delta_time)
        self.heal_effects = [effect for effect in self.heal_effects if not effect.done]
        self.no_bomb_time = max(0.0, self.no_bomb_time - delta_time)
        self.bomb_hud.update(player.bombs, player.bomb_max)
        self.player_hp_bar.update(delta_time)
        self.stamina_bar.update(delta_time)
        for slot, hud in self.slot_huds.items():
            name = self.slots.get(slot)
            hud.update(name, player.cooldown_of(name) if name else 0.0)
        self.dash_hud.icon.cooldown = player.dash_cooldown_max   # 강화로 쿨타임이 짧아지면 표시도 그 길이로
        self.dash_hud.update(player.dash_cooldown)
        if self.material_message is not None:
            text, left = self.material_message
            self.material_message = (text, left - delta_time) if left > delta_time else None
        self.gold_ui.update()
        self.camera.follow(player.x, player.y, delta_time)

    def _update_items(self, player, active_boss, delta_time):
        """아이템 떨어뜨리기·흐려져 사라지기·먹기. 싸우는 동안(플레이어·보스 모두 살아 있을 때)만 새로 떨어짐."""
        fighting = not player.is_dead and not (active_boss is not None and active_boss.is_dead)
        if fighting:
            self.item_timer -= delta_time
            if self.item_timer <= 0:
                self.item_timer = random.uniform(*ITEM_DROP_INTERVAL)
                self._drop_item(player)
        for item in self.items:
            item.update(delta_time)
        if not player.is_dead:
            foot_x, foot_y = player.hitbox_center
            for item in self.items:
                if item.kind == "bomb" and player.bombs >= player.bomb_max:
                    continue            # 폭탄이 꽉 차 있으면 줍지 않음 (그대로 둠)
                if item.pickable and item.touches(foot_x, foot_y, player.collision_radius):
                    item.gone = True
                    self._on_item_picked(item.kind)
        self.items = [item for item in self.items if not item.gone]

    def _drop_item(self, player):
        """원래 있던 아이템은 흐려지기 시작하고, 새 아이템(물약 또는 폭탄)이 플레이어 근처 빈 바닥에 떨어짐."""
        for item in self.items:
            item.start_fading()
        x, y = self._random_item_spot(player)
        scale = player.collision_radius / PLAYER_COLLISION_RADIUS
        self.items.append(FieldItem(random.choice(ITEM_KINDS), x, y, scale))

    def _random_item_spot(self, player):
        """플레이어가 걸어갈 수 있는 빈 바닥 (맵 밖·벽·장애물·기둥·드래곤 몸이 아닌 곳). 바닥(발) 월드 좌표."""
        scale = player.collision_radius / PLAYER_COLLISION_RADIUS
        foot_x, foot_y = player.hitbox_center
        for _ in range(ITEM_SPOT_TRIES):
            angle = random.uniform(0, 2 * math.pi)
            distance = random.uniform(*ITEM_DROP_DISTANCE) * scale
            x, y = foot_x + math.cos(angle) * distance, foot_y + math.sin(angle) * distance
            if self._open_floor(player, x, y):
                return x, y
        return foot_x, foot_y

    def _open_floor(self, player, x, y):
        """(x, y)가 플레이어가 설 수 있는 빈 바닥인지 (맵 밖·벽·돌무더기·기둥·드래곤 몸이 아님). 발 월드 좌표."""
        boxes = list(self.obstacles) + [p.get_bb() for p in self.pillars if p.alive]
        if self.boss3 is not None and not self.boss3.is_dead:
            boxes.append(self.boss3.get_bb())
        saved = player.x, player.y
        offset = player.y - player.hitbox_center[1]
        # 플레이어를 잠깐 그 자리에 놓고 맵 경계로 밀리지 않는지 봄
        player.x, player.y = x, y + offset
        player.clamp_to_world()
        moved = abs(player.x - x) > 0.5 or abs(player.y - offset - y) > 0.5
        player.x, player.y = saved
        radius = player.collision_radius
        blocked = any(left - radius < x < right + radius and bottom - radius < y < top + radius
                      for left, bottom, right, top in boxes)
        return not moved and not blocked

    def _on_item_picked(self, kind):
        """아이템을 먹었을 때. 폭탄은 하나 더 가짐, 물약은 체력 50 회복 + 초록 + 이펙트."""
        player = self.player
        sound.play("item_pickup")
        if kind == "bomb":
            player.bombs = min(player.bomb_max, player.bombs + 1)
        elif kind == "heal":
            sound.play("heal")
            player.hp = min(player.max_hp, player.hp + player.heal_amount)
            scale = player.collision_radius / PLAYER_COLLISION_RADIUS
            self.heal_effects.append(HealEffect(player, scale))

    def _throw_bomb(self):
        """D 키: 폭탄이 있으면 바라보는 쪽으로 던짐, 없으면 화면 가운데 안내. 연속 베기(경직)·대쉬 중엔 안 됨."""
        player = self.player
        if player.skill_attacking or player.rolling or player.casting:
            return
        if player.bombs <= 0:
            self.no_bomb_time = NO_BOMB_TIME
            self.bomb_hud.deny()
            sound.deny()
            return
        player.bombs -= 1
        sound.play("bomb_throw")
        scale = player.collision_radius / PLAYER_COLLISION_RADIUS
        foot_x, foot_y = player.hitbox_center
        dx, dy = dirs.VECTORS[player.direction]
        target = foot_x, foot_y
        # 앞으로 던지되, 벽·맵 밖이면 그 앞 빈 바닥에 떨어짐
        for k in range(10, 0, -1):
            distance = BOMB_THROW_DISTANCE * scale * k / 10
            x, y = foot_x + dx * distance, foot_y + dy * distance
            if self._open_floor(player, x, y):
                target = x, y
                break
        self.bombs.append(ThrownBomb((foot_x, foot_y), target, scale))

    def _update_bombs(self, player, delta_time):
        """던진 폭탄: 땅에 닿는 순간 범위 안의 보스와 기둥에 300 피해 (한 번)."""
        for bomb in self.bombs:
            bomb.update(delta_time)
            if bomb.exploded and not bomb.damage_done:
                bomb.damage_done = True
                sound.play(BOMB_EXPLOSION_SOUND)
                self._explode_bomb(player, bomb)
        self.bombs = [bomb for bomb in self.bombs if not bomb.gone]

    def _explode_bomb(self, player, bomb):
        x, y = bomb.target
        radius = bomb.radius
        body_offset = player.y - player.hitbox_center[1]
        for boss in (self.boss, self.boss2, self.boss3):
            if boss is None or boss.is_dead or boss.is_airborne:
                continue
            if hasattr(boss, "hurt_box"):                   # 보스3: 몸 사각형에서 가장 가까운 점
                left, bottom, right, top = boss.hurt_box()
                hit = math.hypot(min(max(x, left), right) - x, min(max(y, bottom), top) - y) <= radius
            elif hasattr(boss, "foot_position"):            # 보스2: 발 위치
                bx, by = boss.foot_position
                hit = math.hypot(bx - x, by - y) <= radius + boss.collision_radius
            else:                                           # 보스1: 몸 가운데 (플레이어 몸 가운데 높이로 비교)
                hit = math.hypot(boss.x - x, boss.y - (y + body_offset)) <= radius + boss.collision_radius
            if hit:
                self._damage_boss(boss, player.bomb_damage, big_effect=True)
        for pillar in self.pillars:
            if not pillar.alive:
                continue
            left, bottom, right, top = pillar.get_bb()
            if math.hypot(min(max(x, left), right) - x, min(max(y, bottom), top) - y) <= radius:
                pillar.hit(PILLAR_HITS)     # 폭탄은 한 방에 부서짐
                self.hit_effects.append(HitEffect(min(max(x, left), right), min(max(y, bottom), top) + body_offset, kind="stone"))

    # ---------- 플레이어 스킬 (S 스프레드 에로우 화살, F 브레스 피해) ----------
    def _skill_targets(self):
        return [b for b in (self.boss, self.boss2, self.boss3)
                if b is not None and not b.is_dead and not b.is_airborne]

    def _boss_foot_circle(self, boss, body_offset):
        """보스2는 발 위치, 보스1은 몸 가운데를 발 높이로 내린 원 (바닥 좌표)."""
        if hasattr(boss, "foot_position"):
            x, y = boss.foot_position
        else:
            x, y = boss.x, boss.y - body_offset
        return x, y, boss.collision_radius

    def _update_player_skills(self, player, delta_time):
        body_offset = player.y - player.hitbox_center[1]
        targets = self._skill_targets()
        for _ in range(player.consume_spread_shots()):
            self._fire_player_spread(player, body_offset)
        for arrow in self.player_arrows:
            was_alive = arrow.alive
            arrow.update(delta_time)
            if was_alive and not arrow.alive:
                for pillar in self.pillars:     # 기둥에 박힘: 한 대
                    left, bottom, right, top = pillar.get_bb()
                    if pillar.alive and left <= arrow.x <= right and bottom <= arrow.y <= top:
                        pillar.hit(1)
                        self.hit_effects.append(HitEffect(arrow.x, arrow.y + body_offset, kind="stone"))
                        break
                continue
            for boss in targets:
                if hasattr(boss, "hurt_box"):
                    left, bottom, right, top = boss.hurt_box()
                    hit = arrow.hits(min(max(arrow.x, left), right), min(max(arrow.y, bottom), top), 0)
                else:
                    hit = arrow.hits(*self._boss_foot_circle(boss, body_offset))
                if hit:
                    arrow.alive = False
                    self._damage_boss(boss, arrow.damage)
                    break
        self.player_arrows = [arrow for arrow in self.player_arrows if arrow.alive]

        ticks, pillar_hits = player.consume_breath_ticks()
        if ticks:
            origin, angle, length = player.breath_cone()
            for boss in targets:
                if hasattr(boss, "hurt_box"):
                    hit = ps.cone_hits_box(origin, angle, length, boss.hurt_box())
                else:
                    hit = ps.cone_hits_circle(origin, angle, length, *self._boss_foot_circle(boss, body_offset))
                if hit:
                    self._damage_boss(boss, player.breath_damage * ticks)
            for pillar in self.pillars if pillar_hits else ():
                if pillar.alive and ps.cone_hits_box(origin, angle, length, pillar.get_bb()):
                    pillar.hit(pillar_hits)
                    self._add_pillar_hit_effect(pillar)

    def _fire_player_spread(self, player, body_offset):
        """바라보는 쪽으로 부채꼴 화살 (보스2 화살 그림을 작게)."""
        foot_x, foot_y = player.hitbox_center
        dx, dy = dirs.VECTORS[player.direction]
        base = math.atan2(dy, dx)
        step = math.radians(ps.SPREAD_TOTAL_ANGLE) / (ps.SPREAD_ARROW_COUNT - 1)
        middle = (ps.SPREAD_ARROW_COUNT - 1) / 2
        scale = player.screen_scale * ps.SPREAD_ARROW_SCALE
        start_x = foot_x + dx * player.collision_radius
        start_y = foot_y + dy * player.collision_radius
        for k in range(ps.SPREAD_ARROW_COUNT):
            self.player_arrows.append(Arrow(
                start_x, start_y, base + (k - middle) * step, player.spread_damage, scale,
                body_offset, body_offset,
                obstacles=self.pillars, floor_bounds=player.floor_bounds,
                speed=ps.SPREAD_ARROW_SPEED, max_distance=ps.SPREAD_ARROW_RANGE,
            ))

    def _draw_center_message(self, text, alpha, y_offset=120):
        """화면 가운데 안내 글자 (검은 테두리 + 흰 글자, alpha로 흐려짐)."""
        font = self.message_font
        width, height = pico2d.pico2d.c_int(), pico2d.pico2d.c_int()
        pico2d.pico2d.TTF_SizeUTF8(font.font, text.encode("utf-8"), width, height)
        x = pico2d.get_canvas_width() / 2 - width.value / 2
        y = pico2d.get_canvas_height() / 2 + y_offset
        shade = round(255 * alpha)
        for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2), (2, -2)):
            font.draw(x + ox, y + oy, text, (0, 0, 0))
        font.draw(x, y, text, (shade, round(shade * 0.92), round(shade * 0.84)))

    def _summon_boss2_pillars(self, boss2):
        """보스2 기둥 스킬에서 하늘로 한 발 쏘면(pillar_requests) 맵의 기둥 12개가 땅에서 솟아오름 (약 1초).
        이미 서 있는 기둥은 그대로, 부서진 기둥(잔해)은 치우고 새로 솟음.
        보스2가 그 자리에 서 있으면 그 기둥만 보스가 비킨 뒤에 솟아오름 (보스가 기둥에 갇히지 않게)."""
        if boss2.consume_pillar_request():
            standing = {(p.x, p.y) for p in self.pillars if p.state in ("stand", "summon")}
            self.pillars[:] = [p for p in self.pillars if (p.x, p.y) in standing]   # 같은 목록 (보스2 장애물)
            unit = Pillar.zoom
            self.pending_pillars = [
                (x * unit, y * unit) for x, y in PILLAR_POSITIONS
                if (x * unit, y * unit) not in standing
            ]
        if not self.pending_pillars:
            return
        boss_x, boss_y = boss2.foot_position
        radius = boss2.collision_radius
        waiting = []
        for x, y in self.pending_pillars:
            pillar = Pillar(x, y, summon=True)
            left, bottom, right, top = x - 60 * Pillar.zoom, y, x + 60 * Pillar.zoom, y + 54 * Pillar.zoom
            if left - radius < boss_x < right + radius and bottom - radius < boss_y < top + radius:
                waiting.append((x, y))
                continue
            self.pillars.append(pillar)  # 같은 목록 객체라 보스2 장애물에도 바로 들어감
        self.pending_pillars = waiting

    def _update_portal(self, player, active_boss, delta_time):
        """보스가 쓰러지면 그 자리에 포털, 다 나오고 1초 뒤 플레이어 발이 닿으면 들어감 -> 다음 스테이지.
        다음 스테이지로 넘어갔으면 True."""
        if self.portal is None:
            if active_boss is None or not active_boss.is_dead or player.is_dead or self.demo:
                return False
            if not active_boss.death_done:
                return False                # 보스가 다 쓰러져 사라진 뒤에 포털
            x, y = self._portal_spot(player, active_boss)
            self.portal = Portal(x, y, player.collision_radius / PLAYER_COLLISION_RADIUS)
        portal = self.portal
        portal.update(delta_time)
        if not portal.entered and portal.enterable and not player.is_dead:
            if portal.touches(*player.hitbox_center):
                portal.enter()              # 사라지는 동작 + 플레이어 숨김
                player.visible = False
                player.clear_input()
        if portal.done:
            next_map = NEXT_STAGE.get(self.current_map_id)
            if next_map is None:
                from ending_mode import EndingMode   # 서로 불러오는 고리를 피하려고 여기서
                if not self.ending_shown:
                    self.ending_shown = True
                    game_framework.push_mode(EndingMode(self))   # 마지막 보스 다음은 엔딩
            elif not self.upgrade_after_portal:
                if next_map not in self.unlocked:   # 포털을 타고 넘어가야 다음 보스가 열림
                    self.unlocked.append(next_map)
                    self.save_game()
                # 보스1·2: 강화 창을 띄우고, 닫으면(U·ESC) 다음 스테이지로
                self.upgrade_after_portal = True
                game_framework.push_mode(UpgradeMode(self, on_close=lambda: self.reset_map(next_map)))
            return True
        return False

    def _portal_spot(self, player, boss):
        """보스가 쓰러진 발 자리. 그 자리가 막혀 있으면(드래곤 몸·기둥·쓰러진 보스 몸) 가까운 빈 바닥."""
        if hasattr(boss, "hurt_box"):                     # 보스3: x, y가 발
            x, y = boss.x, boss.y
        elif hasattr(boss, "foot_position"):              # 보스2: 발
            x, y = boss.foot_position
        else:                                             # 보스1: 몸 가운데 -> 발
            x, y = boss.x, boss.y - boss._foot_offset()
        scale = player.collision_radius / PLAYER_COLLISION_RADIUS
        body = 0                                          # 죽은 보스는 사라져 몸 충돌이 없음
        for ring in range(0, 40):
            distance = ring * PORTAL_SPOT_STEP * scale
            if distance < body:
                continue
            steps = 1 if distance == 0 else 16
            for k in range(steps):
                angle = -math.pi / 2 + 2 * math.pi * k / steps     # 아래쪽(화면 앞)부터
                sx, sy = x + math.cos(angle) * distance, y + math.sin(angle) * distance
                if self._open_floor(player, sx, sy):
                    return sx, sy
        return player.hitbox_center

    def _drive_demo_player(self, delta_time):
        """보이지 않는 플레이어: 가끔 드래곤 주변의 새 자리를 골라 방향키로 걸어간다."""
        player, dragon = self.player, self.boss3
        self.demo_timer -= delta_time
        if self.demo_timer <= 0 or self.demo_target is None:
            self.demo_timer = DEMO_MOVE_INTERVAL
            angle = random.uniform(0, 2 * math.pi)
            distance = random.uniform(*DEMO_DISTANCE)
            self.demo_target = (
                dragon.x + math.cos(angle) * distance,
                dragon.y + math.sin(angle) * distance * 0.7,
            )
        foot_x, foot_y = player.hitbox_center
        dx, dy = self.demo_target[0] - foot_x, self.demo_target[1] - foot_y
        keys = []
        if abs(dx) > 40:
            keys.append(pico2d.SDLK_RIGHT if dx > 0 else pico2d.SDLK_LEFT)
        if abs(dy) > 40:
            keys.append(pico2d.SDLK_UP if dy > 0 else pico2d.SDLK_DOWN)
        player.pressed_keys = keys

    @staticmethod
    def _resolve_boss2_collision(player, boss2):
        """플레이어 발(원)과 보스2 발(원)이 겹치면 플레이어를 밀어낸다."""
        foot_x, foot_y = player.hitbox_center
        push_x, push_y = push_circle_out_of_circle(
            foot_x,
            foot_y,
            player.collision_radius,
            boss2.x,
            boss2.y,
            boss2.collision_radius,
        )
        player.x += push_x
        player.y += push_y

    def _update_boss3(self, player, delta_time):
        """드래곤을 움직이고, 몸에 밀린 플레이어를 밀어낸다.

        플레이어가 벽·돌무더기와 드래곤 사이에 끼어 밀려날 곳이 없으면 드래곤이 그 자리에 멈춘다.
        """
        dragon = self.boss3
        old_x, old_y = dragon.x, dragon.y
        dragon.update(player, delta_time)
        if (dragon.x, dragon.y) == (old_x, old_y) or dragon.is_airborne:
            return                     # 공중에서는 몸 충돌 없음
        before_x, before_y = player.x, player.y
        if not self._push_out_of_boxes(
            player, self.obstacles + [dragon.get_bb()]
        ):
            player.x, player.y = before_x, before_y
            dragon.x, dragon.y = old_x, old_y
            dragon.moving = False

    def _move_through_obstacles(self, player, previous_x, previous_y):
        """이번 프레임 이동을 잘게 나눠 돌무더기·쓰러진 기둥·드래곤 몸과 충돌 처리한다.

        한 번에 많이 움직이면 작은 사각형들 안쪽까지 파고들 수 있어서, 조금씩 움직이며 밀어낸다.
        """
        boxes = self.obstacles
        if self.boss3 is not None and not self.boss3.is_airborne and not self.boss3.is_dead:
            boxes = boxes + [self.boss3.get_bb()]   # 죽은 드래곤은 화면에서 사라지므로 막지 않음
        if not boxes:
            return
        move_x, move_y = player.x - previous_x, player.y - previous_y
        distance = (move_x * move_x + move_y * move_y) ** 0.5
        steps = max(1, int(distance / (player.collision_radius * 0.25)) + 1)
        player.x, player.y = previous_x, previous_y
        for _ in range(steps):
            before_x, before_y = player.x, player.y
            player.x += move_x / steps
            player.y += move_y / steps
            player.clamp_to_world()
            if not self._push_out_of_boxes(player, boxes):
                # 좁은 틈에 끼어 빠져나올 곳이 없으면 그 앞에서 멈춘다.
                player.x, player.y = before_x, before_y
                return

    @staticmethod
    def _push_out_of_boxes(player, boxes):
        """플레이어 발(원)을 장애물 밖으로 밀어낸다. 다 빠져나왔으면 True."""
        foot_x, foot_y = player.hitbox_center
        reach = player.collision_radius * 2
        nearby = [
            box
            for box in boxes
            if box[0] - reach < foot_x < box[2] + reach
            and box[1] - reach < foot_y < box[3] + reach
        ]
        for _ in range(8):
            moved = False
            for box in nearby:
                foot_x, foot_y = player.hitbox_center
                push_x, push_y = push_circle_out_of_box(
                    foot_x, foot_y, player.collision_radius, box
                )
                if abs(push_x) + abs(push_y) > 0.1:
                    player.x += push_x
                    player.y += push_y
                    player.clamp_to_world()
                    moved = True
            if not moved:
                return True
        return False

    @staticmethod
    def _resolve_pillar_collision(player, pillar):
        """플레이어 발(원)이 기둥 받침(사각형)에 들어가면 밖으로 밀어낸다."""
        foot_x, foot_y = player.hitbox_center
        push_x, push_y = push_circle_out_of_box(
            foot_x, foot_y, player.collision_radius, pillar.get_bb()
        )
        player.x += push_x
        player.y += push_y

    def _update_hit_effects(self):
        for effect in self.hit_effects:
            effect.update()
        self.hit_effects = [e for e in self.hit_effects if not e.done]
        for text in self.damage_texts:
            text.update(game_framework.frame_time)
        self.damage_texts = [t for t in self.damage_texts if not t.done]

    # ---------- 보스 등장 연출 ----------
    def _start_intro(self):
        """보스 맵을 시작할 때마다 등장 연출 (처음 도전·다시 도전·다음 스테이지 모두)."""
        boss = self.boss or self.boss2 or self.boss3
        name = INTRO_NAMES.get(self.current_map_id)
        if self.demo or boss is None or name is None:
            return
        if self.boss3 is not None:                      # 드래곤: 몸 가운데
            left, bottom, right, top = self.boss3.hurt_box()
            focus = ((left + right) / 2, (bottom + top) / 2)
        elif self.boss2 is not None:                    # 궁수: 발에서 몸 가운데까지 올림
            focus = (self.boss2.x, self.boss2.y + INTRO_BOSS2_BODY * self.boss2.sprite_scale)
        else:
            focus = (boss.x, boss.y)
        self.intro = BossIntro(name, (self.player.x, self.player.y), focus)
        self.player.clear_input()

    def _update_intro(self, delta_time):
        """연출 동안: 카메라만 움직이고 플레이어·보스는 멈춤 (서 있는 숨쉬기 동작만)."""
        intro = self.intro
        intro.update(delta_time, (self.player.x, self.player.y))
        self.player.animation_time += delta_time
        for boss in (self.boss, self.boss2, self.boss3):
            if boss is not None and hasattr(boss, "animation_time"):
                boss.animation_time += delta_time
        self.camera.reset(*intro.camera_target())
        self.gold_ui.update()
        if intro.done:
            self.intro = None
            self.camera.reset(self.player.x, self.player.y)

    def _damage_boss(self, boss, amount, big_effect=False):
        dealt = boss.take_damage(amount)
        self.run_damage += dealt
        if dealt:
            x, y = self._boss_hit_point(boss)
            self.hit_effects.append(HitEffect(x, y, big=big_effect))
            self.damage_texts.append(DamageText(x, y + DAMAGE_TEXT_ABOVE * self.player.screen_scale, dealt, "big" if big_effect else "deal"))   # 입힌 피해
            sound.play(BOSS_HIT_SOUND)  # 보스1·2·3 모두, 실제로 피해가 들어갔을 때만

    def _boss_hit_point(self, boss):
        """보스가 맞은 지점: 보스 몸에서 플레이어 쪽 (보스2는 발 위치라 칼 높이만큼 올림)."""
        player = self.player
        if hasattr(boss, "hurt_box"):
            return self._box_hit_point(boss.hurt_box())
        on_foot = hasattr(boss, "foot_position")
        from_x, from_y = player.hitbox_center if on_foot else (player.x, player.y)
        dx, dy = from_x - boss.x, from_y - boss.y
        distance = (dx * dx + dy * dy) ** 0.5 or 1
        inset = min(distance, boss.collision_radius * 0.6)
        height = player.y - from_y
        return boss.x + dx / distance * inset, boss.y + dy / distance * inset + height

    def _settle_run(self):
        """도전이 끝나면(플레이어 사망 또는 보스 처치) 입힌 피해를 골드로 적립."""
        if self.run_settled:
            return
        self.run_settled = True
        self.gold_ui.add(self.run_damage * self.player.gold_rate)
        active_boss = self.boss or self.boss2 or self.boss3
        name = BOSS_NAMES.get(self.current_map_id)
        if active_boss is not None and active_boss.is_dead and name not in self.cleared_bosses:
            self.cleared_bosses.append(name)
        material = ps.BOSS_MATERIALS.get(self.current_map_id)
        if active_boss is not None and active_boss.is_dead and material is not None:
            self.materials[material] += 1          # 보스를 잡을 때마다 그 보스 재화 1개
            self.material_message = (f"{ps.MATERIAL_NAMES[material]} 획득!", MATERIAL_MESSAGE_TIME)
            sound.play("reward")
        self.save_game()                # 사망·보스 처치: 번 골드와 깬 보스까지 저장

    def save_data(self):
        """저장할 내용 (save_data.py 형식)."""
        return {
            "cleared_bosses": list(self.cleared_bosses),
            "levels": dict(self.levels),
            "gold": int(self.gold_ui.gold),
            "special": sum(self.materials.values()),
            "materials": dict(self.materials),
            "slots": dict(self.slots),
            "skills": list(self.unlocked_skills),
            "map": self.current_map_id,
            "unlocked": list(self.unlocked),
        }

    def save_game(self):
        if self.demo or self.save_slot is None:
            return
        save_data.write_slot(self.save_slot, self.save_data())

    def _apply_player_attacks_to_pillars(self, player, skill_hit_events):
        """기둥 피해. 보스와 겹쳐 있으면 둘 다 맞고, 기둥 피해는 골드로 치지 않는다."""
        if player.is_dead:
            return
        for pillar in self.pillars:
            if not pillar.alive or not player.attack_reaches_box(pillar.get_bb()):
                continue
            if (
                player.attack_frame_active
                and pillar.last_attack_id != player.attack_id
            ):
                pillar.last_attack_id = player.attack_id
                pillar.hit(1)               # 공격력과 상관없이 한 번 = 1 (10번에 부서짐)
                self._add_pillar_hit_effect(pillar)
            if skill_hit_events:
                pillar.hit(skill_hit_events)  # 연속베기도 베는 한 번마다 1
                self._add_pillar_hit_effect(pillar)

    def _add_pillar_hit_effect(self, pillar):
        """기둥 받침에서 플레이어 발과 가장 가까운 점, 칼 높이에 돌 조각 이펙트."""
        x, y = self._box_hit_point(pillar.get_bb())
        self.hit_effects.append(HitEffect(x, y, kind="stone"))

    def _box_hit_point(self, box):
        """사각형에서 플레이어 발과 가장 가까운 점을 칼 높이로 올린 위치."""
        player = self.player
        foot_x, foot_y = player.hitbox_center
        left, bottom, right, top = box
        x = min(max(foot_x, left), right)
        y = min(max(foot_y, bottom), top)
        if (x, y) == (foot_x, foot_y):
            # 머리·꼬리 밑에서 때림: 칼이 닿는 앞쪽에 표시
            direction_x, direction_y = dirs.VECTORS[player.direction]
            x += direction_x * player.collision_radius
            y += direction_y * player.collision_radius
        return x, y + player.y - foot_y

    def _apply_player_attacks(self, player, boss, skill_hit_events):
        if boss.is_dead or player.is_dead or boss.is_airborne:
            return
        if player.attack_hits(boss):
            self._damage_boss(boss, player.attack_damage)
            player.register_attack_hit()
        if skill_hit_events and player.skill_hits(boss):
            self._damage_boss(
                boss,
                player.skill_damage_per_hit * skill_hit_events,
                big_effect=player.skill_hit_count == len(SKILL_HIT_FRAMES),
            )

    @staticmethod
    def _apply_boss3_attacks(boss3, player):
        foot_x, foot_y = player.hitbox_center
        rate = boss3.damage_rate             # 2페이즈 1.4배
        damage = lambda amount: round(amount * rate)
        for fireball in boss3.fireballs:
            # 폭발 1~2프레임: 타원 안이면 한 번 피해 (구르기 중이면 다음 프레임까지 기회가 남음)
            if (
                fireball.explosion_damage_active
                and fireball.contains(foot_x, foot_y)
                and player.take_damage(damage(FIREBALL_DAMAGE))
            ):
                fireball.explosion_hit_done = True
            # 불 장판: 0.5초마다 15 (구르는 중이면 그 한 번은 무시)
            ticks = fireball.consume_floor_ticks()
            if ticks and fireball.contains(foot_x, foot_y):
                player.take_damage(damage(FIRE_FLOOR_TICK_DAMAGE) * ticks)
        # 파이어 브레스: 0.5초마다 30, 원뿔 안에 몸 가운데가 있으면 (구르는 중이면 그 한 번은 무시)
        ticks = boss3.consume_breath_ticks()
        if ticks and boss3.breath_contains(player.x, player.y):
            player.take_damage(damage(BREATH_TICK_DAMAGE) * ticks)
        # 낙하: 박차는 순간 주변 40, 착지 순간 원 안 150 (각각 한 번)
        if (
            boss3.takeoff_hit_active
            and boss3.takeoff_hits(foot_x, foot_y)
            and player.take_damage(damage(DIVE_TAKEOFF_DAMAGE))
        ):
            boss3.takeoff_hit_done = True
        if (
            boss3.landing_hit_active
            and boss3.landing_hits(foot_x, foot_y)
            and player.take_damage(damage(DIVE_LANDING_DAMAGE))
        ):
            boss3.landing_hit_done = True
        # 공중 브레스: 1차는 띠 위, 2차는 네모 칸 안이면 80 (각각 한 번, 불길이 붙어 있는 동안)
        wave = boss3.sky_hit_phase()
        if (
            wave is not None
            and boss3.sky_hits(wave, foot_x, foot_y)
            and player.take_damage(damage(SKY_DAMAGE))
        ):
            boss3.sky_hit_done[wave - 1] = True
        # 앞발 공격: 내려치는 순간 부채꼴 안이면 90 (한 번)
        if (
            boss3.slam_hit_active
            and boss3.slam_hits(foot_x, foot_y)
            and player.take_damage(damage(SLAM_DAMAGE))
        ):
            boss3.slam_hit_done = True

    @staticmethod
    def _apply_boss2_attacks(boss2, player):
        # 레인 샤워: 비가 내리는 동안 0.5초마다, 원 안에 발이 있으면 피해 (구르기 중에는 무시)
        foot_x, foot_y = player.hitbox_center
        for zone in boss2.rain_zones:
            ticks = zone.consume_ticks()
            if ticks and zone.contains(foot_x, foot_y):
                player.take_damage(round(RAIN_TICK_DAMAGE * boss2.damage_rate) * ticks)
        # 화살(스프레드 애로우): 플레이어 발에 닿으면 피해 후 사라짐, 구르는 중이면 그냥 지나감
        for arrow in boss2.arrows:
            if arrow.hits(foot_x, foot_y, player.collision_radius) and player.take_damage(
                arrow.damage
            ):
                arrow.alive = False

    def _apply_boss_attacks(self, boss, player):
        if boss.shield_sweep_hits(player) and player.take_damage(
            BOSS1_SHIELD_SWEEP_DAMAGE
        ):
            boss.register_shield_sweep_hit()
        if boss.slam_hits(player) and player.take_damage(BOSS1_SLAM_DAMAGE):
            boss.register_slam_hit()
        if boss.charge_hits(player) and player.take_damage(BOSS1_CHARGE_DAMAGE):
            boss.register_charge_hit()
        if boss.jump_hits(player) and player.take_damage(BOSS1_JUMP_DAMAGE):
            boss.register_jump_hit()

    def _draw_with_pillars(self):
        """기둥·보스와 플레이어를 발 y 기준으로 정렬해 그린다 (y가 큰 쪽 = 뒤쪽이 먼저)."""
        camera_x, camera_y = self.camera.x, self.camera.y
        Pillar.to_screen = staticmethod(
            lambda x, y: (x - camera_x, y - camera_y)
        )
        drawables = [(pillar.y, pillar.draw) for pillar in self.pillars]
        if self.boss3 is not None and not (self.boss3.is_dead and self.boss3.death_done):   # 다 쓰러지면 사라짐
            # 공중에 뜬 드래곤은 맨 나중에 (기둥·플레이어 위에) 그린다
            sort_y = float("-inf") if self.boss3.is_airborne else self.boss3.y
            drawables.append(
                (sort_y, lambda: self.boss3.draw(camera_x, camera_y))
            )
        if self.boss2 is not None and not (self.boss2.is_dead and self.boss2.death_done):
            drawables.append(
                (self.boss2.sort_y, lambda: self.boss2.draw(camera_x, camera_y))
            )
        if not self.demo:
            drawables.append(
                (
                    self.player.hitbox_center[1],
                    lambda: self.player.draw(camera_x, camera_y),
                )
            )
        for _, draw in sorted(drawables, key=lambda item: -item[0]):
            draw()
        for pillar in self.pillars:
            pillar.draw_hp_bar()

    def draw(self):
        canvas_width = pico2d.get_canvas_width()
        canvas_height = pico2d.get_canvas_height()
        self.background.draw(
            self.background.w * self.background_scale / 2 - self.camera.x,
            self.background.h * self.background_scale / 2 - self.camera.y,
            self.background.w * self.background_scale,
            self.background.h * self.background_scale,
        )
        if self.boss2 is not None:
            self.boss2.draw_ground_effects(self.camera.x, self.camera.y)
        if self.boss3 is not None:
            self.boss3.draw_ground_effects(self.camera.x, self.camera.y)
        for item in self.items:         # 바닥 아이템: 캐릭터보다 아래
            item.draw(self.camera.x, self.camera.y)
        if self.boss is not None and not (self.boss.is_dead and self.boss.death_done):   # 다 쓰러지면 사라짐
            self.boss.draw(self.camera.x, self.camera.y)
        if self.pillars or self.boss2 is not None or self.boss3 is not None:
            self._draw_with_pillars()
        else:
            self.player.draw(self.camera.x, self.camera.y)
        if self.portal is not None:     # 포털: 쓰러진 보스 몸에 가리지 않게 캐릭터 위에
            self.portal.draw(self.camera.x, self.camera.y)
        if self.boss is not None:
            self.boss.draw_slam_effects(self.camera.x, self.camera.y)
        if self.boss2 is not None:
            self.boss2.draw_air_effects(self.camera.x, self.camera.y)
        if self.boss3 is not None:
            self.boss3.draw_air_effects(self.camera.x, self.camera.y)
        for bomb in self.bombs:         # 던진 폭탄·폭발: 캐릭터 위
            bomb.draw(self.camera.x, self.camera.y)
        for arrow in self.player_arrows:
            arrow.draw(self.camera.x, self.camera.y)
        for effect in self.heal_effects:
            effect.draw(self.camera.x, self.camera.y)
        camera_x, camera_y = self.camera.x, self.camera.y
        HitEffect.to_screen = staticmethod(
            lambda x, y: (x - camera_x, y - camera_y)
        )
        for effect in self.hit_effects:
            effect.draw()
        for text in self.damage_texts:  # 피해 숫자: 타격 이펙트 위
            text.draw(camera_x, camera_y)
        if self.demo or self.ending_shown or self.ui_hidden:
            return                     # 메인 화면 배경·엔딩 배경·보스 선택 뒤: UI 없음 (보스 체력바 이름 등)
        self.boss_pointer.draw(self.boss2, self.camera.x, self.camera.y, PILLAR_HOP_INTERVAL)
        boss2 = self.boss2
        if boss2 is not None and not boss2.is_dead and boss2.pillar_state == "on":
            self._draw_center_message(PILLAR_HINT_TEXT, 1.0, y_offset=PILLAR_HINT_Y)   # 기둥 패턴 파훼 방법
        self.player_hp_bar.draw()
        self.stamina_bar.draw()
        for hud in self.slot_huds.values():
            hud.draw()
        self.dash_hud.draw()
        self.bomb_hud.draw()
        if self.material_message is not None:
            text, left = self.material_message
            self._draw_center_message(text, min(1.0, left / 0.5), y_offset=220)
        if self.god_mode:               # 왼쪽 위: 무적 모드 표시
            for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
                self.god_font.draw(24 + ox, pico2d.get_canvas_height() - 40 + oy, GOD_MODE_TEXT, (0, 0, 0))
            self.god_font.draw(24, pico2d.get_canvas_height() - 40, GOD_MODE_TEXT, (255, 214, 110))
        if self.no_bomb_time > 0:
            self._draw_center_message(NO_BOMB_TEXT, min(1.0, self.no_bomb_time / 0.4))
        if self.boss_hp_bar is not None:
            self.boss_hp_bar.draw()
        self.game_over.draw()
        # 골드는 사망 화면(어두운 막) 위에 그려서 계속 또렷하게 보이게 한다.
        self.gold_ui.draw()
        if self.intro is not None:      # 보스 등장 연출: 오른쪽 가운데 이름 + 밑줄
            self.intro.draw()
        self.key_help.draw()            # F1 개발용 키 설명 (맨 위)
