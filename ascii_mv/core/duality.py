"""
具象化双生艺术装置模块 (Duality Sculptures, 88.59 - 99.35s)：
1. F <-> M：维纳斯之镜 ♀ + XX 对称双染色体  <->  玛尔斯之盾矛 ♂ + XY 异形染色体
2. AM <-> PM：破晓海面朝阳 + 黄道弧轨与晨鸟  <->  写实环形山盈亏弯月 + 星座星图 + 夜海银波
3. S <-> M：五尖峰荆棘帝王冠 + 交叉长鞭压迫力场  <->  立体木偶十字操线架 + 绷紧提线 + 环扣铁链囚笼
"""

import math
from .backdrop import draw_formula_banner
from .canvas import (
    C_AMBER, C_CRIMSON, C_CYAN, C_DAY_BG, C_DAY_INK, C_DIM, C_ECYAN, C_GOLD,
    C_MUTED, C_ORANGE, C_ROSE, C_SLATE, C_VIOLET, C_WHITE,
    TAU, clamp, ease_out_cubic, lerp, lerp_rgb, scale_rgb,
)
from .kinetic import draw_kinetic_text


def _draw_chromosome_x(braille, cx: float, cy: float, rx: float, ry: float, col: tuple[int, int, int]):
    """在 Braille 上绘制立体 X 型染色体（双斜交叉染色单体 + 中心着丝粒 + 碱基横杠）"""
    for off in (-1.2, 1.2):
        braille.draw_line(cx - rx + off, cy - ry, cx + rx + off, cy + ry, col)
        braille.draw_line(cx + rx + off, cy - ry, cx - rx + off, cy + ry, col)
    braille.draw_circle(cx, cy, max(2.5, min(rx, ry) * 0.25), C_WHITE, steps=12)
    for k in (-0.55, 0.55):
        braille.draw_line(cx - rx * 0.55, cy + ry * k, cx + rx * 0.55, cy + ry * k, scale_rgb(col, 0.75))


def _draw_chromosome_y(braille, cx: float, cy: float, rx: float, ry: float, col: tuple[int, int, int]):
    """绘制短小异形 Y 型染色体"""
    braille.draw_line(cx - rx, cy - ry * 0.85, cx, cy, col)
    braille.draw_line(cx + rx, cy - ry * 0.85, cx, cy, col)
    for off in (-1.0, 1.0):
        braille.draw_line(cx + off, cy, cx + off, cy + ry * 0.9, col)
    braille.draw_circle(cx, cy, max(2.2, rx * 0.35), C_WHITE, steps=10)


def render_gender_duality(canvas, braille, stage_top: int, stage_bot: int, t: float, beat: float, wide: bool):
    """88.59 - 92.02s: 维纳斯之镜 ♀ (XX) <-> 玛尔斯之盾矛 ♂ (XY)"""
    w = canvas.w
    stage_h = stage_bot - stage_top
    cy = stage_top + stage_h // 2
    pw, ph = braille.pw, braille.ph
    pcy = ph * 0.46

    switched = t >= 90.20
    sw_p = ease_out_cubic(clamp((t - 90.20) / 0.30, 0.0, 1.0)) if switched else 0.0
    split_x = int(w * lerp(0.66, 0.34, sw_p))

    bg_f = (38, 7, 22)
    bg_m = (6, 22, 38)
    for y in range(stage_top, stage_bot):
        for x in range(0, split_x):
            canvas.set_cell(x, y, "~" if (x + y + int(t * 8)) % 7 == 0 else " ", (110, 26, 58), bg_f)
        for x in range(split_x + 1, w):
            canvas.set_cell(x, y, "+" if (x % 5 == 0 and y % 3 == 0) else " ", (26, 88, 118), bg_m)
        canvas.set_cell(split_x, y, "┃", C_WHITE, C_GOLD)

    # 左侧具象：维纳斯之镜 ♀ + XX 染色体
    f_cx = max(10, split_x // 2)
    f_pcx = f_cx * 2.0
    f_act = not switched
    f_col = C_ROSE if f_act else (145, 68, 96)
    f_hi = C_WHITE if f_act else (180, 110, 130)
    r_f = min(max(12.0, split_x * 0.50), ph * (0.24 if f_act else 0.16)) * (1.0 + (0.04 * beat if f_act else 0.0))

    mirror_cx = f_pcx - (r_f * 0.65 if (wide and split_x >= 46 and f_act) else 0.0)
    mirror_cy = pcy - r_f * 0.25
    braille.draw_circle(mirror_cx, mirror_cy, r_f, f_col, steps=64)
    braille.draw_circle(mirror_cx, mirror_cy, r_f * 0.80, f_hi, steps=52)
    # 镜面高光斜线
    braille.draw_line(mirror_cx - r_f * 0.48, mirror_cy - r_f * 0.10, mirror_cx - r_f * 0.08, mirror_cy - r_f * 0.50, f_hi)
    braille.draw_line(mirror_cx - r_f * 0.42, mirror_cy + r_f * 0.22, mirror_cx + r_f * 0.20, mirror_cy - r_f * 0.40, scale_rgb(f_hi, 0.7))
    # 对称粗十字镜柄
    stem_top = mirror_cy + r_f
    stem_bot = min(ph - 18.0, stem_top + r_f * 1.15)
    for off in (-2.0, 0.0, 2.0):
        braille.draw_line(mirror_cx + off, stem_top, mirror_cx + off, stem_bot, f_col)
    cross_y = lerp(stem_top, stem_bot, 0.52)
    for off in (-1.5, 0.0, 1.5):
        braille.draw_line(mirror_cx - r_f * 0.68, cross_y + off, mirror_cx + r_f * 0.68, cross_y + off, f_hi)

    if wide and split_x >= 46 and f_act:
        chr_cx = mirror_cx + r_f * 1.65
        _draw_chromosome_x(braille, chr_cx - 7.5, pcy, 5.0, r_f * 0.55, C_ROSE)
        _draw_chromosome_x(braille, chr_cx + 7.5, pcy, 5.0, r_f * 0.55, C_GOLD)

    # 右侧具象：玛尔斯之盾矛 ♂ + XY 染色体
    m_w = w - split_x
    m_cx = min(w - 10, split_x + m_w // 2)
    m_pcx = m_cx * 2.0
    m_act = switched
    m_col = C_ECYAN if m_act else (62, 108, 130)
    m_hi = C_WHITE if m_act else (110, 150, 175)
    r_m = min(max(12.0, m_w * 0.48), ph * (0.24 if m_act else 0.16)) * (1.0 + (0.04 * beat if m_act else 0.0))

    shield_cx = m_pcx - (r_m * 0.65 if (wide and m_w >= 46 and m_act) else 0.0)
    shield_cy = pcy + r_m * 0.15
    braille.draw_circle(shield_cx, shield_cy, r_m, m_col, steps=64)
    braille.draw_circle(shield_cx, shield_cy, r_m * 0.78, m_hi, steps=52)
    braille.draw_circle(shield_cx, shield_cy, r_m * 0.25, m_col, steps=24)
    braille.draw_line(shield_cx - r_m * 0.5, shield_cy, shield_cx + r_m * 0.5, shield_cy, scale_rgb(m_hi, 0.75))
    braille.draw_line(shield_cx, shield_cy - r_m * 0.5, shield_cx, shield_cy + r_m * 0.5, scale_rgb(m_hi, 0.75))

    # 右上方 45° 突刺长矛杆 + 锐利双翼矛尖
    ang_s = -math.pi * 0.24
    sx0 = shield_cx + math.cos(ang_s) * r_m * 0.96
    sy0 = shield_cy + math.sin(ang_s) * r_m * 0.96
    sx1 = shield_cx + math.cos(ang_s) * r_m * 2.05
    sy1 = shield_cy + math.sin(ang_s) * r_m * 2.05
    for off in (-1.5, 0.0, 1.5):
        braille.draw_line(sx0, sy0 + off, sx1, sy1 + off, m_hi)
    # 矛尖倒钩双翼
    head_l = r_m * 0.52
    for delta in (2.55, -2.55):
        hx = sx1 + math.cos(ang_s + delta) * head_l
        hy = sy1 + math.sin(ang_s + delta) * head_l
        braille.draw_line(sx1, sy1, hx, hy, C_GOLD if m_act else m_hi)

    if wide and m_w >= 46 and m_act:
        chr_cx = shield_cx + r_m * 1.75
        _draw_chromosome_x(braille, chr_cx - 7.0, pcy + 2.0, 5.0, r_m * 0.55, C_ECYAN)
        _draw_chromosome_y(braille, chr_cx + 8.0, pcy + 4.0, 3.8, r_m * 0.36, C_GOLD)

    braille.blit_to(canvas, 0, stage_top)

    # 紧凑 3 行标签（严格居中放在各域底部，绝不遮挡图腾）
    lbl_y = stage_bot - 4
    draw_kinetic_text(canvas, "F", lbl_y, f_col, t, 88.59, 0.5, style="slam_impact", cx=f_cx, compact=True, beat=beat, accent_rgb=f_hi, bg_rgb=bg_f)
    draw_kinetic_text(canvas, "M", lbl_y, m_col, t, 90.20 if switched else 88.59, 0.5, style="slam_impact", cx=m_cx, compact=True, beat=beat, accent_rgb=m_hi, bg_rgb=bg_m)
    canvas.draw_centered_text(stage_bot - 1, "VENUS ♀ // 46,XX" if f_act else "46,XX", f_col, bg_f, cx=f_cx)
    canvas.draw_centered_text(stage_bot - 1, "MARS ♂ // 46,XY" if m_act else "46,XY", m_col, bg_m, cx=m_cx)
    draw_formula_banner(canvas, "chromosomes := swap(46,XX, 46,XY)  //  VENUS ♀ <-> MARS ♂", stage_top + 1, C_WHITE, (12, 16, 28))


def render_day_night_duality(canvas, braille, stage_top: int, stage_bot: int, t: float, beat: float, wide: bool):
    """92.02 - 95.47s: AM 破晓海面朝阳 + 黄道弧轨  <->  PM 环形山弯月 + 几何星座 + 夜海银波"""
    w = canvas.w
    stage_h = stage_bot - stage_top
    pw, ph = braille.pw, braille.ph
    is_pm = t >= 93.95

    if not is_pm:
        canvas.fill_rect(0, stage_top, w, stage_h, C_DAY_BG, " ", C_DAY_INK)
        rise_p = ease_out_cubic(clamp((t - 92.02) / 1.55, 0.0, 1.0))
        sea_y = stage_top + int(stage_h * 0.64)
        sun_cx = int(w * 0.42)
        sun_cy = int(round(lerp(sea_y + 2, stage_top + int(stage_h * 0.42), rise_p)))
        sun_rx = max(7.0, w * 0.068)
        sun_ry = max(4.0, stage_h * 0.21)

        # 海面填充与炽金碎光倒影通路
        for py in range(sea_y + 1, stage_bot):
            depth = (py - sea_y) / max(1, stage_bot - sea_y)
            spread = sun_rx * (0.45 + depth * 1.15)
            for px in range(2, w - 2):
                dist = abs(px - sun_cx)
                if dist <= spread and ((px * 3 + py * 7 + int(t * 14)) % 3 != 0):
                    col_g = C_GOLD if dist < spread * 0.45 else C_AMBER
                    canvas.set_cell(px, py, "═" if dist < spread * 0.4 else "≈", col_g, C_DAY_BG)
                elif (px + py + int(t * 5)) % 5 == 0:
                    canvas.set_cell(px, py, "~", (148, 162, 182), C_DAY_BG)

        # 立体渐变朝阳圆盘（仅渲染于海平线以上）
        for py in range(stage_top + 2, sea_y):
            ny = (py - sun_cy) / sun_ry
            for px in range(max(2, int(sun_cx - sun_rx * 1.2)), min(w - 2, int(sun_cx + sun_rx * 1.2) + 1)):
                nx = (px - sun_cx) / sun_rx
                r = math.hypot(nx, ny)
                if r <= 1.0:
                    if r < 0.42:
                        canvas.set_cell(px, py, "█", C_GOLD, C_DAY_BG)
                    elif r < 0.76:
                        canvas.set_cell(px, py, "▓", C_ORANGE, C_DAY_BG)
                    else:
                        canvas.set_cell(px, py, "▒", C_AMBER, C_DAY_BG)

        for px in range(2, w - 2):
            canvas.set_cell(px, sea_y, "═", C_AMBER if abs(px - sun_cx) < sun_rx * 1.5 else (110, 124, 148), C_DAY_BG)

        # 晨鸟剪影
        if wide:
            birds = [(int(w * 0.22), stage_top + 6), (int(w * 0.27), stage_top + 8), (int(w * 0.56), stage_top + 5)]
            wing = "^v^" if int(t * 4) % 2 == 0 else "~v~"
            for bx, by in birds:
                if by < sea_y - 2:
                    canvas.draw_text(bx, by, wing, C_DAY_INK, C_DAY_BG)

        # Braille 16 道太阳放射线 + 天幕黄道弧轨
        psun_x = sun_cx * 2.0
        psun_y = (sun_cy - stage_top) * 4.0
        psea_y = (sea_y - stage_top) * 4.0
        pr_in = sun_ry * 4.2
        for k in range(16):
            a = -math.pi + (k / 15.0) * math.pi
            r_out = pr_in + (16.0 if k % 2 == 0 else 9.0) + 4.0 * beat
            rx0, ry0 = psun_x + math.cos(a) * pr_in * 1.1, psun_y + math.sin(a) * pr_in
            rx1, ry1 = psun_x + math.cos(a) * r_out * 1.1, psun_y + math.sin(a) * r_out
            if ry0 < psea_y:
                braille.draw_line(rx0, ry0, rx1, min(psea_y - 1.0, ry1), C_AMBER if k % 2 == 0 else C_ORANGE)
        # 黄道弧轨
        braille.draw_circle(psun_x, psea_y, min(pw * 0.40, ph * 0.56), (130, 118, 96), start=math.pi + 0.12, end=TAU - 0.12, steps=56)
        braille.blit_to(canvas, 0, stage_top)

        # 右侧 5 行精致 AM 标题
        am_cx = int(w * 0.76) if wide else int(w * 0.74)
        am_cy = stage_top + int(stage_h * 0.36)
        draw_kinetic_text(canvas, "AM", am_cy, C_DAY_INK, t, 92.02, 0.65, style="rise_infuse", cx=am_cx, compact=False, size=5, beat=beat, accent_rgb=C_AMBER, shadow_rgb=None, bg_rgb=C_DAY_BG)
        canvas.draw_centered_text(min(sea_y - 1, am_cy + 4), "DAWN // 06:00 AM", C_AMBER, C_DAY_BG, cx=am_cx)
        canvas.draw_centered_text(stage_top + 1, "[ SOLAR_ECLIPTIC: ELEV +18°  |  LUMINANCE = 100% ]", C_DAY_INK, C_DAY_BG)
        return

    # PM 深邃星夜实景
    night_bg = (4, 6, 18)
    canvas.fill_rect(0, stage_top, w, stage_h, night_bg, " ", C_WHITE)
    horizon_y = stage_bot - 5

    # 闪烁星空
    for i in range(55):
        sx = (i * 53 + 13) % (w - 4) + 2
        sy = stage_top + 2 + ((i * 31 + 7) % max(2, horizon_y - stage_top - 3))
        twinkle = (i + int(t * 4)) % 5 == 0
        canvas.set_cell(sx, sy, "✦" if (i % 7 == 0 and twinkle) else ("*" if i % 4 == 0 else "·"), C_GOLD if (i % 11 == 0) else (C_ECYAN if i % 2 == 0 else C_WHITE), night_bg)

    # 写实环形山盈亏弯月（两错位圆相减 + 地球反照暗面）
    moon_cx = int(w * 0.28)
    moon_cy = stage_top + int(stage_h * 0.40)
    moon_rx = max(8.0, w * 0.068)
    moon_ry = max(4.5, stage_h * 0.24)
    for py in range(stage_top + 2, horizon_y):
        ny = (py - moon_cy) / moon_ry
        for px in range(max(2, int(moon_cx - moon_rx * 1.1)), min(w - 2, int(moon_cx + moon_rx * 1.1) + 1)):
            nx = (px - moon_cx) / moon_rx
            if nx * nx + ny * ny <= 1.0:
                # 偏移暗影圆产生饱满弯月弧
                sx_off = nx - 0.48
                sy_off = ny + 0.14
                in_shadow = (sx_off * sx_off + sy_off * sy_off) <= 0.84
                if not in_shadow:
                    crater = ((px * 7 + py * 11) % 19 == 0)
                    canvas.set_cell(px, py, "o" if crater else ("█" if nx < -0.3 else "▓"), C_MUTED if crater else C_WHITE, night_bg)
                elif ((px + py) % 2 == 0):
                    canvas.set_cell(px, py, "░", (26, 36, 60), night_bg)

    # 底部连绵远山剪影 + 夜海银月涟漪
    for px in range(2, w - 2):
        ridge = int(1.5 + 1.4 * math.sin(px * 0.08) + 0.8 * math.cos(px * 0.21))
        for ry in range(max(stage_top + 2, horizon_y - ridge), horizon_y):
            canvas.set_cell(px, ry, "▓", (12, 18, 34), night_bg)
        canvas.set_cell(px, horizon_y, "─", (44, 62, 92), night_bg)
    for py in range(horizon_y + 1, stage_bot):
        for px in range(2, w - 2):
            dist = abs(px - moon_cx)
            if dist < moon_rx * 1.2 and ((px + py + int(t * 9)) % 3 == 0):
                canvas.set_cell(px, py, "≈", C_ECYAN if dist < moon_rx * 0.5 else C_MUTED, night_bg)

    # 右侧夜空 7 主星几何星座图（Braille）
    stars = [
        (0.56, 0.22), (0.64, 0.30), (0.72, 0.20),
        (0.66, 0.44), (0.74, 0.50), (0.83, 0.42), (0.88, 0.28),
    ]
    star_pts = [(pw * sx, ph * sy) for sx, sy in stars]
    for a, b in ((0, 1), (1, 2), (1, 3), (3, 4), (4, 5), (5, 6), (2, 6)):
        braille.draw_line(star_pts[a][0], star_pts[a][1], star_pts[b][0], star_pts[b][1], C_DIM)
    for sx, sy in star_pts:
        braille.draw_circle(sx, sy, 2.5, C_ECYAN, steps=8)
    braille.blit_to(canvas, 0, stage_top)
    for sx, sy in star_pts:
        cx_s = int(round(sx * 0.5))
        cy_s = stage_top + int(round(sy * 0.25))
        if 2 <= cx_s < w - 2 and stage_top + 1 <= cy_s < horizon_y:
            canvas.set_cell(cx_s, cy_s, "✦", C_WHITE, night_bg)

    pm_cx = int(w * 0.72) if wide else int(w * 0.72)
    pm_cy = stage_top + int(stage_h * 0.62)
    draw_kinetic_text(canvas, "PM", pm_cy, C_ECYAN, t, 93.95, 0.9, style="halo_materialize", cx=pm_cx, compact=False, size=5, beat=beat, accent_rgb=C_WHITE, shadow_rgb=C_SLATE, bg_rgb=night_bg)
    canvas.draw_centered_text(min(horizon_y - 1, pm_cy + 4), "MIDNIGHT // 23:59 PM", C_MUTED, night_bg, cx=pm_cx)
    draw_formula_banner(canvas, "LUNAR_PHASE: 23:59 PM  |  CRESCENT_ALBEDO & CONSTELLATION", stage_top + 1, C_ECYAN, night_bg)


def render_role_duality(canvas, braille, stage_top: int, stage_bot: int, t: float, beat: float, wide: bool):
    """95.47 - 99.35s: S 五尖峰荆棘帝王冠 + 交叉长鞭  <->  M 立体木偶十字操线架 + 环扣铁链囚笼"""
    w = canvas.w
    stage_h = stage_bot - stage_top
    cy = stage_top + stage_h // 2
    cx = w // 2
    pw, ph = braille.pw, braille.ph
    pcx = pw * 0.5
    is_sub = t >= 97.60

    if not is_sub:
        dom_bg = (30, 5, 13)
        canvas.fill_rect(0, stage_top, w, stage_h, dom_bg, " ", C_WHITE)
        for x in range(2, w - 2, 5):
            canvas.draw_text(x, stage_top + 1, "▼▼", C_CRIMSON, dom_bg)

        press_p = ease_out_cubic(clamp((t - 95.47) / 0.75, 0.0, 1.0))
        crown_y = lerp(ph * 0.14, ph * 0.34, press_p)
        crown_hw = min(pw * 0.27, ph * 0.54)
        crown_h = ph * 0.20

        # 巨幅立体五尖峰帝王皇冠（底座双层厚环 + 5 尖峰）
        for off in (-2.0, 0.0, 2.0):
            braille.draw_line(pcx - crown_hw, crown_y + off, pcx + crown_hw, crown_y + off, C_GOLD)
        braille.draw_line(pcx - crown_hw * 0.96, crown_y - 5.0, pcx + crown_hw * 0.96, crown_y - 5.0, C_CRIMSON)

        peak_xs = [pcx + crown_hw * f for f in (-0.92, -0.46, 0.0, 0.46, 0.92)]
        peak_hs = [0.72, 0.88, 1.15, 0.88, 0.72]
        val_xs = [pcx + crown_hw * f for f in (-0.69, -0.23, 0.23, 0.69)]
        val_y = crown_y - crown_h * 0.28

        # 连接底座与 5 个荆棘尖峰
        pts_chain = [(pcx - crown_hw, crown_y)]
        for k in range(5):
            pts_chain.append((peak_xs[k], crown_y - crown_h * peak_hs[k]))
            if k < 4:
                pts_chain.append((val_xs[k], val_y))
        pts_chain.append((pcx + crown_hw, crown_y))
        for i in range(len(pts_chain) - 1):
            braille.draw_line(pts_chain[i][0], pts_chain[i][1], pts_chain[i + 1][0], pts_chain[i + 1][1], C_WHITE if i % 2 == 0 else C_GOLD)
            braille.draw_line(pts_chain[i][0] + 1.5, pts_chain[i][1] + 1.5, pts_chain[i + 1][0] + 1.5, pts_chain[i + 1][1] + 1.5, C_CRIMSON)

        # 两侧对称交叉长鞭轨迹与控制力场环
        for side in (-1.0, 1.0):
            prev_w = None
            for i in range(36):
                u = i / 35.0
                wx = pcx + side * lerp(crown_hw * 1.45, -crown_hw * 0.45, u) + math.sin(u * 6.0 + t * 5.0) * 6.0
                wy = lerp(ph * 0.36, ph * 0.86, u)
                if prev_w is not None:
                    braille.draw_line(prev_w[0], prev_w[1], wx, wy, C_CRIMSON if i % 2 == 0 else C_ROSE)
                prev_w = (wx, wy)
        braille.draw_circle(pcx, ph * 0.68, ph * (0.28 + 0.04 * beat), C_CRIMSON, steps=48)
        braille.blit_to(canvas, 0, stage_top)

        # 皇冠五峰顶贴亮金菱形宝石 ◆
        for k in range(5):
            gx = int(round(peak_xs[k] * 0.5))
            gy = stage_top + int(round((crown_y - crown_h * peak_hs[k]) * 0.25))
            if 2 <= gx < w - 2 and stage_top + 1 <= gy < stage_bot - 1:
                canvas.set_cell(gx, gy, "◆", C_GOLD if k != 2 else C_WHITE, dom_bg)

        s_cy = min(stage_bot - 6, cy + 3)
        draw_kinetic_text(canvas, "S", s_cy, C_WHITE, t, 95.47, 0.55, style="slam_impact", cx=cx, compact=False, size=5, beat=beat, accent_rgb=C_GOLD, shadow_rgb=C_CRIMSON, bg_rgb=dom_bg)
        canvas.draw_centered_text(stage_bot - 2, "DOMINATE  //  SOVEREIGN_CROWN  //  OVERRIDE(ALL)", C_GOLD, dom_bg)
        draw_formula_banner(canvas, "Authority: S >> M  |  F_down = +∞", stage_top + 2, C_WHITE, dom_bg)
        return

    # M 立体木偶十字操线架 + 6 根绷紧提线 + 环扣粗铁链锁住双层枷锁环
    sub_bg = (5, 10, 24)
    canvas.fill_rect(0, stage_top, w, stage_h, sub_bg, " ", C_CYAN)
    for x in range(4, w - 4, 2):
        canvas.set_cell(x, stage_top + 1, "╬", C_SLATE, sub_bg)
        canvas.set_cell(x, stage_bot - 1, "╬", C_SLATE, sub_bg)
    for y in range(stage_top + 2, stage_bot - 1):
        canvas.set_cell(4, y, "║", C_SLATE, sub_bg)
        canvas.set_cell(w - 5, y, "║", C_SLATE, sub_bg)

    swing = math.sin(t * 3.8)
    pend_cx_off = int(round(swing * 3.5))
    pend_px = (cx + pend_cx_off) * 2.0
    pend_py = ((cy + 2) - stage_top) * 4.0

    # 1) 上方立体倾斜木偶十字操线架 (Marionette Control Cross)
    cross_y = ph * 0.16
    tilt = swing * 0.18
    arm_w = min(pw * 0.16, ph * 0.34)
    c_l = (pcx - math.cos(tilt) * arm_w, cross_y - math.sin(tilt) * arm_w * 0.5)
    c_r = (pcx + math.cos(tilt) * arm_w, cross_y + math.sin(tilt) * arm_w * 0.5)
    c_f = (pcx + swing * 4.0, cross_y + 7.0)
    c_b = (pcx - swing * 4.0, cross_y - 7.0)
    for off in (-1.0, 1.0):
        braille.draw_line(c_l[0], c_l[1] + off, c_r[0], c_r[1] + off, C_GOLD)
    braille.draw_line(c_b[0], c_b[1], c_f[0], c_f[1], C_WHITE)
    for pt in (c_l, c_r, c_f, c_b):
        braille.draw_circle(pt[0], pt[1], 2.2, C_WHITE, steps=8)

    # 2) 中央摆动双层金属枷锁环
    shackle_r = min(pw * 0.12, ph * 0.22)
    braille.draw_circle(pend_px, pend_py, shackle_r, C_ECYAN, steps=44)
    braille.draw_circle(pend_px, pend_py, shackle_r * 0.84, C_SLATE, steps=36)

    # 3) 6 根绷紧银白提线从十字操线架精准连接枷锁与双肩
    targets = [
        (c_l, (pend_px - shackle_r * 0.85, pend_py - 2.0)),
        (c_l, (pend_px - shackle_r * 0.42, pend_py - shackle_r * 0.82)),
        (c_b, (pend_px, pend_py - shackle_r * 0.95)),
        (c_f, (pend_px, pend_py - shackle_r * 0.72)),
        (c_r, (pend_px + shackle_r * 0.42, pend_py - shackle_r * 0.82)),
        (c_r, (pend_px + shackle_r * 0.85, pend_py - 2.0)),
    ]
    for p0, p1 in targets:
        braille.draw_line(p0[0], p0[1], p1[0], p1[1], C_MUTED)

    # 4) 左右两条悬链线环扣粗铁链（从囚笼边墙锁住中央枷锁环）
    for side in (-1.0, 1.0):
        ax = 10.0 if side < 0 else (pw - 10.0)
        ay = ph * 0.42
        bx = pend_px + side * shackle_r
        by = pend_py
        n_links = 7
        for idx in range(n_links + 1):
            u = idx / n_links
            lx = lerp(ax, bx, u)
            sag = math.sin(u * math.pi) * (ph * 0.11)
            ly = lerp(ay, by, u) + sag
            link_r = 4.2 if idx % 2 == 0 else 2.8
            braille.draw_circle(lx, ly, link_r, C_ECYAN if idx % 2 == 0 else C_WHITE, steps=12)

    braille.blit_to(canvas, 0, stage_top)

    draw_kinetic_text(canvas, "M", cy + 2, C_ECYAN, t, 97.60, 1.0, style="swing_pendulum", cx=cx, compact=False, size=5, beat=beat, accent_rgb=C_WHITE, shadow_rgb=C_SLATE, bg_rgb=sub_bg)
    canvas.draw_centered_text(stage_bot - 2, "SUBMIT  //  MARIONETTE_BOUND  //  DOF = 0", C_MUTED, sub_bg)
    draw_formula_banner(canvas, "Authority: M <= S  |  CHAINS & STRINGS ENGAGED", stage_top + 2, C_ECYAN, sub_bg)
