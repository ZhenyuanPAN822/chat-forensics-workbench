"""HTTP server + CLI entrypoint for the Chat-Log Forensics Workbench."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from chat_forensics import parse_text, parse, run_pipeline, to_markdown, to_json, render_svgs
from chat_forensics.parser import parse_fixture_json


REPO_ROOT = Path(__file__).resolve().parent
SESSION_CACHE = {}

EXAMPLE_LOG = """[2026-04-25 23:30] 你: 在吗
[2026-04-25 23:48] TA: 在
[2026-04-26 09:15] 你: 早安
[2026-04-26 14:32] TA: 早
[2026-04-26 23:00] 你: 睡了么
[2026-04-27 01:18] TA: 还没
[2026-04-27 09:00] 你: 早
[2026-04-27 18:44] TA: 嗯
[2026-04-28 00:15] 你: 在吗
[2026-04-28 11:05] TA: 嗯
"""

HOME_HTML = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"/><title>聊天记录法医工作台 / Chat-Log Forensics</title>
<link rel="preconnect" href="https://fonts.googleapis.com"/><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin/>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,300;9..144,500;9..144,700&family=JetBrains+Mono:wght@400;600&family=Noto+Serif+SC:wght@400;500;700&family=Noto+Sans+SC:wght@400&display=swap"/>
<link rel="stylesheet" href="/static/style.css"/></head>
<body><div class="sky"></div><div class="grain"></div>
<header class="hero"><p class="eyebrow">// 本机运行 · 标准库 · 文献可溯</p>
<h1><span class="glyph">&#9881;</span> 聊天记录<br/><em>法医工作台</em></h1>
<p class="lede">把你的聊天记录扔进来 &mdash; 我们用 <span class="cite">K-S 检验</span>、<span class="cite">M/M/1 排队论</span>、<span class="cite">Barabási 重尾</span>、<span class="cite">Granger 因果</span>、<span class="cite">FFT 频谱</span> 把"已读不回"翻译成有引用的统计学结论。半严肃 meme 工具,非心理咨询。</p>
</header><main>
<h2 class="section-label"><span class="num">01</span> 选择数据来源</h2>
<div class="cards">
<a class="card" href="/input?source=demo"><span class="card-glyph">&#9728;</span><span class="card-num">/01</span><h3>看 Demo</h3><p>用合成 fixture 直接跑一次 — 不需要你的真实数据。</p><span class="card-arrow">&rarr;</span></a>
<a class="card" href="/input?source=manual"><span class="card-glyph">&#9998;</span><span class="card-num">/02</span><h3>手动粘贴</h3><p>把聊天记录粘进来,格式 <code>[YYYY-MM-DD HH:MM] sender: msg</code>。</p><span class="card-arrow">&rarr;</span></a>
<a class="card" href="/input?source=wechat"><span class="card-glyph">&#9993;</span><span class="card-num">/03</span><h3>微信导出</h3><p>用 PC 客户端备份并导出为文本,粘贴或上传。</p><span class="card-arrow">&rarr;</span></a>
<a class="card" href="/input?source=qq"><span class="card-glyph">&#9734;</span><span class="card-num">/04</span><h3>QQ 导出</h3><p>QQ 桌面端消息记录导出格式。</p><span class="card-arrow">&rarr;</span></a>
</div>
<section class="ledger">
<div class="ledger-row"><span class="ledger-key">回复延迟</span><span class="ledger-val">K-S 检验 vs 指数分布 (Massey 1951)</span></div>
<div class="ledger-row"><span class="ledger-key">分布形状</span><span class="ledger-val">AIC 比较 指数 / 对数正态 / 幂律 (Clauset 2009)</span></div>
<div class="ledger-row"><span class="ledger-key">队列稳定性</span><span class="ledger-val">M/M/1 ρ = λ/μ (Kleinrock 1975)</span></div>
<div class="ledger-row"><span class="ledger-key">日内频谱</span><span class="ledger-val">DFT (Cooley-Tukey 1965)</span></div>
<div class="ledger-row"><span class="ledger-key">主动率</span><span class="ledger-val">二项检验 vs 50/50</span></div>
<div class="ledger-row"><span class="ledger-key">因果</span><span class="ledger-val">Granger F-检验 (Granger 1969)</span></div>
</section>
<p class="privacy-banner">隐私: 所有计算都在你这台电脑上完成。不联网,不上传,不留 cookie。</p>
</main>
<footer><p>开源 MIT &middot; 本地优先 &middot; 引用 7 篇公开文献</p></footer>
</body></html>"""

INPUT_HTML_TMPL = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"/><title>输入 &mdash; {label}</title>
<link rel="preconnect" href="https://fonts.googleapis.com"/><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin/>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,300;9..144,500;9..144,700&family=JetBrains+Mono:wght@400;600&family=Noto+Serif+SC:wght@400;500;700&family=Noto+Sans+SC:wght@400&display=swap"/>
<link rel="stylesheet" href="/static/style.css"/></head>
<body><div class="sky"></div><div class="grain"></div>
<header class="subhero"><p class="eyebrow"><a href="/">&larr; 返回首页</a> &middot; 数据来源</p><h1>{label}</h1></header>
<main><form id="compute-form" class="stack">
<input type="hidden" name="source" value="{source}"/>
<fieldset class="section"><legend><span class="num">01</span> 聊天记录</legend>
<label class="field"><span class="field-label">{instr}</span>
<textarea name="log_text" rows="10" spellcheck="false" placeholder="[YYYY-MM-DD HH:MM] 你: ...">{example}</textarea></label></fieldset>
<fieldset class="section"><legend><span class="num">02</span> 标签</legend>
<label class="field range"><span class="field-label">你的昵称 <span class="hint">(用于识别 sender 列;若不确定填 你)</span></span>
<input name="you_label" value="你"/></label>
<label class="field range"><span class="field-label">TA 的昵称 <span class="hint">(留空让程序自动识别)</span></span>
<input name="partner_label" value=""/></label>
<label class="field range"><span class="field-label">语言 <span class="hint">输出语言</span></span>
<select name="lang"><option value="zh">中文</option><option value="en">English</option></select></label></fieldset>
<button class="btn-primary" type="submit"><span class="btn-glyph">&#9881;</span> 计算法医报告 <span class="btn-arrow">&rarr;</span></button>
</form></main>
<script>
document.getElementById('compute-form').addEventListener('submit', async function(e) {{
  e.preventDefault();
  const fd = new FormData(e.target);
  const body = {{}}; fd.forEach(function(v, k) {{ body[k] = v; }});
  const r = await fetch('/api/compute', {{ method:'POST', headers:{{'Content-Type':'application/json'}}, body: JSON.stringify(body) }});
  const data = await r.json();
  if (data.id) {{ window.location.href = '/results?id=' + encodeURIComponent(data.id) + '&lang=' + (body.lang || 'zh'); }}
  else {{ alert('计算失败: ' + JSON.stringify(data)); }}
}});
</script></body></html>"""

RESULTS_HTML_TMPL = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"/><title>法医报告</title>
<link rel="preconnect" href="https://fonts.googleapis.com"/><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin/>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,300;9..144,500;9..144,700&family=JetBrains+Mono:wght@400;600&family=Noto+Serif+SC:wght@400;500;700&family=Noto+Sans+SC:wght@400&display=swap"/>
<link rel="stylesheet" href="/static/style.css"/></head>
<body><div class="sky"></div><div class="grain"></div>
<header class="subhero"><p class="eyebrow"><a href="/">&larr; 首页</a> &middot; 法医报告</p><h1>{title}</h1></header>
<main>
<section class="readouts">{readouts}</section>
<section class="timeline-frame"><h2 class="section-label"><span class="num">01</span> 回复延迟分布</h2><div class="svg-wrap">{svg1}</div></section>
<section class="timeline-frame"><h2 class="section-label"><span class="num">02</span> 24 小时频谱</h2><div class="svg-wrap">{svg2}</div></section>
<section class="timeline-frame"><h2 class="section-label"><span class="num">03</span> M/M/1 ρ 指针</h2><div class="svg-wrap">{svg3}</div></section>
<section><h2 class="section-label"><span class="num">04</span> 各模块结论</h2>{module_blocks}</section>
{warnings_block}
<section><h2 class="section-label"><span class="num">05</span> 文献引用</h2><ul class="cites">{cites}</ul></section>
<section class="export-row"><h2 class="section-label"><span class="num">06</span> 导出</h2>
<a class="btn-secondary" href="/export/{rid}.md?lang={lang}">&darr; Markdown</a>
<a class="btn-secondary" href="/export/{rid}.json">&darr; JSON</a></section>
<p class="disclaimer"><em>本工具基于公开统计学方法, 半严肃, 仅作参考, 非心理咨询。</em></p>
</main></body></html>"""

STYLE_CSS = """:root { --ink:#0b0e1f; --ink-2:#141937; --parchment:#f5ecd9; --amber:#ffb454; --amber-soft:#f7d8a3; --twilight:#7ec4cf; --rust:#c44536; --rule:rgba(245,236,217,0.18); --rule-strong:rgba(245,236,217,0.42); }
*{box-sizing:border-box} html,body{margin:0;padding:0}
body{font-family:'JetBrains Mono','Noto Sans SC',monospace;font-size:14.5px;line-height:1.55;color:var(--parchment);background:var(--ink);min-height:100vh;position:relative;overflow-x:hidden}
.sky{position:fixed;inset:0;z-index:-2;pointer-events:none;background:radial-gradient(ellipse 60% 45% at 12% 8%,rgba(255,180,84,0.18),transparent 60%),radial-gradient(ellipse 50% 40% at 88% 14%,rgba(126,196,207,0.14),transparent 65%),radial-gradient(ellipse 70% 55% at 50% 105%,rgba(196,69,54,0.16),transparent 60%),linear-gradient(180deg,#060818 0%,#0b0e1f 38%,#14122b 78%,#1a1430 100%)}
.grain{position:fixed;inset:0;z-index:-1;pointer-events:none;opacity:0.06;background-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='2' stitchTiles='stitch'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>");mix-blend-mode:overlay}
main,header,footer{max-width:1080px;margin:0 auto;padding:0 28px}
.hero{padding:64px 28px 28px;position:relative}
.eyebrow{font-size:11px;letter-spacing:0.22em;text-transform:uppercase;color:var(--amber);opacity:0.85;margin:0 0 28px}
.eyebrow a{color:inherit;text-decoration:none;border-bottom:1px dotted}
h1{font-family:'Fraunces','Noto Serif SC',Georgia,serif;font-weight:300;font-size:clamp(48px,7vw,92px);line-height:0.96;letter-spacing:-0.02em;margin:0 0 24px;color:var(--parchment)}
h1 em{font-style:italic;font-weight:500;color:var(--amber)}
.glyph{color:var(--amber)}
.lede{max-width:64ch;font-size:15px;line-height:1.7;color:rgba(245,236,217,0.78)}
.cite{color:var(--amber-soft);white-space:nowrap}
.section-label{font-family:'Fraunces','Noto Serif SC',serif;font-weight:300;font-style:italic;font-size:22px;color:var(--parchment);display:flex;align-items:baseline;gap:14px;margin:48px 0 20px;padding-bottom:12px;border-bottom:1px solid var(--rule)}
.section-label .num{font-family:'JetBrains Mono',monospace;font-style:normal;font-size:11px;letter-spacing:0.2em;color:var(--amber)}
.cards{display:grid;grid-template-columns:repeat(2,1fr);gap:20px}
.card{position:relative;display:block;padding:28px 26px 56px;background:linear-gradient(160deg,rgba(245,236,217,0.06),rgba(245,236,217,0.02));border:1px solid var(--rule);border-radius:2px;text-decoration:none;color:var(--parchment);transition:transform 0.4s,border-color 0.3s,background 0.3s;overflow:hidden;min-height:200px}
.card::before{content:"";position:absolute;left:0;top:0;bottom:0;width:3px;background:var(--amber);transform:scaleY(0.3);transform-origin:top;transition:transform 0.5s}
.card:hover{transform:translateY(-4px);border-color:var(--rule-strong);background:linear-gradient(160deg,rgba(255,180,84,0.08),rgba(245,236,217,0.03))}
.card:hover::before{transform:scaleY(1)}
.card-glyph{position:absolute;top:22px;right:24px;font-size:28px;color:var(--amber)}
.card-num{font-size:10.5px;letter-spacing:0.2em;color:var(--twilight);opacity:0.75}
.card h3{font-family:'Fraunces','Noto Serif SC',serif;font-weight:500;font-size:24px;margin:8px 0 10px}
.card p{color:rgba(245,236,217,0.72);margin:0;font-size:13.5px}
.card code{background:rgba(255,180,84,0.08);padding:1px 4px;border-radius:2px;font-size:11.5px}
.card-arrow{position:absolute;bottom:20px;right:26px;color:var(--amber);font-size:20px;transition:transform 0.3s}
.card:hover .card-arrow{transform:translateX(6px)}
.ledger{margin:48px 0 24px;padding:22px 26px;border:1px solid var(--rule);border-radius:2px;background:rgba(11,14,31,0.4);display:grid;grid-template-columns:repeat(2,1fr);gap:12px 28px}
.ledger-row{display:flex;gap:18px;align-items:baseline;padding:4px 0;border-bottom:1px dotted var(--rule)}
.ledger-key{color:var(--amber);font-size:11px;letter-spacing:0.2em;text-transform:uppercase;min-width:80px}
.ledger-val{color:rgba(245,236,217,0.85);font-size:13px}
.privacy-banner{margin-top:32px;padding:14px 18px;border:1px dashed rgba(126,196,207,0.5);border-radius:2px;color:var(--twilight);font-size:13px;text-align:center}
footer{padding:36px 28px 50px;color:rgba(245,236,217,0.4);font-size:12px;text-align:center}
.subhero{padding:48px 28px 24px}
.subhero h1{font-size:clamp(36px,5vw,60px)}
form.stack{display:flex;flex-direction:column;gap:24px;padding-bottom:50px}
fieldset.section{border:1px solid var(--rule);border-radius:2px;padding:20px 24px 24px;background:rgba(11,14,31,0.45)}
fieldset.section legend{font-family:'Fraunces','Noto Serif SC',serif;font-style:italic;font-weight:400;font-size:18px;color:var(--parchment);padding:0 10px}
fieldset.section legend .num{display:inline-block;font-family:'JetBrains Mono',monospace;font-style:normal;font-size:10.5px;letter-spacing:0.22em;color:var(--amber);margin-right:8px}
.hint{font-family:'JetBrains Mono',monospace;font-size:10.5px;color:rgba(245,236,217,0.5);font-style:normal}
.hint code{background:rgba(255,180,84,0.08);padding:1px 6px;border-radius:2px;color:var(--amber-soft)}
.field{display:flex;flex-direction:column;gap:8px;margin-top:18px}
.field-label{font-size:12px;letter-spacing:0.06em;color:rgba(245,236,217,0.85);display:flex;flex-wrap:wrap;gap:10px;align-items:baseline}
.field input,.field select,.field textarea{font-family:'JetBrains Mono',monospace;font-size:13.5px;background:rgba(6,8,24,0.7);color:var(--parchment);border:1px solid var(--rule);border-radius:2px;padding:10px 12px;outline:none;transition:border-color 0.2s,box-shadow 0.2s;width:100%}
.field textarea{resize:vertical;line-height:1.6;min-height:200px}
.field input:focus,.field select:focus,.field textarea:focus{border-color:var(--amber);box-shadow:0 0 0 3px rgba(255,180,84,0.15)}
.field.range input{max-width:280px}
.btn-primary{align-self:flex-start;display:inline-flex;align-items:center;gap:14px;padding:16px 28px;font-family:'Fraunces','Noto Serif SC',serif;font-weight:500;font-size:16px;color:var(--ink);background:var(--amber);border:none;border-radius:2px;cursor:pointer;box-shadow:0 30px 80px -20px rgba(0,0,0,0.55)}
.btn-primary:hover{background:#ffc274}
.readouts{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px;margin-top:12px}
.readout{padding:18px 22px;background:linear-gradient(165deg,rgba(255,180,84,0.08),rgba(245,236,217,0.02));border:1px solid var(--rule);border-left:3px solid var(--amber);border-radius:2px;display:flex;flex-direction:column;gap:6px}
.readout-label{font-size:10.5px;letter-spacing:0.22em;text-transform:uppercase;color:var(--amber)}
.readout-value{font-family:'Fraunces','Noto Serif SC',serif;font-weight:500;font-size:24px;line-height:1;color:var(--parchment)}
.readout-foot{font-size:11.5px;color:rgba(245,236,217,0.6)}
.svg-wrap{padding:14px;background:rgba(245,236,217,0.96);border-radius:2px;overflow-x:auto;box-shadow:0 30px 80px -20px rgba(0,0,0,0.55)}
.svg-wrap svg{display:block;max-width:100%;height:auto}
.module-block{border:1px solid var(--rule);border-radius:2px;padding:18px 22px;margin:12px 0;background:rgba(11,14,31,0.45)}
.module-id{color:var(--amber);font-size:11px;letter-spacing:0.2em}
.module-verdict{margin:8px 0;color:rgba(245,236,217,0.92)}
.module-conf{font-size:11.5px;color:var(--twilight)}
.warnings{margin-top:24px;background:linear-gradient(160deg,rgba(196,69,54,0.18),rgba(196,69,54,0.06));border:1px solid rgba(196,69,54,0.55);border-left:3px solid var(--rust);padding:16px 20px;border-radius:2px}
.warnings strong{color:var(--rust);font-size:11px;text-transform:uppercase;letter-spacing:0.12em}
.cites{padding-left:20px;color:rgba(245,236,217,0.78)}
.cites li{margin-bottom:6px;font-size:13px}
.export-row{display:flex;flex-wrap:wrap;align-items:center;gap:14px}
.export-row .section-label{width:100%}
.btn-secondary{display:inline-block;padding:10px 18px;font-family:'JetBrains Mono',monospace;font-size:12.5px;letter-spacing:0.1em;color:var(--amber);background:transparent;border:1px solid var(--amber);border-radius:2px;text-decoration:none;transition:background 0.2s,color 0.2s}
.btn-secondary:hover{background:var(--amber);color:var(--ink)}
.disclaimer{margin:48px 0 32px;font-size:12px;color:rgba(245,236,217,0.45);text-align:center}
@media (max-width:720px){.cards{grid-template-columns:1fr}.ledger{grid-template-columns:1fr}}"""


SOURCE_LABEL = {
    "demo": "Demo (合成 Fixture)",
    "manual": "手动粘贴",
    "wechat": "微信导出",
    "qq": "QQ 导出",
}
SOURCE_INSTR = {
    "demo": "已为你预填示例日志,直接点击下方按钮即可。",
    "manual": "粘贴日志文本; 每行一条; 格式 [YYYY-MM-DD HH:MM] 发送方: 内容。",
    "wechat": "用微信桌面端 备份与恢复 -> 导出文本; 把文本粘贴到此处。",
    "qq": "用 QQ 桌面端导出聊天记录为文本格式; 粘贴到此处。",
}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):  # noqa: A002
        pass

    def do_GET(self):
        path = self.path.split("?")[0]
        query = urllib.parse.parse_qs(self.path.split("?", 1)[1]) if "?" in self.path else {}
        if path == "/":
            self._html(HOME_HTML); return
        if path == "/static/style.css":
            self._send(STYLE_CSS, "text/css"); return
        if path == "/input":
            source = query.get("source", ["manual"])[0]
            label = SOURCE_LABEL.get(source, "Manual")
            instr = SOURCE_INSTR.get(source, "")
            example = EXAMPLE_LOG if source in ("demo", "manual") else ""
            self._html(INPUT_HTML_TMPL.format(label=label, source=source, instr=instr, example=example))
            return
        if path == "/results":
            rid = query.get("id", [""])[0]; lang = query.get("lang", ["zh"])[0]
            data = SESSION_CACHE.get(rid)
            if not data:
                self._html("<html><body><h1>结果已过期</h1><p><a href='/'>返回首页</a></p></body></html>", code=404); return
            html = self._render_results(rid, data["report"], lang)
            self._html(html); return
        if path.startswith("/export/") and path.endswith(".md"):
            rid = path[len("/export/"):-3]; lang = query.get("lang", ["zh"])[0]
            data = SESSION_CACHE.get(rid)
            if not data:
                self._send("not found", "text/plain", 404); return
            self._send(to_markdown(data["report"], lang=lang), "text/markdown"); return
        if path.startswith("/export/") and path.endswith(".json"):
            rid = path[len("/export/"):-5]
            data = SESSION_CACHE.get(rid)
            if not data:
                self._send("not found", "text/plain", 404); return
            self._send(to_json(data["report"]), "application/json"); return
        self._send("not found", "text/plain", 404)

    def do_POST(self):
        if self.path == "/api/compute":
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8") if length else "{}"
            try:
                body = json.loads(raw)
            except json.JSONDecodeError:
                self._json({"error": "invalid json"}, 400); return
            try:
                report = self._compute(body)
            except Exception as e:
                self._json({"error": str(e)}, 400); return
            rid = hashlib.sha1(raw.encode("utf-8")).hexdigest()[:12]
            SESSION_CACHE[rid] = {"report": report}
            self._json({"id": rid}); return
        self._json({"error": "not found"}, 404)

    def _compute(self, body):
        source = body.get("source", "manual")
        if source == "demo":
            stream = parse_fixture_json((REPO_ROOT / "fixtures" / "R2.json").read_text(encoding="utf-8"))
        else:
            text = body.get("log_text", "") or EXAMPLE_LOG
            you_label = body.get("you_label") or "你"
            partner_label = body.get("partner_label") or None
            fmt = "manual" if source in ("manual", "wechat") else ("qq" if source == "qq" else "auto")
            stream = parse_text(text, fmt=fmt, you_label=you_label, partner_label=partner_label)
        return run_pipeline(stream)

    def _render_results(self, rid, report, lang):
        readouts = []
        for m in report.modules:
            stat = "—" if m.statistic is None else f"{m.statistic:.3f}"
            readouts.append(
                f"<div class='readout'><span class='readout-label'>{m.module_id}</span>"
                f"<span class='readout-value'>{stat}</span>"
                f"<span class='readout-foot'>conf {m.confidence}</span></div>"
            )
        svgs = render_svgs(report)
        module_blocks = []
        for m in report.modules:
            verdict = m.verdict_zh if lang == "zh" else m.verdict_en
            module_blocks.append(
                f"<div class='module-block'><div class='module-id'>{m.module_id}</div>"
                f"<div class='module-verdict'>{verdict}</div>"
                f"<div class='module-conf'>置信度 {m.confidence}</div></div>"
            )
        warnings_block = ""
        if report.overall_warnings:
            warnings_block = "<div class='warnings'><strong>警告</strong><ul>" + "".join(f"<li>{w}</li>" for w in report.overall_warnings) + "</ul></div>"
        cites = "".join(f"<li>{c}</li>" for c in report.citations)
        title = "你的关系法医报告" if lang == "zh" else "Your Forensics Report"
        return RESULTS_HTML_TMPL.format(
            rid=rid, lang=lang, title=title,
            readouts="".join(readouts),
            svg1=svgs["reply_delay_histogram"], svg2=svgs["diurnal_spectrum"], svg3=svgs["queue_gauge"],
            module_blocks="".join(module_blocks), warnings_block=warnings_block, cites=cites,
        )

    def _html(self, html, code=200):
        self._send(html, "text/html; charset=utf-8", code)

    def _json(self, data, code=200):
        self._send(json.dumps(data, ensure_ascii=False), "application/json", code)

    def _send(self, body, content_type, code=200):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def serve(host, port):
    server = HTTPServer((host, port), Handler)
    print(f"聊天记录法医工作台 运行于 http://{host}:{port}")
    print("按 Ctrl-C 停止。")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n停止...")
        server.server_close()


def cli_main(args):
    text = Path(args.log).read_text(encoding="utf-8")
    if args.log.endswith(".json"):
        stream = parse_fixture_json(text)
    else:
        stream = parse_text(text, fmt=args.source, you_label=args.you_label, partner_label=args.partner_label)
    report = run_pipeline(stream, granger_lags=args.granger_lags)
    if args.format == "json":
        out = to_json(report)
    else:
        out = to_markdown(report, lang=args.lang)
    if args.out:
        Path(args.out).write_text(out, encoding="utf-8")
        print(f"Wrote {args.out}")
    else:
        print(out)


def main():
    p = argparse.ArgumentParser(description="Chat-Log Forensics Workbench")
    p.add_argument("--cli", action="store_true")
    p.add_argument("--source", default="auto", choices=["auto", "manual", "wechat", "qq"])
    p.add_argument("--log", help="path to chat log text or fixture json")
    p.add_argument("--you-label", default="你")
    p.add_argument("--partner-label", default=None)
    p.add_argument("--lang", default="zh", choices=["zh", "en"])
    p.add_argument("--format", default="markdown", choices=["markdown", "json"])
    p.add_argument("--granger-lags", type=int, default=3)
    p.add_argument("--out")
    p.add_argument("--host", default=os.environ.get("CHATFORENSICS_HOST", "127.0.0.1"))
    p.add_argument("--port", type=int, default=int(os.environ.get("CHATFORENSICS_PORT", "8780")))
    a = p.parse_args()
    if a.cli:
        if not a.log:
            p.error("--cli mode requires --log")
        cli_main(a)
    else:
        serve(a.host, a.port)


if __name__ == "__main__":
    main()
