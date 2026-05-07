"""Frozen dataclasses for the forensics pipeline.

Privacy: we store message length only, never message text.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal


@dataclass(frozen=True)
class Message:
    timestamp: datetime
    sender: Literal["you", "partner"]
    text_length: int


@dataclass(frozen=True)
class ChatStream:
    messages: tuple
    you_label: str
    partner_label: str
    t0: datetime
    t1: datetime
    source_format: str

    def n(self) -> int:
        return len(self.messages)

    def your_messages(self) -> tuple:
        return tuple(m for m in self.messages if m.sender == "you")

    def partner_messages(self) -> tuple:
        return tuple(m for m in self.messages if m.sender == "partner")

    def to_dict(self) -> dict:
        return {
            "n": self.n(),
            "you_label": self.you_label,
            "partner_label": self.partner_label,
            "t0": self.t0.isoformat(),
            "t1": self.t1.isoformat(),
            "source_format": self.source_format,
            "your_count": len(self.your_messages()),
            "partner_count": len(self.partner_messages()),
            "span_hours": (self.t1 - self.t0).total_seconds() / 3600.0,
        }


@dataclass(frozen=True)
class ModuleResult:
    module_id: str
    statistic: float | None
    p_value: float | None
    verdict_zh: str
    verdict_en: str
    confidence: str
    warnings: tuple
    extras: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "module_id": self.module_id,
            "statistic": self.statistic,
            "p_value": self.p_value,
            "verdict_zh": self.verdict_zh,
            "verdict_en": self.verdict_en,
            "confidence": self.confidence,
            "warnings": list(self.warnings),
            "extras": self.extras,
        }


@dataclass(frozen=True)
class ForensicsReport:
    stream_summary: dict
    modules: tuple
    citations: tuple
    overall_warnings: tuple
    integration_clean: bool
    version: str = "0.1.0"

    def to_dict(self) -> dict:
        return {
            "version": self.version,
            "stream_summary": self.stream_summary,
            "modules": [m.to_dict() for m in self.modules],
            "citations": list(self.citations),
            "warnings": list(self.overall_warnings),
            "integration_clean": self.integration_clean,
        }
