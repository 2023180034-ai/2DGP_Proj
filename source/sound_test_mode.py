"""사운드 테스트 룸 (메인 화면에서 F2 키): 지금까지 넣은 효과음·음악을 하나씩 들어 보는 창

- 줄마다: 이름 / 파일 이름·쓰는 곳 / 길이·영향받는 볼륨(설정 창) / [재생] (재생 중이면 [정지])
- 목록은 sound.SOUND_INFO + sounds/ 폴더의 파일 (설명이 없는 새 파일도 자동으로 나옴)
- 소리 크기는 설정 창에서 적용한 볼륨 그대로 (게임에서 들리는 크기)
- 목록이 길면 마우스 휠로 위아래 이동, 왼쪽 아래 '뒤로가기'(또는 ESC), 오른쪽 아래 '모두 정지'
"""
import pico2d
import pico2d.pico2d as pico2d_core

import game_framework
import sound
from load_mode import (
    BACK_BOX, BACKGROUND, BOLD_FONT, DISABLED_TEXT, FONT, GOLD, GREY, SOFT, WHITE,
    _box, _inside, _text_width,
)

SCREEN_W, SCREEN_H = game_framework.SCREEN_WIDTH, game_framework.SCREEN_HEIGHT
TITLE_Y = 990
VIEW = (200, 170, 1720, 910)
LIST_LEFT, LIST_RIGHT = 240, 1680
ROW_H, ROW_GAP = 116, 14
NAME_X = 280
INFO_X = 640
LENGTH_RIGHT = 1440
PLAY_W, PLAY_H = 170, 62
STOP_ALL_BOX = (1618, 36, 1838, 110)
WHEEL_STEP = 70


class SoundTestMode(game_framework.Mode):
    def enter(self):
        self.background = pico2d.load_image(str(BACKGROUND))
        self.font_title = pico2d.load_font(BOLD_FONT, 72)
        self.font_name = pico2d.load_font(BOLD_FONT, 36)
        self.font_info = pico2d.load_font(FONT, 26)
        self.font_button = pico2d.load_font(BOLD_FONT, 34)
        self.entries = sound.sound_list()      # [(이름, 표시 이름, 쓰는 곳, 종류)]
        self.channels = {}                     # 이름 -> 재생 채널
        self.scroll = 0.0
        self.hover = None
        sound.fade_out_music(0.3)             # 소리를 하나씩 들을 수 있게 메뉴 배경음은 끔

    def exit(self):
        sound.stop_all()
        sound.stop_music()

    # ---------- 배치 ----------
    def row_box(self, index):
        top = VIEW[3] + self.scroll - index * (ROW_H + ROW_GAP)
        return LIST_LEFT, top - ROW_H, LIST_RIGHT, top

    @staticmethod
    def play_box(row):
        y = (row[1] + row[3]) / 2
        return LIST_RIGHT - 30 - PLAY_W, y - PLAY_H / 2, LIST_RIGHT - 30, y + PLAY_H / 2

    @property
    def max_scroll(self):
        content = len(self.entries) * (ROW_H + ROW_GAP) - ROW_GAP
        return max(0.0, content - (VIEW[3] - VIEW[1]))

    @staticmethod
    def _visible(row):
        return row[1] >= VIEW[1] - 1 and row[3] <= VIEW[3] + 1

    def is_playing(self, name, kind):
        if kind == "music":
            return sound.music_playing(name)
        return sound.is_playing(self.channels.get(name), name)

    def _thing_at(self, x, y):
        if _inside(BACK_BOX, x, y):
            return "back"
        if _inside(STOP_ALL_BOX, x, y):
            return "stop_all"
        if not _inside(VIEW, x, y):
            return None
        for index in range(len(self.entries)):
            row = self.row_box(index)
            if self._visible(row) and _inside(self.play_box(row), x, y):
                return ("play", index)
        return None

    # ---------- 입력 ----------
    def handle_event(self, event):
        if event.type == pico2d.SDL_KEYDOWN and event.key == pico2d.SDLK_ESCAPE:
            game_framework.pop_mode()
        elif event.type == pico2d.SDL_MOUSEWHEEL:
            self.scroll = max(0.0, min(self.max_scroll, self.scroll - event.y * WHEEL_STEP))
        elif event.type in (pico2d.SDL_MOUSEMOTION, pico2d.SDL_MOUSEBUTTONDOWN):
            thing = self._thing_at(event.x, SCREEN_H - 1 - event.y)
            if thing is not None and thing != self.hover and event.type == pico2d.SDL_MOUSEMOTION:
                sound.move()                    # 마우스로 다른 칸·버튼에 올림: 방향키와 같은 소리
            self.hover = thing
            if event.type != pico2d.SDL_MOUSEBUTTONDOWN or thing is None:
                return
            if thing == "back":
                sound.click()
                game_framework.pop_mode()
            elif thing == "stop_all":
                sound.click()
                sound.stop_all()
                sound.stop_music()
            else:
                self.toggle(thing[1])

    def toggle(self, index):
        name, _label, _usage, kind = self.entries[index]
        if self.is_playing(name, kind):
            if kind == "music":
                sound.stop_music()
            else:
                sound.stop(self.channels.pop(name, None), fade=0.1, name=name)
        elif kind == "music":
            sound.play_music(name, repeat=False)
        else:
            self.channels[name] = sound.play(name)

    # ---------- 그리기 ----------
    def draw(self):
        self.background.draw_to_origin(0, 0, SCREEN_W, SCREEN_H)
        pico2d_core.SDL_SetRenderDrawBlendMode(
            pico2d_core.renderer, pico2d_core.SDL_BLENDMODE_BLEND
        )
        title = "사운드 테스트"
        width = _text_width(self.font_title, title)
        self.font_title.draw(SCREEN_W / 2 - width / 2, TITLE_Y, title, WHITE)
        pico2d.draw_rectangle(SCREEN_W / 2 - 300, TITLE_Y - 58, SCREEN_W / 2 + 300, TITLE_Y - 57, *GOLD, 120, True)
        if not self.entries:
            text = "sounds 폴더에 소리가 없어요"
            width = _text_width(self.font_name, text)
            self.font_name.draw(SCREEN_W / 2 - width / 2, SCREEN_H / 2, text, GREY)
        for index, entry in enumerate(self.entries):
            row = self.row_box(index)
            if self._visible(row):
                self._draw_row(index, entry, row)
        self._draw_scrollbar()
        self._draw_button(BACK_BOX, "뒤로가기", True, self.hover == "back")
        self._draw_button(STOP_ALL_BOX, "모두 정지", True, self.hover == "stop_all")

    def _draw_row(self, index, entry, row):
        name, label, usage, kind = entry
        playing = self.is_playing(name, kind)
        _box(row, GOLD if playing else (150, 150, 160), fill_alpha=160, thickness=2 + (1 if playing else 0))
        y = (row[1] + row[3]) / 2
        self.font_name.draw(NAME_X, y, label, GOLD if playing else WHITE)
        if name in sound.NEW_SOUNDS:            # 새로 만든 효과음: 이름 위에 '신규'
            text = "신규"
            width = _text_width(self.font_info, text)
            left = NAME_X + _text_width(self.font_name, label) + 14   # 이름 바로 오른쪽
            pico2d.draw_rectangle(left, y - 17, left + width + 20, y + 17, 200, 70, 60, 255, True)
            self.font_info.draw(left + 10, y, text, WHITE)
        # 세 줄: 파일 이름 / 쓰는 곳 / 영향받는 설정 창 볼륨과 소리 자체의 기본 크기
        self.font_info.draw(INFO_X, y + 32, sound.file_name(name), SOFT)
        self.font_info.draw(INFO_X, y, usage, GREY)
        tags = " × ".join(sound.volume_tags(name)) + f"   (기본 {sound.base_volume(name):g})"
        self.font_info.draw(INFO_X, y - 32, tags, (210, 180, 110))
        seconds = sound.length(name)
        if seconds is not None:
            text = f"{seconds:.1f}초"
            width = _text_width(self.font_info, text)
            self.font_info.draw(LENGTH_RIGHT - width, y, text, SOFT)
        label = "정지" if playing else "재생"
        self._draw_button(self.play_box(row), label, True, self.hover == ("play", index) or playing)

    def _draw_scrollbar(self):
        max_scroll = self.max_scroll
        if max_scroll <= 0:
            return
        track = (LIST_RIGHT + 16, VIEW[1], LIST_RIGHT + 26, VIEW[3])
        pico2d.draw_rectangle(*track, 70, 70, 78, 200, True)
        view_h = VIEW[3] - VIEW[1]
        thumb_h = view_h * view_h / (view_h + max_scroll)
        top = VIEW[3] - (view_h - thumb_h) * self.scroll / max_scroll
        pico2d.draw_rectangle(track[0], top - thumb_h, track[2], top, *GOLD, 220, True)

    def _draw_button(self, box, label, enabled, highlighted):
        if not enabled:
            color = DISABLED_TEXT
            _box(box, GREY, fill_alpha=150)
        else:
            color = GOLD if highlighted else WHITE
            _box(box, color, fill_alpha=170)
        left, bottom, right, top = box
        width = _text_width(self.font_button, label)
        self.font_button.draw((left + right) / 2 - width / 2, (bottom + top) / 2, label, color)
