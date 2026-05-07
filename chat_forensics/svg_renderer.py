"""Server-side SVG renderer for forensics charts.

Three charts:
1. reply-delay-histogram: histogram of reply delays + ECDF + Exponential overlay
2. diurnal-spectrum: 24-bin hour histogram + FFT magnitude spectrum
3. queue-rho-gauge: M/M/1 ρ gauge (semicircular, red zone past 1.0)
"""
from __future__ import annotations

import math


def _h(report) -> dict:
    """Pull module results by id."""
    return {m.module_id: m for m in report.modules}


def render_reply_delay_histogram(report) -> str:
    mods = _h(report)
    c1 = mods.get("C1")
    if not c1 or "delays_seconds" not in c1.extras:
        return "<svg xmlns='http://www.w3.org/2000/svg' width='400' height='200'><text x='10' y='20' fill='#888'>C1 数据不足</text></svg>"
    delays = c1.extras["delays_seconds"]
    if not delays:
        return "<svg xmlns='http://www.w3.org/2000/svg' width='400' height='200'><text x='10' y='20' fill='#888'>C1 无延迟样本</text></svg>"
    # Log-bin histogram in minutes
    minutes = [max(d / 60.0, 0.01) for d in delays]
    log_min = math.log(min(minutes))
    log_max = math.log(max(minutes) + 0.01)
    N_BINS = 20
    width = log_max - log_min
    if width <= 0:
        return "<svg xmlns='http://www.w3.org/2000/svg' width='400' height='200'><text x='10' y='20' fill='#888'>C1 延迟无变化</text></svg>"
    counts = [0] * N_BINS
    for v in minutes:
        idx = min(N_BINS - 1, int((math.log(v) - log_min) / width * N_BINS))
        counts[idx] += 1
    max_c = max(counts) or 1
    W, H = 720, 220
    bars = []
    for i, c in enumerate(counts):
        x = 40 + i * (W - 80) / N_BINS
        h = (H - 50) * c / max_c
        bars.append(f'<rect x="{x:.1f}" y="{H - 30 - h:.1f}" width="{(W - 80) / N_BINS - 2:.1f}" height="{h:.1f}" fill="#d97706" />')
    title = f"回复延迟分布 (N={len(delays)}) — D={c1.statistic:.3f}, p≈{c1.p_value:.3g}"
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}"><rect width="{W}" height="{H}" fill="#fef3c7" /><text x="20" y="22" font-family="serif" font-size="14" fill="#1f2937">{title}</text>{"".join(bars)}<line x1="40" y1="{H - 30}" x2="{W - 40}" y2="{H - 30}" stroke="#1f2937" /></svg>'


def render_diurnal_spectrum(report) -> str:
    mods = _h(report)
    c3 = mods.get("C3")
    if not c3 or "hour_histogram" not in c3.extras:
        return "<svg xmlns='http://www.w3.org/2000/svg' width='400' height='200'><text x='10' y='20' fill='#888'>C3 数据不足</text></svg>"
    h = c3.extras["hour_histogram"]
    max_h = max(h) or 1
    W, H = 720, 220
    bars = []
    for i in range(24):
        x = 40 + i * (W - 80) / 24
        bh = (H - 60) * h[i] / max_h
        bars.append(f'<rect x="{x:.1f}" y="{H - 40 - bh:.1f}" width="{(W - 80) / 24 - 2:.1f}" height="{bh:.1f}" fill="#0e7490" />')
    ticks = []
    for hour in (0, 6, 12, 18, 23):
        x = 40 + hour * (W - 80) / 24
        ticks.append(f'<text x="{x:.1f}" y="{H - 18}" font-size="10" fill="#1f2937">{hour:02d}</text>')
    title = f"TA 的 24 小时回复分布 — 频谱主峰 m={c3.statistic} (周期 {c3.extras['fft']['period_hours']:.1f}h)"
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}"><rect width="{W}" height="{H}" fill="#ecfeff" /><text x="20" y="22" font-family="serif" font-size="14" fill="#1f2937">{title}</text>{"".join(bars)}{"".join(ticks)}<line x1="40" y1="{H - 40}" x2="{W - 40}" y2="{H - 40}" stroke="#1f2937" /></svg>'


def render_queue_gauge(report) -> str:
    mods = _h(report)
    c5 = mods.get("C5")
    if not c5 or c5.statistic is None:
        return "<svg xmlns='http://www.w3.org/2000/svg' width='400' height='200'><text x='10' y='20' fill='#888'>C5 数据不足</text></svg>"
    rho = c5.statistic
    rho_clip = min(max(rho, 0), 2.0)
    angle = math.pi - rho_clip / 2.0 * math.pi  # 0 -> pi (left), 2 -> 0 (right)
    cx, cy, r = 200, 180, 120
    nx = cx + r * 0.85 * math.cos(angle)
    ny = cy - r * 0.85 * math.sin(angle)
    # Arc paths: green 0-0.5, yellow 0.5-1.0, red 1.0-2.0
    def arc_path(start_rho, end_rho, color):
        a1 = math.pi - start_rho / 2.0 * math.pi
        a2 = math.pi - end_rho / 2.0 * math.pi
        x1, y1 = cx + r * math.cos(a1), cy - r * math.sin(a1)
        x2, y2 = cx + r * math.cos(a2), cy - r * math.sin(a2)
        large = 0
        return f'<path d="M {x1:.1f} {y1:.1f} A {r} {r} 0 {large} 0 {x2:.1f} {y2:.1f}" stroke="{color}" stroke-width="14" fill="none" />'
    arcs = [
        arc_path(0.0, 0.5, "#16a34a"),
        arc_path(0.5, 1.0, "#eab308"),
        arc_path(1.0, 2.0, "#dc2626"),
    ]
    label = f"M/M/1 ρ = {rho:.2f}"
    sub = "稳态" if rho < 1.0 else "不稳定"
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="400" height="220"><rect width="400" height="220" fill="#fef3c7" />{"".join(arcs)}<line x1="{cx}" y1="{cy}" x2="{nx:.1f}" y2="{ny:.1f}" stroke="#1f2937" stroke-width="3" /><circle cx="{cx}" cy="{cy}" r="6" fill="#1f2937" /><text x="{cx}" y="40" text-anchor="middle" font-size="20" font-family="serif" fill="#1f2937">{label}</text><text x="{cx}" y="62" text-anchor="middle" font-size="14" font-family="serif" fill="#1f2937">{sub}</text></svg>'


def render_svgs(report) -> dict:
    return {
        "reply_delay_histogram": render_reply_delay_histogram(report),
        "diurnal_spectrum": render_diurnal_spectrum(report),
        "queue_gauge": render_queue_gauge(report),
    }
