"""
纯 Python 标准库读取二进制频谱文件 data/spectrum.bin：
1. 提供毫秒级插值能量与 16 频带数据
2. 预扫描全曲鼓点/瞬态峰值，实时测算真实瞬间心率 (BPM / RR_ms)
3. 提供高速轻量级历史能量采样接口，供心电/脉搏示波器绘制真实波形
"""

import bisect
import math
import struct
from dataclasses import dataclass

from .canvas import clamp


@dataclass(slots=True)
class AudioFrame:
    t: float
    rms: float
    low: float
    mid: float
    high: float
    flux: float
    beat: float      # 130 BPM 结合低频瞬态衰减的拍点脉冲 (0..1)
    beat_idx: int
    bands: list[float]
    hr_bpm: float = 130.0
    rr_ms: int = 461
    spec_reader: object = None


class SpectrumReader:
    def __init__(self, bin_path: str):
        with open(bin_path, "rb") as f:
            header = f.read(20)
            magic, fps, n_frames, duration, beat_offset = struct.unpack("<4sIIff", header)
            if magic != b"WEMS":
                raise ValueError("Invalid spectrum.bin magic header")
            raw = f.read(n_frames * 21)

        self.fps = fps
        self.n_frames = n_frames
        self.duration = duration
        self.beat_offset = beat_offset
        self.bpm = 130.0
        self.beat_sec = 60.0 / self.bpm
        self._raw = raw

        # 一次性预扫描全曲真实脉冲峰值（供 1:50 心率测算与 peak-locked ECG 使用）
        imp = [
            (raw[i * 21 + 1] / 255.0) * 0.72 + (raw[i * 21 + 4] / 255.0) * 0.28
            for i in range(n_frames)
        ]
        self.peak_times: list[float] = []
        self.peak_strengths: list[float] = []
        last_pk = -10.0
        for i in range(1, n_frames - 1):
            v = imp[i]
            if v > 0.42 and v >= imp[i - 1] and v >= imp[i + 1]:
                pt = i / fps
                if pt - last_pk >= 0.32:
                    self.peak_times.append(pt)
                    self.peak_strengths.append(v)
                    last_pk = pt

    def sample_energy(self, t: float) -> tuple[float, float, float, float]:
        """高速轻量返回任意时刻 (rms, low, mid, flux)"""
        ct = 0.0 if t < 0.0 else (self.duration if t > self.duration else t)
        pos = ct * self.fps
        i0 = int(pos)
        if i0 >= self.n_frames - 1:
            i0 = self.n_frames - 1
            i1 = i0
            frac = 0.0
        else:
            i1 = i0 + 1
            frac = pos - i0

        o0 = i0 * 21
        o1 = i1 * 21
        r = self._raw
        inv_255 = 1.0 / 255.0
        rms = (r[o0] + (r[o1] - r[o0]) * frac) * inv_255
        low = (r[o0 + 1] + (r[o1 + 1] - r[o0 + 1]) * frac) * inv_255
        mid = (r[o0 + 2] + (r[o1 + 2] - r[o0 + 2]) * frac) * inv_255
        flux = (r[o0 + 4] + (r[o1 + 4] - r[o0 + 4]) * frac) * inv_255
        return rms, low, mid, flux

    def _window_bpm(self, t: float, rms: float) -> float:
        idx1 = bisect.bisect_right(self.peak_times, t + 0.08)
        idx0 = bisect.bisect_left(self.peak_times, t - 2.60)
        start_j = max(idx0 + 1, idx1 - 5)
        dts = []
        for j in range(start_j, idx1):
            dt = self.peak_times[j] - self.peak_times[j - 1]
            if 0.27 <= dt <= 1.15:
                dts.append(dt)
        if not dts:
            return 64.0 + (96.0 - 64.0) * clamp(rms, 0.0, 1.0)
        dts.sort()
        med_dt = dts[len(dts) // 2]
        return clamp(60.0 / med_dt, 62.0, 192.0)

    def estimate_heart_rate(self, t: float, rms: float | None = None) -> tuple[float, int]:
        """基于过去 2.6s 真实音频鼓点峰间距测算平滑心率与 R-R 间期"""
        if rms is None:
            rms, _, _, _ = self.sample_energy(t)
        h0 = self._window_bpm(t, rms)
        h1 = self._window_bpm(max(0.0, t - 0.18), rms)
        hr = 0.62 * h0 + 0.38 * h1
        rr_ms = int(round(60000.0 / max(1.0, hr)))
        return hr, rr_ms

    def sample(self, t: float) -> AudioFrame:
        ct = max(0.0, min(self.duration, t))
        pos = ct * self.fps
        i0 = min(self.n_frames - 1, int(pos))
        i1 = min(self.n_frames - 1, i0 + 1)
        frac = pos - i0

        o0 = i0 * 21
        o1 = i1 * 21
        r = self._raw

        def interp(col: int) -> float:
            v0 = r[o0 + col] / 255.0
            v1 = r[o1 + col] / 255.0
            return v0 + (v1 - v0) * frac

        rms = interp(0)
        low = interp(1)
        mid = interp(2)
        high = interp(3)
        flux = interp(4)
        bands = [interp(5 + b) for b in range(16)]

        # 精确 130 BPM 相位脉冲，并与真实低频能量和瞬态通量混合
        rel = max(0.0, ct - self.beat_offset)
        beat_float = rel / self.beat_sec
        beat_idx = int(beat_float)
        phase = beat_float - beat_idx
        bpm_env = math.exp(-phase * 5.2)
        beat = min(1.0, max(bpm_env * (0.45 + 0.55 * low), flux * 1.15))
        hr_bpm, rr_ms = self.estimate_heart_rate(ct, rms)

        return AudioFrame(
            t=ct,
            rms=rms,
            low=low,
            mid=mid,
            high=high,
            flux=flux,
            beat=beat,
            beat_idx=beat_idx,
            bands=bands,
            hr_bpm=hr_bpm,
            rr_ms=rr_ms,
            spec_reader=self,
        )
