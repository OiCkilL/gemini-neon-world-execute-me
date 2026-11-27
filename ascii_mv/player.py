#!/usr/bin/env python3
"""
world.execute(me); — 纯终端 ASCII 字符动画 MV 主播放器（AI 第一人称视角）
精简顶部/底部 UI 把最大空间留给饱满的主舞台、公式遥测背景与经典像素视觉。
"""

import argparse
import bisect
import json
import os
import sys
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(BASE_DIR)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from ascii_mv.core.audio import SUPPORTED_BACKENDS, AudioClock
from ascii_mv.core.backdrop import render_backdrop
from ascii_mv.core.canvas import (
    C_CRIMSON, C_ECYAN, C_GOLD, C_MUTED, C_ROSE, C_SLATE, C_VOID, C_WHITE,
    BrailleCanvas, Canvas, clamp,
)
from ascii_mv.core.spectrum import SpectrumReader
from ascii_mv.core.terminal import TerminalController, display_width, truncate_to_width
from ascii_mv.scenes import get_formula_telemetry, render_scene

SPECTRUM_BARS = " ▁▂▃▄▅▆▇█"
ACT_JUMPS = {"1": 0.0, "2": 29.71, "3": 74.05, "4": 118.33, "5": 162.63}
AUDIO_EXTS = (".mp3", ".flac", ".wav", ".m4a", ".ogg")


def resolve_audio_path(cli_audio: str | None = None) -> str | None:
    """按 CLI 参数 -> 环境变量 -> audio/ -> 根目录 -> reference/ 顺序自动查找本地音频"""
    candidates_direct = [cli_audio, os.environ.get("WEM_AUDIO")]
    for p in candidates_direct:
        if p and os.path.isfile(p):
            return os.path.abspath(p)

    search_dirs = [
        os.path.join(ROOT_DIR, "audio"),
        ROOT_DIR,
        os.path.join(ROOT_DIR, "reference"),
    ]
    for d in search_dirs:
        if not os.path.isdir(d):
            continue
        files = sorted(
            f for f in os.listdir(d)
            if os.path.isfile(os.path.join(d, f)) and f.lower().endswith(AUDIO_EXTS)
        )
        if not files:
            continue
        preferred = [
            f for f in files
            if any(k in f.lower() for k in ("world", "execute", "mili"))
        ]
        chosen = preferred[0] if preferred else files[0]
        return os.path.join(d, chosen)
    return None


def format_mmss(sec: float) -> str:
    s = max(0, int(sec))
    return f"{s // 60:02d}:{s % 60:02d}"


class LyricBook:
    def __init__(self, json_path: str):
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.chapters = data["chapters"]
        self.lyrics = data["lyrics"]
        self._times = [item["time"] for item in self.lyrics]

    def chapter_at(self, t: float) -> dict:
        for ch in self.chapters:
            if ch["start"] <= t < ch["end"]:
                return ch
        return self.chapters[-1]

    def lyric_at(self, t: float) -> dict | None:
        idx = bisect.bisect_right(self._times, t) - 1
        if idx < 0:
            return None
        item = self.lyrics[idx]
        if t <= item["end"]:
            return item
        return None


def mood_accent(mood: str) -> tuple[tuple[int, int, int], tuple[int, int, int]]:
    if mood in ("error", "exec"):
        return (12, 4, 8), C_CRIMSON
    if mood == "isolation":
        return (5, 8, 14), C_SLATE
    if mood in ("love", "final"):
        return (9, 7, 18), C_ROSE
    if mood in ("morph", "shift", "chorus1"):
        return (7, 11, 22), C_GOLD
    return C_VOID, C_ECYAN


def draw_chrome(
    canvas: Canvas,
    frame,
    chapter: dict,
    lyric: dict | None,
    playing: bool,
    muted: bool,
    duration: float,
    no_audio: bool = False,
    show_lyrics: bool = True,
):
    w, h = canvas.w, canvas.h
    mood = chapter["mood"]
    _, accent = mood_accent(mood)

    # 1) 顶部极简单行状态栏 (y=0)：左英文乐章码，中微缩频谱，右纯英文系统态（右上角不放中文）
    eng_title = chapter["title"].split("·")[-1].strip() if "·" in chapter["title"] else chapter["title"]
    canvas.draw_text(1, 0, f" [{chapter['id'].upper()}] {eng_title}", accent)

    spec_str = "".join(SPECTRUM_BARS[min(8, int(b * 8.9))] for b in frame.bands)
    spec_col = C_CRIMSON if mood in ("error", "exec") else (C_SLATE if mood == "isolation" else C_ECYAN)
    canvas.draw_centered_text(0, spec_str, spec_col)

    if playing:
        state_lbl = "RUN/SILENT" if no_audio else "RUN"
    else:
        state_lbl = "PAUSE"
    if muted and not no_audio:
        state_lbl += "/MUTE"
    right_txt = f"{state_lbl} | {int(round(frame.hr_bpm)):3d}BPM | {frame.t:05.1f}s "
    rw = display_width(right_txt)
    if rw < w // 2 - 10:
        canvas.draw_text(w - rw - 1, 0, right_txt, C_MUTED)

    line_col = (52, 20, 32) if mood in ("error", "exec") else (28, 38, 56)
    for x in range(w):
        canvas.set_cell(x, 1, "─", line_col)
        canvas.set_cell(x, h - 5, "─", line_col)

    # 2) 底部独立稳定中英双语字幕区 (h-4 英文, h-3 中文)，可通过 L 键或 --no-lyrics 隐藏
    if show_lyrics and lyric:
        en_trim = truncate_to_width(lyric["en"], w - 4)
        zh_trim = truncate_to_width(lyric["zh"], w - 4)
        zh_col = C_CRIMSON if mood in ("error", "exec") else (C_MUTED if mood == "isolation" else C_GOLD)
        if en_trim:
            canvas.draw_centered_text(h - 4, en_trim, C_WHITE)
        if zh_trim:
            canvas.draw_centered_text(h - 3, zh_trim, zh_col)

    # 3) 极细底部进度条 (h-2) 与纯英文操作快捷键栏 (h-1，控制在 80 列以内)
    time_txt = f" {format_mmss(frame.t)}/{format_mmss(duration)} "
    bar_len = max(10, w - len(time_txt) - 6)
    ratio = clamp(frame.t / max(1.0, duration), 0.0, 1.0)
    fill_n = int(bar_len * ratio)
    bar_str = "━" * fill_n + "●" + "─" * max(0, bar_len - fill_n - 1)
    canvas.draw_text(2, h - 2, bar_str, accent)
    canvas.draw_text(2 + len(bar_str) + 1, h - 2, time_txt, C_WHITE)

    help_txt = "[Space] Play [←/→] ±5s [1-5] Act [L] Lyrics [R] Reset [M] Mute [Q] Quit"
    canvas.draw_centered_text(h - 1, truncate_to_width(help_txt, w - 2), C_MUTED)


def render_single_frame(
    w: int,
    h: int,
    t: float,
    spec: SpectrumReader,
    book: LyricBook,
    playing: bool = True,
    muted: bool = False,
    no_audio: bool = False,
    show_lyrics: bool = True,
) -> Canvas:
    canvas = Canvas(w, h)
    # 关键修复：stage_top=2, stage_bot=h-5, stage_h = h - 7，BrailleCanvas 严丝合缝铺满全舞台
    braille = BrailleCanvas(w, max(10, h - 7))
    frame = spec.sample(t)
    chapter = book.chapter_at(t)
    lyric = book.lyric_at(t)
    bg_col, _ = mood_accent(chapter["mood"])
    canvas.clear(bg_col)
    render_backdrop(canvas, frame, chapter, get_formula_telemetry(frame))
    render_scene(canvas, braille, frame, chapter["id"])
    draw_chrome(
        canvas,
        frame,
        chapter,
        lyric,
        playing,
        muted,
        spec.duration,
        no_audio=no_audio,
        show_lyrics=show_lyrics,
    )
    return canvas


def main():
    parser = argparse.ArgumentParser(description="world.execute(me); 跨平台终端 ASCII 动画 MV")
    parser.add_argument("--start", type=float, default=0.0, help="起始播放时间（秒）")
    parser.add_argument("--audio", type=str, default=None, help="指定伴奏音频路径（默认自动扫描 audio/ 目录）")
    parser.add_argument("--backend", choices=SUPPORTED_BACKENDS, default="auto", help="指定音频后端（默认自动探测）")
    parser.add_argument("--no-audio", action="store_true", help="纯视觉时钟模式（不播放声音）")
    parser.add_argument("--no-lyrics", action="store_true", help="默认隐藏底部双语歌词（播放中可按 L 切换）")
    parser.add_argument("--paused", action="store_true", help="启动后暂停在首帧等待按空格")
    args = parser.parse_args()

    audio_path = None if args.no_audio else resolve_audio_path(args.audio)
    clock_bin = os.path.join(BASE_DIR, "bin", "audio_clock")
    spec_path = os.path.join(BASE_DIR, "data", "spectrum.bin")
    lyrics_path = os.path.join(BASE_DIR, "data", "lyrics.json")

    spec = SpectrumReader(spec_path)
    book = LyricBook(lyrics_path)
    term = TerminalController()
    clock = AudioClock(
        mp3_path=audio_path,
        clock_bin=clock_bin,
        duration_fallback=spec.duration,
        no_audio=args.no_audio or (audio_path is None),
        backend=args.backend,
    )

    w, h = term.get_size()
    canvas = Canvas(w, h)
    braille = BrailleCanvas(w, max(10, h - 7))
    show_lyrics = not args.no_lyrics

    try:
        term.enter()
        clock.start(start_sec=args.start, autoplay=not args.paused)

        target_dt = 1.0 / 30.0
        while True:
            loop_start = time.monotonic()

            resized, nw, nh = term.check_resize(w, h)
            if resized:
                w, h = nw, nh
                canvas = Canvas(w, h)
                braille = BrailleCanvas(w, max(10, h - 7))

            key = term.poll_key()
            if key:
                low_k = key.lower() if len(key) == 1 else key
                if low_k in ("q", "ESC"):
                    break
                elif key == " ":
                    clock.toggle_play()
                elif key == "LEFT":
                    clock.seek_delta(-5.0)
                elif key == "RIGHT":
                    clock.seek_delta(5.0)
                elif low_k == "l":
                    show_lyrics = not show_lyrics
                elif low_k == "r":
                    clock.seek(0.0)
                    clock.play()
                elif low_k == "m":
                    clock.toggle_mute()
                elif key in ACT_JUMPS:
                    clock.seek(ACT_JUMPS[key])
                    if not clock.playing:
                        clock.play()

            t = clock.current_time()
            frame = spec.sample(t)
            chapter = book.chapter_at(t)
            lyric = book.lyric_at(t)
            bg_col, _ = mood_accent(chapter["mood"])

            canvas.clear(bg_col)
            render_backdrop(canvas, frame, chapter, get_formula_telemetry(frame))
            render_scene(canvas, braille, frame, chapter["id"])
            draw_chrome(
                canvas,
                frame,
                chapter,
                lyric,
                clock.playing,
                clock.muted,
                clock.duration,
                no_audio=clock.no_audio,
                show_lyrics=show_lyrics,
            )

            term.write_frame(canvas.render_ansi())

            elapsed = time.monotonic() - loop_start
            if elapsed < target_dt:
                time.sleep(target_dt - elapsed)
    except KeyboardInterrupt:
        pass
    finally:
        clock.close()
        term.leave()


if __name__ == "__main__":
    main()
