"""C4 — Distribution-Shape Diagnostic: AIC across exp/log-normal/power-law."""
from __future__ import annotations

from ..models import ChatStream, ModuleResult
from ..primitives.aic import best_fit
from .c1_reply_delay import reply_delays_seconds


def _confidence(n: int) -> str:
    if n >= 200:
        return "HIGH"
    if n >= 50:
        return "MEDIUM"
    return "LOW"


def run(stream: ChatStream) -> ModuleResult:
    delays = reply_delays_seconds(stream)
    n = len(delays)
    warnings = []
    if n < 50:
        warnings.append(f"样本仅 {n} 个延迟, AIC 比较不稳定")
    if n < 20:
        return ModuleResult(
            module_id="C4", statistic=None, p_value=None,
            verdict_zh=f"样本仅 {n}, 不足以做 AIC 分布比较",
            verdict_en=f"Only {n} samples; insufficient for AIC comparison",
            confidence="LOW", warnings=tuple(warnings),
        )
    res = best_fit(delays)
    best = res["best"]
    delta = res["delta_aic"]
    if best == "exponential":
        verdict_zh = (
            f"AIC 最佳拟合: 指数分布 (Δ对数正态={delta.get('lognormal', 0):.1f}, Δ幂律={delta.get('powerlaw', 0):.1f})。"
            f"对话节奏近泊松, 比较规律 (Akaike 1974)。"
        )
        verdict_en = "AIC best: Exponential. Conversation rhythm is near-Poisson and regular."
    elif best == "lognormal":
        verdict_zh = (
            f"AIC 最佳拟合: 对数正态 (Δ指数={delta.get('exponential', 0):.1f}, Δ幂律={delta.get('powerlaw', 0):.1f})。"
            f"重尾但非幂律 — 中等突发性 (Clauset 2009)。"
        )
        verdict_en = "AIC best: Log-Normal. Heavy-tail but not power-law — moderate burstiness."
    else:  # powerlaw
        verdict_zh = (
            f"AIC 最佳拟合: 幂律分布 (Δ指数={delta.get('exponential', 0):.1f}, Δ对数正态={delta.get('lognormal', 0):.1f})。"
            f"教科书级 Barabási 重尾突发模式 — 你确实把对话推向了高度不均衡的节奏。"
        )
        verdict_en = "AIC best: Power-Law. Textbook Barabási bursty regime."
    return ModuleResult(
        module_id="C4",
        statistic=res["best_aic"], p_value=None,
        verdict_zh=verdict_zh, verdict_en=verdict_en,
        confidence=_confidence(n),
        warnings=tuple(warnings),
        extras=res,
    )
