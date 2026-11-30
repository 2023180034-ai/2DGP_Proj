"""게임 설정 (화면·소리) 저장과 적용

파일: 프로젝트 폴더/saves/settings.json (저장 파일과 같이 .gitignore로 커밋에서 빠짐)
    {"fullscreen": false, "resolution": [1280, 720], "master": 100, "music": 100, "sfx": 100, "debug": false}
- resolution: 창 모드일 때 창 크기. 게임 화면은 늘 1920x1080 기준으로 그리고 창 크기에 맞춰 늘이고 줄임
- master / music / sfx: 0~100 (sound.py의 전체·배경음·효과음(일반 효과음) 볼륨)
- debug: 디버그 모드. 켜야만 개발용 키(F1~F7, M, 1·2·3)가 동작

    settings.apply_saved()      # 게임을 켤 때 (저장된 설정이 없으면 화면은 그대로 둠)
    settings.current()          # 지금 적용된 설정 (dict 복사본)
    settings.apply_and_save(d)  # 설정 창 '적용'
    settings.debug_mode()       # 디버그 모드가 켜져 있는지
"""
import json
from pathlib import Path

import pico2d.pico2d as pico2d_core

import sound

SETTINGS_PATH = Path(__file__).resolve().parent.parent / "saves" / "settings.json"
RESOLUTIONS = [(1920, 1080), (1280, 720), (800, 600)]
DEFAULTS = {
    "fullscreen": False,
    "resolution": list(RESOLUTIONS[0]),
    "master": 100,
    "music": 100,
    "sfx": 100,
    "debug": False,
}

_current = dict(DEFAULTS)


def _clean(data):
    result = dict(DEFAULTS)
    if isinstance(data, dict):
        result["fullscreen"] = bool(data.get("fullscreen", result["fullscreen"]))
        result["debug"] = bool(data.get("debug", result["debug"]))
        resolution = data.get("resolution")
        if isinstance(resolution, (list, tuple)) and tuple(resolution) in RESOLUTIONS:
            result["resolution"] = list(resolution)
        for key in ("master", "music", "sfx"):
            try:
                result[key] = max(0, min(100, int(data.get(key, result[key]))))
            except (TypeError, ValueError):
                pass
    return result


def load():
    try:
        with open(SETTINGS_PATH, encoding="utf-8") as file:
            return _clean(json.load(file))
    except (OSError, ValueError):
        return None


def save(data):
    SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    temporary = SETTINGS_PATH.with_suffix(".tmp")
    with open(temporary, "w", encoding="utf-8") as file:
        json.dump(_clean(data), file, ensure_ascii=False, indent=2)
    temporary.replace(SETTINGS_PATH)


def debug_mode():
    """디버그 모드: 켜져 있어야 개발용 키(F1~F7, M, 1·2·3)를 쓸 수 있음."""
    return _current["debug"]


def current():
    return dict(_current, resolution=list(_current["resolution"]))


# ---------- 적용 ----------
def apply_sound(data):
    sound.set_master_volume(data["master"] / 100)
    sound.set_music_volume(data["music"] / 100)
    sound.set_sfx_volume(data["sfx"] / 100)


def apply_display(data):
    window = pico2d_core.window
    if window is None:
        return
    if data["fullscreen"]:
        # 모니터 해상도 그대로 꽉 채움 (게임 화면은 비율을 지키며 늘어남)
        pico2d_core.SDL_SetWindowFullscreen(window, pico2d_core.SDL_WINDOW_FULLSCREEN_DESKTOP)
        return
    pico2d_core.SDL_SetWindowFullscreen(window, 0)
    pico2d_core.SDL_RestoreWindow(window)
    width, height = data["resolution"]
    desktop = pico2d_core.SDL_DisplayMode()
    if pico2d_core.SDL_GetDesktopDisplayMode(0, desktop) == 0 and (
        width >= desktop.w or height >= desktop.h
    ):
        # 모니터보다 크거나 같으면 창이 화면 밖으로 나가므로 최대화로 대신함
        pico2d_core.SDL_MaximizeWindow(window)
        return
    pico2d_core.SDL_SetWindowSize(window, width, height)
    centered = pico2d_core.SDL_WINDOWPOS_CENTERED
    pico2d_core.SDL_SetWindowPosition(window, centered, centered)


def apply(data, display=True):
    global _current
    _current = _clean(data)
    apply_sound(_current)
    if display:
        apply_display(_current)


def apply_and_save(data):
    apply(data)
    save(_current)


def apply_saved():
    """게임을 켤 때. 저장된 설정이 없으면 소리만 기본값, 화면은 처음 그대로(최대화된 창)."""
    data = load()
    if data is None:
        apply(DEFAULTS, display=False)
    else:
        apply(data)
