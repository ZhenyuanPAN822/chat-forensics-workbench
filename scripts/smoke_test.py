"""End-to-end smoke test against all 21 fixtures."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from chat_forensics import run_pipeline, to_markdown, to_json
from chat_forensics.parser import parse_fixture_json


REPO = Path(__file__).resolve().parents[1]


def main():
    fixtures = sorted((REPO / "fixtures").glob("*.json"))
    chat_fixtures = [f for f in fixtures if not f.stem.startswith("V")]
    n_warned = 0
    for f in chat_fixtures:
        data = json.loads(f.read_text(encoding="utf-8"))
        if "messages" not in data:
            continue
        try:
            stream = parse_fixture_json(f.read_text(encoding="utf-8"))
            report = run_pipeline(stream)
            md = to_markdown(report)
            if report.overall_warnings:
                n_warned += 1
        except Exception as e:
            print(f"FAIL {f.name}: {e}")
            continue
    out_dir = REPO / "sample_outputs"
    out_dir.mkdir(exist_ok=True)
    # Generate reference outputs from R2 (bursty pursuer)
    r2 = parse_fixture_json((REPO / "fixtures" / "R2.json").read_text(encoding="utf-8"))
    ref = run_pipeline(r2)
    (out_dir / "sample-report.md").write_text(to_markdown(ref, lang="zh"), encoding="utf-8")
    (out_dir / "sample-report.json").write_text(to_json(ref), encoding="utf-8")
    summary = {
        "fixtures_checked": len(chat_fixtures),
        "fixtures_with_warnings": n_warned,
        "exports_generated": 2,
    }
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
