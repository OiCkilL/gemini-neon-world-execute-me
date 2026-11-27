"""
真实频谱驱动全宽三舱临床 ICU 监护仪 (103.49 - 118.33s)：
1. 顶舱：纯等宽 ASCII 遥测条（零同行 Braille 边框错位），实测 HR BPM / RR_ms / 链路拓扑 / RMS 能量
2. 中主舱：全宽双轨示波器（CH1: 真实音频峰值锁定 ECG P-QRS-T；CH2: 真实 RMS/Low 脉搏容积波）
3. 底舱：左右对称真实 16 频段实时频谱柱 + 中央呼吸动态标题窗
"""

import bisect
import math
from .backdrop import apply_crt_glitch
from .canvas import (
    C_CRIMSON, C_CYAN, C_DIM, C_ECYAN, C_EMERALD, C_GOLD, C_MUTED, C_ROSE, C_SLATE, C_WHITE,
    clamp,
)
from .kinetic import draw_kinetic_text

SPEC_BARS = " ▁▂▃▄▅▆▇█"


def _clinical_pqrst(dt: float) -> float:
    """相对真实音频峰值的临床 P-QRS-T 波形合成 (dt = sample_t - nearest_peak)"""
    if dt < -0.13 or dt > 0.22:
        return 0.0
    # P 波 (-0.08s), Q 谷 (-0.024s), R 尖峰 (0.000s), S 谷 (+0.024s), T 波 (+0.12s)
    p_wave = 0.16 * math.exp(-((dt + 0.080) / 0.020) ** 2)
    q_dip = -0.22 * math.exp(-((dt + 0.024) / 0.010) ** 2)
    r_spike = 1.00 * math.exp(-(dt / 0.012) ** 2)
    s_dip = -0.34 * math.exp(-((dt - 0.024) / 0.011) ** 2)
    t_wave = 0.28 * math.exp(-((dt - 0.120) / 0.036) ** 2)
    return p_wave + q_dip + r_spike + s_dip + t_wave


def _draw_top_telemetry(canvas, frame, x0: int, x1: int, stage_top: int, top_rows: int, is_disconnect: bool, drop: float, broken_count: int):
    """顶舱：纯等宽 ASCII 四槽（窄屏自动合并为两槽）临床遥测条"""
    inner_w = max(20, x1 - x0)
    sep_y_top = stage_top
    sep_y_bot = stage_top + top_rows + 1
    line_col = C_CRIMSON if (is_disconnect and drop > 0.35) else (36, 92, 128)
    for x in range(x0, x1):
        canvas.set_cell(x, sep_y_top, "─", line_col)
        canvas.set_cell(x, sep_y_bot, "─", line_col)

    hr_int = int(round(frame.hr_bpm))
    heart_on = frame.beat > 0.55
    heart_ch = "♥" if heart_on else "♡"
    heart_col = (C_WHITE if is_disconnect else C_ROSE) if heart_on else (C_CRIMSON if is_disconnect else C_EMERALD)
    hr_col = C_CRIMSON if is_disconnect else C_EMERALD
    status_lbl = "ALARM!" if is_disconnect else "SINUS "

    link_pct = 99 if not is_disconnect else max(0, int((1.0 - drop) * 99))
    imp_val = clamp(frame.low * 0.58 + frame.flux * 0.42, 0.0, 1.0)
    imp_n = int(round(imp_val * 6))
    imp_bar = "█" * imp_n + "░" * (6 - imp_n)

    y1 = stage_top + 1
    y2 = stage_top + 2
    y3 = stage_top + 3

    if inner_w >= 88:
        slot_w = inner_w // 4
        s0, s1, s2, s3 = x0, x0 + slot_w, x0 + slot_w * 2, x0 + slot_w * 3
        for r_y in range(y1, sep_y_bot):
            for sx in (s1, s2, s3):
                canvas.set_cell(sx, r_y, "│", line_col)

        # 槽 1：实测心率与心电状态
        canvas.draw_text(s0 + 1, y1, f"{heart_ch} HR {hr_int:3d} BPM  [{status_lbl}]"[:slot_w - 2], hr_col)
        canvas.set_cell(s0 + 1, y1, heart_ch, heart_col)
        if top_rows >= 3:
            canvas.draw_text(s0 + 1, y2, f"LOCK: {'DESYNC-ERR' if is_disconnect else 'PEAK-SYNC'}"[:slot_w - 2], C_ROSE if is_disconnect else C_ECYAN)
            canvas.draw_text(s0 + 1, y3, f"BEAT: #{frame.beat_idx:03d}  ENV:{frame.beat:.2f}"[:slot_w - 2], C_MUTED)

        # 槽 2：实测 R-R 间期与脉冲能量
        canvas.draw_text(s1 + 2, y1, f"RR  : {frame.rr_ms:3d} ms"[:slot_w - 3], C_GOLD if not is_disconnect else C_ROSE)
        if top_rows >= 3:
            canvas.draw_text(s1 + 2, y2, f"IMP : [{imp_bar}] {int(imp_val*100):2d}%"[:slot_w - 3], C_ECYAN if not is_disconnect else C_CRIMSON)
            canvas.draw_text(s1 + 2, y3, f"LEAD: I/II REAL-TIME"[:slot_w - 3], C_MUTED)

        # 槽 3：链路同步 / 断联节点拓扑
        link_txt = f"LINK: {link_pct:2d}% [{'LOST!' if is_disconnect else 'SYNCED'}]"
        canvas.draw_text(s2 + 2, y1, link_txt[:slot_w - 3], C_CRIMSON if is_disconnect else C_EMERALD)
        if top_rows >= 3:
            nodes = ["YOU", "N1", "N2", "N3", "ME"]
            tx = s2 + 2
            for idx, name in enumerate(nodes):
                if tx + len(name) >= s3 - 1:
                    break
                alive = (not is_disconnect) or (idx > broken_count) or (idx == 4)
                canvas.draw_text(tx, y2, name, C_ECYAN if alive else C_SLATE)
                tx += len(name)
                if idx < 4 and tx + 2 < s3 - 1:
                    broken = is_disconnect and (idx < broken_count)
                    canvas.draw_text(tx, y2, "xx" if broken else "──", C_CRIMSON if broken else C_ECYAN)
                    tx += 2
            canvas.draw_text(s2 + 2, y3, ("ERR_OBSERVER_GONE" if is_disconnect else "CORR(ME,YOU)=0.99")[:slot_w - 3], C_ROSE if is_disconnect else C_MUTED)

        # 槽 4：实时频谱峰与 RMS/FLUX
        canvas.draw_text(s3 + 2, y1, f"RMS :{frame.rms:.2f} | FLUX:{frame.flux:.2f}"[:x1 - s3 - 3], C_WHITE)
        if top_rows >= 3:
            canvas.draw_text(s3 + 2, y2, f"LOW :{frame.low:.2f} | MID :{frame.mid:.2f}"[:x1 - s3 - 3], C_GOLD)
            canvas.draw_text(s3 + 2, y3, f"CLK :{frame.t:05.2f}s | WIN:3.8s"[:x1 - s3 - 3], C_MUTED)
    else:
        # 窄屏（80x24）双槽紧凑布局
        mid_s = x0 + inner_w // 2
        for r_y in range(y1, sep_y_bot):
            canvas.set_cell(mid_s, r_y, "│", line_col)
        canvas.draw_text(x0 + 1, y1, f"{heart_ch} {hr_int:3d}BPM RR:{frame.rr_ms:3d}ms {status_lbl}"[:mid_s - x0 - 2], hr_col)
        canvas.set_cell(x0 + 1, y1, heart_ch, heart_col)
        canvas.draw_text(mid_s + 2, y1, f"LINK:{link_pct:2d}% IMP:[{imp_bar}]"[:x1 - mid_s - 3], C_CRIMSON if is_disconnect else C_ECYAN)
        if top_rows >= 2:
            canvas.draw_text(x0 + 1, y2, f"RMS:{frame.rms:.2f} LOW:{frame.low:.2f}"[:mid_s - x0 - 2], C_GOLD)
            canvas.draw_text(mid_s + 2, y2, f"{'DESYNC-ERR' if is_disconnect else 'PEAK-SYNC'} {frame.t:05.1f}s"[:x1 - mid_s - 3], C_MUTED)


def render_icu_monitor(canvas, braille, frame, stage_top: int, stage_bot: int):
    """渲染真实频谱驱动全宽三舱 ICU 监护仪"""
    t = frame.t
    beat = frame.beat
    w = canvas.w
    stage_h = max(10, stage_bot - stage_top)
    wide_box = w >= 100
    x0 = 15 if wide_box else 3
    x1 = (w - 15) if wide_box else (w - 3)
    cx = (x0 + x1) // 2

    is_disconnect = t >= 110.90
    drop = clamp((t - 110.90) / 6.37, 0.0, 1.0) if is_disconnect else 0.0
    broken_count = int(drop * 5)

    # 三舱行高分配（窄高终端自动压缩，保障中舱示波器足够高）
    if stage_h >= 22:
        top_rows = 3
        bot_rows = 5
    else:
        top_rows = 2
        bot_rows = 3

    scope_top = stage_top + top_rows + 2
    scope_bot = stage_bot - bot_rows - 1
    if scope_bot <= scope_top + 4:
        scope_bot = scope_top + 4

    # 1) 顶舱纯等宽 ASCII 遥测
    _draw_top_telemetry(canvas, frame, x0, x1, stage_top, top_rows, is_disconnect, drop, broken_count)

    # 2) 中主舱背景网格 + 右侧实时扫描基线
    for sy in range(scope_top, scope_bot):
        for sx in range(x0 + 10, x1 - 2, 12):
            canvas.set_cell(sx, sy, "┆" if sy % 2 == 0 else "·", (22, 32, 48))
        canvas.set_cell(x1 - 1, sy, "┃", C_CRIMSON if is_disconnect else C_ECYAN)

    # 3) 中主舱全宽双轨真实示波器
    py_top = (scope_top - stage_top) * 4.0
    py_bot = (scope_bot - stage_top) * 4.0
    py_h = max(12.0, py_bot - py_top)
    y_ecg = py_top + py_h * 0.34
    y_pleth = py_top + py_h * 0.80
    amp_ecg = py_h * 0.25
    amp_pleth = py_h * 0.27

    px0 = x0 * 2
    px1 = (x1 - 2) * 2
    span_px = max(1.0, float(px1 - px0))
    window_sec = 3.8

    spec = frame.spec_reader
    peak_times = spec.peak_times if spec is not None else []
    peak_strengths = spec.peak_strengths if spec is not None else []
    n_peaks = len(peak_times)

    prev1 = prev2 = None
    last_py1 = y_ecg
    last_py2 = y_pleth
    for px in range(px0, px1, 2):
        sample_t = t - ((px1 - px) / span_px) * window_sec

        # Track 1：基于真实音频峰值时刻合成 peak-locked ECG P-QRS-T
        v1 = 0.0
        if spec is not None and n_peaks > 0:
            idx = bisect.bisect_left(peak_times, sample_t)
            best_dt = 99.0
            best_str = 0.7
            for cand in (idx - 1, idx):
                if 0 <= cand < n_peaks:
                    dt = sample_t - peak_times[cand]
                    if abs(dt) < abs(best_dt):
                        best_dt = dt
                        best_str = peak_strengths[cand]
            if abs(best_dt) <= 0.22:
                v1 = _clinical_pqrst(best_dt) * clamp(0.65 + 0.55 * best_str, 0.65, 1.25)

        if spec is not None:
            s_rms, s_low, _, s_flux = spec.sample_energy(sample_t - 0.08)
            v1 += s_flux * 0.09 * math.sin(px * 0.85)
            pleth_v = s_rms * 0.66 + s_low * 0.34
        else:
            pleth_v = 0.3

        py1 = clamp(y_ecg - v1 * amp_ecg, py_top + 1.0, py_top + py_h * 0.58)
        py2 = clamp(y_pleth - pleth_v * amp_pleth, py_top + py_h * 0.52, py_bot - 1.5)

        if is_disconnect:
            col1 = C_WHITE if v1 > 0.60 else (C_ROSE if v1 < -0.15 else C_CRIMSON)
            col2 = C_ROSE if pleth_v > 0.55 else (165, 42, 72)
        else:
            col1 = C_WHITE if v1 > 0.72 else (C_GOLD if v1 > 0.35 else (C_ROSE if v1 < -0.15 else C_EMERALD))
            col2 = C_GOLD if pleth_v > 0.55 else C_ECYAN

        if prev1 is not None:
            braille.draw_line(prev1[0], prev1[1], px, py1, col1)
            braille.draw_line(prev2[0], prev2[1], px, py2, col2)
            braille.draw_line(prev2[0], prev2[1] + 1.5, px, py2 + 1.5, col2)
        prev1, prev2 = (px, py1), (px, py2)
        last_py1, last_py2 = py1, py2

    braille.blit_to(canvas, 0, stage_top)

    # 轨道标牌、实时右侧扫描亮点 & 时间标尺
    canvas.draw_text(x0 + 1, scope_top, "CH1: ECG [PEAK-LOCKED]", C_CRIMSON if is_disconnect else C_EMERALD)
    pleth_lbl_y = clamp(scope_top + int((scope_bot - scope_top) * 0.54), scope_top + 2, scope_bot - 2)
    canvas.draw_text(x0 + 1, pleth_lbl_y, "CH2: PLETH [REAL RMS]", C_ROSE if is_disconnect else C_GOLD)

    dot1_y = clamp(stage_top + int(round(last_py1 * 0.25)), scope_top, scope_bot - 1)
    dot2_y = clamp(stage_top + int(round(last_py2 * 0.25)), scope_top, scope_bot - 1)
    canvas.set_cell(x1 - 1, dot1_y, "●", C_WHITE)
    canvas.set_cell(x1 - 1, dot2_y, "●", C_GOLD if not is_disconnect else C_ROSE)

    # 底部分隔时间标尺 (y = scope_bot)
    for x in range(x0, x1):
        canvas.set_cell(x, scope_bot, "─", (28, 44, 66))
    marks = [("-3.8s", 0.0), ("-2.8s", 0.25), ("-1.9s", 0.50), ("-0.9s", 0.75)]
    for lbl, frac in marks:
        mx = int(x0 + (x1 - x0 - 8) * frac)
        canvas.draw_text(mx, scope_bot, lbl, C_MUTED)
    canvas.draw_text(max(x0, x1 - 7), scope_bot, "LIVE ◄", C_CRIMSON if is_disconnect else C_ECYAN)

    # 4) 底舱：左右对称真实 16 频段实时频谱柱 + 中央动态关键词/同步呼吸窗
    spec_h = 3 if bot_rows >= 5 else 2
    spec_bot_y = stage_bot - 1
    bar_cols = min(16, max(6, (x1 - x0 - 52) // 2)) if wide_box else 0
    if bar_cols >= 6:
        for idx in range(bar_cols):
            b_idx = min(15, int(idx * (16 / bar_cols)))
            val = frame.bands[b_idx]
            col_b = (C_CRIMSON if val > 0.5 else C_ROSE) if is_disconnect else (C_GOLD if val > 0.65 else C_ECYAN)
            h_units = val * spec_h * 8.0
            lx = x0 + 2 + idx * 2
            rx = x1 - 3 - idx * 2
            for row_i in range(spec_h):
                ry = spec_bot_y - row_i
                lvl = clamp(h_units - row_i * 8.0, 0.0, 8.0)
                ch_bar = SPEC_BARS[int(round(lvl))]
                if ch_bar != " ":
                    canvas.set_cell(lx, ry, ch_bar, col_b)
                    canvas.set_cell(rx, ry, ch_bar, col_b)

    bot_mid_y = stage_bot - (3 if bot_rows >= 5 else 2)
    if is_disconnect:
        if t >= 117.0:
            draw_kinetic_text(canvas, "ISOLATION", bot_mid_y, C_CYAN if drop < 0.95 else C_SLATE, t, 117.0, 1.3, style="drift_apart", cx=cx, compact=True, beat=beat, accent_rgb=C_SLATE, shadow_rgb=(16, 22, 34))
        else:
            canvas.draw_centered_text(bot_mid_y, "[ ♥ ME ── xx SIGNAL LOST xx ── YOU ♡ ]", C_CRIMSON, cx=cx)
        apply_crt_glitch(canvas, severity=clamp(drop * 0.42, 0.0, 0.42), seed_t=t)
    else:
        if 106.2 <= t < 107.6:
            draw_kinetic_text(canvas, "VIBRATIONS", bot_mid_y, C_ECYAN, t, 106.2, 1.0, style="heartbeat_vibe", cx=cx, compact=True, beat=beat, accent_rgb=C_WHITE, shadow_rgb=C_SLATE)
        elif 109.8 <= t < 110.9:
            draw_kinetic_text(canvas, "COMPLETION", bot_mid_y, C_GOLD, t, 109.8, 0.9, style="lock_converge", cx=cx, compact=True, beat=beat, accent_rgb=C_WHITE, shadow_rgb=C_SLATE)
        else:
            pulse_ch = "═══" if beat > 0.5 else "───"
            canvas.draw_centered_text(bot_mid_y, f"[ ♥ ME {pulse_ch} SYNCED {pulse_ch} YOU ♥ ]", C_EMERALD, cx=cx)
