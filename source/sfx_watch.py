"""게임 속 동작이 바뀌는 순간을 지켜보다가 효과음을 낸다 (보스 기술·기둥·포털·떨어지는 아이템·대쉬·막기·지침)

보스·기둥 코드를 고치지 않고, 매 프레임 상태(기술 이름, 돌진 중인지 등)를 이전 프레임과 비교한다.
IngameMode.update에서 매 프레임 update(ingame)을 부르고, 맵을 바꾸면 새로 만든다 (처음 프레임엔 소리 없음).
소리 파일은 sounds/tools/make_sfx.py가 만든 것.
"""
import random

import sound
import player_skills as ps
from player import RUN_ANIMATION_FPS, WALK_ANIMATION_FPS

STEP_EVERY = 4                       # 걷기·달리기 그림 8프레임 중 4프레임마다 발이 땅에 닿음 (한 바퀴에 두 걸음)
STEP_VARIANTS = 4                    # 발소리 파일 수 (step_grass_1~4 등)
STONE_MAPS = ("boss2", "boss3")      # 성 안 돌바닥 (나머지는 풀밭)

GUARD_BREAK_AT = ps.GUARD_INVULNERABLE_TIME - ps.BARRIER_BREAK_TIME   # 막이 금 가기 시작하는 때


class SfxWatch:
    def __init__(self):
        self.prev = {}
        self.seen_arrows = set()
        self.rain_started = set()
        self.pillars = {}
        self.items = set()
        self.last_step = 0

    def _swap(self, key, value):
        old = self.prev.get(key)
        self.prev[key] = value
        return old

    def _rise(self, key, value):
        """value가 거짓 -> 참이 된 순간 (처음 본 프레임은 아님)."""
        first = key not in self.prev
        old = self._swap(key, bool(value))
        return bool(value) and not old and not first

    def update(self, ingame):
        if ingame.demo:
            return
        self._player(ingame.player)
        self._footsteps(ingame.player, ingame.current_map_id)
        boss = ingame.boss
        if boss is not None and not boss.is_dead:
            self._boss1(boss)
        boss2 = ingame.boss2
        if boss2 is not None and not boss2.is_dead:
            self._boss2(boss2)
        boss3 = ingame.boss3
        if boss3 is not None and not boss3.is_dead:
            self._boss3(boss3)
        self._pillars(ingame.pillars)
        self._portal(ingame.portal)
        self._items(ingame.items)

    # ---------- 플레이어 ----------
    def _player(self, player):
        if player.is_dead:
            return
        if self._rise("dash", player.rolling):
            sound.play("dash_whoosh")
        age = player.guard_age
        old = self._swap("guard_age", age)
        if old is not None and age < old:
            sound.play("guard_up")                    # 막기를 씀 (무적 시간이 다시 0부터)
        elif old is not None and old < GUARD_BREAK_AT <= age:
            sound.play("guard_break")
        if self._rise("tired", player.exhausted):
            sound.play("stamina_out")

    def _footsteps(self, player, map_id):
        """걷거나 달릴 때 발이 닿는 프레임마다 발소리 (풀밭 / 돌바닥, 달리면 빠르고 높은 소리)."""
        walking = player.moving and player.visible and not player.rolling and not player.is_dead
        if not walking:
            self.prev["step"] = None
            return
        fps = RUN_ANIMATION_FPS if player.running else WALK_ANIMATION_FPS
        beat = int(player.animation_time * fps) // STEP_EVERY
        old = self._swap("step", beat)
        if old is None or beat == old:
            return
        surface = "stone" if map_id in STONE_MAPS else "grass"
        kind = "_run" if player.running else ""
        k = random.choice([i for i in range(1, STEP_VARIANTS + 1) if i != self.last_step])   # 같은 소리 연달아 안 나게
        self.last_step = k
        sound.play(f"step_{surface}{kind}_{k}")

    # ---------- 보스1 방패병 ----------
    def _boss1(self, boss):
        if self._rise("b1_sweep", boss.shield_sweeping):
            sound.play("heavy_swing")
        if self._rise("b1_charge", boss.charging):
            sound.play("boss_charge")
        if self._rise("b1_land", boss.jump_state == "land"):
            sound.play("heavy_land")

    # ---------- 보스2 궁수 ----------
    def _boss2(self, boss):
        cast = boss.casting
        old = self._swap("b2_cast", cast)
        if "b2_seen" in self.prev and cast != old:
            if cast == "rain":
                sound.play("bow_release")             # 하늘로 쏘아 올림
            elif cast == "snipe":
                sound.play("bow_charge")
            elif cast == "backstep":
                sound.play("dash_whoosh")
        self.prev["b2_seen"] = True
        new = [a for a in boss.arrows if id(a) not in self.seen_arrows]
        if new and "b2_arrows" in self.prev:
            sound.play("bow_heavy" if any(a.kind == "snipe" for a in new) else "bow_release")
        self.prev["b2_arrows"] = True
        self.seen_arrows = {id(a) for a in boss.arrows}
        started = set()
        for zone in boss.rain_zones:
            if id(zone) in self.rain_started:
                started.add(id(zone))
            elif zone.arrows:
                started.add(id(zone))
                sound.play("arrow_rain")              # 예고가 끝나고 화살비가 내리기 시작
        self.rain_started = started

    # ---------- 보스3 드래곤 ----------
    def _boss3(self, boss):
        if boss.silent:
            return
        cast = boss.casting
        old_cast = self._swap("b3_cast", cast)
        t = boss.cast_elapsed if cast else 0.0
        old_t = self._swap("b3_t", t)
        started = old_cast != cast
        if cast == "slam":
            hits = getattr(boss, "slam_impacted", 0)
            old_hits = self._swap("b3_slam", hits)
            if not started and old_hits is not None and hits > old_hits:
                sound.play("heavy_land")              # 앞발이 땅을 내려침
        if cast == "dive":
            if self._rise("b3_kick", boss.dive_kicked):
                sound.play("wing_flap")
            if self._rise("b3_dive_land", boss.dive_landed):
                sound.play("heavy_land")
        if cast == "sky":
            t1, t2, t3, t4, t5, landing, end = boss._sky_times
            if started:
                sound.play("wing_flap")
            elif old_t is not None:
                for mark in (t2, t4):                 # 공중 브레스 두 번
                    if old_t < mark <= t:
                        sound.play("fire_burst")
                if old_t < landing <= t:
                    sound.play("heavy_land")

    # ---------- 기둥 · 포털 · 아이템 ----------
    def _pillars(self, pillars):
        now = {}
        for pillar in pillars:
            key = id(pillar)
            state = (pillar.hp, pillar.state)
            old = self.pillars.get(key)
            if old is not None:
                if old[1] == "stand" and state[1] == "breaking":
                    sound.play("stone_break")
                elif state[0] < old[0] and state[1] == "stand":
                    sound.play("stone_hit")
            now[key] = state
        self.pillars = now

    def _portal(self, portal):
        if self._rise("portal", portal is not None):
            sound.play("portal_open")
        if portal is not None and self._rise("portal_in", portal.entered):
            sound.play("portal_enter")

    def _items(self, items):
        landed = set()
        for item in items:
            if item.landed:
                landed.add(id(item))
                if id(item) not in self.items and "items" in self.prev:
                    sound.play("item_land")
        self.prev["items"] = True
        self.items = landed
