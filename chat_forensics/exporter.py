"""Markdown + JSON exporters, bilingual."""
from __future__ import annotations

import json

from .models import ForensicsReport


_DISCLAIMER_ZH = "本工具基于公开统计学方法,半严肃,仅作参考,非心理咨询。结论仅描述数据,不评判任何关系。"
_DISCLAIMER_EN = "Half-serious tool based on published statistical methods. Guidance, not therapy. Conclusions describe data, not relationships."


def to_markdown(report: ForensicsReport, lang: str = "zh") -> str:
    lines = []
    if lang == "zh":
        lines.append("# 聊天记录法医报告")
        lines.append("")
        lines.append(f"- 数据格式: {report.stream_summary['source_format']}")
        lines.append(f"- 时间跨度: {report.stream_summary['t0']} → {report.stream_summary['t1']} ({report.stream_summary['span_hours']:.1f} 小时)")
        lines.append(f"- 消息总数: {report.stream_summary['n']} (你 {report.stream_summary['your_count']}, TA {report.stream_summary['partner_count']})")
        lines.append("")
        if report.overall_warnings:
            lines.append("## 总体警告")
            for w in report.overall_warnings:
                lines.append(f"- {w}")
            lines.append("")
        for m in report.modules:
            lines.append(f"## 模块 {m.module_id}")
            lines.append("")
            lines.append(m.verdict_zh)
            lines.append("")
            lines.append(f"*置信度:* **{m.confidence}**")
            if m.warnings:
                lines.append("")
                lines.append("警告:")
                for w in m.warnings:
                    lines.append(f"- {w}")
            lines.append("")
        lines.append("## 文献引用")
        for c in report.citations:
            lines.append(f"- {c}")
        lines.append("")
        lines.append("---")
        lines.append(_DISCLAIMER_ZH)
    else:
        lines.append("# Chat-Log Forensics Report")
        lines.append("")
        lines.append(f"- Source format: {report.stream_summary['source_format']}")
        lines.append(f"- Time span: {report.stream_summary['t0']} → {report.stream_summary['t1']} ({report.stream_summary['span_hours']:.1f}h)")
        lines.append(f"- Total messages: {report.stream_summary['n']} (you {report.stream_summary['your_count']}, partner {report.stream_summary['partner_count']})")
        lines.append("")
        if report.overall_warnings:
            lines.append("## Warnings")
            for w in report.overall_warnings:
                lines.append(f"- {w}")
            lines.append("")
        for m in report.modules:
            lines.append(f"## Module {m.module_id}")
            lines.append("")
            lines.append(m.verdict_en)
            lines.append("")
            lines.append(f"*Confidence:* **{m.confidence}**")
            if m.warnings:
                lines.append("")
                lines.append("Warnings:")
                for w in m.warnings:
                    lines.append(f"- {w}")
            lines.append("")
        lines.append("## Citations")
        for c in report.citations:
            lines.append(f"- {c}")
        lines.append("")
        lines.append("---")
        lines.append(_DISCLAIMER_EN)
    return "\n".join(lines)


def to_json(report: ForensicsReport) -> str:
    return json.dumps(report.to_dict(), indent=2, ensure_ascii=False, default=str)
