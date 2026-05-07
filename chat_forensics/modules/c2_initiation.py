"""C2 — Initiation Imbalance: binomial test vs 50/50.

Thread start = a message preceded by ≥THREAD_GAP_HOURS of silence.
"""
from __future__ import annotations

from ..models import ChatStream, ModuleResult
from ..primitives.binomial import binomial_test


THREAD_GAP_HOURS = 6.0


def find_thread_starts(stream: ChatStream) -> list:
    """Return list of Message objects that start a thread."""
    starts = []
    last_t = None
    for m in stream.messages:
        if last_t is None or (m.timestamp - last_t).total_seconds() / 3600.0 >= THREAD_GAP_HOURS:
            starts.append(m)
        last_t = m.timestamp
    return starts


def _confidence(n: int) -> str:
    if n >= 50:
        return "HIGH"
    if n >= 20:
        return "MEDIUM"
    return "LOW"


def run(stream: ChatStream) -> ModuleResult:
    starts = find_thread_starts(stream)
    n_threads = len(starts)
    n_you = sum(1 for m in starts if m.sender == "you")
    n_partner = n_threads - n_you
    warnings = []
    if n_threads < 20:
        warnings.append(f"仅识别出 {n_threads} 个对话起点 (≥6小时间隔),样本量较小")
    if n_threads < 5:
        return ModuleResult(
            module_id="C2",
            statistic=None, p_value=None,
            verdict_zh=f"样本太少 (仅 {n_threads} 个对话起点),无法做开启不平衡检验",
            verdict_en=f"Sample too small ({n_threads} thread starts) for initiation test",
            confidence="LOW",
            warnings=tuple(warnings),
        )
    res = binomial_test(n_you, n_threads, p0=0.5)
    share_you = n_you / n_threads
    if res["p_value"] < 0.05 and share_you > 0.5:
        verdict_zh = (
            f"二项检验显著 (p={res['p_value']:.3g}, 你开启 {n_you}/{n_threads}={share_you:.0%})。"
            f"你是显著的对话主动开启方。"
        )
        verdict_en = (
            f"Binomial test significant (p={res['p_value']:.3g}, you initiated {n_you}/{n_threads}={share_you:.0%}). "
            f"You are the dominant conversation initiator."
        )
    elif res["p_value"] < 0.05 and share_you < 0.5:
        verdict_zh = (
            f"二项检验显著 (p={res['p_value']:.3g}, 你只开启了 {share_you:.0%})。"
            f"TA 是更主动的开启方,你不算舔狗。"
        )
        verdict_en = (
            f"Binomial test significant (p={res['p_value']:.3g}, you initiated only {share_you:.0%}). "
            f"Partner is the dominant initiator."
        )
    else:
        verdict_zh = (
            f"二项检验不显著 (p={res['p_value']:.3g}, 你 {share_you:.0%})。"
            f"开启分布接近 50/50,无显著不平衡。"
        )
        verdict_en = (
            f"Binomial test not significant (p={res['p_value']:.3g}, you {share_you:.0%}). "
            f"Initiation distribution is balanced."
        )
    return ModuleResult(
        module_id="C2",
        statistic=share_you, p_value=res["p_value"],
        verdict_zh=verdict_zh, verdict_en=verdict_en,
        confidence=_confidence(n_threads),
        warnings=tuple(warnings),
        extras={"n_threads": n_threads, "n_you": n_you, "n_partner": n_partner, "share_you": share_you},
    )
