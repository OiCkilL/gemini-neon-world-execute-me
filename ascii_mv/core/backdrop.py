"""
全屏信息场背景引擎（Backdrop Telemetry & CRT Post-FX）：
- 左右两侧遥测信息流均等分布铺满整个舞台垂直高度 [stage_top, stage_bot)
- 精密坐标网格 + CRT 安全故障移位
"""

import math
from .canvas import C_CRIMSON, C_CYAN, C_SLATE
from .terminal import char_width


def render_backdrop(canvas, frame, chapter: dict, formula_lines: list[str] | None = None):
    mood = chapter["mood"]
    w, h = canvas.w, canvas.h
    top = 2
    bot = h - 5
    stage_h = bot - top
    if stage_h <= 4:
        return

    t = frame.t

    if mood in ("error", "exec"):
        grid_c, tick_c, side_c = (46, 16, 26), (92, 26, 46), (138, 42, 68)
    elif mood == "isolation":
        grid_c, tick_c, side_c = (18, 26, 40), (36, 50, 72), (66, 84, 110)
    elif mood in ("love", "final"):
        grid_c, tick_c, side_c = (32, 20, 46), (72, 46, 90), (134, 88, 152)
    elif mood in ("morph", "shift", "chorus1"):
        grid_c, tick_c, side_c = (20, 32, 50), (48, 72, 102), (98, 132, 174)
    else:
        grid_c, tick_c, side_c = (16, 28, 44), (38, 64, 94), (82, 122, 162)

    # 1) 全屏均匀坐标十字网格
    for y in range(top, bot):
        is_row_major = ((y - top) % 5 == 0)
        canvas.set_cell(1, y, "├" if is_row_major else "│", tick_c)
        canvas.set_cell(w - 2, y, "┤" if is_row_major else "│", tick_c)
        for x in range(14, w - 12, 14):
            if is_row_major:
                canvas.set_cell(x, y, "┼", tick_c)
            elif (y + int(t * 2)) % 3 == 0:
                canvas.set_cell(x, y, "·", grid_c)

    # 2) 左右侧边遥测均匀铺满整个垂直高度（消除下半屏空洞）
    if w >= 104:
        scroll = int(t * 3.0)
        left_stream = [
            f"CLK:{t:06.2f}s",
            f"BPM:130.0",
            f"RMS:{frame.rms:0.3f}",
            f"LOW:{frame.low:0.3f}",
            f"MID:{frame.mid:0.3f}",
            f"HI :{frame.high:0.3f}",
            f"FLX:{frame.flux:0.3f}",
            f"MEM:0x{(int(t*97)%65535):04X}",
            f"BEAT#{frame.beat_idx:03d}",
            f"THR:ACTIVE",
            f"DIM:{w}x{h}",
        ]
        n_left = min(len(left_stream), max(4, (stage_h - 2) // 3))
        step_y = max(2, (stage_h - 2) // max(1, n_left))
        for i in range(n_left):
            y = top + 1 + i * step_y
            if y >= bot - 1:
                break
            item = left_stream[(i + scroll // 6) % len(left_stream)]
            canvas.draw_text(3, y, item, side_c)

        base_formulas = formula_lines or ["WORLD.EXECUTE(ME)"]
        extra_right = [
            *base_formulas,
            f"PULSE:{frame.beat:0.2f}",
            f"B00:[{'#'*int(frame.bands[0]*5):<5}]",
            f"B04:[{'#'*int(frame.bands[4]*5):<5}]",
            f"B08:[{'#'*int(frame.bands[8]*5):<5}]",
            f"B12:[{'#'*int(frame.bands[12]*5):<5}]",
            "SYNC:LOCKED",
        ]
        n_right = min(len(extra_right), max(4, (stage_h - 2) // 3))
        step_ry = max(2, (stage_h - 2) // max(1, n_right))
        for i in range(n_right):
            y = top + 1 + i * step_ry
            if y >= bot - 1:
                break
            txt = extra_right[i]
            tw = sum(char_width(c) for c in txt)
            canvas.draw_text(max(3, w - 3 - tw), y, txt, side_c)

    for x in range(4, w - 4, 8):
        canvas.set_cell(x, top, "┬", grid_c)
        canvas.set_cell(x, bot - 1, "┴", grid_c)


def draw_formula_banner(canvas, formula: str, y: int, fg_rgb: tuple[int, int, int], bg_rgb: tuple[int, int, int] | None = None):
    canvas.draw_centered_text(y, f"[ {formula} ]", fg_rgb, bg_rgb)


def apply_crt_glitch(canvas, severity: float, seed_t: float):
    if severity <= 0.02:
        return
    w = canvas.w
    top = 2
    bot = canvas.h - 5
    noise_chars = "#$%&@!/?*~"

    for y in range(top, bot):
        h = math.sin(y * 12.9898 + math.floor(seed_t * 18.0) * 78.233) * 43758.5453
        r = h - math.floor(h)
        if r > 1.0 - severity * 0.42:
            shift = int((r - 0.5) * 14 * severity)
            if shift != 0:
                if all(c != "" and char_width(c) == 1 for c in canvas.chars[y]):
                    s_mod = shift % w
                    canvas.chars[y] = canvas.chars[y][-s_mod:] + canvas.chars[y][:-s_mod]
                    canvas.fg[y] = canvas.fg[y][-s_mod:] + canvas.fg[y][:-s_mod]
        if r < severity * 0.25:
            nx = int((r * 997.0) % max(4, w - 4)) + 2
            if canvas.chars[y][nx] == " ":
                nc = noise_chars[int(r * 100) % len(noise_chars)]
                canvas.set_cell(nx, y, nc, C_CRIMSON if int(r * 10) % 2 == 0 else C_CYAN)
