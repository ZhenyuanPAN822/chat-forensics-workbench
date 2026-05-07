"""Tests for dataclass models."""
from __future__ import annotations

from datetime import datetime

import pytest

from chat_forensics.models import Message, ChatStream, ModuleResult, ForensicsReport


def test_message_frozen():
    m = Message(timestamp=datetime(2026, 4, 25, 23, 30), sender="you", text_length=3)
    with pytest.raises(Exception):
        m.text_length = 99


def test_stream_to_dict():
    msgs = (
        Message(datetime(2026, 4, 25, 23, 30), "you", 3),
        Message(datetime(2026, 4, 25, 23, 48), "partner", 2),
    )
    s = ChatStream(msgs, "你", "TA", msgs[0].timestamp, msgs[1].timestamp, "manual")
    d = s.to_dict()
    assert d["n"] == 2
    assert d["your_count"] == 1


def test_module_result_to_dict():
    r = ModuleResult("C1", 0.5, 0.05, "verdict", "verdict en", "HIGH", ())
    d = r.to_dict()
    assert d["module_id"] == "C1"
