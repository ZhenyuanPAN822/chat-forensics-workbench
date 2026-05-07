"""Tests for the chat-log parser."""
from __future__ import annotations

from chat_forensics.parser import parse_text, parse_fixture_json


def test_manual_format_basic():
    text = "[2026-04-25 23:30] 你: hi\n[2026-04-25 23:48] TA: 在"
    s = parse_text(text, fmt="manual", you_label="你", partner_label="TA")
    assert s.n() == 2
    assert s.messages[0].sender == "you"
    assert s.messages[1].sender == "partner"


def test_manual_with_seconds():
    text = "[2026-04-25 23:30:15] 你: hi\n[2026-04-25 23:48:00] TA: 在"
    s = parse_text(text, fmt="manual", you_label="你", partner_label="TA")
    assert s.n() == 2


def test_auto_detect_manual():
    text = "[2026-04-25 23:30] you: hi"
    s = parse_text(text, fmt="auto", you_label="you", partner_label="someone")
    assert s.n() == 1


def test_partner_label_autodetect():
    text = "[2026-04-25 23:30] 你: hi\n[2026-04-25 23:31] 张三: 在"
    s = parse_text(text, fmt="manual", you_label="你", partner_label=None)
    assert s.partner_label == "张三"
    assert s.messages[1].sender == "partner"


def test_qq_format():
    text = "2026-04-25 23:30:15 你\nhello\n2026-04-25 23:48:00 TA\n在"
    s = parse_text(text, fmt="qq", you_label="你", partner_label="TA")
    assert s.n() == 2


def test_text_length_stored_not_text():
    text = "[2026-04-25 23:30] 你: 这条消息有内容"
    s = parse_text(text, fmt="manual", you_label="你", partner_label="TA")
    assert s.messages[0].text_length > 0


def test_empty_input_raises():
    import pytest
    with pytest.raises(ValueError):
        parse_text("", fmt="manual")


def test_fixture_json_roundtrip():
    j = '{"messages":[{"timestamp":"2026-04-25T09:00:00","sender":"you","text_length":3}]}'
    s = parse_fixture_json(j)
    assert s.n() == 1
