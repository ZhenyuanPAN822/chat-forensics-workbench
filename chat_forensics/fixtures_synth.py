"""Synthetic fixture generators — produce ChatStream JSON for fixtures/."""
from __future__ import annotations

import json
import math
import random
from datetime import datetime, timedelta


def _ts(t0: datetime, offset_hours: float) -> str:
    return (t0 + timedelta(hours=offset_hours)).isoformat()


def gen_balanced_couple(seed=1, n=80) -> dict:
    random.seed(seed)
    t0 = datetime(2026, 4, 1, 9, 0, 0)
    msgs = []
    t = 0.0
    for _ in range(n):
        # alternate roughly; near-Poisson interarrivals at ~1/hr
        sender = random.choice(["you", "partner"])
        msgs.append({"timestamp": _ts(t0, t), "sender": sender, "text_length": random.randint(5, 40)})
        t += random.expovariate(1.0)
    return {"description": "balanced-couple R1", "messages": msgs}


def gen_bursty_pursuer(seed=2, n=120) -> dict:
    random.seed(seed)
    t0 = datetime(2026, 4, 1, 9, 0, 0)
    msgs = []
    t = 0.0
    for _ in range(n):
        # 80% you-side; partner replies in long-tail bursts
        sender = "you" if random.random() < 0.78 else "partner"
        if sender == "you":
            t += random.expovariate(2.0)
        else:
            # Pareto-like delay: heavy tail
            t += random.paretovariate(1.3) * 0.5
        msgs.append({"timestamp": _ts(t0, t), "sender": sender, "text_length": random.randint(5, 40)})
    return {"description": "bursty-pursuer R2 (ρ>1, heavy-tail)", "messages": msgs}


def gen_late_night(seed=3, n=100) -> dict:
    random.seed(seed)
    t0 = datetime(2026, 4, 1, 0, 0, 0)
    msgs = []
    days = 14
    for _ in range(n):
        d = random.randint(0, days - 1)
        # partner replies cluster 23-02
        if random.random() < 0.7:
            sender = "partner"
            hour = random.choices([22, 23, 0, 1, 2], weights=[1, 3, 4, 3, 2])[0]
        else:
            sender = "you"
            hour = random.randint(8, 21)
        minute = random.randint(0, 59)
        ts = (t0 + timedelta(days=d, hours=hour, minutes=minute)).isoformat()
        msgs.append({"timestamp": ts, "sender": sender, "text_length": random.randint(5, 30)})
    msgs.sort(key=lambda m: m["timestamp"])
    return {"description": "late-night-only R3", "messages": msgs}


def gen_declining_engagement(seed=4, n=100) -> dict:
    random.seed(seed)
    t0 = datetime(2026, 4, 1, 9, 0, 0)
    msgs = []
    t = 0.0
    for i in range(n):
        sender = random.choice(["you", "partner"])
        # delay grows with i
        delay = random.expovariate(1.0 / (1.0 + i * 0.05))
        t += delay
        msgs.append({"timestamp": _ts(t0, t), "sender": sender, "text_length": random.randint(5, 30)})
    return {"description": "declining-engagement R4", "messages": msgs}


def gen_warmup(seed=5, n=80) -> dict:
    random.seed(seed)
    t0 = datetime(2026, 4, 15, 9, 0, 0)
    msgs = []
    t = 0.0
    for i in range(n):
        # first half: 90% you; second half: balanced
        if i < n // 2:
            sender = "you" if random.random() < 0.9 else "partner"
        else:
            sender = random.choice(["you", "partner"])
        t += random.expovariate(1.5)
        msgs.append({"timestamp": _ts(t0, t), "sender": sender, "text_length": random.randint(5, 30)})
    return {"description": "warmup R5", "messages": msgs}


def gen_strict_unbalanced(seed=6, n=200) -> dict:
    """UC2: clear initiation imbalance ≥80%."""
    random.seed(seed)
    t0 = datetime(2026, 4, 1, 9, 0, 0)
    msgs = []
    t = 0.0
    last_t = -100.0
    for _ in range(n):
        # gap > 6h triggers thread start; force "you" to start most
        gap = random.expovariate(0.05) if random.random() < 0.4 else random.expovariate(2.0)
        t += gap
        if t - last_t > 6 * 3600:
            sender = "you" if random.random() < 0.85 else "partner"
            last_t = t
        else:
            sender = random.choice(["you", "partner"])
        msgs.append({"timestamp": _ts(t0, t / 3600), "sender": sender, "text_length": 10})
    return {"description": "UC2 imbalanced initiation 85/15", "messages": msgs}


def gen_uc1_bursty(seed=7) -> dict:
    """UC1: clear bursty interarrival to trigger K-S rejection."""
    random.seed(seed)
    t0 = datetime(2026, 4, 1, 9, 0, 0)
    msgs = []
    t = 0.0
    for _ in range(150):
        sender = "you" if random.random() < 0.5 else "partner"
        if sender == "partner":
            # heavy-tail delays
            t += random.paretovariate(1.2) * 60
        else:
            t += random.expovariate(0.5) * 60
        msgs.append({"timestamp": _ts(t0, t / 60), "sender": sender, "text_length": 10})
    return {"description": "UC1 bursty for K-S rejection", "messages": msgs}


def gen_uc3_diurnal_peak(seed=8) -> dict:
    """UC3: clear diurnal peak at hour 23."""
    random.seed(seed)
    t0 = datetime(2026, 4, 1, 0, 0, 0)
    msgs = []
    for d in range(20):
        for _ in range(8):
            hour = random.choices(list(range(24)), weights=[1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 6, 12])[0]
            mn = random.randint(0, 59)
            ts = (t0 + timedelta(days=d, hours=hour, minutes=mn)).isoformat()
            sender = random.choice(["you", "partner"])
            msgs.append({"timestamp": ts, "sender": sender, "text_length": 10})
    msgs.sort(key=lambda m: m["timestamp"])
    return {"description": "UC3 diurnal peak hour 23", "messages": msgs}


def gen_uc4_powerlaw(seed=9) -> dict:
    """UC4: clear power-law-best AIC outcome."""
    random.seed(seed)
    t0 = datetime(2026, 4, 1, 9, 0, 0)
    msgs = []
    t = 0.0
    for _ in range(400):
        sender = "partner" if random.random() < 0.6 else "you"
        if sender == "partner":
            t += random.paretovariate(1.5) * 30
        else:
            t += random.expovariate(0.2) * 30
        msgs.append({"timestamp": _ts(t0, t / 60), "sender": sender, "text_length": 10})
    return {"description": "UC4 power-law-best", "messages": msgs}


def gen_uc5_unstable(seed=10) -> dict:
    """UC5: ρ > 1."""
    random.seed(seed)
    t0 = datetime(2026, 4, 1, 9, 0, 0)
    msgs = []
    # 600 you, 100 partner over 7 days = lambda 3.5/hr, mu 0.6/hr -> ρ ~ 6
    times = []
    span = 7 * 24
    for _ in range(600):
        times.append(("you", random.uniform(0, span)))
    for _ in range(100):
        times.append(("partner", random.uniform(0, span)))
    times.sort(key=lambda x: x[1])
    for sender, t in times:
        msgs.append({"timestamp": _ts(t0, t), "sender": sender, "text_length": 10})
    return {"description": "UC5 ρ>1 unstable", "messages": msgs}


def gen_e1_too_few() -> dict:
    t0 = datetime(2026, 4, 1, 9, 0, 0)
    msgs = [{"timestamp": _ts(t0, i), "sender": "you", "text_length": 5} for i in range(8)]
    return {"description": "E1 only 8 messages", "messages": msgs}


def gen_e2_one_sided() -> dict:
    t0 = datetime(2026, 4, 1, 9, 0, 0)
    msgs = [{"timestamp": _ts(t0, i * 2), "sender": "you", "text_length": 5} for i in range(50)]
    return {"description": "E2 all-you", "messages": msgs}


def gen_e3_identical_delays() -> dict:
    t0 = datetime(2026, 4, 1, 9, 0, 0)
    msgs = []
    for i in range(40):
        if i % 2 == 0:
            msgs.append({"timestamp": _ts(t0, i), "sender": "you", "text_length": 10})
        else:
            msgs.append({"timestamp": _ts(t0, i), "sender": "partner", "text_length": 10})
    return {"description": "E3 identical delays", "messages": msgs}


def gen_e4_short_span() -> dict:
    t0 = datetime(2026, 4, 1, 9, 0, 0)
    msgs = []
    for i in range(40):
        msgs.append({"timestamp": _ts(t0, i / 60), "sender": "you" if i % 2 else "partner", "text_length": 5})
    return {"description": "E4 span <24h", "messages": msgs}


def gen_e5_low_granger() -> dict:
    """span ~50h so n_bins ~50 (LOW Granger)"""
    t0 = datetime(2026, 4, 1, 9, 0, 0)
    msgs = []
    for i in range(80):
        sender = "you" if i % 2 else "partner"
        msgs.append({"timestamp": _ts(t0, i * 0.6), "sender": sender, "text_length": 5})
    return {"description": "E5 small Granger sample", "messages": msgs}


def gen_e6_large() -> dict:
    """5000 messages — performance check."""
    import random as _r
    _r.seed(99)
    t0 = datetime(2026, 4, 1, 9, 0, 0)
    msgs = []
    t = 0.0
    for _ in range(5000):
        sender = _r.choice(["you", "partner"])
        t += _r.expovariate(1.0) * 60
        msgs.append({"timestamp": _ts(t0, t / 60), "sender": sender, "text_length": _r.randint(5, 50)})
    return {"description": "E6 5000 messages", "messages": msgs}


def gen_v1_uniform_ks() -> dict:
    """V1: 30 uniform samples; with N=30 critical = 0.242 (Massey table)."""
    return {
        "description": "V1 uniform K-S validation N=30",
        "samples": [(i + 0.5) / 30.0 for i in range(30)],
        "expected_critical_05": 0.242,
    }


def gen_v2_powerlaw_ref() -> dict:
    """V2: 200 samples drawn from x_min=1, alpha=2.5 (target alpha within ±0.2)."""
    import random as _r
    _r.seed(42)
    samples = []
    for _ in range(200):
        u = _r.random()
        x = 1.0 / (u ** (1.0 / (2.5 - 1)))
        samples.append(x)
    return {
        "description": "V2 power-law validation x_min=1 alpha=2.5",
        "samples": samples,
        "expected_alpha": 2.5,
    }


def gen_v3_binomial_known() -> dict:
    return {
        "description": "V3 binomial known: k=15, n=20, p0=0.5; expected p~0.041",
        "k": 15, "n": 20, "p0": 0.5,
        "expected_p_approx": 0.041,
    }


def gen_v4_granger_ar() -> dict:
    """V4: 200-step AR-process where x[t] influences y[t]; expect Granger F p<0.05."""
    import random as _r
    _r.seed(7)
    n = 200
    x = [0.0] * n
    y = [0.0] * n
    for t in range(1, n):
        x[t] = 0.5 * x[t - 1] + _r.gauss(0, 1)
        y[t] = 0.3 * y[t - 1] + 0.6 * x[t - 1] + _r.gauss(0, 1)
    return {
        "description": "V4 AR(1) Granger validation: x causes y",
        "x": x, "y": y, "lags": 3, "expected_p_below": 0.05,
    }


def gen_n1_clean() -> dict:
    """N1: clean balanced 100-msg exchange."""
    import random as _r
    _r.seed(123)
    t0 = datetime(2026, 4, 1, 9, 0, 0)
    msgs = []
    t = 0.0
    for _ in range(100):
        sender = _r.choice(["you", "partner"])
        t += _r.expovariate(2.0)
        msgs.append({"timestamp": _ts(t0, t), "sender": sender, "text_length": 15})
    return {"description": "N1 clean balanced exchange", "messages": msgs}


ALL_FIXTURES = {
    "R1.json": gen_balanced_couple,
    "R2.json": gen_bursty_pursuer,
    "R3.json": gen_late_night,
    "R4.json": gen_declining_engagement,
    "R5.json": gen_warmup,
    "UC1.json": gen_uc1_bursty,
    "UC2.json": gen_strict_unbalanced,
    "UC3.json": gen_uc3_diurnal_peak,
    "UC4.json": gen_uc4_powerlaw,
    "UC5.json": gen_uc5_unstable,
    "E1.json": gen_e1_too_few,
    "E2.json": gen_e2_one_sided,
    "E3.json": gen_e3_identical_delays,
    "E4.json": gen_e4_short_span,
    "E5.json": gen_e5_low_granger,
    "E6.json": gen_e6_large,
    "V1.json": gen_v1_uniform_ks,
    "V2.json": gen_v2_powerlaw_ref,
    "V3.json": gen_v3_binomial_known,
    "V4.json": gen_v4_granger_ar,
    "N1.json": gen_n1_clean,
}


def write_all(target_dir):
    from pathlib import Path
    target_dir = Path(target_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    for name, fn in ALL_FIXTURES.items():
        (target_dir / name).write_text(json.dumps(fn(), indent=2, ensure_ascii=False), encoding="utf-8")
    return list(ALL_FIXTURES.keys())
