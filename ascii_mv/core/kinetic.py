"""
歌词语义动态排版引擎 (Kinetic Typography)：
1. Half-Block (▀/▄/█) 3 行高锐利紧凑像素字形，保留经典像素质感同时体积轻盈。
2. 兼容 PIXEL_FONT_5 (5 行) 与 PIXEL_FONT_7 (7 行) 严格 scale=1 输出。
3. 超过 30 种逐字级/像素级歌词语义动效，根据节奏与时间戳动态演化。
"""

import math
from .canvas import (
    C_CRIMSON, C_CYAN, C_DIM, C_ECYAN, C_GOLD, C_MUTED, C_ROSE, C_SLATE, C_VIOLET, C_VOID, C_WHITE,
    PIXEL_FONT_5, PIXEL_FONT_7, Canvas, clamp, ease_out_back, ease_out_cubic, lerp, lerp_rgb, scale_rgb,
)


def _build_halfblock_glyph(rows_5: list[str]) -> list[str]:
    """将 5 行像素字形垂直折叠为 3 行高 Half-Block（▀/▄/█）"""
    gw = len(rows_5[0])
    out = []
    pairs = ((0, 1), (2, 3), (4, None))
    for r_top, r_bot in pairs:
        line_top = rows_5[r_top]
        line_bot = rows_5[r_bot] if r_bot is not None else (" " * gw)
        buf = []
        for x in range(gw):
            t_on = line_top[x] != " "
            b_on = line_bot[x] != " "
            if t_on and b_on:
                buf.append("█")
            elif t_on:
                buf.append("▀")
            elif b_on:
                buf.append("▄")
            else:
                buf.append(" ")
        out.append("".join(buf))
    return out


_HALFBLOCK_FONT: dict[str, list[str]] = {
    ch: _build_halfblock_glyph(rows) for ch, rows in PIXEL_FONT_5.items()
}

_SCRAMBLE_POOL = "01#$%&X/<>!"


def _hash01(a: int, b: int = 0, c: int = 0) -> float:
    """确定性伪随机哈希，返回 [0.0, 1.0)"""
    v = (a * 73856093) ^ (b * 19349663) ^ (c * 83492791)
    v = ((v >> 13) ^ v) * 1274126177
    return ((v ^ (v >> 16)) & 0xFFFF) / 65536.0


def _select_font(text: str, compact: bool, size: int) -> tuple[dict[str, list[str]], int]:
    """按档位选择字库与字高：3 行 / 5 行 / 7 行"""
    up = text.upper()
    if compact:
        return _HALFBLOCK_FONT, 3
    if size >= 7 and all(ch in PIXEL_FONT_7 for ch in up):
        return PIXEL_FONT_7, 7
    return PIXEL_FONT_5, 5


def _measure_width(up: str, font: dict[str, list[str]], gap: int) -> list[int]:
    """计算每个字符宽度列表"""
    widths = []
    for ch in up:
        g = font.get(ch, PIXEL_FONT_5.get(ch, font.get(" ", ["  "])))
        widths.append(len(g[0]))
    return widths


def _draw_glyph(
    canvas: Canvas,
    glyph: list[str],
    gx: int,
    gy: int,
    fg_rgb: tuple[int, int, int],
    *,
    shadow_rgb: tuple[int, int, int] | None = None,
    bg_rgb: tuple[int, int, int] | None = None,
    row_dx_fn=None,
    clip_top: int = 0,
    clip_bot: int | None = None,
    pixel_keep_fn=None,
    pixel_dy_fn=None,
    max_y: int | None = None,
):
    """在指定坐标绘制单个像素字形，保留背景穿透与舞台底界防污染裁切"""
    gh = len(glyph)
    c_bot = gh if clip_bot is None else clip_bot
    y_limit = canvas.h if max_y is None else max_y
    for ry in range(gh):
        if ry < clip_top or ry >= c_bot:
            continue
        row = glyph[ry]
        rdx = row_dx_fn(ry) if row_dx_fn is not None else 0
        for rx, px in enumerate(row):
            if px == " ":
                continue
            if pixel_keep_fn is not None and not pixel_keep_fn(rx, ry):
                continue
            pdy = pixel_dy_fn(rx, ry) if pixel_dy_fn is not None else 0
            tx = gx + rx + rdx
            ty = gy + ry + pdy
            if ty >= y_limit:
                continue
            if shadow_rgb is not None and (ty + 1) < y_limit:
                canvas.set_cell(tx + 1, ty + 1, "░", shadow_rgb, bg_rgb)
            canvas.set_cell(tx, ty, px, fg_rgb, bg_rgb)


def _split_two_lines(text: str) -> tuple[str, str] | None:
    """在最靠近中心的空格处将长文本拆成两行"""
    spaces = [i for i, ch in enumerate(text) if ch == " "]
    if not spaces:
        return None
    mid = len(text) / 2.0
    best = min(spaces, key=lambda idx: abs(idx - mid))
    left = text[:best].strip()
    right = text[best + 1:].strip()
    if left and right:
        return left, right
    return None


def draw_kinetic_text(
    canvas: Canvas,
    text: str,
    cy: int,
    fg_rgb: tuple[int, int, int],
    t: float,
    t_start: float,
    duration: float = 1.2,
    style: str = "fade_slide",
    *,
    cx: int | None = None,
    compact: bool = True,
    size: int = 5,
    gap: int = 1,
    beat: float = 0.0,
    accent_rgb: tuple[int, int, int] | None = None,
    shadow_rgb: tuple[int, int, int] | None = None,
    bg_rgb: tuple[int, int, int] | None = None,
    extra: float = 0.0,
    _allow_wrap: bool = True,
):
    """
    依据歌词语义与时间进度的动态像素文字排版。
    支持 Half-Block 3 行精简像素字与 5/7 行经典像素字（严格 scale=1）。
    """
    if not text:
        return

    up = text.upper()
    font, gh = _select_font(up, compact, size)
    widths = _measure_width(up, font, gap)
    total_w = sum(widths) + gap * max(0, len(up) - 1)

    use_gap = gap
    if total_w > canvas.w - 4:
        use_gap = 0
        total_w = sum(widths)

    center_x = (canvas.w // 2) if cx is None else cx

    # 窄屏下超宽时先尝试按空格断成两行，仍超宽则退化为高对比单行徽章
    if total_w > canvas.w - 4:
        if _allow_wrap:
            pair = _split_two_lines(up)
            if pair is not None:
                step = gh + 1
                draw_kinetic_text(
                    canvas, pair[0], cy - step // 2 - (1 if gh >= 5 else 0), fg_rgb,
                    t, t_start, duration, style,
                    cx=center_x, compact=compact, size=size, gap=gap, beat=beat,
                    accent_rgb=accent_rgb, shadow_rgb=shadow_rgb, bg_rgb=bg_rgb,
                    extra=extra, _allow_wrap=False,
                )
                draw_kinetic_text(
                    canvas, pair[1], cy + step // 2 + (1 if gh >= 5 else 0), fg_rgb,
                    t, t_start, duration, style,
                    cx=center_x, compact=compact, size=size, gap=gap, beat=beat,
                    accent_rgb=accent_rgb, shadow_rgb=shadow_rgb, bg_rgb=bg_rgb,
                    extra=extra, _allow_wrap=False,
                )
                return
            if not compact:
                # 5/7 行无法单行放下时，尝试退回更轻盈的 3 行 Half-Block
                draw_kinetic_text(
                    canvas, up, cy, fg_rgb, t, t_start, duration, style,
                    cx=center_x, compact=True, size=5, gap=gap, beat=beat,
                    accent_rgb=accent_rgb, shadow_rgb=shadow_rgb, bg_rgb=bg_rgb,
                    extra=extra, _allow_wrap=False,
                )
                return

        badge = f"[ {' '.join(up)} ]"
        if len(badge) > canvas.w - 4:
            badge = f"[ {up} ]"
        canvas.draw_centered_text(cy, badge[:max(4, canvas.w - 4)], fg_rgb, bg_rgb, cx=center_x)
        return

    elapsed = max(0.0, t - t_start)
    p = clamp(elapsed / max(0.05, duration), 0.0, 1.0)
    ac = accent_rgb if accent_rgb is not None else C_GOLD
    n = len(up)
    mid_idx = (n - 1) * 0.5

    # 动态间距微调（部分动效会动态改变字距）
    dyn_gap = float(use_gap)
    if style == "scanline_boot":
        dyn_gap = lerp(use_gap + 2.0, float(use_gap), ease_out_cubic(p))
    elif style == "dim_unfold":
        dyn_gap = lerp(-2.0, float(use_gap), ease_out_back(p, 1.2))
    elif style == "halo_materialize":
        dyn_gap = lerp(use_gap + 1.5, float(use_gap), ease_out_cubic(p))
    elif style == "drift_apart":
        dyn_gap = lerp(float(use_gap), use_gap + 3.0, ease_out_cubic(p))
    elif style == "cage_squeeze":
        dyn_gap = max(0.0, use_gap - 0.3 * p)

    # 依据动态字距重新定位每个字符的基准 X 坐标
    scaled_total = sum(widths) + dyn_gap * max(0, n - 1)
    sx = center_x - scaled_total * 0.5
    base_xs: list[float] = []
    cur = sx
    for w_ch in widths:
        base_xs.append(cur)
        cur += w_ch + dyn_gap

    sy = cy - gh // 2

    # 部分整体偏移量
    global_dx = 0.0
    global_dy = 0.0
    if style == "slam_impact":
        if p < 0.25:
            global_dy = lerp(-8.0, 0.0, ease_out_cubic(p / 0.25))
        elif p < 0.48:
            u = (p - 0.25) / 0.23
            global_dy = -math.sin(u * math.pi) * 1.5
    elif style == "heartbeat_pulse":
        global_dy = -round(beat * 1.2)
    elif style == "heartbeat_vibe":
        global_dy = math.sin(t * 42.0) * (0.4 + 0.9 * beat)
    elif style == "stall_tremble":
        # 每 1.4s 尝试突破到 100% 却被死锁弹回颤抖
        cycle = t % 1.4
        if cycle < 0.22:
            global_dx = 2.0 * math.sin((cycle / 0.22) * math.pi)
        elif cycle < 0.45:
            global_dx = math.sin(t * 65.0) * 1.2
    elif style == "swing_pendulum":
        global_dx = round(math.sin(t * 3.8) * 3.5)

    # 右侧渐近线边界参数（asymptote_press）
    lim_col = extra if extra > 0 else (center_x + scaled_total * 0.5 + 3)

    # 绘制外围动态框/饰条
    if style == "shield_clamp":
        brace_off = int(round((1.0 - ease_out_back(p, 1.3)) * 14.0))
        b_col = C_WHITE if beat > 0.65 else ac
        lx = int(round(sx)) - 3 - brace_off
        rx = int(round(sx + scaled_total)) + 1 + brace_off
        for r in range(gh):
            canvas.set_cell(lx, sy + r, "▐", b_col, bg_rgb)
            canvas.set_cell(rx, sy + r, "▌", b_col, bg_rgb)
    elif style == "cage_glitch":
        bar_w = int(round(scaled_total)) + 6
        bx0 = int(round(center_x - bar_w * 0.5))
        for k in range(bar_w):
            ch_b = "─" if (k + int(t * 8)) % 3 else "┄"
            canvas.set_cell(bx0 + k, sy - 1, ch_b, ac, bg_rgb)
            canvas.set_cell(bx0 + k, sy + gh, ch_b, ac, bg_rgb)
    elif style == "cage_squeeze":
        squeeze = int(round(lerp(5.0, 1.0, ease_out_cubic(p))))
        lx = int(round(sx)) - squeeze - 1
        rx = int(round(sx + scaled_total)) + squeeze
        for r in range(-1, gh + 1):
            canvas.set_cell(lx, sy + r, "║", ac, bg_rgb)
            canvas.set_cell(rx, sy + r, "║", ac, bg_rgb)

    # 逐字符计算动态坐标、颜色、遮罩与乱码并渲染
    for i, ch in enumerate(up):
        if ch == " ":
            continue

        glyph = font.get(ch, PIXEL_FONT_5.get(ch, font.get(" ")))
        gw = widths[i]
        dx = global_dx
        dy = global_dy
        col = fg_rgb
        clip_top = 0
        clip_bot = gh
        row_dx_fn = None
        pixel_keep_fn = None
        pixel_dy_fn = None
        draw_glyph = glyph
        use_shadow = shadow_rgb

        if style == "fade_slide":
            cp = ease_out_cubic(clamp((p - i * 0.03) / 0.55, 0.0, 1.0))
            dy += (1.0 - cp) * 3.0
            col = lerp_rgb(C_DIM, fg_rgb, cp)

        elif style == "shield_clamp":
            cp = ease_out_back(clamp(p / 0.85, 0.0, 1.0), 1.1)
            dir_s = -1.0 if i < mid_idx else 1.0
            dx += dir_s * (1.0 - cp) * 14.0
            if p > 0.7 and beat > 0.72:
                col = lerp_rgb(fg_rgb, ac, 0.45)

        elif style == "type_compile":
            reveal_t = i * (duration * 0.65 / max(1, n))
            if elapsed < reveal_t:
                continue
            dt_ch = elapsed - reveal_t
            if dt_ch < 0.14:
                s_idx = int((t * 32.0 + i * 7) % len(_SCRAMBLE_POOL))
                sc_ch = _SCRAMBLE_POOL[s_idx]
                draw_glyph = _HALFBLOCK_FONT.get(sc_ch, glyph) if compact else PIXEL_FONT_5.get(sc_ch, glyph)
                col = ac
            elif dt_ch < 0.26:
                col = C_WHITE

        elif style == "scanline_boot":
            scan_row = int(p * (gh + 2))
            clip_bot = clamp(scan_row - (i % 2), 0, gh)
            if clip_bot <= 0:
                continue
            if p < 0.85:
                col = lerp_rgb(ac, fg_rgb, p)

        elif style == "depth_perspective":
            spread = (1.0 - ease_out_cubic(p)) * 5.0 + math.sin(t * 2.5) * 0.8
            _draw_glyph(canvas, glyph, int(round(base_xs[i] - spread)), int(round(sy + dy)), C_ECYAN)
            _draw_glyph(canvas, glyph, int(round(base_xs[i] + spread)), int(round(sy + dy)), ac)
            dy += math.sin(t * 3.2 + i * 0.35) * 0.6

        elif style == "code_execute":
            # 分段亮起：WORLD. (0..0.35) -> EXECUTE (0.35..0.75) -> (ME); (0.75..1.0)
            seg_t = 0.0 if i < 6 else (0.32 if i < 13 else 0.66)
            local_p = clamp((p - seg_t) / 0.34, 0.0, 1.0)
            if local_p <= 0.0:
                continue
            if local_p < 0.38:
                s_idx = int((t * 36.0 + i * 5) % len(_SCRAMBLE_POOL))
                sc_ch = _SCRAMBLE_POOL[s_idx]
                draw_glyph = _HALFBLOCK_FONT.get(sc_ch, glyph) if compact else PIXEL_FONT_5.get(sc_ch, glyph)
                col = ac
            elif local_p < 0.72:
                col = C_WHITE
            else:
                # 周期性从左到右掠过流光波
                wave_pos = ((t * 14.0) % (n + 12)) - 4.0
                dist_w = abs(i - wave_pos)
                if dist_w < 1.8:
                    col = lerp_rgb(fg_rgb, ac, 1.0 - dist_w / 1.8)
                dy += math.sin(t * 5.0 + i * 0.4) * (0.4 * beat)

        elif style == "dim_unfold":
            cp = ease_out_back(p, 1.2)
            # 先展开主字再叠一层轻青/金视差重影
            _draw_glyph(canvas, glyph, int(round(base_xs[i] + 1 + (1.0 - cp) * 3)), int(round(sy + 1)), scale_rgb(ac, 0.65))
            dx += (i - mid_idx) * (1.0 - cp) * -2.2

        elif style == "orbit_arc":
            u = (i - mid_idx) / max(1.0, mid_idx)
            arc_h = 2.2
            dy += -round(arc_h * math.cos(u * 1.15)) + (1.0 - ease_out_cubic(p)) * 4.0
            dx += math.sin(t * 2.6 + u) * 0.8
            if abs(u) < 0.25:
                col = lerp_rgb(fg_rgb, ac, 0.4 + 0.4 * beat)

        elif style == "sine_ride":
            wave_y = math.sin(i * 0.72 + t * 7.5) * 1.8
            dy += round(wave_y)
            if wave_y < -0.8:
                col = lerp_rgb(fg_rgb, ac, 0.75)

        elif style == "asymptote_press":
            # 冲向右侧渐近线，右侧字符被压缩并撞出火花
            approach = 1.0 - math.exp(-5.0 * p)
            start_shift = -26.0 * (1.0 - approach)
            # 越接近末尾，字符间越挤压
            char_x = base_xs[i] + start_shift
            dist_lim = max(1.0, lim_col - (char_x + gw))
            if dist_lim < 12.0:
                squeeze_dx = (12.0 - dist_lim) * 0.16 * ((i / max(1, n - 1)) ** 1.5)
                dx -= squeeze_dx
            dx += start_shift
            if i == n - 1 and approach > 0.7:
                col = C_WHITE if int(t * 18) % 2 == 0 else ac

        elif style == "ac_rectify":
            rectify = clamp(extra, 0.0, 1.0)
            sign = 1.0 if i % 2 == 0 else -1.0
            amp_ac = (1.0 - rectify) * 2.6
            dy += round(math.sin(t * 18.0 + i * 1.4) * amp_ac * sign)
            col = lerp_rgb(ac if (i + int(t * 14)) % 2 == 0 else fg_rgb, fg_rgb, rectify)

        elif style == "vortex_sway":
            ang = t * 6.5 + i * 0.85
            ox = round(math.cos(ang) * 1.8)
            oy = round(math.sin(ang) * 1.2)
            _draw_glyph(canvas, glyph, int(round(base_xs[i] - ox)), int(round(sy - oy)), scale_rgb(ac, 0.60))
            dx += ox
            dy += oy

        elif style == "time_rewind":
            # 前半与后半反向抽影、中间箭号流动
            if "<" in up or ">" in up or "-" in up:
                pass
            if ch in ("<", ">", "-"):
                col = ac if int(t * 12 + i) % 2 == 0 else C_WHITE
                dx += -1 if int(t * 10) % 2 == 0 else 0
            elif i < mid_idx:
                dx += (1.0 - ease_out_cubic(p)) * 10.0
            else:
                dx -= (1.0 - ease_out_cubic(p)) * 10.0

        elif style == "merge_collide":
            cp = ease_out_cubic(p)
            from_left = (i % 2 == 0)
            dx += (-18.0 if from_left else 18.0) * (1.0 - cp)
            if cp < 0.85:
                col = C_ECYAN if from_left else ac
            else:
                col = lerp_rgb(C_ECYAN if from_left else ac, fg_rgb, (cp - 0.85) / 0.15)

        elif style == "electric_spark":
            h1 = _hash01(i, int(t * 28), 1)
            h2 = _hash01(i, int(t * 28), 2)
            if h1 > 0.72:
                dx += 1 if h2 > 0.5 else -1
            if h2 > 0.82:
                dy += -1 if h1 > 0.86 else 1
                col = ac

        elif style == "bloom_ripple":
            dist_m = abs(i - mid_idx) / max(1.0, mid_idx)
            cp = ease_out_back(clamp((p - dist_m * 0.35) / 0.65, 0.0, 1.0), 1.3)
            if cp <= 0.05:
                continue
            dy += (1.0 - cp) * 3.5 - math.sin(t * 4.5 - dist_m * 2.5) * 0.6
            if abs(cp - 0.65) < 0.25:
                col = lerp_rgb(fg_rgb, ac, 0.7)

        elif style == "slam_impact":
            if p < 0.18:
                col = C_WHITE
            elif p < 0.36:
                col = lerp_rgb(ac, fg_rgb, (p - 0.18) / 0.18)

        elif style == "cage_glitch":
            def _cage_row(ry, _i=i):
                if _hash01(ry, int(t * 20), _i) > 0.90:
                    return 1 if _hash01(ry, int(t * 20), 9) > 0.5 else -1
                return 0
            row_dx_fn = _cage_row

        elif style == "rise_infuse":
            cp = ease_out_cubic(clamp((p - i * 0.04) / 0.62, 0.0, 1.0))
            if cp <= 0.02:
                continue
            dy += (1.0 - cp) * 2.5
            if cp < 0.75:
                col = lerp_rgb(ac, fg_rgb, cp / 0.75)

        elif style == "purr_wave":
            wave = math.sin(t * 8.0 + i * 0.6) * 0.5 + 0.5
            dy += round(math.sin(t * 6.0 + i * 0.7) * 0.8)
            col = lerp_rgb(fg_rgb, ac, wave * 0.65)

        elif style == "halo_materialize":
            if p < 0.95:
                thresh = 1.0 - ease_out_cubic(p)
                def _keep_halo(rx, ry, _i=i, _th=thresh):
                    return _hash01(rx + _i * 11, ry, 7) >= _th
                pixel_keep_fn = _keep_halo
                col = lerp_rgb(ac, fg_rgb, p)

        elif style == "chromatic_drift":
            ox = round(math.sin(t * 5.2 + i * 0.4) * 2.2)
            oy = round(math.cos(t * 4.4 + i * 0.5) * 1.0)
            _draw_glyph(canvas, glyph, int(round(base_xs[i] - ox)), int(round(sy - oy)), C_ECYAN)
            _draw_glyph(canvas, glyph, int(round(base_xs[i] + ox)), int(round(sy + oy)), ac)

        elif style == "heartbeat_vibe":
            dy += round(math.sin(i * 1.1 + t * 24.0) * (0.5 + 1.1 * beat))
            if beat > 0.68:
                col = lerp_rgb(fg_rgb, ac, 0.5)

        elif style == "lock_converge":
            cp = ease_out_cubic(clamp(p / 0.75, 0.0, 1.0))
            dir_s = -1.0 if i < mid_idx else 1.0
            dx += dir_s * (1.0 - cp) * 14.0
            if 0.72 <= p <= 0.92:
                col = C_WHITE

        elif style == "drift_apart":
            dx += (i - mid_idx) * p * 1.4
            col = lerp_rgb(fg_rgb, C_SLATE, p * 0.75)
            if p > 0.55 and _hash01(i, int(t * 14), 5) > 0.72:
                continue

        elif style == "scatter_erase":
            sweep_idx = p * (n + 2.0)
            if i < sweep_idx - 1.2:
                er_p = clamp((sweep_idx - 1.2 - i) * 0.45, 0.0, 1.0)
                col = lerp_rgb(fg_rgb, ac, er_p)
                def _keep_sc(rx, ry, _i=i, _ep=er_p):
                    return _hash01(rx, ry, _i + int(t * 12)) >= _ep * 0.82
                def _dy_sc(rx, ry, _i=i, _ep=er_p):
                    return int(round(_ep * 3.5 * _hash01(rx + 3, ry + 5, _i)))
                pixel_keep_fn = _keep_sc
                pixel_dy_fn = _dy_sc
            elif abs(i - sweep_idx) < 1.0:
                col = C_WHITE

        elif style == "crack_sink":
            cp = ease_out_cubic(p)
            is_left = i < mid_idx
            dx += (-2.5 if is_left else 2.5) * cp
            dy += (2.2 if is_left else 3.2) * cp + (0.6 if not is_left else 0.0)
            if cp > 0.45:
                col = lerp_rgb(fg_rgb, ac, (cp - 0.45) / 0.55)

        elif style == "glitch_corrupt":
            if _hash01(i, int(t * 18), 3) > 0.84:
                sc_ch = _SCRAMBLE_POOL[int((t * 30 + i * 9) % len(_SCRAMBLE_POOL))]
                draw_glyph = _HALFBLOCK_FONT.get(sc_ch, glyph) if compact else PIXEL_FONT_5.get(sc_ch, glyph)
                col = ac
            elif _hash01(i, int(t * 14), 8) > 0.78:
                col = C_WHITE
            def _gl_row(ry, _i=i):
                if _hash01(ry, int(t * 22), _i + 10) > 0.82:
                    return 2 if _hash01(ry, int(t * 22), 1) > 0.5 else -2
                return 0
            row_dx_fn = _gl_row

        elif style == "slice_shear":
            # 上半字与下半字反向横向水平错切后快速复位
            shear = round((1.0 - ease_out_cubic(clamp(p / 0.55, 0.0, 1.0))) * 7.0)
            row_dx_fn = (lambda ry, _s=shear, _gh=gh: (-_s if ry < _gh // 2 else _s))

        elif style == "side_slash":
            cp = ease_out_back(clamp(p / 0.65, 0.0, 1.0), 1.1)
            from_dir = 1.0 if int(extra) % 2 == 0 else -1.0
            dx += from_dir * (1.0 - cp) * 20.0
            if cp < 0.7:
                col = C_WHITE

        elif style == "echo_stack":
            off = max(1, int(round((1.0 - ease_out_cubic(p)) * 4.0)))
            _draw_glyph(canvas, glyph, int(round(base_xs[i])), int(round(sy - off)), scale_rgb(ac, 0.55))
            _draw_glyph(canvas, glyph, int(round(base_xs[i])), int(round(sy + off)), scale_rgb(ac, 0.55))

        elif style == "burst_expand":
            dist_m = abs(i - mid_idx) / max(1.0, mid_idx)
            cp = ease_out_cubic(clamp((p - dist_m * 0.25) / 0.55, 0.0, 1.0))
            if cp <= 0.05:
                continue
            dx += (i - mid_idx) * (1.0 - cp) * -1.4

        elif style == "cage_squeeze":
            if _hash01(i, int(t * 24), 4) > 0.82:
                dy += 1 if _hash01(i, int(t * 24), 6) > 0.5 else -1

        elif style == "stall_tremble":
            if ch == "%" and (t % 1.4) < 0.45 and int(t * 16) % 2 == 0:
                col = ac

        gx = int(round(base_xs[i] + dx))
        gy = int(round(sy + dy))
        stage_limit = (canvas.h - 5) if cy < (canvas.h - 5) else None
        _draw_glyph(
            canvas, draw_glyph, gx, gy, col,
            shadow_rgb=use_shadow, bg_rgb=bg_rgb,
            row_dx_fn=row_dx_fn, clip_top=clip_top, clip_bot=clip_bot,
            pixel_keep_fn=pixel_keep_fn, pixel_dy_fn=pixel_dy_fn,
            max_y=stage_limit,
        )

    # type_compile 末尾闪烁光标
    if style == "type_compile" and p < 0.96 and int(t * 8) % 2 == 0:
        cur_x = int(round(base_xs[-1] + widths[-1] + 1))
        for r in range(gh):
            canvas.set_cell(cur_x, sy + r, "█", ac, bg_rgb)
