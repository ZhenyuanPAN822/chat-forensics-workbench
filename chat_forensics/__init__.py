"""Chat-Log Statistical Forensics Workbench.

Half-serious meme tool that runs textbook statistics on chat-log timestamps
to produce an academically-cited verdict on relationship dynamics.

Pure Python stdlib. Local-first. Bilingual.
"""

from .parser import parse, parse_text
from .pipeline import run_pipeline, CITATIONS
from .exporter import to_markdown, to_json
from .svg_renderer import render_svgs
from .models import (
    Message,
    ChatStream,
    ModuleResult,
    ForensicsReport,
)

__version__ = "0.1.0"
