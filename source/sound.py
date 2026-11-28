"""소리 한곳에서 관리하기 (나중에 소리 설정 창에서 이 함수들만 부르면 됨)

- 효과음: sound.play("knife_swish") 처럼 이름으로 재생. 파일은 sounds/ 폴더, 처음 쓸 때 한 번만 읽음
  play()는 재생 채널 번호를 돌려줌 -> 긴 소리는 sound.stop(채널)로 중간에 끊을 수 있음
- stop_all() / pause_all() / resume_all(): 효과음 전체 (맵을 바꾸거나 게임이 멈출 때)
- 배경음: sound.play_music("파일이름") / sound.stop_music()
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
    "fireball_impact": 0.6,   # 보스3 파이어 볼 (Pixabay)
    "fire_breath": 0.45,      # 보스3 파이어 브레스 (fireball_impact를 길게 편집한 5.5초)
}

_settings = {"master": 1.0, "sfx": 1.0, "music": 1.0, "muted": False}
_sfx = {}                        # 이름 -> pico2d Wav (못 읽으면 None)
_music = None                    # 지금 배경음 (pico2d Music)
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


def stop_all():
    pico2d_core.Mix_HaltChannel(-1)


def pause_all():
    pico2d_core.Mix_Pause(-1)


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
def play_music(name, volume=1.0, repeat=True):
    """배경음을 바꿔 튼다. volume은 이 곡의 기본 볼륨."""
    global _music, _music_base
    stop_music()
    try:
        _music = pico2d.load_music(str(_find_file(name)))
    except Exception:
        _music = None
        return
    _music_base = _clamp(volume)
    _music.set_volume(_level("music", _music_base))
    if repeat:
        _music.repeat_play()
    else:
        _music.play()


def stop_music():
    global _music
    if _music is not None:
        _music.stop()
    _music = None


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
