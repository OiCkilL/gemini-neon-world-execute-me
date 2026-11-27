"""
终端渲染画布核心（满画幅巨物版）：
1. 24-bit TrueColor 双缓冲 Canvas（CJK 双宽防错位）
2. Unicode Braille (2x4) 超分辨率矢量画布
3. 经典实心像素字体 PIXEL_FONT_5 & PIXEL_FONT_7（默认 scale=1 精致比例，可显式传 scale=2）
4. Taubin 3D 隐式立体光照旋转心形 draw_3d_heart
"""

import math
from .terminal import char_width

TAU = math.pi * 2.0

# 经典终端数字意识色彩体系
C_VOID    = (6, 9, 18)
C_CYAN    = (42, 168, 224)
C_ECYAN   = (56, 210, 240)
C_WHITE   = (240, 244, 250)
C_MUTED   = (110, 128, 158)
C_DIM     = (34, 46, 68)
C_SLATE   = (68, 84, 112)
C_GOLD    = (245, 182, 42)
C_AMBER   = (217, 119, 6)
C_VIOLET  = (148, 124, 242)
C_ROSE    = (244, 63, 94)
C_CRIMSON = (239, 32, 74)
C_EMERALD = (46, 204, 142)
C_PURPLE  = (147, 72, 232)
C_ORANGE  = (245, 148, 56)
C_DAY_BG  = (236, 231, 216)
C_DAY_INK = (18, 20, 28)

ASCII_RAMP = " .:-=+*#%@"


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else hi if v > hi else v


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def lerp_rgb(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    u = clamp(t, 0.0, 1.0)
    return (
        int(c1[0] + (c2[0] - c1[0]) * u),
        int(c1[1] + (c2[1] - c1[1]) * u),
        int(c1[2] + (c2[2] - c1[2]) * u),
    )


def scale_rgb(c: tuple[int, int, int], k: float) -> tuple[int, int, int]:
    return (
        int(clamp(c[0] * k, 0, 255)),
        int(clamp(c[1] * k, 0, 255)),
        int(clamp(c[2] * k, 0, 255)),
    )


def ease_out_cubic(t: float) -> float:
    u = clamp(t, 0.0, 1.0)
    return 1.0 - (1.0 - u) ** 3


def ease_out_back(t: float, s: float = 1.5) -> float:
    u = clamp(t, 0.0, 1.0) - 1.0
    return 1.0 + (s + 1.0) * u * u * u + s * u * u


class Canvas:
    """24-bit TrueColor 双缓冲字符画布，严格保持每行显示宽度等于 w"""

    def __init__(self, w: int, h: int, bg_default: tuple[int, int, int] = C_VOID):
        self.w = w
        self.h = h
        self.bg_default = bg_default
        self.chars = [[" "] * w for _ in range(h)]
        self.fg = [[C_WHITE] * w for _ in range(h)]
        self.bg = [[bg_default] * w for _ in range(h)]

    def clear(self, bg_rgb: tuple[int, int, int] | None = None):
        b = bg_rgb if bg_rgb is not None else self.bg_default
        w = self.w
        for y in range(self.h):
            self.chars[y] = [" "] * w
            self.fg[y] = [C_WHITE] * w
            self.bg[y] = [b] * w

    def _clear_cell_safely(self, x: int, y: int):
        row_c = self.chars[y]
        if row_c[x] == "" and x > 0:
            row_c[x - 1] = " "
            row_c[x] = " "
        elif char_width(row_c[x]) == 2 and x + 1 < self.w:
            row_c[x] = " "
            row_c[x + 1] = " "

    def set_cell(self, x: int, y: int, ch: str, fg_rgb: tuple[int, int, int] = C_WHITE, bg_rgb: tuple[int, int, int] | None = None):
        if y < 0 or y >= self.h or x < 0 or x >= self.w or not ch:
            return
        cw = char_width(ch)
        if cw == 0:
            return
        if cw == 2:
            if x + 1 >= self.w:
                return
            self._clear_cell_safely(x, y)
            self._clear_cell_safely(x + 1, y)
            self.chars[y][x] = ch
            self.chars[y][x + 1] = ""
            self.fg[y][x] = fg_rgb
            self.fg[y][x + 1] = fg_rgb
            if bg_rgb is not None:
                self.bg[y][x] = bg_rgb
                self.bg[y][x + 1] = bg_rgb
        else:
            self._clear_cell_safely(x, y)
            self.chars[y][x] = ch
            self.fg[y][x] = fg_rgb
            if bg_rgb is not None:
                self.bg[y][x] = bg_rgb

    def draw_text(self, x: int, y: int, text: str, fg_rgb: tuple[int, int, int] = C_WHITE, bg_rgb: tuple[int, int, int] | None = None):
        if y < 0 or y >= self.h:
            return
        cx = x
        for ch in text:
            cw = char_width(ch)
            if cw == 0:
                continue
            if cx + cw > self.w:
                break
            if cx >= 0:
                self.set_cell(cx, y, ch, fg_rgb, bg_rgb)
            cx += cw

    def draw_centered_text(self, y: int, text: str, fg_rgb: tuple[int, int, int] = C_WHITE, bg_rgb: tuple[int, int, int] | None = None, cx: int | None = None):
        tw = sum(char_width(c) for c in text)
        center = (self.w // 2) if cx is None else cx
        self.draw_text(center - tw // 2, y, text, fg_rgb, bg_rgb)

    def fill_rect(self, x: int, y: int, w: int, h: int, bg_rgb: tuple[int, int, int], ch: str = " ", fg_rgb: tuple[int, int, int] = C_WHITE):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        for yy in range(y0, y1):
            for xx in range(x0, x1):
                self.set_cell(xx, yy, ch, fg_rgb, bg_rgb)

    def draw_box(self, x: int, y: int, w: int, h: int, border_rgb: tuple[int, int, int], bg_rgb: tuple[int, int, int] | None = None, double: bool = False):
        if w < 2 or h < 2:
            return
        tl, tr, bl, br, hz, vt = ("╔", "╗", "╚", "╝", "═", "║") if double else ("╭", "╮", "╰", "╯", "─", "│")
        if bg_rgb is not None:
            self.fill_rect(x + 1, y + 1, w - 2, h - 2, bg_rgb)
        self.set_cell(x, y, tl, border_rgb, bg_rgb)
        self.set_cell(x + w - 1, y, tr, border_rgb, bg_rgb)
        self.set_cell(x, y + h - 1, bl, border_rgb, bg_rgb)
        self.set_cell(x + w - 1, y + h - 1, br, border_rgb, bg_rgb)
        for xx in range(x + 1, x + w - 1):
            self.set_cell(xx, y, hz, border_rgb, bg_rgb)
            self.set_cell(xx, y + h - 1, hz, border_rgb, bg_rgb)
        for yy in range(y + 1, y + h - 1):
            self.set_cell(x, yy, vt, border_rgb, bg_rgb)
            self.set_cell(x + w - 1, yy, vt, border_rgb, bg_rgb)

    def render_ansi(self) -> bytes:
        out = ["\x1b[?2026h\x1b[H"]
        last_fg = None
        last_bg = None
        for y in range(self.h):
            if y > 0:
                out.append("\r\n")
            row_c = self.chars[y]
            row_f = self.fg[y]
            row_b = self.bg[y]
            for x in range(self.w):
                ch = row_c[x]
                if ch == "":
                    continue
                fg = row_f[x]
                bg = row_b[x]
                if bg != last_bg:
                    out.append(f"\x1b[48;2;{bg[0]};{bg[1]};{bg[2]}m")
                    last_bg = bg
                if fg != last_fg and ch != " ":
                    out.append(f"\x1b[38;2;{fg[0]};{fg[1]};{fg[2]}m")
                    last_fg = fg
                out.append(ch)
        out.append("\x1b[0m\x1b[?2026l")
        return "".join(out).encode("utf-8")


_BRAILLE_BITS = (
    (0x01, 0x08),
    (0x02, 0x10),
    (0x04, 0x20),
    (0x40, 0x80),
)


class BrailleCanvas:
    """2×4 超分辨率 Unicode Braille 画布"""

    def __init__(self, cell_w: int, cell_h: int):
        self.cw = max(1, cell_w)
        self.ch = max(1, cell_h)
        self.pw = self.cw * 2
        self.ph = self.ch * 4
        n = self.cw * self.ch
        self.masks = [0] * n
        self.colors: list[tuple[int, int, int] | None] = [None] * n

    def clear(self):
        n = self.cw * self.ch
        self.masks = [0] * n
        self.colors = [None] * n

    def set_px(self, px: int, py: int, rgb: tuple[int, int, int]):
        if px < 0 or px >= self.pw or py < 0 or py >= self.ph:
            return
        cx = px >> 1
        cy = py >> 2
        idx = cy * self.cw + cx
        self.masks[idx] |= _BRAILLE_BITS[py & 3][px & 1]
        self.colors[idx] = rgb

    def draw_line(self, x0: float, y0: float, x1: float, y1: float, rgb: tuple[int, int, int]):
        ix0, iy0 = int(round(x0)), int(round(y0))
        ix1, iy1 = int(round(x1)), int(round(y1))
        dx = abs(ix1 - ix0)
        dy = -abs(iy1 - iy0)
        sx = 1 if ix0 < ix1 else -1
        sy = 1 if iy0 < iy1 else -1
        err = dx + dy
        steps = 0
        max_steps = self.pw + self.ph + 24
        while steps < max_steps:
            self.set_px(ix0, iy0, rgb)
            if ix0 == ix1 and iy0 == iy1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                ix0 += sx
            if e2 <= dx:
                err += dx
                iy0 += sy
            steps += 1

    def draw_circle(self, cx: float, cy: float, r: float, rgb: tuple[int, int, int], start: float = 0.0, end: float = TAU, steps: int = 72):
        if r <= 0.4:
            return
        px = py = None
        for i in range(steps + 1):
            a = start + (end - start) * (i / steps)
            nx = cx + math.cos(a) * r
            ny = cy + math.sin(a) * r
            if px is not None:
                self.draw_line(px, py, nx, ny, rgb)
            px, py = nx, ny

    def blit_to(self, canvas: Canvas, ox: int = 0, oy: int = 0):
        for cy in range(self.ch):
            ty = oy + cy
            if ty < 0 or ty >= canvas.h:
                continue
            row_off = cy * self.cw
            for cx in range(self.cw):
                m = self.masks[row_off + cx]
                if m == 0:
                    continue
                tx = ox + cx
                if 0 <= tx < canvas.w:
                    canvas.set_cell(tx, ty, chr(0x2800 | m), self.colors[row_off + cx] or C_WHITE)


# ============================================================================
# 3D / 4D 投影几何
# ============================================================================

TESSERACT_VERTS = [
    (1.0 if (i & 1) else -1.0, 1.0 if (i & 2) else -1.0, 1.0 if (i & 4) else -1.0, 1.0 if (i & 8) else -1.0)
    for i in range(16)
]
TESSERACT_EDGES = [
    (i, j, (i ^ j) == 8)
    for i in range(16)
    for j in range(i + 1, 16)
    if (i ^ j) and ((i ^ j) & ((i ^ j) - 1)) == 0
]

_PHI = (1.0 + math.sqrt(5.0)) / 2.0
_ICO_RAW = [
    (-1, _PHI, 0), (1, _PHI, 0), (-1, -_PHI, 0), (1, -_PHI, 0),
    (0, -1, _PHI), (0, 1, _PHI), (0, -1, -_PHI), (0, 1, -_PHI),
    (_PHI, 0, -1), (_PHI, 0, 1), (-_PHI, 0, -1), (-_PHI, 0, 1),
]
ICO_VERTS = [
    (x / math.sqrt(x * x + y * y + z * z), y / math.sqrt(x * x + y * y + z * z), z / math.sqrt(x * x + y * y + z * z))
    for x, y, z in _ICO_RAW
]
ICO_EDGES = [
    (i, j)
    for i in range(len(ICO_VERTS))
    for j in range(i + 1, len(ICO_VERTS))
    if math.dist(ICO_VERTS[i], ICO_VERTS[j]) < 1.15
]


def project_3d(p: tuple[float, float, float], rx: float, ry: float, rz: float, cx: float, cy: float, scale: float, dist: float = 3.6):
    x, y, z = p
    if ry != 0.0:
        c, s = math.cos(ry), math.sin(ry)
        x, z = x * c + z * s, -x * s + z * c
    if rx != 0.0:
        c, s = math.cos(rx), math.sin(rx)
        y, z = y * c - z * s, y * s + z * c
    if rz != 0.0:
        c, s = math.cos(rz), math.sin(rz)
        x, y = x * c - y * s, x * s + y * c
    k = 1.0 / max(0.35, dist - z)
    return cx + x * k * scale * 2.5, cy + y * k * scale * 2.5, z


def project_tesseract(xw: float, yw: float, xy: float, xz: float, cx: float, cy: float, scale: float):
    cxw, sxw = math.cos(xw), math.sin(xw)
    cyw, syw = math.cos(yw), math.sin(yw)
    cxy, sxy = math.cos(xy), math.sin(xy)
    cxz, sxz = math.cos(xz), math.sin(xz)
    pts = []
    for vx, vy, vz, vw in TESSERACT_VERTS:
        x = vx * cxw - vw * sxw
        w = vx * sxw + vw * cxw
        y = vy * cyw - w * syw
        w = vy * syw + w * cyw
        x, y = x * cxy - y * sxy, x * sxy + y * cxy
        x, z = x * cxz - vz * sxz, x * sxz + vz * cxz
        p4 = 1.65 / max(0.5, 2.7 - w)
        x3, y3, z3 = x * p4, y * p4, z * p4
        p3 = 1.0 / max(0.4, 3.8 - z3)
        pts.append((cx + x3 * p3 * scale * 2.4, cy + y3 * p3 * scale * 2.4, w))
    return pts


# ============================================================================
# 经典实心像素字体（支持 scale=1 与大屏 scale=2 双倍巨幅像素块）
# ============================================================================

PIXEL_FONT_5 = {
    "A": [" ███ ", "█   █", "█████", "█   █", "█   █"],
    "B": ["████ ", "█   █", "████ ", "█   █", "████ "],
    "C": [" ████", "█    ", "█    ", "█    ", " ████"],
    "D": ["████ ", "█   █", "█   █", "█   █", "████ "],
    "E": ["█████", "█    ", "████ ", "█    ", "█████"],
    "F": ["█████", "█    ", "████ ", "█    ", "█    "],
    "G": [" ████", "█    ", "█  ██", "█   █", " ████"],
    "H": ["█   █", "█   █", "█████", "█   █", "█   █"],
    "I": ["█████", "  █  ", "  █  ", "  █  ", "█████"],
    "J": ["█████", "   █ ", "   █ ", "█  █ ", " ██  "],
    "K": ["█   █", "█  █ ", "███  ", "█  █ ", "█   █"],
    "L": ["█    ", "█    ", "█    ", "█    ", "█████"],
    "M": ["█   █", "██ ██", "█ █ █", "█   █", "█   █"],
    "N": ["█   █", "██  █", "█ █ █", "█  ██", "█   █"],
    "O": [" ███ ", "█   █", "█   █", "█   █", " ███ "],
    "P": ["████ ", "█   █", "████ ", "█    ", "█    "],
    "Q": [" ███ ", "█   █", "█   █", "█  █ ", " ██ █"],
    "R": ["████ ", "█   █", "████ ", "█  █ ", "█   █"],
    "S": [" ████", "█    ", " ███ ", "    █", "████ "],
    "T": ["█████", "  █  ", "  █  ", "  █  ", "  █  "],
    "U": ["█   █", "█   █", "█   █", "█   █", " ███ "],
    "V": ["█   █", "█   █", "█   █", " █ █ ", "  █  "],
    "W": ["█   █", "█   █", "█ █ █", "██ ██", "█   █"],
    "X": ["█   █", " █ █ ", "  █  ", " █ █ ", "█   █"],
    "Y": ["█   █", " █ █ ", "  █  ", "  █  ", "  █  "],
    "Z": ["█████", "   █ ", "  █  ", " █   ", "█████"],
    "0": [" ███ ", "█  ██", "█ █ █", "██  █", " ███ "],
    "1": ["  █  ", " ██  ", "  █  ", "  █  ", "█████"],
    "2": ["████ ", "    █", " ███ ", "█    ", "█████"],
    "3": ["████ ", "    █", " ███ ", "    █", "████ "],
    "4": ["█   █", "█   █", "█████", "    █", "    █"],
    "5": ["█████", "█    ", "████ ", "    █", "████ "],
    "6": [" ███ ", "█    ", "████ ", "█   █", " ███ "],
    "7": ["█████", "    █", "   █ ", "  █  ", "  █  "],
    "8": [" ███ ", "█   █", " ███ ", "█   █", " ███ "],
    "9": [" ███ ", "█   █", " ████", "    █", " ███ "],
    ".": ["  ", "  ", "  ", "  ", "██"],
    ",": ["  ", "  ", "  ", " █", "█ "],
    ";": ["  ", "██", "  ", "██", "█ "],
    ":": ["  ", "██", "  ", "██", "  "],
    "-": ["   ", "   ", "███", "   ", "   "],
    "!": ["██", "██", "██", "  ", "██"],
    "%": ["█   █", "   █ ", "  █  ", " █   ", "█   █"],
    "(": [" █", "█ ", "█ ", "█ ", " █"],
    ")": ["█ ", " █", " █", " █", "█ "],
    ">": ["█  ", " █ ", "  █", " █ ", "█  "],
    "<": ["  █", " █ ", "█  ", " █ ", "  █"],
    "/": ["    █", "   █ ", "  █  ", " █   ", "█    "],
    " ": ["  ", "  ", "  ", "  ", "  "],
    "六": ["  █  ", "█████", "     ", " █ █ ", "█   █"],
    "넷": ["█   █ █", "█  ██ █", "███ █ █", "  █ █  ", " █   █ "],
}

PIXEL_FONT_7 = {
    "A": ["  █████  ", " ██   ██ ", "██     ██", "█████████", "██     ██", "██     ██", "██     ██"],
    "C": [" ███████ ", "██     ██", "██       ", "██       ", "██       ", "██     ██", " ███████ "],
    "D": ["███████  ", "██    ██ ", "██     ██", "██     ██", "██     ██", "██    ██ ", "███████  "],
    "E": ["█████████", "██       ", "██       ", "███████  ", "██       ", "██       ", "█████████"],
    "F": ["█████████", "██       ", "██       ", "███████  ", "██       ", "██       ", "██       "],
    "I": ["█████████", "   ███   ", "   ███   ", "   ███   ", "   ███   ", "   ███   ", "█████████"],
    "L": ["██       ", "██       ", "██       ", "██       ", "██       ", "██       ", "█████████"],
    "M": ["██     ██", "███   ███", "████ ████", "██ ███ ██", "██     ██", "██     ██", "██     ██"],
    "N": ["██     ██", "███    ██", "████   ██", "██ ██  ██", "██  ██ ██", "██   ████", "██    ███"],
    "O": [" ███████ ", "██     ██", "██     ██", "██     ██", "██     ██", "██     ██", " ███████ "],
    "P": ["████████ ", "██     ██", "██     ██", "████████ ", "██       ", "██       ", "██       "],
    "R": ["████████ ", "██     ██", "██     ██", "████████ ", "██   ██  ", "██    ██ ", "██     ██"],
    "S": [" ███████ ", "██     ██", "██       ", " ███████ ", "       ██", "██     ██", " ███████ "],
    "T": ["█████████", "   ███   ", "   ███   ", "   ███   ", "   ███   ", "   ███   ", "   ███   "],
    "U": ["██     ██", "██     ██", "██     ██", "██     ██", "██     ██", "██     ██", " ███████ "],
    "V": ["██     ██", "██     ██", "██     ██", "██     ██", " ██   ██ ", "  ██ ██  ", "   ███   "],
    "X": ["██     ██", " ██   ██ ", "  ██ ██  ", "   ███   ", "  ██ ██  ", " ██   ██ ", "██     ██"],
    "9": [" ███████ ", "██     ██", "██     ██", " ████████", "       ██", "██     ██", " ███████ "],
    "%": ["██     ██", "██    ██ ", "     ██  ", "   ███   ", "  ██     ", " ██    ██", "██     ██"],
    "-": ["         ", "         ", "         ", "█████████", "         ", "         ", "         "],
    " ": ["   ", "   ", "   ", "   ", "   ", "   ", "   "],
    "六": ["   ███   ", "   ███   ", "█████████", "         ", " ██   ██ ", "██     ██", "█       █"],
    "넷": ["█    █  █", "█   ██  █", "████ █  █", "         ", "    █    ", "  ██ ██  ", "██     ██"],
}


def measure_pixel_text(text: str, font: dict, gap: int = 1, scale: int = 1) -> int:
    up = text.upper()
    total = 0
    for idx, ch in enumerate(up):
        g = font.get(ch, PIXEL_FONT_5.get(ch, font.get(" ")))
        total += len(g[0]) * scale
        if idx < len(up) - 1:
            total += gap * scale
    return total


def draw_pixel_text(
    canvas: Canvas,
    text: str,
    cy: int,
    fg_rgb: tuple[int, int, int],
    shadow_rgb: tuple[int, int, int] | None = (18, 24, 38),
    cx: int | None = None,
    size: int = 5,
    gap: int = 1,
    bg_rgb: tuple[int, int, int] | None = None,
    scale: int | None = None,
):
    """
    经典纯色实心像素字（默认 scale=1 精致比例，避免大屏下过度遮挡）。
    """
    up = text.upper()
    font = PIXEL_FONT_7 if (size >= 7 and all(c in PIXEL_FONT_7 for c in up)) else PIXEL_FONT_5
    rows = len(next(iter(font.values())))

    # 默认采用 1x 精致尺寸，仅在显式要求 scale=2 且空间充足时放大
    use_scale = 1 if scale is None else scale

    if use_scale == 2 and (rows * 2 > canvas.h - 10 or measure_pixel_text(up, font, gap, 2) > canvas.w - 4):
        use_scale = 1

    total_w = measure_pixel_text(up, font, gap, use_scale)
    if total_w > canvas.w - 4 and font is PIXEL_FONT_7:
        font = PIXEL_FONT_5
        rows = 5
        total_w = measure_pixel_text(up, font, gap, use_scale)

    if total_w > canvas.w - 4:
        gap = 0
        total_w = measure_pixel_text(up, font, 0, use_scale)

    center_x = (canvas.w // 2) if cx is None else cx
    if total_w > canvas.w - 4:
        bw = min(canvas.w - 4, len(text) + 6)
        bx = max(1, center_x - bw // 2)
        canvas.draw_box(bx, cy - 1, bw, 3, fg_rgb, bg_rgb or C_VOID, double=True)
        canvas.draw_centered_text(cy, text, fg_rgb, bg_rgb, cx=center_x)
        return

    sx = center_x - total_w // 2
    sy = cy - (rows * use_scale) // 2
    cur_x = sx

    for ch in up:
        glyph = font.get(ch, font.get(" "))
        gw = len(glyph[0])
        for ry in range(rows):
            row = glyph[ry]
            for rx, px in enumerate(row):
                if px == " ":
                    continue
                for dy in range(use_scale):
                    for dx in range(use_scale):
                        tx = cur_x + rx * use_scale + dx
                        ty = sy + ry * use_scale + dy
                        if shadow_rgb is not None:
                            canvas.set_cell(tx + use_scale, ty + use_scale, "░", shadow_rgb, bg_rgb)
                        canvas.set_cell(tx, ty, "█", fg_rgb, bg_rgb)
        cur_x += (gw + gap) * use_scale


def draw_big_text(canvas: Canvas, text: str, cy: int, fg_left: tuple[int, int, int], fg_right: tuple[int, int, int] | None = None, shadow_rgb: tuple[int, int, int] | None = (22, 28, 44), cx: int | None = None, gap: int = 1):
    draw_pixel_text(canvas, text, cy, fg_left, shadow_rgb=shadow_rgb, cx=cx, size=5, gap=gap)


# ============================================================================
# Taubin 3D 隐式立体光照旋转心形：F(x,y,z) = (x^2 + 9/4 z^2 + y^2 - 1)^3 - x^2 y^3 - 9/80 z^2 y^3 = 0
# 造型圆润丰满（绝非米奇耳朵+尖），带真实 3D 光影与旋转！
# ============================================================================

def _taubin_f(x: float, y: float, z: float) -> float:
    x2 = x * x
    y2 = y * y
    z2 = z * z
    a = x2 + 2.25 * z2 + y2 - 1.0
    y3 = y2 * y
    return a * a * a - x2 * y3 - 0.1125 * z2 * y3


def draw_3d_heart(
    canvas: Canvas,
    cx: int,
    cy: int,
    rx: float,
    ry: float,
    rot_y: float = 0.0,
    fill_rgb: tuple[int, int, int] = C_ROSE,
    hi_rgb: tuple[int, int, int] = C_WHITE,
    edge_rgb: tuple[int, int, int] = C_GOLD,
    fill_ratio: float = 1.0,
    crack_split: float = 0.0,
):
    """
    高速 3D 光照心形着色器：绕 Y 轴旋转 + 左上角主光漫反射 + Phong 镜面高光 + 菲涅尔轮廓光。
    """
    if rx <= 2.0 or ry <= 2.0 or fill_ratio <= 0.02:
        return

    c_rot = math.cos(rot_y)
    s_rot = math.sin(rot_y)
    # 投影放大因子让心形饱满撑开且不失立体深度
    x_min = max(2, int(cx - rx * 1.24))
    x_max = min(canvas.w - 3, int(cx + rx * 1.24))
    y_min = max(2, int(cy - ry * 1.32))
    y_max = min(canvas.h - 6, int(cy + ry * 1.15))

    water_y = lerp(y_max + 1, y_min - 1, clamp(fill_ratio, 0.0, 1.0))

    # 归一化主光源方向 (左上前方)
    lx, ly, lz = -0.52, 0.56, 0.64

    shade_chars = ".:+*=#@▓█"
    shade_len = len(shade_chars) - 1

    for py in range(y_min, y_max + 1):
        if py < water_y:
            continue
        # Taubin 模型中 y ∈ [-1.1, 1.25]，上偏 0.08 让心形重心视觉稳重
        wy = -((py - cy) / ry) + 0.08
        if wy < -1.15 or wy > 1.30:
            continue
        wy2 = wy * wy
        wy3 = wy2 * wy

        for px in range(x_min, x_max + 1):
            offset_x = 0.0
            if crack_split > 0.0:
                if abs(px - cx) <= crack_split * 1.4:
                    continue
                offset_x = -crack_split if px < cx else crack_split

            wx_cam = (px - offset_x - cx) / rx
            if abs(wx_cam) > 1.22:
                continue

            # 沿相机 Z 轴从前(+1.05)向后(-0.2)粗扫首次穿入 F <= 0
            hit_z = None
            prev_z = 1.05
            z = 1.05
            while z >= -0.25:
                # 将相机空间 (wx_cam, wy, z) 绕 Y 轴反旋至物体空间
                ox = wx_cam * c_rot + z * s_rot
                oz = -wx_cam * s_rot + z * c_rot
                ox2 = ox * ox
                oz2 = oz * oz
                a = ox2 + 2.25 * oz2 + wy2 - 1.0
                f_val = a * a * a - ox2 * wy3 - 0.1125 * oz2 * wy3
                if f_val <= 0.0:
                    # 4 步二分精确定位曲面点
                    lo, hi = z, prev_z
                    for _ in range(4):
                        mid = 0.5 * (lo + hi)
                        mox = wx_cam * c_rot + mid * s_rot
                        moz = -wx_cam * s_rot + mid * c_rot
                        ma = mox * mox + 2.25 * moz * moz + wy2 - 1.0
                        if ma * ma * ma - mox * mox * wy3 - 0.1125 * moz * moz * wy3 <= 0.0:
                            lo = mid
                        else:
                            hi = mid
                    hit_z = 0.5 * (lo + hi)
                    break
                prev_z = z
                z -= 0.14

            if hit_z is None:
                continue

            # 解析法向量梯度 ∇F(ox, wy, oz) 并旋回相机空间算光照
            ox = wx_cam * c_rot + hit_z * s_rot
            oz = -wx_cam * s_rot + hit_z * c_rot
            ox2 = ox * ox
            oz2 = oz * oz
            a = ox2 + 2.25 * oz2 + wy2 - 1.0
            a2_3 = 3.0 * a * a

            gx = a2_3 * 2.0 * ox - 2.0 * ox * wy3
            gy = a2_3 * 2.0 * wy - 3.0 * ox2 * wy2 - 0.3375 * oz2 * wy2
            gz = a2_3 * 4.5 * oz - 0.225 * oz * wy3

            # 物体法线旋回相机坐标
            nx = gx * c_rot - gz * s_rot
            nz = gx * s_rot + gz * c_rot
            ny = gy
            inv_n = 1.0 / max(1e-5, math.sqrt(nx * nx + ny * ny + nz * nz))
            nx *= inv_n
            ny *= inv_n
            nz *= inv_n

            # 漫反射 + 平滑 Blinn-Phong 镜面高光 + 菲涅尔轮廓光（消除硬边白块）
            diff = max(0.0, nx * lx + ny * ly + nz * lz)
            hx, hy, hz = lx, ly, lz + 1.0
            hlen = math.sqrt(hx * hx + hy * hy + hz * hz) or 1.0
            ndoth = max(0.0, (nx * hx + ny * hy + nz * hz) / hlen)
            u = clamp((diff - 0.05) / 0.30, 0.0, 1.0)
            spec = (ndoth ** 18) * 0.62 * (u * u * (3.0 - 2.0 * u))
            rim = (1.0 - clamp(nz, 0.0, 1.0)) ** 2.2

            lum = clamp(0.32 + 0.68 * diff + spec * 0.45, 0.24, 1.0)
            ch = shade_chars[int(lum * shade_len)]

            base_col = lerp_rgb(scale_rgb(fill_rgb, 0.46), fill_rgb, clamp(0.35 + 0.65 * diff, 0.0, 1.0))
            col = lerp_rgb(base_col, edge_rgb, clamp(rim * 0.52, 0.0, 0.55))
            col = lerp_rgb(col, hi_rgb, clamp(spec, 0.0, 0.78))

            canvas.set_cell(px, py, ch, col)


def draw_solid_heart(canvas: Canvas, cx: int, cy: int, rx: float, ry: float, fill_rgb: tuple[int, int, int], edge_rgb: tuple[int, int, int] | None = None, fill_ratio: float = 1.0, crack_split: float = 0.0):
    """兼容别名：统一使用造型丰满优雅的 3D 立体光照旋转心形"""
    draw_3d_heart(
        canvas, cx, cy, rx, ry,
        rot_y=0.22,
        fill_rgb=fill_rgb,
        hi_rgb=C_WHITE,
        edge_rgb=edge_rgb or C_GOLD,
        fill_ratio=fill_ratio,
        crack_split=crack_split,
    )
