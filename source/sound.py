"""소리 한곳에서 관리하기 (나중에 소리 설정 창에서 이 함수들만 부르면 됨)

- 효과음: sound.play("knife_swish") 처럼 이름으로 재생. 파일은 sounds/ 폴더, 처음 쓸 때 한 번만 읽음
  play()는 재생 채널 번호를 돌려줌 -> 긴 소리는 sound.stop(채널)로 중간에 끊을 수 있음
- stop_all() / pause_all() / resume_all(): 효과음 전체 (맵을 바꾸거나 게임이 멈출 때)
- 배경음: sound.play_music("파일이름") / sound.stop_music()
  ensure_music(이름): 이미 그 곡이 나오고 있으면 그대로, 아니면 서서히 켬 / fade_out_music(초): 서서히 끔
- 볼륨은 0.0 ~ 1.0
  실제 크기 = 소리마다 기본 볼륨 x 종류(효과음·배경음) 볼륨 x 전체 볼륨, 음소거면 0
- 설정을 바꾸면 이미 읽어 둔 소리에도 바로 반영됨

소리 설정 창에서 쓸 함수:
    set_master_volume(v) / get_master_volume()
    set_sfx_volume(v)    / get_sfx_volume()
    set_music_volume(v)  / get_music_volume()
    set_muted(True/False) / is_muted() / toggle_muted()
    get_settings() / apply_settings(dict)   # 저장·불러오기용
"""
import ctypes
from pathlib import Path

import pico2d
import pico2d.pico2d as pico2d_core

SOUND_DIRECTORY = Path(__file__).resolve().parent.parent / "sounds"
EXTENSIONS = (".wav", ".mp3", ".ogg")
MAX_VOLUME = 128                 # pico2d(SDL_mixer) 볼륨 최댓값

# 효과음마다 기본 볼륨 (0.0 ~ 1.0). 여기 없는 소리는 1.0
SFX_BASE_VOLUME = {
    "knife_swish": 0.5,
    "boss_hit": 0.55,         # 보스가 맞을 때 (Pixabay)
    "ui_click": 0.6,          # 버튼 누를 때 (Pixabay)
    "player_hit": 0.5,        # 플레이어 피격 (Pixabay 'body drop'에서 첫 '쿵'만 자름)
    "shield_slam": 0.2,       # 보스1 방패 내려찍기 (Pixabay)
    "player_death": 0.3,      # 플레이어 사망 (Pixabay 음악을 낮추고 중간에 줄여 끝냄)
    "fireball_impact": 0.6,   # 보스3 파이어 볼 (Pixabay)
    "fire_breath": 0.45,      # 보스3 파이어 브레스 (fireball_impact를 길게 편집한 5.5초)
    "boss_dust": 0.5,         # 보스1·2가 가루가 되어 사라질 때 (Pixabay 'burst', 앞 1초가 가장 크고 서서히 줄어듦)
    "boss2_phase": 0.45,      # 보스2 2페이즈 진입 '쾅' (shield_slam + fireball_impact + 땅울림으로 만듦)
    # 아래는 sounds/tools/make_sfx.py로 있던 소리를 편집·합성해 만든 효과음 (크기는 기존 소리와 비슷하게 맞춤)
    "dash_whoosh": 0.45,
    "guard_up": 0.29,
    "guard_break": 0.36,
    "bow_release": 0.4,
    "bow_heavy": 0.6,
    "bow_charge": 0.23,
    "arrow_rain": 0.47,
    "teleport": 0.5,
    "heavy_swing": 0.69,
    "boss_charge": 0.38,
    "heavy_land": 0.33,
    "wing_flap": 0.6,
    "fire_burst": 0.4,
    "stone_hit": 0.39,
    "stone_break": 0.41,
    "portal_open": 0.33,
    "portal_enter": 0.43,
    "item_land": 0.125,
    "item_pickup": 0.19,
    "heal": 0.26,
    "bomb_throw": 0.47,
    "bomb_explode": 0.44,
    "stamina_out": 0.32,
    "ui_deny": 0.12,
    "ui_move": 0.22,
    "upgrade": 0.15,
    "unlock": 0.22,
    "reward": 0.26,
    # 발소리: 받은 녹음에서 발걸음을 잘라 만듦 (sounds/tools/make_footsteps.py), 칼 소리보다 작게
    "step_grass_1": 0.17,
    "step_grass_2": 0.17,
    "step_grass_3": 0.17,
    "step_grass_4": 0.17,
    "step_grass_run_1": 0.22,
    "step_grass_run_2": 0.22,
    "step_grass_run_3": 0.22,
    "step_grass_run_4": 0.22,
    "step_stone_1": 0.15,
    "step_stone_2": 0.15,
    "step_stone_3": 0.15,
    "step_stone_4": 0.15,
    "step_stone_run_1": 0.19,
    "step_stone_run_2": 0.19,
    "step_stone_run_3": 0.19,
    "step_stone_run_4": 0.19,
}

# 배경음마다 기본 볼륨 (0.0 ~ 1.0), 실제 크기 = 기본 볼륨 x 음악 볼륨 x 전체 볼륨
MUSIC_BASE_VOLUME = {
    "calm_music": 0.5,        # 메뉴·사망 후·강화 배경음 (Pixabay)
    "boss1_music": 0.9,       # 보스1 전투 (Pixabay, 원래 소리가 작아서 크게)
    "boss2_music": 0.45,      # 보스2 전투 (Pixabay)
    "boss3_music": 0.4,       # 보스3 전투 (Pixabay)
}

# 사운드 테스트 룸에 보여 줄 이름과 쓰는 곳 (이름 -> (표시 이름, 쓰는 곳, "sfx" 또는 "music"))
# 여기 없는 sounds/ 폴더의 파일도 테스트 룸에 파일 이름 그대로 나옴
SOUND_INFO = {
    "knife_swish": ("칼 휘두르기", "플레이어 Z 공격 · X 연속베기 (휘두를 때마다)", "sfx"),
    "boss_hit": ("보스 피격", "보스1·2·3이 맞을 때", "sfx"),
    "player_hit": ("플레이어 피격", "플레이어가 맞을 때 (죽는 한 방은 사망음만)", "sfx"),
    "shield_slam": ("방패 내려찍기", "보스1 방패 내려찍기 (방패가 땅에 닿을 때)", "sfx"),
    "player_death": ("플레이어 사망", "죽어서 사망 화면이 뜰 때", "sfx"),
    "fireball_impact": ("파이어 볼", "보스3 파이어 볼 (날아와서 폭발)", "sfx"),
    "fire_breath": ("파이어 브레스", "보스3 파이어 브레스 (5.5초)", "sfx"),
    "boss_dust": ("보스 가루 사라짐", "보스1·2가 죽어 가루가 되어 사라질 때 (한 번)", "sfx"),
    "boss2_phase": ("보스2 2페이즈 진입", "보스2가 하늘로 쏘고 기둥이 솟아오르는 순간 (2.2초)", "sfx"),
    "ui_click": ("버튼 클릭", "메뉴·창 버튼을 누를 때", "sfx"),
    "dash_whoosh": ("대쉬", "대쉬(Space) · 보스2 백스텝", "sfx"),
    "guard_up": ("막기", "막기: 하얀 막이 생길 때", "sfx"),
    "guard_break": ("막 깨짐", "막기: 막이 금 가며 깨질 때", "sfx"),
    "bow_release": ("활 쏘기", "스프레드 에로우 · 보스2 화살 · 레인 샤워", "sfx"),
    "bow_heavy": ("대궁 쏘기", "보스2 스나이핑 한 발마다", "sfx"),
    "bow_charge": ("대궁 당기기", "보스2 스나이핑 차징 (1.2초)", "sfx"),
    "arrow_rain": ("화살비", "보스2 레인 샤워 화살비 (4초)", "sfx"),
    "teleport": ("텔레포트", "보스2 기둥 위로 텔레포트", "sfx"),
    "heavy_swing": ("방패 휘두르기", "보스1 방패 휘두르기", "sfx"),
    "boss_charge": ("돌진", "보스1 돌진 시작", "sfx"),
    "heavy_land": ("무거운 착지", "보스1 점프 · 보스2 추락 · 보스3 앞발·착지", "sfx"),
    "wing_flap": ("날갯짓", "보스3 낙하 · 공중 브레스 날아오름", "sfx"),
    "fire_burst": ("공중 브레스", "보스3 공중 브레스 한 번 (1.1초)", "sfx"),
    "stone_hit": ("기둥 타격", "보스2 맵 기둥이 맞을 때", "sfx"),
    "stone_break": ("기둥 부서짐", "보스2 맵 기둥이 부서질 때", "sfx"),
    "portal_open": ("포털 열림", "보스를 잡고 포털이 나타날 때", "sfx"),
    "portal_enter": ("포털 들어감", "포털에 들어갈 때", "sfx"),
    "item_land": ("아이템 떨어짐", "물약 · 폭탄이 바닥에 떨어질 때", "sfx"),
    "item_pickup": ("아이템 줍기", "물약 · 폭탄을 주울 때", "sfx"),
    "heal": ("회복", "물약을 먹고 체력이 찰 때", "sfx"),
    "bomb_throw": ("폭탄 던지기", "D 키로 폭탄을 던질 때", "sfx"),
    "bomb_explode": ("폭탄 폭발", "폭탄이 땅에 닿아 터질 때", "sfx"),
    "stamina_out": ("지침", "스태미나를 다 써서 지쳤을 때", "sfx"),
    "ui_deny": ("안 됨", "쿨타임 중 · 폭탄 없음 · 강화 실패", "sfx"),
    "ui_move": ("메뉴 이동", "메뉴에서 방향키·마우스로 칸을 옮길 때", "sfx"),
    "upgrade": ("강화 성공", "능력치 강화 성공", "sfx"),
    "unlock": ("스킬 해방", "강화 창 스킬 탭에서 해방했을 때", "sfx"),
    "reward": ("보스 재화 획득", "보스를 잡고 '○○ 획득!'이 뜰 때", "sfx"),
    "step_grass_1": ("발소리 풀밭 걷기 1", "보스1 맵(풀밭)에서 걷기", "sfx"),
    "step_grass_2": ("발소리 풀밭 걷기 2", "보스1 맵(풀밭)에서 걷기", "sfx"),
    "step_grass_3": ("발소리 풀밭 걷기 3", "보스1 맵(풀밭)에서 걷기", "sfx"),
    "step_grass_4": ("발소리 풀밭 걷기 4", "보스1 맵(풀밭)에서 걷기", "sfx"),
    "step_grass_run_1": ("발소리 풀밭 달리기 1", "보스1 맵(풀밭)에서 달리기", "sfx"),
    "step_grass_run_2": ("발소리 풀밭 달리기 2", "보스1 맵(풀밭)에서 달리기", "sfx"),
    "step_grass_run_3": ("발소리 풀밭 달리기 3", "보스1 맵(풀밭)에서 달리기", "sfx"),
    "step_grass_run_4": ("발소리 풀밭 달리기 4", "보스1 맵(풀밭)에서 달리기", "sfx"),
    "step_stone_1": ("발소리 돌바닥 걷기 1", "보스2·3 맵(성 안 돌바닥)에서 걷기", "sfx"),
    "step_stone_2": ("발소리 돌바닥 걷기 2", "보스2·3 맵(성 안 돌바닥)에서 걷기", "sfx"),
    "step_stone_3": ("발소리 돌바닥 걷기 3", "보스2·3 맵(성 안 돌바닥)에서 걷기", "sfx"),
    "step_stone_4": ("발소리 돌바닥 걷기 4", "보스2·3 맵(성 안 돌바닥)에서 걷기", "sfx"),
    "step_stone_run_1": ("발소리 돌바닥 달리기 1", "보스2·3 맵(성 안 돌바닥)에서 달리기", "sfx"),
    "step_stone_run_2": ("발소리 돌바닥 달리기 2", "보스2·3 맵(성 안 돌바닥)에서 달리기", "sfx"),
    "step_stone_run_3": ("발소리 돌바닥 달리기 3", "보스2·3 맵(성 안 돌바닥)에서 달리기", "sfx"),
    "step_stone_run_4": ("발소리 돌바닥 달리기 4", "보스2·3 맵(성 안 돌바닥)에서 달리기", "sfx"),
    "calm_music": ("잔잔한 배경음", "메인 화면·불러오기·설정 등 메뉴, 사망 후·강화 창", "music"),
    "boss1_music": ("보스1 전투 배경음", "보스1 맵에서 싸우는 동안 (죽으면 꺼짐)", "music"),
    "boss2_music": ("보스2 전투 배경음", "보스2 맵에서 싸우는 동안 (죽으면 꺼짐)", "music"),
    "boss3_music": ("보스3 전투 배경음", "보스3 맵에서 싸우는 동안 (죽으면 꺼짐)", "music"),
}

_settings = {"master": 1.0, "sfx": 1.0, "music": 1.0, "muted": False}
_sfx = {}                        # 이름 -> pico2d Wav (못 읽으면 None)
_music = None                    # 지금 배경음 (pico2d Music)
_music_name = None
_fading_music = []               # 서서히 꺼지는 중인 곡 (다 꺼질 때까지 메모리에서 풀지 않음)
_music_base = 1.0


def _clamp(value):
    return max(0.0, min(1.0, float(value)))


def _level(kind, base):
    if _settings["muted"]:
        return 0
    return round(MAX_VOLUME * base * _settings[kind] * _settings["master"])


def _find_file(name):
    path = SOUND_DIRECTORY / name
    if path.suffix:
        return path
    for extension in EXTENSIONS:
        if path.with_suffix(extension).exists():
            return path.with_suffix(extension)
    return path


# ---------- 효과음 ----------
def load(name):
    """효과음을 미리 읽어 둔다 (첫 재생 때 끊기지 않게). 못 읽으면 None."""
    if name not in _sfx:
        try:
            wav = pico2d.load_wav(str(_find_file(name)))
            wav.set_volume(_level("sfx", SFX_BASE_VOLUME.get(name, 1.0)))
        except Exception:
            wav = None           # 소리 장치·파일이 없어도 게임은 돌아가게
        _sfx[name] = wav
    return _sfx[name]


def play(name):
    """효과음을 한 번 재생 (겹쳐 울려도 됨). 재생한 채널 번호, 못 틀었으면 None."""
    wav = load(name)
    if wav is None or _settings["muted"]:
        return None
    channel = pico2d_core.Mix_PlayChannel(-1, wav.wav, 0)
    return channel if channel >= 0 else None


def stop(channel, fade=0.15, name=None):
    """play()가 돌려준 채널을 fade초 동안 줄이며 끊는다.
    name을 주면 그 채널이 아직 그 소리를 틀고 있을 때만 끊음 (다른 소리가 채널을 이어 받았을 수 있어서)."""
    if channel is None:
        return
    if name is not None:
        wav = _sfx.get(name)
        get_chunk = getattr(pico2d_core, "Mix_GetChunk", None)
        if wav is None or (get_chunk is not None and ctypes.cast(get_chunk(channel), ctypes.c_void_p).value
                           != ctypes.cast(wav.wav, ctypes.c_void_p).value):
            return
    pico2d_core.Mix_FadeOutChannel(channel, int(fade * 1000))


NEW_SOUNDS = {"step_grass_1", "step_grass_2", "step_grass_3", "step_grass_4", "step_grass_run_1", "step_grass_run_2", "step_grass_run_3", "step_grass_run_4", "step_stone_1", "step_stone_2", "step_stone_3", "step_stone_4", "step_stone_run_1", "step_stone_run_2", "step_stone_run_3", "step_stone_run_4", "dash_whoosh", "guard_up", "guard_break", "bow_release", "bow_heavy", "bow_charge", "arrow_rain", "teleport", "heavy_swing", "boss_charge", "heavy_land", "wing_flap", "fire_burst", "stone_hit", "stone_break", "portal_open", "portal_enter", "item_land", "item_pickup", "heal", "bomb_throw", "bomb_explode", "stamina_out", "ui_deny", "ui_move", "upgrade", "unlock", "reward"}   # 사운드 테스트 룸에 '신규'로 표시

UI_SOUNDS = ("ui_click", "ui_move", "ui_deny", "upgrade", "unlock")   # 화면이 바뀌거나 게임이 멈춰도 끊지 않는 소리 (버튼을 누르자마자 화면이 바뀌므로)


def click():
    """버튼을 눌렀을 때 효과음."""
    play("ui_click")


def move():
    """메뉴에서 방향키로 고르는 칸이 바뀔 때."""
    play("ui_move")


def deny():
    """안 될 때 (쿨타임 중, 폭탄 없음, 강화·해방 실패)."""
    play("ui_deny")


def _game_channels():
    """UI 소리를 틀고 있지 않은 채널 번호들."""
    keep = {
        ctypes.cast(_sfx[name].wav, ctypes.c_void_p).value
        for name in UI_SOUNDS if _sfx.get(name) is not None
    }
    for channel in range(pico2d_core.Mix_AllocateChannels(-1)):
        chunk = ctypes.cast(pico2d_core.Mix_GetChunk(channel), ctypes.c_void_p).value
        if not (pico2d_core.Mix_Playing(channel) and chunk in keep):
            yield channel


def stop_all():
    """게임 효과음을 모두 끊음 (버튼 클릭음은 끝까지 남)."""
    for channel in _game_channels():
        pico2d_core.Mix_HaltChannel(channel)


def pause_all():
    for channel in _game_channels():
        pico2d_core.Mix_Pause(channel)


def resume_all():
    pico2d_core.Mix_Resume(-1)


_preview = {}                    # 미리 듣기용 따로 읽은 소리 (설정 창)


def preview(name, master, sfx):
    """설정 창: 아직 적용하지 않은 볼륨(전체 x 효과음, 0.0~1.0)으로 효과음을 한 번 들려줌.
    게임에서 쓰는 소리와 따로 읽어서, 적용된 볼륨은 건드리지 않는다."""
    if name not in _preview:
        try:
            _preview[name] = pico2d.load_wav(str(_find_file(name)))
        except Exception:
            _preview[name] = None
    wav = _preview[name]
    if wav is None:
        return
    level = round(MAX_VOLUME * SFX_BASE_VOLUME.get(name, 1.0) * _clamp(sfx) * _clamp(master))
    wav.set_volume(level)
    if level > 0:
        wav.play()


def set_sfx_base_volume(name, volume):
    """소리 하나의 기본 볼륨 (소리끼리 크기 맞출 때)."""
    SFX_BASE_VOLUME[name] = _clamp(volume)
    _apply_volumes()


# ---------- 배경음 ----------
def play_music(name, volume=None, repeat=True, fade_in=0.0):
    """배경음을 바꿔 튼다. volume: 이 곡의 기본 볼륨 (없으면 MUSIC_BASE_VOLUME), fade_in: 서서히 커지는 시간(초)."""
    global _music, _music_base, _music_name
    stop_music()
    pico2d_core.Mix_HaltMusic()   # 서서히 꺼지는 중인 곡도 끊음 (안 그러면 새 곡을 틀 때 다 꺼질 때까지 멈춤)
    try:
        _music = pico2d.load_music(str(_find_file(name)))
    except Exception:
        _music = None
        return
    _music_base = _clamp(MUSIC_BASE_VOLUME.get(name, 1.0) if volume is None else volume)
    _music_name = name
    _music.set_volume(_level("music", _music_base))
    loops = -1 if repeat else 1
    if fade_in > 0:
        pico2d_core.Mix_FadeInMusic(_music.music, loops, int(fade_in * 1000))
    else:
        pico2d_core.Mix_PlayMusic(_music.music, loops)


def ensure_music(name, fade_in=1.5):
    """그 곡이 이미 나오고 있으면 그대로 두고(화면을 옮겨도 끊기지 않게), 아니면 서서히 켬."""
    if music_playing(name):
        return
    play_music(name, fade_in=fade_in)


def fade_out_music(seconds=1.0):
    """지금 배경음을 서서히 끔."""
    global _music, _music_name
    if _music is None:
        return
    pico2d_core.Mix_FadeOutMusic(int(seconds * 1000))
    _fading_music.append(_music)
    del _fading_music[:-2]
    _music = None
    _music_name = None


def stop_music():
    global _music, _music_name
    if _music is not None:
        _music.stop()
    _music = None
    _music_name = None


def music_playing(name=None):
    """배경음이 나오는 중인지 (서서히 꺼지는 중이면 아님)."""
    playing = _music is not None and bool(pico2d_core.Mix_PlayingMusic())
    return playing and (name is None or name == _music_name)


# ---------- 사운드 테스트 룸 ----------
def sound_list():
    """[(이름, 표시 이름, 쓰는 곳, 종류)]: SOUND_INFO 순서, 그다음 설명이 없는 sounds/ 폴더 파일."""
    entries = []
    for name, (label, usage, kind) in SOUND_INFO.items():
        if _find_file(name).exists():
            entries.append((name, label, usage, kind))
    known = {entry[0] for entry in entries}
    if SOUND_DIRECTORY.exists():
        for path in sorted(SOUND_DIRECTORY.iterdir()):
            if path.suffix.lower() in EXTENSIONS and path.stem not in known:
                entries.append((path.stem, path.stem, "(설명 없음, sound.py의 SOUND_INFO에 적으면 나옴)", "sfx"))
                known.add(path.stem)
    return entries


VOLUME_TAGS = {"sfx": ("전체 볼륨", "일반 효과음"), "music": ("전체 볼륨", "음악")}


def volume_tags(name):
    """이 소리 크기에 영향을 주는 설정 창 볼륨 이름들."""
    kind = SOUND_INFO.get(name, (None, None, "sfx"))[2]
    return VOLUME_TAGS[kind]


def base_volume(name):
    if SOUND_INFO.get(name, (0, 0, "sfx"))[2] == "music":
        return MUSIC_BASE_VOLUME.get(name, 1.0)
    return SFX_BASE_VOLUME.get(name, 1.0)


def file_name(name):
    return _find_file(name).name


def length(name):
    """소리 길이 (초). 못 읽으면 None."""
    if SOUND_INFO.get(name, (0, 0, "sfx"))[2] == "music":
        try:
            music = pico2d.load_music(str(_find_file(name)))
            seconds = pico2d_core.Mix_MusicDuration(music.music)
            return seconds if seconds > 0 else None
        except Exception:
            return None
    wav = load(name)
    if wav is None:
        return None
    frequency, audio_format, channels = ctypes.c_int(), ctypes.c_uint16(), ctypes.c_int()
    if not pico2d_core.Mix_QuerySpec(ctypes.byref(frequency), ctypes.byref(audio_format), ctypes.byref(channels)):
        return None
    bytes_per_frame = (audio_format.value & 0xFF) // 8 * channels.value
    return wav.wav.contents.alen / bytes_per_frame / frequency.value


def is_playing(channel, name):
    """play()가 돌려준 채널이 아직 그 소리를 틀고 있는지."""
    wav = _sfx.get(name)
    if channel is None or wav is None or not pico2d_core.Mix_Playing(channel):
        return False
    chunk = ctypes.cast(pico2d_core.Mix_GetChunk(channel), ctypes.c_void_p).value
    return chunk == ctypes.cast(wav.wav, ctypes.c_void_p).value


def pause_music():
    if _music is not None:
        _music.pause()


def resume_music():
    if _music is not None:
        _music.resume()


# ---------- 설정 ----------
def _apply_volumes():
    for name, wav in _sfx.items():
        if wav is not None:
            wav.set_volume(_level("sfx", SFX_BASE_VOLUME.get(name, 1.0)))
    if _music is not None:
        _music.set_volume(_level("music", _music_base))


def set_master_volume(volume):
    _settings["master"] = _clamp(volume)
    _apply_volumes()


def get_master_volume():
    return _settings["master"]


def set_sfx_volume(volume):
    _settings["sfx"] = _clamp(volume)
    _apply_volumes()


def get_sfx_volume():
    return _settings["sfx"]


def set_music_volume(volume):
    _settings["music"] = _clamp(volume)
    _apply_volumes()


def get_music_volume():
    return _settings["music"]


def set_muted(muted):
    _settings["muted"] = bool(muted)
    _apply_volumes()


def is_muted():
    return _settings["muted"]


def toggle_muted():
    set_muted(not _settings["muted"])
    return _settings["muted"]


def get_settings():
    """지금 설정을 dict로 (파일에 저장할 때)."""
    return dict(_settings)


def apply_settings(settings):
    """저장해 둔 설정을 한 번에 적용. 없는 값은 그대로 둠."""
    for key in ("master", "sfx", "music"):
        if key in settings:
            _settings[key] = _clamp(settings[key])
    if "muted" in settings:
        _settings["muted"] = bool(settings["muted"])
    _apply_volumes()
