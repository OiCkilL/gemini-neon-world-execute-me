"""
场景路由与每幕对应数学/物理/逻辑公式元数据
"""

from .act1_genesis import render_act1
from .act2_math import render_act2
from .act3_shift import render_act3
from .act4_execution import render_act4
from .act5_love import render_act5


def get_formula_telemetry(frame) -> list[str]:
    """为右侧信息栏提供与当前乐章强绑定的实时数学公式与变量值"""
    t = frame.t
    if t < 16.0:
        v = 5.0 * (1.0 - pow(2.71828, -max(0.1, t) / 1.4))
        return ["V(t)=V0(1-e^-t/τ)", f"V_BUS={v:0.2f}V", "S_t1=δ(S_t,u_t)"]
    if t < 29.71:
        return ["u = f * X / Z", "v = f * Y / Z", "EYE.IRIS=FFT[16]"]
    if t < 44.45:
        return ["R_xw(θ) ∈ SO(4)", "e^iθ=cosθ+isinθ", "lim(a-x)^-1 = +∞"]
    if t < 59.22:
        return ["I_dc=|I0 sin ωt|", "r = a * e^(bθ)", "Δt'=γ(Δt-vΔx/c^2)"]
    if t < 74.05:
        return ["Cm dV/dt = -I_ion", "r = a cos(5θ)", "TRAP: ||p|| <= R"]
    if t < 88.59:
        return ["C42H49O23+ / Nasunin", "C40H56 / Lycopene", "f0=26Hz; Obs=>God"]
    if t < 103.49:
        return ["MODE: F <-> M", "CYCLE: AM <-> PM", "ROLE: S <-> M"]
    if t < 118.33:
        return ["ECG: P-Q-R-S-T", "RTT=inf / LOSS=100%", "H = -Σ p log p"]
    if t < 147.66:
        return ["GC.sweep(mem)", "σ > σ_c -> CRACK", "¬(You∈W) => ⊥"]
    if t < 162.63:
        return ["D(n) = 2^n -> OOM", "EXEC[k] mod 12", "CNT = k mod 6"]
    if t < 177.25:
        return ["LOCK: ONLY_EXEC", "SIG: POSSESSIVE", "FRACTURE: KINTSUGI"]
    if t < 195.86:
        return ["L(θ) -> NaN", "(x^2+y^2-1)^3=x^2y^3", "while(1){wait()}"]
    return ["PROG: 99% STALL", "IRQ: 0xCEASE", "LOOP REMAINS"]


def render_scene(canvas, braille, frame, chapter_id: str):
    t = frame.t
    if t < 29.71:
        render_act1(canvas, braille, frame)
    elif t < 74.05:
        render_act2(canvas, braille, frame)
    elif t < 118.33:
        render_act3(canvas, braille, frame)
    elif t < 162.63:
        render_act4(canvas, braille, frame)
    else:
        render_act5(canvas, braille, frame)
