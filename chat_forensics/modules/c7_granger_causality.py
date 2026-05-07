"""C7 — Granger Causality (conditional on sample size)."""
from __future__ import annotations

from ..models import ChatStream, ModuleResult
from ..primitives.granger import granger_test


def hourly_counts(stream: ChatStream) -> tuple[list[float], list[float]]:
    """Bin messages into 1-hour bins; return (you_counts, partner_counts)."""
    span_h = int((stream.t1 - stream.t0).total_seconds() / 3600.0) + 1
    if span_h <= 0:
        return [], []
    you = [0.0] * span_h
    partner = [0.0] * span_h
    for m in stream.messages:
        idx = int((m.timestamp - stream.t0).total_seconds() / 3600.0)
        if 0 <= idx < span_h:
            if m.sender == "you":
                you[idx] += 1.0
            else:
                partner[idx] += 1.0
    return you, partner


def _confidence(n_bins: int) -> str:
    if n_bins >= 300:
        return "HIGH"
    if n_bins >= 100:
        return "MEDIUM"
    return "LOW"


def run(stream: ChatStream, lags: int = 3) -> ModuleResult:
    you, partner = hourly_counts(stream)
    n = len(you)
    warnings = []
    if n < 30:
        return ModuleResult(
            module_id="C7", statistic=None, p_value=None,
            verdict_zh=f"小时桶仅 {n} 个,样本量不足以检测 Granger 因果",
            verdict_en=f"Only {n} hourly bins; insufficient for Granger causality",
            confidence="LOW", warnings=tuple(warnings),
        )
    if n < 100:
        warnings.append(f"小时桶 {n}<100, Granger 结论置信度 LOW")
    res = granger_test(you, partner, p=lags)
    f = res.get("f_stat", float("nan"))
    pv = res.get("p_value", 1.0)
    conf = _confidence(n)
    if conf == "LOW":
        verdict_zh = (
            f"Granger F={f:.2f} (p={pv:.3g}, p={lags} 滞后)。样本不足 (n={n}<100), "
            f"仅作诊断, 不下结论 (Granger 1969)。"
        )
        verdict_en = (
            f"Granger F={f:.2f} (p={pv:.3g}, lags={lags}). Sample too small (n={n}<100); diagnostic only."
        )
    elif pv < 0.05:
        verdict_zh = (
            f"Granger F={f:.2f}, p={pv:.3g} < 0.05 (滞后={lags}, n={n})。"
            f"你过去的发消息节奏 Granger-导致 TA 的回复 — 你在带节奏, TA 在跟随 (Granger 1969)。"
        )
        verdict_en = (
            f"Granger F={f:.2f}, p={pv:.3g} < 0.05. Your past messaging significantly predicts partner's reply rate."
        )
    else:
        verdict_zh = (
            f"Granger F={f:.2f}, p={pv:.3g} ≥ 0.05 (滞后={lags}, n={n})。无显著 Granger 因果。"
        )
        verdict_en = (
            f"Granger F={f:.2f}, p={pv:.3g} ≥ 0.05. No significant Granger causality."
        )
    return ModuleResult(
        module_id="C7",
        statistic=f, p_value=pv,
        verdict_zh=verdict_zh, verdict_en=verdict_en,
        confidence=conf,
        warnings=tuple(warnings),
        extras=res,
    )
