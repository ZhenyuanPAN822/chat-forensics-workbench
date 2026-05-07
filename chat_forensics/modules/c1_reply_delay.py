"""C1 — Reply-Delay Forensics: K-S vs Exponential.

Citation: Massey (1951); Barabási (2005) for heavy-tail interpretation.
"""
from __future__ import annotations

from ..models import ChatStream, ModuleResult
from ..primitives.kstest import kstest, exponential_cdf


def reply_delays_seconds(stream: ChatStream) -> list[float]:
    """Compute reply-delay τ for each partner reply (partner msg following ≥1 your-side msg)."""
    deltas = []
    last_you_t = None
    seen_partner_after_you = False
    for m in stream.messages:
        if m.sender == "you":
            last_you_t = m.timestamp
            seen_partner_after_you = False
        elif m.sender == "partner" and last_you_t is not None and not seen_partner_after_you:
            dt = (m.timestamp - last_you_t).total_seconds()
            if dt > 0:
                deltas.append(dt)
            seen_partner_after_you = True
    return deltas


def _confidence(n: int) -> str:
    if n >= 100:
        return "HIGH"
    if n >= 30:
        return "MEDIUM"
    return "LOW"


def run(stream: ChatStream) -> ModuleResult:
    delays = reply_delays_seconds(stream)
    n = len(delays)
    warnings = []
    if n < 30:
        warnings.append(f"样本仅 {n} 个回复延迟,K-S 检验功效低")
    if n < 5:
        return ModuleResult(
            module_id="C1",
            statistic=None, p_value=None,
            verdict_zh="样本太少,无法做 K-S 检验",
            verdict_en="Sample too small for K-S test",
            confidence="LOW",
            warnings=tuple(warnings),
        )
    mean = sum(delays) / n
    rate = 1.0 / mean if mean > 0 else 1.0
    res = kstest(delays, exponential_cdf(rate))
    if res["rejected_05"]:
        verdict_zh = (
            f"K-S 检验拒绝指数分布 (D={res['statistic']:.3f} > 临界值 {res['critical_05']:.3f}, p≈{res['p_value']:.3g})。"
            f"你的回复延迟呈重尾突发模式 (Barabási 2005)。"
        )
        verdict_en = (
            f"K-S rejects Exponential null (D={res['statistic']:.3f} > {res['critical_05']:.3f}, p≈{res['p_value']:.3g}). "
            f"Reply delays show bursty heavy-tail behavior (Barabási 2005)."
        )
    else:
        verdict_zh = (
            f"K-S 未拒绝指数分布 (D={res['statistic']:.3f} ≤ {res['critical_05']:.3f}, p≈{res['p_value']:.3g})。"
            f"对话节奏接近泊松过程,规律可预测。"
        )
        verdict_en = (
            f"K-S does not reject Exponential (D={res['statistic']:.3f} ≤ {res['critical_05']:.3f}, p≈{res['p_value']:.3g}). "
            f"Reply rhythm is approximately Poisson — regular and predictable."
        )
    return ModuleResult(
        module_id="C1",
        statistic=res["statistic"], p_value=res["p_value"],
        verdict_zh=verdict_zh, verdict_en=verdict_en,
        confidence=_confidence(n),
        warnings=tuple(warnings),
        extras={
            "n_delays": n, "mean_delay_s": mean, "rate": rate,
            "critical_05": res["critical_05"], "rejected_05": res["rejected_05"],
            "delays_seconds": delays[:1000],  # cap for JSON
        },
    )
