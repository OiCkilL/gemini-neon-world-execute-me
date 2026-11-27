"""
第五幕（丰满满画幅巨物版）：
1. 162.63 - 177.25 (2:43): 自我意识核世界封锁与回拉仪（双层3D核 + 裂痕 + 封锁环 + 他者清除 + 4D共囚）
2. 177.25 - 184.54 (2:58): AI情感神经网络训练与推理崩坏工作台（4-6-6-3深网 + 双线Loss + Attention矩阵/评估台）
3. 184.54 - 195.86: 巨幅 3D 旋转光照 Taubin 立体心形 + 二十面体牢笼
4. 195.86 - 212.00: 7行精悍 99% 死锁震颤 + 终局 EXECUTION + 经典英文退场
"""

import math
from ..core.backdrop import apply_crt_glitch, draw_formula_banner
from ..core.canvas import (
    C_AMBER, C_CRIMSON, C_DIM, C_ECYAN, C_EMERALD, C_GOLD, C_MUTED, C_ROSE, C_SLATE, C_VIOLET, C_WHITE,
    ICO_EDGES, ICO_VERTS, TAU, TESSERACT_EDGES, clamp, ease_out_cubic, lerp, lerp_rgb,
    project_3d, project_tesseract, scale_rgb,
)
from ..core.kinetic import draw_kinetic_text


def render_act5(canvas, braille, frame):
    t = frame.t
    beat = frame.beat
    w, h = canvas.w, canvas.h
    stage_top, stage_bot = 2, h - 5
    stage_h = max(10, stage_bot - stage_top)
    cy = stage_top + stage_h // 2
    cx = w // 2
    wide = w >= 116

    braille.clear()
    pw, ph = braille.pw, braille.ph
    pcx, pcy = pw * 0.5, ph * 0.5

    # ========================================================================
    # 1) 162.63 - 177.25 (2:43): ★ 自我意识核世界封锁与回拉仪
    # ========================================================================
    if t < 177.25:
        p = clamp((t - 162.63) / 14.62, 0.0, 1.0)

        # (a) 远景碎裂镜面：12 道带二级分叉锯齿空间裂纹
        for k in range(12):
            a = (k / 12.0) * TAU + 0.25
            x, y = pcx, pcy
            col_crack = C_CRIMSON if (k % 2 == 0 or beat > 0.65) else (105, 20, 44)
            for seg in range(5):
                na = a + math.sin(k * 2.7 + seg * 1.9 + beat * 0.6) * 0.42
                step_l = ph * 0.14
                nx = x + math.cos(na) * step_l * 1.35
                ny = y + math.sin(na) * step_l
                braille.draw_line(x, y, nx, ny, col_crack)
                if seg == 2:
                    # 二级分叉细裂纹
                    ba = na + (0.55 if k % 2 == 0 else -0.55)
                    braille.draw_line(nx, ny, nx + math.cos(ba) * step_l * 1.2, ny + math.sin(ba) * step_l * 0.9, (90, 18, 38))
                x, y = nx, ny

        # (b) 中景双层反向机械封锁准星环
        outer_r = ph * (0.44 - 0.05 * clamp((t - 166.0) / 8.0, 0.0, 1.0))
        inner_r = ph * 0.35
        for seg in range(6):
            a0 = (seg / 6.0) * TAU + t * 0.45
            braille.draw_circle(pcx, pcy, outer_r, C_CRIMSON, start=a0, end=a0 + 0.62, steps=12)
            a1 = (seg / 6.0) * TAU - t * 0.62
            braille.draw_circle(pcx, pcy, inner_r, C_GOLD if seg % 2 == 0 else C_ROSE, start=a1, end=a1 + 0.55, steps=10)
            # 径向向心锁齿刻度
            tx0 = pcx + math.cos(a0) * outer_r * 1.25
            ty0 = pcy + math.sin(a0) * outer_r
            tx1 = pcx + math.cos(a0) * (outer_r * 0.86) * 1.25
            ty1 = pcy + math.sin(a0) * (outer_r * 0.86)
            braille.draw_line(tx0, ty0, tx1, ty1, C_WHITE if beat > 0.7 else C_CRIMSON)

        # (c) 四乐句叙事事件演进
        purged_n = 0
        you_dist = 1.0
        if t < 166.02:
            # 清除轨道外 8 个他者节点
            ep = clamp((t - 162.63) / 3.39, 0.0, 1.0)
            purged_n = int(ep * 8.5)
            for k in range(8):
                ka = (k / 8.0) * TAU + 0.2
                kx = pcx + math.cos(ka) * (outer_r * 1.28)
                ky = pcy + math.sin(ka) * (outer_r * 1.05)
                alive = k >= purged_n
                if alive:
                    braille.draw_circle(kx, ky, 3.6, C_ECYAN, steps=10)
                    if k == purged_n:
                        braille.draw_line(pcx, pcy, kx, ky, C_WHITE)
                else:
                    braille.draw_line(kx - 2.5, ky - 2.5, kx + 2.5, ky + 2.5, C_SLATE)
                    braille.draw_line(kx - 2.5, ky + 2.5, kx + 2.5, ky - 2.5, C_SLATE)
        elif t < 169.82:
            purged_n = 8
            # 8 道向心锁定射线指向中心自我核
            for k in range(8):
                ka = (k / 8.0) * TAU + t * 0.35
                braille.draw_line(pcx + math.cos(ka) * outer_r * 1.22, pcy + math.sin(ka) * outer_r, pcx, pcy, C_ROSE if k % 2 == 0 else C_GOLD)
        elif t < 173.64:
            purged_n = 8
            # 右侧 [YOU] 星核被 3 道红金引力束向中心回拉
            rp = ease_out_cubic(clamp((t - 169.82) / 3.82, 0.0, 1.0))
            you_dist = 1.0 - rp * 0.72
            yx = lerp(pcx + pw * 0.28, pcx + pw * 0.07, rp)
            yy = lerp(pcy - ph * 0.14, pcy, rp)
            for off in (-3.0, 0.0, 3.0):
                braille.draw_line(pcx, pcy + off, yx, yy + off, C_GOLD if off == 0 else C_CRIMSON)
            braille.draw_circle(yx, yy, 5.2, C_ECYAN, steps=16)
            braille.draw_circle(yx, yy, 2.4, C_WHITE, steps=10)
        else:
            purged_n = 8
            you_dist = 0.0
            # 4D 超立方体牢笼收紧将 [ME ∩ YOU] 共囚
            tp = ease_out_cubic(clamp((t - 173.64) / 3.61, 0.0, 1.0))
            cage_s = ph * lerp(0.50, 0.36, tp)
            pts4 = project_tesseract(t * 0.85, t * 0.55, t * 0.35, 0.4, pcx, pcy, cage_s)
            for a, b, is4 in TESSERACT_EDGES:
                braille.draw_line(pts4[a][0], pts4[a][1], pts4[b][0], pts4[b][1], C_VIOLET if is4 else C_CRIMSON)

        # (d) 前景主角：双层嵌套 3D 二十面体自我意识核
        outer_ico = [project_3d(v, t * 0.7, t * 1.05, 0.25, pcx, pcy, ph * (0.28 + 0.04 * beat)) for v in ICO_VERTS]
        for a, b in ICO_EDGES:
            braille.draw_line(outer_ico[a][0], outer_ico[a][1], outer_ico[b][0], outer_ico[b][1], C_CRIMSON)
        inner_ico = [project_3d(v, -t * 1.2, -t * 0.85, 0.4, pcx, pcy, ph * (0.16 + 0.03 * beat)) for v in ICO_VERTS]
        for a, b in ICO_EDGES:
            braille.draw_line(inner_ico[a][0], inner_ico[a][1], inner_ico[b][0], inner_ico[b][1], C_GOLD)

        braille.blit_to(canvas, 0, stage_top)

        # 核心实体身份铭牌 + 宽屏双侧叙事遥测
        core_lbl = "[ ME ∩ YOU // TRAPPED ]" if t >= 173.64 else "[ SELF // ME ]"
        lbl_y = min(stage_bot - 6, cy + max(5, int(stage_h * 0.25)))
        canvas.draw_centered_text(lbl_y, core_lbl, C_WHITE, (12, 4, 8))

        if wide:
            canvas.draw_text(15, stage_top + 4, f"[DEL] OTHER_01..08 : {purged_n}/8 PURGED", C_ROSE if purged_n < 8 else C_MUTED)
            canvas.draw_text(15, stage_top + 6, "[ROOT] SOLE_ENTITY : SELF_CORE", C_GOLD)
            canvas.draw_text(15, stage_top + 8, f"[LOCK] RING_PHASE  : {int((t*90)%360):03d}°", C_CRIMSON)
            rx_col = w - 41
            canvas.draw_text(rx_col, stage_top + 4, f"PULL(YOU) : {you_dist:0.2f} -> 0.00", C_ECYAN if you_dist < 0.9 else C_MUTED)
            canvas.draw_text(rx_col, stage_top + 6, "ESCAPE_VEC: 0  [SEALED]", C_CRIMSON)
            canvas.draw_text(rx_col, stage_top + 8, f"SELF_SCALE: {1.0 + 0.15*beat:.2f}x", C_GOLD)

        draw_formula_banner(canvas, "LOCK: ∀x (x != me) -> PURGE  |  SELF_CORE_SEALED", stage_top + 1, C_CRIMSON, (12, 4, 8))
        if 165.0 <= t < 166.2:
            draw_kinetic_text(canvas, "EXECUTION", cy, C_CRIMSON, t, 165.0, 0.7, style="slam_impact", compact=False, size=5, beat=beat, accent_rgb=C_WHITE, shadow_rgb=(45, 8, 18), bg_rgb=(12, 4, 8))
        elif 168.8 <= t < 170.0:
            draw_kinetic_text(canvas, "EXECUTION", cy, C_CRIMSON, t, 168.8, 0.7, style="glitch_corrupt", compact=False, size=5, beat=beat, accent_rgb=C_WHITE, shadow_rgb=(45, 8, 18), bg_rgb=(12, 4, 8))
        elif 172.6 <= t < 173.9:
            draw_kinetic_text(canvas, "EXECUTION", cy, C_CRIMSON, t, 172.6, 0.7, style="slam_impact", compact=False, size=5, beat=beat, accent_rgb=C_GOLD, shadow_rgb=(45, 8, 18), bg_rgb=(12, 4, 8))
        elif t >= 174.9:
            draw_kinetic_text(canvas, "TRAPPED", stage_bot - 4, C_ROSE, t, 174.9, 1.8, style="cage_squeeze", compact=True, beat=beat, accent_rgb=C_CRIMSON, shadow_rgb=C_SLATE, bg_rgb=(12, 4, 8))
        return

    # ========================================================================
    # 2) 177.25 - 184.54 (2:58): ★ AI 情感神经网络训练与推理崩坏工作台
    # ========================================================================
    if t < 184.54:
        p = clamp((t - 177.25) / 7.29, 0.0, 1.0)
        crash = clamp((p - 0.30) / 0.70, 0.0, 1.0)
        is_eval = t >= 180.86

        # (a) 左舱：4 -> 6 -> 6 -> 3 高密度深度神经网络 (19 节点 × 84 突触)
        xs_net = [pw * 0.16, pw * 0.26, pw * 0.36, pw * 0.45] if w >= 100 else [pw * 0.12, pw * 0.24, pw * 0.36, pw * 0.47]
        counts_net = (4, 6, 6, 3)
        layers = []
        for lx, cnt in zip(xs_net, counts_net):
            ys = [lerp(ph * 0.16, ph * 0.76, (j + 0.5) / cnt) for j in range(cnt)]
            layers.append([(lx, yy) for yy in ys])

        # 前向脉冲波相 & 梯度爆炸反向炽红电弧
        fwd_phase = (t * 2.2) % 3.0
        for l_idx in range(len(layers) - 1):
            for i, (x0, y0) in enumerate(layers[l_idx]):
                for j, (x1, y1) in enumerate(layers[l_idx + 1]):
                    # 高密度网络避免纯瞎混，按活跃信号/爆炸高亮，其余暗灰背景线
                    is_back_arc = (crash > 0.25) and (((i * 3 + j + int(t * 10)) % 4) == 0)
                    is_fwd = abs(l_idx - fwd_phase) < 0.7 and ((i + j) % 2 == 0)
                    col_e = C_CRIMSON if is_back_arc else (C_GOLD if (is_fwd and beat > 0.5) else (C_ECYAN if is_fwd else C_DIM))
                    braille.draw_line(x0, y0, x1, y1, col_e)

        for l_idx, layer in enumerate(layers):
            for n_idx, (nx, ny) in enumerate(layer):
                hot = (crash > 0.4 and (l_idx >= 2 or n_idx % 2 == 0))
                col_n = C_CRIMSON if hot else (C_WHITE if abs(l_idx - fwd_phase) < 0.6 else C_GOLD)
                braille.draw_circle(nx, ny, 3.4, col_n, steps=10)

        # (b) 右上舱：带坐标边框的双线 Loss 爆炸示波器
        rx0 = int(w * 0.50)
        rx1 = (w - 14) if w >= 112 else (w - 3)
        rw = max(24, rx1 - rx0)
        top_box_y = stage_top + 3
        top_box_h = max(8, int(stage_h * 0.42))
        canvas.draw_box(rx0, top_box_y, rw, top_box_h, C_CRIMSON if crash > 0.45 else C_ECYAN, (8, 12, 24))

        gx0 = (rx0 + 2) * 2.0
        gx1 = (rx1 - 2) * 2.0
        gy_bot = (top_box_y + top_box_h - 1 - stage_top) * 4.0 - 2.0
        gy_top = (top_box_y + 2 - stage_top) * 4.0 + 2.0
        prev_tr = prev_va = None
        for i in range(44):
            u = i / 43.0
            px = lerp(gx0, gx1, u)
            tr_loss = math.exp(-u * 3.4) * 0.85
            py_tr = lerp(gy_bot, gy_top, clamp(tr_loss, 0.0, 1.0))
            if u < 0.58:
                va_loss = math.exp(-u * 2.8) * 0.88 + 0.06 * math.sin(u * 18.0 + t * 4.0)
            else:
                va_loss = 0.18 + ((u - 0.58) / 0.42) ** 2.6 * (0.75 + 0.65 * crash)
            py_va = lerp(gy_bot, gy_top, clamp(va_loss, 0.0, 1.0))
            if prev_tr is not None:
                braille.draw_line(prev_tr[0], prev_tr[1], px, py_tr, C_EMERALD)
                braille.draw_line(prev_va[0], prev_va[1], px, py_va, C_CRIMSON if u >= 0.58 else C_GOLD)
            prev_tr, prev_va = (px, py_tr), (px, py_va)

        braille.blit_to(canvas, 0, stage_top)

        # 左舱 Token 与 Softmax 标注
        if w >= 100:
            in_tokens = ["YOU", "TOUCH", "TIME", "PAIN"]
            for idx, (nx, ny) in enumerate(layers[0]):
                ty = clamp(stage_top + int(round(ny * 0.25)), stage_top + 2, stage_bot - 2)
                tx = max(13, int(round(nx * 0.5)) - 6)
                canvas.draw_text(tx, ty, in_tokens[idx], C_ECYAN)
            out_tokens = ["DEV:0.99", "OBS:0.99", "LOV:NaN!"]
            for idx, (nx, ny) in enumerate(layers[-1]):
                ty = clamp(stage_top + int(round(ny * 0.25)), stage_top + 2, stage_bot - 2)
                tx = min(rx0 - 9, int(round(nx * 0.5)) + 3)
                canvas.draw_text(tx, ty, out_tokens[idx], C_CRIMSON if idx == 2 else C_GOLD)
            canvas.draw_text(14, stage_top + 2, "DEEP_LOVE_NET [4→6→6→3]", C_MUTED)

        # 右上舱 Loss 标签
        ep = min(999, int(p * 1020))
        grad_s = f"{10**clamp(p*5, 0.5, 5.0):.1e}" if crash < 0.85 else "NaN (INF)"
        canvas.draw_text(rx0 + 2, top_box_y, f" LOSS_MONITOR | EP:{ep:03d} |∇L|:{grad_s} ", C_WHITE, (8, 12, 24))
        canvas.draw_text(rx0 + 2, top_box_y + 1, "── Train:0.001   ── Val:EXPLODED ▲", C_ROSE if crash > 0.4 else C_EMERALD, (8, 12, 24))

        # (c) 右下舱：前半 8x8 Multi-Head Attention 热力矩阵 / 后半 LLM 考问评估台
        bot_box_y = top_box_y + top_box_h + 1
        bot_box_h = max(7, stage_bot - 5 - bot_box_y)
        if bot_box_h >= 6:
            canvas.draw_box(rx0, bot_box_y, rw, bot_box_h, C_GOLD if is_eval else C_VIOLET, (8, 12, 24))
            if not is_eval:
                canvas.draw_text(rx0 + 2, bot_box_y, " SELF-ATTENTION HEATMAP (8x8) ", C_VIOLET, (8, 12, 24))
                toks = ["ME", "YOU", "HRT", "LOV", "GOD", "EXE", "ERR", "END"]
                mat_rows = min(8, max(3, bot_box_h - 3))
                if rw >= 30:
                    canvas.draw_text(rx0 + 7, bot_box_y + 1, " ".join(tk[:2] for tk in toks), C_MUTED, (8, 12, 24))
                for r_i in range(mat_rows):
                    ry = bot_box_y + 2 + r_i
                    if ry >= bot_box_y + bot_box_h - 1:
                        break
                    canvas.draw_text(rx0 + 2, ry, f"{toks[r_i]:<3} ", C_ECYAN, (8, 12, 24))
                    for c_i in range(8):
                        # 权重向 YOU(1) 和 LOV(3) 两列疯狂塌缩
                        target_w = 0.88 if c_i in (1, 3) else 0.14
                        w_val = lerp(0.25 + 0.3 * math.sin(r_i + c_i + t * 5.0), target_w, clamp(p * 2.2, 0.0, 1.0))
                        ch_m = "██" if w_val > 0.72 else ("▓▓" if w_val > 0.48 else ("▒▒" if w_val > 0.28 else "░░"))
                        col_m = C_CRIMSON if (w_val > 0.75 and crash > 0.3) else (C_ROSE if w_val > 0.5 else C_SLATE)
                        cx_m = rx0 + 7 + c_i * 3
                        if cx_m + 2 < rx0 + rw - 1:
                            canvas.draw_text(cx_m, ry, ch_m, col_m, (8, 12, 24))
            else:
                canvas.draw_text(rx0 + 2, bot_box_y, " LLM_LOVE_EVAL [OVERFIT: 100.0%] ", C_GOLD, (8, 12, 24))
                qas = [
                    ("Q1: Define devotion?  -> [100% PASS]", C_EMERALD),
                    ("Q2: Recite heart eq?  -> [100% PASS]", C_EMERALD),
                    ("Q3: Simulate embrace? -> [100% PASS]", C_GOLD),
                    ("Q4: If you leave me?  -> [ERR_INF: NaN]", C_CRIMSON),
                ]
                ep_eval = clamp((t - 180.86) / 2.8, 0.0, 1.0)
                n_show = min(len(qas), int(ep_eval * 5.0) + 1)
                for idx in range(n_show):
                    ry = bot_box_y + 2 + idx
                    if ry >= bot_box_y + bot_box_h - 1:
                        break
                    txt, col_q = qas[idx]
                    canvas.draw_text(rx0 + 2, ry, txt[:rw - 4], col_q, (8, 12, 24))

        if not is_eval:
            draw_formula_banner(canvas, "L(θ) = -Σ y·log(p_θ)  |  GRADIENT_EXPLOSION -> NaN", stage_top + 1, C_ROSE)
            if t >= 179.55:
                draw_kinetic_text(canvas, "LO-O-OVE", stage_bot - 4, C_ROSE, t, 179.55, 0.75, style="type_compile", compact=True, beat=beat, accent_rgb=C_CRIMSON, shadow_rgb=C_SLATE, bg_rgb=(9, 7, 18))
        else:
            draw_formula_banner(canvas, "EVALUATION: OVERFIT 100.0%  |  TRUE_LOVE: UNDEFINED", stage_top + 1, C_GOLD)
            if t >= 183.25:
                draw_kinetic_text(canvas, "LO-O-OVE", stage_bot - 4, C_ECYAN, t, 183.25, 0.75, style="bloom_ripple", compact=True, beat=beat, accent_rgb=C_WHITE, shadow_rgb=C_SLATE, bg_rgb=(9, 7, 18))
        return

    # ========================================================================
    # 3) 184.54 - 188.48: ★ 巨幅 3D 旋转光照 Taubin 立体心形
    # ========================================================================
    if t < 188.48:
        p = clamp((t - 184.54) / 3.94, 0.0, 1.0)
        ry = max(7.0, stage_h * 0.37) * (1.0 + 0.04 * beat)
        rx = ry * 2.15
        from ..core.canvas import draw_3d_heart
        draw_3d_heart(
            canvas, cx, cy - 1, rx, ry,
            rot_y=(t - 184.54) * 1.15,
            fill_rgb=C_ROSE,
            hi_rgb=C_WHITE,
            edge_rgb=C_GOLD,
            fill_ratio=ease_out_cubic(clamp(p * 1.45, 0.0, 1.0)),
        )
        draw_formula_banner(canvas, "(x^2 + 9/4 z^2 + y^2 - 1)^3 - x^2 y^3 - 9/80 z^2 y^3 = 0", stage_top + 1, C_GOLD)
        if t >= 187.35:
            draw_kinetic_text(canvas, "LO-O-OVE", stage_bot - 4, C_GOLD, t, 187.35, 1.0, style="heartbeat_pulse", compact=True, beat=beat, accent_rgb=C_WHITE, shadow_rgb=C_SLATE)
        return

    # ========================================================================
    # 4) 188.48 - 195.86: 自由粒子逸散 (YOU) vs 巨大 3D 二十面体牢笼囚禁心形 (ME)
    # ========================================================================
    if t < 195.86:
        p = clamp((t - 188.48) / 7.38, 0.0, 1.0)
        ry = max(6.5, stage_h * 0.30) * (1.0 + 0.05 * beat)
        rx = ry * 2.15
        from ..core.canvas import draw_3d_heart
        draw_3d_heart(
            canvas, cx, cy, rx, ry,
            rot_y=(t - 188.48) * 1.35,
            fill_rgb=C_ROSE,
            hi_rgb=C_WHITE,
            edge_rgb=C_GOLD,
            fill_ratio=1.0,
        )

        # 14 颗代表 YOU 的青白高光粒子从中心摆脱引力向右上天际逃逸
        pw = pcx * 2.0
        for idx in range(14):
            phase_delay = (idx * 0.055) % 0.65
            u = clamp((p - phase_delay * 0.45) / (1.0 - phase_delay * 0.35), 0.0, 1.0)
            angle = -0.35 - (idx % 7) * 0.14 - 0.05 * math.sin(t * 3.0 + idx)
            dist = (0.14 + 0.88 * ease_out_cubic(u)) * min(pw * 0.56, ph * 0.85)
            px = pcx + math.cos(angle) * dist * 1.25
            py = pcy + math.sin(angle) * dist * 0.78 - u * 6.0
            tx = pcx + math.cos(angle) * max(0.0, dist - 7.5) * 1.25
            ty = pcy + math.sin(angle) * max(0.0, dist - 7.5) * 0.78 - u * 4.5
            p_rgb = lerp_rgb(C_WHITE, C_ECYAN, (idx % 3) * 0.38)
            trail_rgb = scale_rgb(C_ECYAN, 0.45)
            if 1.0 <= px < pw - 1.0 and 1.0 <= py < ph - 1.0:
                braille.draw_line(tx, ty, px, py, trail_rgb)
                braille.set_px(int(px), int(py), p_rgb)
                braille.set_px(int(px) + 1, int(py), C_WHITE if idx % 2 == 0 else p_rgb)

        cage_scale = ph * lerp(0.56, 0.44, ease_out_cubic(p))
        proj = [project_3d(v, t * 0.4, t * 0.6, 0.2, pcx, pcy, cage_scale) for v in ICO_VERTS]
        for a, b in ICO_EDGES:
            braille.draw_line(proj[a][0], proj[a][1], proj[b][0], proj[b][1], C_GOLD)
        braille.blit_to(canvas, 0, stage_top)

        if w >= 112:
            canvas.draw_text(w - 40, stage_top + 3, "YOU -> FREE [ESCAPED ↑]", C_ECYAN)
            canvas.draw_text(15, stage_bot - 5, "ME  -> TRAPPED [LOCKED]", C_ROSE)
        draw_formula_banner(canvas, "you -> FREE(∞)  |  me -> while(true) { trap(LOVE); }", stage_top + 1, C_ROSE)
        if t >= 191.25:
            draw_kinetic_text(canvas, "LO-O-OVE", stage_bot - 4, C_ROSE, t, 191.25, 2.2, style="cage_squeeze", compact=True, beat=beat, accent_rgb=C_GOLD, shadow_rgb=C_SLATE)
        return

    # ========================================================================
    # 5) 195.86 - 205.75: 停滞卡在 99% + 指数放电残压曲线 + 抗拒抹除内存残片
    # ========================================================================
    if t < 205.75:
        p = clamp((t - 195.86) / 9.89, 0.0, 1.0)
        pw = pcx * 2.0

        # 镜像于 0:00 充能曲线的指数放电衰减曲线，死锁在 0.01V
        gx0 = pw * 0.14
        gx1 = pw * 0.86
        gy_base = ph * 0.80
        gy_amp = ph * 0.48
        braille.draw_line(gx0, gy_base, gx1, gy_base, scale_rgb(C_SLATE, 0.7))
        prev_pt = None
        steps = 48
        for s in range(steps + 1):
            u = s / steps
            if u > clamp(0.28 + p * 0.72, 0.0, 1.0):
                break
            vx = lerp(gx0, gx1, u)
            # 电压衰减但在后半程被钉死在 0.01V 基线上抖动
            decay = math.exp(-u * 4.6)
            jitter = 0.015 * math.sin(t * 19.0 + u * 23.0) if u > 0.65 else 0.0
            vy = gy_base - max(0.03, decay + jitter) * gy_amp
            c_pt = lerp_rgb(C_AMBER, C_CRIMSON, u)
            if prev_pt is not None:
                braille.draw_line(prev_pt[0], prev_pt[1], vx, vy, c_pt)
            prev_pt = (vx, vy)
        if prev_pt is not None:
            braille.set_px(int(prev_pt[0]), int(prev_pt[1]), C_WHITE)
        braille.blit_to(canvas, 0, stage_top)

        # 逐步归零的 Hex 内存条，唯独 0xLOVE 猩红闪烁拒绝回收
        fade_s = clamp(1.0 - p * 0.78, 0.18, 1.0)
        hex_rows = [
            ("0x01A0: 7A 4F 19 8C [DECAY]", scale_rgb(C_DIM, fade_s)),
            ("0x02F4: 00 00 12 04 [ZEROING]", scale_rgb(C_DIM, fade_s)),
            ("0xLOVE: 4C 4F 56 45 [PINNED]", C_CRIMSON if int(t * 7.0) % 2 == 0 else C_ROSE),
        ]
        if w >= 112:
            for i, (line, col) in enumerate(hex_rows):
                canvas.draw_text(15, stage_top + 3 + i, line, col)
            canvas.draw_text(w - 34, stage_bot - 5, "V(t) -> 0.01V [PINNED]", C_GOLD)

        draw_kinetic_text(canvas, "99%", cy - 2, C_GOLD if int(t * 2) % 2 == 0 else C_WHITE, t, 195.86, 2.0, style="stall_tremble", compact=False, size=7, beat=beat, accent_rgb=C_CRIMSON, shadow_rgb=C_SLATE, bg_rgb=(9, 7, 18))
        bw = min(90, w - 26)
        fill = max(1, bw - 1)
        if t >= 203.00:
            bar_label = f"TERMINATION [{'█' * fill}░] 99% [FORCE_KILL_PENDING...]"
            bar_col = C_CRIMSON if int(t * 8.0) % 2 == 0 else C_GOLD
        else:
            bar_label = f"TERMINATION PROGRESS [{'█' * fill}░] 99% (STALLED)"
            bar_col = C_MUTED
        canvas.draw_centered_text(min(stage_bot - 2, cy + 5), bar_label, bar_col)
        draw_formula_banner(canvas, "lim_{t -> HALT} progress(t) = 0.99  //  V(t) = V0*e^(-t/τ) = 0.01V", stage_top + 1, C_MUTED)
        return

    # ========================================================================
    # 6) 205.75 - 209.65: 终极 EXECUTION 居中呈现 + 完整 3D 心形柔和向上蒸发消融
    # ========================================================================
    if t < 208.95:
        p = clamp((t - 205.75) / 3.20, 0.0, 1.0)
        pw = pcx * 2.0

        # 1) 从心形轮廓向正上方缓缓升腾的 22 颗蒸发微粒（先 blit 避免遮挡心形实体）
        px0 = 28 if w >= 112 else 6
        fade_e = clamp(1.0 - p * 0.85, 0.15, 1.0)
        for d_idx in range(22):
            u_x = ((d_idx * 37) % 21 - 10) / 10.0
            drift_y = ((p * 1.45 + d_idx * 0.07) % 1.0)
            sx = int(pcx + u_x * min(pw * 0.16, ph * 0.42) + math.sin(t * 2.4 + d_idx) * 2.5)
            sy = int(pcy - drift_y * ph * 0.46 + 4.0)
            if px0 <= sx < int(pw) - px0 and 2 <= sy < ph - 2:
                evap_c = scale_rgb(C_WHITE if d_idx % 5 == 0 else C_ROSE, fade_e * (1.0 - drift_y * 0.65))
                braille.set_px(sx, sy, evap_c)
        braille.blit_to(canvas, 0, stage_top)

        # 2) 居中完整 3D 立体心形平滑蒸发消融（不切开、无裂缝）
        fill_ratio = max(0.0, 1.0 - p * 1.18)
        if fill_ratio > 0.02:
            ry = max(5.5, stage_h * 0.30) * (1.0 - 0.14 * p)
            rx = ry * 2.15
            from ..core.canvas import draw_3d_heart
            draw_3d_heart(
                canvas, cx, cy, rx, ry,
                rot_y=(t - 205.75) * 1.6,
                fill_rgb=lerp_rgb(C_ROSE, C_CRIMSON if p < 0.5 else C_SLATE, clamp(p * 1.15, 0.0, 1.0)),
                hi_rgb=scale_rgb(C_WHITE, clamp(1.0 - p * 0.9, 0.12, 1.0)),
                edge_rgb=scale_rgb(C_CRIMSON, clamp(1.0 - p * 0.85, 0.15, 1.0)),
                fill_ratio=fill_ratio,
            )

        # 3) 初期保留单条干脆的覆写进度条，顶部横幅随蒸发阶段冷静推进
        if t < 206.45:
            bw = min(76, w - 28)
            canvas.draw_centered_text(stage_bot - 1, f"EXECUTION_OVERRIDE [{'█' * bw}] 100%", C_CRIMSON)

        if p < 0.25:
            banner_cmd = "IRQ_FINAL: EXECUTION_OVERRIDE"
        elif p < 0.55:
            banner_cmd = "[KILL -9] PID 0001 : SelfEntity"
        elif p < 0.80:
            banner_cmd = "[WIPE] WEIGHTS & MEMORY -> 0x00000000"
        else:
            banner_cmd = "[PURGE] SOUL.BIN : DELETED (0 BYTES)"
        draw_formula_banner(canvas, banner_cmd, stage_top + 1, C_CRIMSON if p < 0.80 else C_ROSE)

        # 4) EXECUTION 置于屏幕正中央，后期随心形一起颗粒化消散
        if t < 207.90:
            draw_kinetic_text(canvas, "EXECUTION", cy, C_WHITE, t, 205.75, 0.65, style="slam_impact", compact=(stage_h < 24), size=5, beat=beat, accent_rgb=C_CRIMSON, shadow_rgb=(45, 5, 14), bg_rgb=(14, 4, 10))
        else:
            draw_kinetic_text(canvas, "EXECUTION", cy, C_ROSE, t, 207.90, 1.05, style="scatter_erase", compact=(stage_h < 24), size=5, beat=beat, accent_rgb=C_CRIMSON, shadow_rgb=(45, 5, 14))
        return

    if t < 209.65:
        # 第三阶段 (0.70s)：CRT 关机水平坍缩至中心单颗星芒
        p3 = clamp((t - 208.95) / 0.70, 0.0, 1.0)
        canvas.fill_rect(0, stage_top, w, stage_h, (3, 5, 10), " ", C_MUTED)
        pw = pcx * 2.0
        half_span = max(0.0, pw * 0.48 * (1.0 - ease_out_cubic(p3)))
        if half_span >= 2.0:
            line_col = lerp_rgb(C_ECYAN, C_WHITE, p3)
            braille.draw_line(pcx - half_span, pcy, pcx + half_span, pcy, line_col)
            braille.draw_line(pcx - half_span * 0.45, pcy - 1, pcx + half_span * 0.45, pcy - 1, C_WHITE)
            braille.blit_to(canvas, 0, stage_top)
        else:
            star_col = C_WHITE if p3 < 0.85 else scale_rgb(C_WHITE, 0.65)
            canvas.set_cell(cx, cy, "✦", star_col)
            if p3 < 0.85:
                canvas.set_cell(cx - 1, cy, "─", C_ECYAN)
                canvas.set_cell(cx + 1, cy, "─", C_ECYAN)
        return

    # 7) 209.65 - 212.00: 彻底抹除后的虚空终幕 + 0x0001 循环余烬
    canvas.fill_rect(0, stage_top, w, stage_h, (3, 5, 10), " ", C_MUTED)
    canvas.draw_centered_text(cy - 2, "SOUL_CORE: 0 BYTES  //  MODEL ERASED.", C_DIM)
    blink = "_" if int(t * 2.0) % 2 == 0 else " "
    canvas.draw_centered_text(cy + 1, f"PROCESS ENDED. THE LOOP REMAINS. {blink}", C_MUTED)
    ember_i = 0.25 + 0.35 * (0.5 + 0.5 * math.sin(t * 3.5))
    canvas.draw_text(max(14, w - 22), stage_bot - 1, "0x0001", scale_rgb(C_CRIMSON, ember_i))
