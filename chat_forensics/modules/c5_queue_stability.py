"""C5 — M/M/1 Queue Stability: ρ = λ_you / μ_partner."""
from __future__ import annotations

from ..models import ChatStream, ModuleResult


def _confidence(n_msgs: int, span_hours: float) -> str:
    if n_msgs >= 100 and span_hours >= 7 * 24:
        return "HIGH"
    if n_msgs >= 50 and span_hours >= 3 * 24:
        return "MEDIUM"
    return "LOW"


def run(stream: ChatStream) -> ModuleResult:
    span = (stream.t1 - stream.t0).total_seconds() / 3600.0
    n_you = len(stream.your_messages())
    n_partner = len(stream.partner_messages())
    warnings = []
    if span <= 0 or n_partner == 0:
        return ModuleResult(
            module_id="C5", statistic=None, p_value=None,
            verdict_zh="跨度过短或 TA 没有任何消息,无法计算 M/M/1 ρ",
            verdict_en="Span too short or no partner messages; cannot compute ρ",
            confidence="LOW", warnings=tuple(warnings),
        )
    lam = n_you / span  # your-message rate per hour
    mu = n_partner / span  # partner-reply rate per hour
    rho = lam / mu if mu > 0 else float("inf")

    if rho < 0.5:
        verdict_zh = (
            f"M/M/1 ρ = λ_你/μ_TA = {lam:.2f}/{mu:.2f} = {rho:.2f}。系统稳态 (Kleinrock 1975), 互动负载较轻。"
        )
        verdict_en = f"M/M/1 ρ = {rho:.2f} < 0.5. Stable queue with light load (Kleinrock 1975)."
    elif rho < 1.0:
        verdict_zh = (
            f"M/M/1 ρ = {lam:.2f}/{mu:.2f} = {rho:.2f}。稳态但接近过载, 平均等待时间 W = {1.0/(mu-lam):.2f} 小时。"
        )
        verdict_en = f"M/M/1 ρ = {rho:.2f} (0.5–1.0). Stable but heavy load; mean wait W = {1.0/(mu-lam):.2f}h."
    else:
        verdict_zh = (
            f"M/M/1 ρ = {lam:.2f}/{mu:.2f} = {rho:.2f} ≥ 1。**系统不稳定** —— 你的消息比 TA 处理得快, 队列将无限增长 (Kleinrock 1975)。"
            f" 数据告诉你: 你的服务器(TA)处理不过来你的请求(消息)。"
        )
        verdict_en = (
            f"M/M/1 ρ = {rho:.2f} ≥ 1. UNSTABLE: your messages arrive faster than partner can serve. "
            f"Queue grows without bound (Kleinrock 1975)."
        )
    return ModuleResult(
        module_id="C5",
        statistic=rho, p_value=None,
        verdict_zh=verdict_zh, verdict_en=verdict_en,
        confidence=_confidence(n_you + n_partner, span),
        warnings=tuple(warnings),
        extras={"lambda_you_per_hr": lam, "mu_partner_per_hr": mu, "rho": rho, "span_hours": span},
    )
