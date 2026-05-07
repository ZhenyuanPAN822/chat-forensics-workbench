"""Tests for Markdown / JSON exporter."""
from __future__ import annotations

import json
from pathlib import Path

from chat_forensics import run_pipeline, to_markdown, to_json
from chat_forensics.parser import parse_fixture_json


REPO = Path(__file__).resolve().parents[1]


def _r():
    return run_pipeline(parse_fixture_json((REPO / "fixtures" / "R1.json").read_text(encoding="utf-8")))


def test_markdown_zh_has_sections():
    md = to_markdown(_r(), lang="zh")
    assert "# 聊天记录法医报告" in md
    assert "文献引用" in md
    assert "Barabási" in md


def test_markdown_en_has_sections():
    md = to_markdown(_r(), lang="en")
    assert "Forensics Report" in md
    assert "Citations" in md


def test_json_roundtrips():
    js = to_json(_r())
    parsed = json.loads(js)
    assert parsed["version"] == "0.1.0"
    assert len(parsed["modules"]) == 6


def test_disclaimer_present():
    md_zh = to_markdown(_r(), lang="zh")
    md_en = to_markdown(_r(), lang="en")
    assert "非心理咨询" in md_zh
    assert "Guidance" in md_en
