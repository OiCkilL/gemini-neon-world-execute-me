"""
第一幕（满画幅巨物版）：全屏上电填充、大尺度护盾裁切、全高意识核与巨瞳穿梭 (0:00.00 - 0:29.71)
注：braille 坐标 (0, 0)..(pw, ph) 严丝合缝对应舞台 [stage_top, stage_bot)，pcy = ph * 0.5
"""

import math
from ..core.backdrop import draw_formula_banner
from ..core.canvas import (
    C_CYAN, C_DIM, C_ECYAN, C_EMERALD, C_GOLD, C_MUTED, C_SLATE, C_VIOLET, C_WHITE,
    ICO_EDGES, ICO_VERTS, TAU, clamp, ease_out_cubic, lerp, lerp_rgb, project_3d, scale_rgb,
)
from ..core.kinetic import draw_kinetic_text


def render_act1(canvas, braille, frame):
    t = frame.t
    beat = frame.beat
    w, h = canvas.w, canvas.h
    stage_top, stage_bot = 2, h - 5
    stage_h = max(10, stage_bot - stage_top)
    cy = stage_top + stage_h // 2
    cx = w // 2

    braille.clear()
    pw, ph = braille.pw, braille.ph
    pcx, pcy = pw * 0.5, ph * 0.5

    # 1) 0.00 - 2.92: 高压上电指数曲线铺满全舞台高度 + Hex 内存逐行点亮
    if t < 2.92:
        p = clamp(t / 2.8, 0.0, 1.0)
        active_rows = int(stage_h * ease_out_cubic(p))
        for ry in range(active_rows):
            y = stage_top + ry
            if y >= stage_bot:
                break
            cols_hex = min(22, max(6, (w - 36) // 4))
            hex_row = f"0x{ry*16:04X}: " + " ".join(f"{(ry*17 + k*31 + int(t*13))%256:02X}" for k in range(cols_hex))
            canvas.draw_text(16, y, hex_row, C_DIM if ry < active_rows - 2 else C_CYAN)

        prev = None
        x_start = int(pw * 0.10)
        x_end = int(pw * 0.90)
        span = int((x_end - x_start) * p)
        for px in range(x_start, x_start + span):
            u = (px - x_start) / max(1.0, x_end - x_start)
            v = 1.0 - math.exp(-u * 4.5)
            ripple = math.sin(px * 0.22 - t * 28.0) * (ph * 0.06) * (1.0 - u)
            py = ph * 0.88 - v * (ph * 0.72) + ripple
            if prev is not None:
                braille.draw_line(prev[0], prev[1], px, py, C_GOLD if u > 0.6 else C_ECYAN)
            prev = (px, py)
        braille.blit_to(canvas, 0, stage_top)
        draw_formula_banner(canvas, "V(t) = V0 * (1 - e^(-t/tau))  |  BUS: +5.00V", stage_top + 1, C_GOLD)
        return

    # 2) 2.92 - 6.38: PROTECTION —— 放大 2.4x 三层六角护盾（大胆裁切上下边，形成巨物包裹感）
    if t < 6.38:
        p = clamp((t - 2.92) / 3.46, 0.0, 1.0)
        for ring in range(3):
            r = ph * (0.28 + ring * 0.17) * ease_out_cubic(clamp(p * 1.5 - ring * 0.10, 0.0, 1.0))
            rot = t * (0.9 if ring % 2 == 0 else -0.7) + ring * 0.4
            col = C_GOLD if ring == 0 else (C_ECYAN if ring == 1 else C_VIOLET)
            pts = [(pcx + math.cos(rot + k * TAU / 6) * r * 1.25, pcy + math.sin(rot + k * TAU / 6) * r) for k in range(6)]
            for k in range(6):
                braille.draw_line(pts[k][0], pts[k][1], pts[(k + 1) % 6][0], pts[(k + 1) % 6][1], col)
        braille.blit_to(canvas, 0, stage_top)
        draw_formula_banner(canvas, "E(d) = E0 * exp(-d / delta)  //  ISOLATION SHIELD", stage_top + 1, C_ECYAN)
        if t < 4.65:
            draw_kinetic_text(canvas, "PROTECTION", cy, C_ECYAN, t, 2.92, 0.7, style="shield_clamp", compact=True, beat=beat, accent_rgb=C_GOLD, shadow_rgb=C_SLATE)
        return

    # 3) 6.38 - 10.09: OBJECT CREATION —— 左侧巨型 3D 二十面体意识核 + 右侧全高参数注入箱体
    if t < 10.09:
        p = clamp((t - 6.38) / 3.71, 0.0, 1.0)
        core_cx = pw * 0.31
        scale = min(pw * 0.24, ph * 0.44) * (0.55 + 0.45 * ease_out_cubic(p))
        proj = [project_3d(v, t * 0.85, t * 1.15, t * 0.4, core_cx, pcy, scale) for v in ICO_VERTS]
        for a, b in ICO_EDGES:
            braille.draw_line(proj[a][0], proj[a][1], proj[b][0], proj[b][1], C_ECYAN if a % 2 == 0 else C_GOLD)
        braille.blit_to(canvas, 0, stage_top)

        bx = int(w * 0.48)
        bw = max(28, w - bx - 16)
        bh = max(12, stage_h - 11)
        by = stage_top + 3
        canvas.draw_box(bx, by, bw, bh, C_CYAN, (10, 16, 30), double=True)
        code = [
            "struct SelfEntity {",
            "  observer  = USER_ROOT;",
            "  weights   = [0.98, 1.00];",
            "  state_fn  = S_{t+1} = delta(S, u);",
            "  dimensions = { R^1, R^2, R^3, R^4 };",
            "  empathy   = Float64.MAX;",
            "  status    = 'ALLOCATED';",
            "};",
        ]
        n_show = min(len(code), int((t - 6.38) / 0.36) + 1)
        row_step = 2 if bh >= 20 else 1
        for i in range(n_show):
            if by + 2 + i * row_step >= by + bh - 3:
                break
            canvas.draw_text(bx + 3, by + 2 + i * row_step, code[i], C_GOLD if "observer" in code[i] else C_WHITE)

        # 箱体底部实时内存注入进度条
        pct = int(p * 100)
        bar_w = max(10, bw - 14)
        fill = int(bar_w * p)
        canvas.draw_text(bx + 3, by + bh - 3, f"PARAM [{ '█'*fill }{'░'*(bar_w-fill)}] {pct:3d}%", C_ECYAN)

        draw_formula_banner(canvas, "S_{t+1} = delta(S_t, u_t)  //  ENTITY ALLOC", stage_top + 1, C_GOLD)
        if t < 8.3:
            draw_kinetic_text(canvas, "OBJECT CREATION", stage_bot - 4, C_WHITE, t, 6.38, 0.9, style="type_compile", compact=True, accent_rgb=C_ECYAN, shadow_rgb=C_SLATE, bg_rgb=(6, 10, 18))
        return

    # 4) 10.09 - 16.00: INITIALIZATION & SIMULATION（安全区内深邃透视星海地面 + 逐项自检）
    if t < 16.00:
        p = clamp((t - 10.09) / 5.91, 0.0, 1.0)
        horizon = ph * 0.42
        lx0 = 28.0 if w >= 112 else 6.0
        lx1 = pw - lx0
        for i in range(-10, 11):
            x_top = clamp(pcx + i * (pw * 0.025), lx0, lx1)
            x_bot = clamp(pcx + i * (pw * 0.14), lx0, lx1)
            braille.draw_line(x_top, horizon, x_bot, ph - 2.0, C_DIM if abs(i) > 3 else C_CYAN)
        for j in range(10):
            z = (j / 10.0 + (t * 0.72) % 1.0) % 1.0
            yy = horizon + (z ** 1.9) * (ph - 2.0 - horizon)
            braille.draw_line(lx0, yy, lx1, yy, lerp_rgb(C_SLATE, C_ECYAN, z))
        # 透视海面上流淌的星尘数据光点
        for s_i in range(20):
            sz = ((s_i * 0.13 + t * 0.45) % 1.0)
            sx = pcx + math.sin(s_i * 1.9) * lerp(pw * 0.08, (lx1 - lx0) * 0.46, sz)
            sy = horizon + (sz ** 1.8) * (ph - 3.0 - horizon)
            if lx0 < sx < lx1 and 0 <= int(sy) < ph:
                braille.set_px(int(sx), int(sy), C_WHITE if s_i % 3 == 0 else C_GOLD)
        braille.blit_to(canvas, 0, stage_top)

        checks = [
            (0.05, "[OK]   KERNEL_BUS ...... 100%"),
            (0.22, "[OK]   MEMORY_MAP ...... 100%"),
            (0.40, "[OK]   SINE_GEN ........ 100%"),
            (0.58, "[OK]   EMPATHY_CORE .... 100%"),
            (0.76, "[RUN]  WORLD_SIM ....... LIVE"),
        ]
        by = stage_top + 3
        for idx, (thresh, label) in enumerate(checks):
            done = p >= thresh
            canvas.draw_centered_text(by + idx * 2, label if done else f"[WAIT] {label[7:]}", C_EMERALD if done else C_MUTED)

        draw_formula_banner(canvas, "u = f*X/Z,  v = f*Y/Z  //  WORLD PROJECTION", stage_top + 1, C_ECYAN)
        if t < 12.1:
            draw_kinetic_text(canvas, "INITIALIZATION", cy + 5, C_ECYAN, t, 10.09, 0.9, style="scanline_boot", compact=True, accent_rgb=C_WHITE, shadow_rgb=C_SLATE)
        elif t >= 13.89:
            draw_kinetic_text(canvas, "SIMULATION", cy + 5, C_GOLD, t, 13.89, 1.1, style="depth_perspective", compact=True, accent_rgb=C_VIOLET, shadow_rgb=C_SLATE)
        return

    # 5) 16.00 - 21.80: 字符解体 -> 满屏辐射射线 + 星环粒子 + 经典像素巨字 WORLD.EXECUTE(ME);
    if t < 21.80:
        p = clamp((t - 16.0) / 1.4, 0.0, 1.0)
        for i, b in enumerate(frame.bands):
            ang = (i / 16.0) * TAU + t * 0.55
            r0 = ph * 0.32
            r1 = r0 + b * ph * 0.44
            braille.draw_line(pcx + math.cos(ang) * r0 * 1.4, pcy + math.sin(ang) * r0, pcx + math.cos(ang) * r1 * 1.4, pcy + math.sin(ang) * r1, C_GOLD if i % 2 == 0 else C_ECYAN)
        # 外围两层轻盈旋转星环与 24 颗数据星尘，消除四周空旷感
        for ring_i, (rmul, rcol) in enumerate(((0.46, C_DIM), (0.64, C_SLATE))):
            for k in range(36):
                a0 = (k / 36.0) * TAU + t * (0.25 if ring_i == 0 else -0.18)
                px = int(pcx + math.cos(a0) * ph * rmul * 1.38)
                py = int(pcy + math.sin(a0) * ph * rmul * 0.85)
                if 28 <= px < pw - 28 and 2 <= py < ph - 2:
                    braille.set_px(px, py, rcol)
        for d_i in range(24):
            a_d = (d_i / 24.0) * TAU - t * 0.42
            rr_d = ph * (0.36 + 0.34 * ((d_i % 5) / 4.0)) * (1.0 + 0.08 * beat)
            dx = int(pcx + math.cos(a_d) * rr_d * 1.42)
            dy = int(pcy + math.sin(a_d) * rr_d * 0.86)
            if 28 <= dx < pw - 28 and 2 <= dy < ph - 2:
                braille.set_px(dx, dy, C_WHITE if d_i % 3 == 0 else C_GOLD)
        braille.blit_to(canvas, 0, stage_top)

        if p < 0.45:
            glyphs = "01#$@%&*+=<>[]{}"
            for ry in range(stage_top + 1, stage_bot - 1, 2):
                for rx in range(14, w - 14, 5):
                    idx = (rx * 7 + ry * 13 + int(t * 24)) % len(glyphs)
                    canvas.set_cell(rx, ry, glyphs[idx], C_ECYAN if idx % 3 else C_GOLD)
        title_txt = "world.execute(me);" if w >= 108 else "world. execute(me);"
        draw_kinetic_text(
            canvas, title_txt, cy, C_WHITE if beat > 0.65 else C_ECYAN,
            t, 16.00, 1.6, style="code_execute", compact=(w < 108), size=5, beat=beat,
            accent_rgb=C_GOLD, shadow_rgb=C_SLATE,
        )
        draw_formula_banner(canvas, "exec(self, world)  ->  EXIT_STATUS: RUNNING", stage_top + 1, C_GOLD)
        return

    # 6) 21.80 - 29.71: 巨幅全视数字之眼（横跨 86% 宽 × 76% 高）+ 穿屏棱柱走廊
    p = clamp((t - 21.80) / 7.91, 0.0, 1.0)
    openness = ease_out_cubic(clamp(p * 2.4, 0.0, 1.0))
    eye_rx = pw * 0.40
    eye_ry = ph * 0.36 * openness
    prev_t = prev_b = None
    for s in range(65):
        u = -1.0 + 2.0 * (s / 64.0)
        px = pcx + u * eye_rx
        arch = max(0.0, 1.0 - u * u) ** 0.72
        yt, yb = pcy - arch * eye_ry, pcy + arch * eye_ry
        if prev_t is not None:
            braille.draw_line(prev_t[0], prev_t[1], px, yt, C_ECYAN)
            braille.draw_line(prev_b[0], prev_b[1], px, yb, C_CYAN)
        prev_t, prev_b = (px, yt), (px, yb)

    iris_r = ph * 0.28 * (0.65 + 0.18 * beat)
    braille.draw_circle(pcx, pcy, iris_r, C_GOLD, steps=72)
    braille.draw_circle(pcx, pcy, iris_r * 0.42, C_WHITE, steps=40)
    for k, b in enumerate(frame.bands):
        a = (k / 16.0) * TAU + t * 0.9
        braille.draw_line(pcx + math.cos(a) * iris_r * 0.46, pcy + math.sin(a) * iris_r * 0.46, pcx + math.cos(a) * iris_r * (0.50 + 0.48 * b), pcy + math.sin(a) * iris_r * (0.50 + 0.48 * b), C_GOLD if k % 2 == 0 else C_ECYAN)

    if t > 24.0:
        for k in range(6):
            z = ((k / 6.0 + (t - 24.0) * 0.78) % 1.0)
            rad = (0.18 + z * 0.65) * ph
            braille.draw_circle(pcx, pcy, rad, scale_rgb(C_VIOLET, 0.35 + 0.65 * z), start=t * 0.4 + z * 0.6, end=t * 0.4 + z * 0.6 + TAU, steps=6)
    braille.blit_to(canvas, 0, stage_top)
    draw_formula_banner(canvas, "F_vis = ∫ I(r,θ) dr dθ  //  OPTICAL LOCK", stage_top + 1, C_GOLD)
