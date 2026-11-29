"""저장 파일 읽기·쓰기 (저장 칸 3개, 칸마다 JSON 파일 하나)

파일: 프로젝트 폴더/saves/slot1.json ~ slot3.json
내용 (load_mode의 정보 창이 이 키들을 읽음):
    {
        "version": 1,
        "saved_at": "2026-11-28 21:30",     # 저장 시간 (화면에 그대로 보여 줌)
        "cleared_bosses": ["보스 1"],        # 깬 보스 이름
        "levels": {"hp": 3, "atk": 2},       # 능력치 강화 레벨
        "gold": 1234,                        # 보유 골드
        "special": 0,                        # 특수 재화
        "skills": ["combo_slash"],           # 가진 스킬
        "map": "boss2",                      # 마지막에 있던 맵
        "unlocked": ["boss1", "boss2"]       # 보스 선택 화면에서 고를 수 있는 맵 (포털을 타면 다음 보스가 열림)
    }
값이 늘어나면 dict에 키만 더하면 된다 (읽을 때 없는 키는 기본값으로 다룸).
"""
import json
import time
from pathlib import Path

SAVE_DIRECTORY = Path(__file__).resolve().parent.parent / "saves"
SLOT_COUNT = 3
SAVE_VERSION = 1


def slot_path(slot):
    return SAVE_DIRECTORY / f"slot{slot + 1}.json"


def now_text():
    return time.strftime("%Y-%m-%d %H:%M")


def read_slot(slot):
    """저장 칸 하나 (없거나 깨졌으면 None)."""
    try:
        with open(slot_path(slot), encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def read_slots():
    return [read_slot(slot) for slot in range(SLOT_COUNT)]


def write_slot(slot, data):
    """저장 칸에 쓴다. 쓰는 도중 꺼져도 원래 파일이 깨지지 않게 임시 파일에 쓰고 바꿔 끼움."""
    SAVE_DIRECTORY.mkdir(parents=True, exist_ok=True)
    data = dict(data, version=SAVE_VERSION, saved_at=now_text())
    path = slot_path(slot)
    temporary = path.with_suffix(".tmp")
    with open(temporary, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
    temporary.replace(path)
    return data


def delete_slot(slot):
    try:
        slot_path(slot).unlink()
    except FileNotFoundError:
        pass
