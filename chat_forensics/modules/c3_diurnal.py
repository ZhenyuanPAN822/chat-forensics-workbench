"""C3 — Diurnal FFT Spectrum: dominant period of partner-reply rhythm."""
from __future__ import annotations

from ..models import ChatStream, ModuleResult
from ..primitives.fft import peak_period_hours


def hour_histogram_partner(stream: ChatStream) -> list[float]:
    h = [0.0] * 24
    for m in stream.messages:
        if m.sender == "partner":
            h[m.timestamp.hour] += 1.0
    return h


def _confidence(span_hours: float) -> str:
    if span_hours >= 30 * 24:
        return "HIGH"
    if span_hours >= 7 * 24:
        return "MEDIUM"
    return "LOW"


def run(stream: ChatStream) -> ModuleResult:
    span_hours = (stream.t1 - stream.t0).total_seconds() / 3600.0
    warnings = []
    if span_hours < 24:
        return ModuleResult(
            module_id="C3", statistic=None, p_value=None,
            verdict_zh="对话跨度不足 24 小时,无法做日内频谱分析",
            verdict_en="Span < 24h; diurnal FFT not applicable",
            confidence="LOW", warnings=tuple(warnings),
        )
    h = hour_histogram_partner(stream)
    if sum(h) < 5:
        return ModuleResult(
            module_id="C3", statistic=None, p_value=None,
            verdict_zh="TA 的消息数太少,无法做日内频谱分析",
            verdict_en="Too few partner messages for diurnal FFT",
            confidence="LOW", warnings=tuple(warnings),
        )
    res = peak_period_hours(h)
    peak_m = res["peak_m"]
    period = res["period_hours"]
    # find the hour where the actual histogram peaks (different from FFT peak m)
    hour_peak = max(range(24), key=lambda i: h[i])
    if peak_m == 1:
        verdict_zh = f"频谱主峰在 24 小时周期 (m=1)。TA 的回复呈现标准昼夜节律, 单峰位于 {hour_peak} 时附近。"
        verdict_en = f"Spectrum peak at 24h period (m=1). Partner replies follow standard diurnal rhythm with mode near {hour_peak}:00."
    elif peak_m == 2:
        verdict_zh = f"频谱主峰在 12 小时周期 (m=2)。TA 在白天和夜晚都活跃, 双峰结构 (Cooley-Tukey FFT)。"
        verdict_en = f"Spectrum peak at 12h period (m=2). Partner active both day and night — bimodal."
    else:
        verdict_zh = f"频谱主峰 m={peak_m} (周期 {period:.1f} 小时), 高频回复模式; 直方图最高位于 {hour_peak} 时。"
        verdict_en = f"Spectrum peak m={peak_m} (period {period:.1f}h); high-frequency rhythm; histogram mode at {hour_peak}:00."
    if 22 <= hour_peak or hour_peak <= 2:
        verdict_zh += " (典型的凌晨集中回复模式)"
        verdict_en += " (late-night reply concentration)"
    return ModuleResult(
        module_id="C3",
        statistic=res["peak_m"], p_value=None,
        verdict_zh=verdict_zh, verdict_en=verdict_en,
        confidence=_confidence(span_hours),
        warnings=tuple(warnings),
        extras={"hour_histogram": h, "fft": res, "hour_peak": hour_peak, "span_hours": span_hours},
    )
