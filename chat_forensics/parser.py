"""Chat-log parser.

Supports three formats:
- 'wechat': WeChat desktop export plain-text (2024+)
- 'qq': QQ PC export
- 'manual': simple `[YYYY-MM-DD HH:MM] sender: msg` (one per line)
- 'json': fixture JSON (list of {timestamp, sender, text_length})

Auto-detect by sniffing line patterns.
"""
from __future__ import annotations

import json
import re
from datetime import datetime

from .models import Message, ChatStream


# Manual/wechat-like: [YYYY-MM-DD HH:MM[:SS]] sender: message
_RE_MANUAL = re.compile(
    r"^\[(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}(?::\d{2})?)\]\s*([^:]+?):\s*(.*)$"
)

# QQ-style: 2024-04-25 23:30:12  sender(<id>)  (newline followed by msg on next line)
# We support QQ as: line1 = "YYYY-MM-DD HH:MM:SS sender", line2 = msg.
_RE_QQ = re.compile(r"^(\d{4}-\d{2}-\d{2})\s+(\d{2}:\d{2}:\d{2})\s+(.+)$")


def _parse_dt(date_str: str, time_str: str) -> datetime:
    if len(time_str) == 5:
        time_str = time_str + ":00"
    return datetime.fromisoformat(f"{date_str}T{time_str}")


def _detect_format(text: str) -> str:
    head = text.strip().splitlines()[:5]
    if any(_RE_MANUAL.match(line) for line in head):
        return "manual"  # also matches WeChat manual-friendly format
    if any(_RE_QQ.match(line) for line in head):
        return "qq"
    return "manual"


def _identify_sender(name: str, you_label: str, partner_label: str) -> str:
    name = name.strip()
    if name == you_label:
        return "you"
    if name == partner_label:
        return "partner"
    # case-insensitive contains fallback
    if you_label and you_label.lower() in name.lower():
        return "you"
    return "partner"


def parse_text(
    text: str,
    fmt: str = "auto",
    you_label: str = "你",
    partner_label: str | None = None,
) -> ChatStream:
    if fmt == "auto":
        fmt = _detect_format(text)

    raw = []  # list of (datetime, sender_name, text_length)
    if fmt in ("manual", "wechat"):
        for line in text.splitlines():
            m = _RE_MANUAL.match(line.strip())
            if not m:
                continue
            date_s, time_s, sender_name, msg = m.groups()
            raw.append((_parse_dt(date_s, time_s), sender_name, len(msg)))
    elif fmt == "qq":
        lines = text.splitlines()
        i = 0
        while i < len(lines):
            m = _RE_QQ.match(lines[i].strip())
            if m and i + 1 < len(lines):
                date_s, time_s, sender_name = m.groups()
                msg = lines[i + 1]
                raw.append((_parse_dt(date_s, time_s), sender_name.strip(), len(msg)))
                i += 2
            else:
                i += 1
    else:
        raise ValueError(f"unknown format: {fmt}")

    if not raw:
        raise ValueError("no messages parsed; check format")

    # Auto-pick partner label = most common non-you sender
    sender_names = [r[1] for r in raw]
    if partner_label is None:
        # find most common name that's not you_label
        counts = {}
        for s in sender_names:
            counts[s] = counts.get(s, 0) + 1
        # Pick the most-frequent sender name distinct from you_label;
        # if you_label not present, just pick most frequent overall as partner
        candidates = [(c, n) for n, c in counts.items() if n != you_label]
        if not candidates:
            # you_label not present at all; fall back to top-2: keep one as you
            ranked = sorted(counts.items(), key=lambda kv: -kv[1])
            you_label = ranked[0][0] if ranked else you_label
            partner_label = ranked[1][0] if len(ranked) > 1 else "TA"
        else:
            partner_label = max(candidates)[1]

    msgs = []
    for ts, name, ln in raw:
        sender = _identify_sender(name, you_label, partner_label)
        msgs.append(Message(timestamp=ts, sender=sender, text_length=ln))
    msgs.sort(key=lambda m: m.timestamp)

    return ChatStream(
        messages=tuple(msgs),
        you_label=you_label,
        partner_label=partner_label,
        t0=msgs[0].timestamp,
        t1=msgs[-1].timestamp,
        source_format=fmt,
    )


def parse(text_or_path, fmt: str = "auto", **kwargs) -> ChatStream:
    """Convenience: accept str path, str text, or fixture JSON path."""
    if isinstance(text_or_path, str) and len(text_or_path) < 200 and "\n" not in text_or_path:
        # likely a path
        from pathlib import Path
        p = Path(text_or_path)
        if p.exists():
            if p.suffix == ".json":
                return parse_fixture_json(p.read_text(encoding="utf-8"), **kwargs)
            return parse_text(p.read_text(encoding="utf-8"), fmt, **kwargs)
    return parse_text(text_or_path, fmt, **kwargs)


def parse_fixture_json(text: str, you_label: str = "你", partner_label: str = "TA") -> ChatStream:
    data = json.loads(text)
    messages = data.get("messages", data) if isinstance(data, dict) else data
    msgs = []
    for m in messages:
        ts = datetime.fromisoformat(m["timestamp"])
        msgs.append(Message(timestamp=ts, sender=m["sender"], text_length=m.get("text_length", 1)))
    msgs.sort(key=lambda m: m.timestamp)
    return ChatStream(
        messages=tuple(msgs),
        you_label=you_label,
        partner_label=partner_label,
        t0=msgs[0].timestamp,
        t1=msgs[-1].timestamp,
        source_format="json-fixture",
    )
