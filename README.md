# Chat-Log Statistical Forensics Workbench

English | [中文](README.zh-CN.md)

A local-first chat-log forensics workbench. Paste a chat-log export, get a statistical verdict on the conversation dynamics — backed by 7 published academic papers. Half-serious meme tool, not therapy.

```bash
python app.py
# open http://127.0.0.1:8780
```

- **Pure Python stdlib** — zero runtime dependencies; one `python app.py` to start.
- **Local-first** — your chat data never leaves your machine. No upload. No telemetry. No external assets at runtime.
- **Bilingual** — English neutral-academic copy + 中文 meme-friendly copy on the same code.
- **Citation-grounded** — every verdict cites at least one published paper.

## What It Does

Takes a parsed chat-log (timestamps + sender labels) and runs six textbook statistical tests:

| Module | Test | Citation |
|---|---|---|
| C1 | K-S test of reply-delay distribution vs Exponential null | Massey 1951; Barabási 2005 |
| C2 | Exact two-sided binomial test of initiation imbalance | textbook |
| C3 | DFT (FFT) of 24-hour partner-reply histogram | Cooley-Tukey 1965 |
| C4 | AIC comparison of Exponential / Log-Normal / Power-law fits | Akaike 1974; Clauset 2009 |
| C5 | M/M/1 queue-stability ρ = λ_you / μ_partner | Kleinrock 1975 |
| C7 | Granger causality F-test (conditional on sample size) | Granger 1969 |

Each module produces: a numeric statistic, a p-value (where applicable), a confidence band (HIGH/MEDIUM/LOW based on sample size), and a verdict in 中文 + English.

## Why This, Not "Sunk-Cost Calculator" or "K-Line for Relationships"

This workbench deliberately avoids the saturated meme-niches of *沉没成本经济学*, *博弈论求婚策略*, and *K线/蜡烛图量化关系*. Instead it uses textbook statistical tests on event-timestamp data — which means the verdicts are reproducible, cite real papers, and are not made-up scoring.

## Quick Start

```bash
python app.py
```

Then open `http://127.0.0.1:8780`. Pick "Demo (合成 Fixture)" to see the pipeline run on a bundled bursty-pursuer fixture without uploading any of your own data.

For your own chat data, pick "Manual Paste" and paste lines like:

```
[2026-04-25 23:30] 你: 在吗
[2026-04-25 23:48] TA: 在
[2026-04-26 09:15] 你: 早安
[2026-04-26 14:32] TA: 早
```

## CLI Mode

```bash
python app.py --cli --log mychat.txt --source manual --lang zh --out report.md
```

Flags:
- `--source {auto,manual,wechat,qq}` — chat-log format
- `--log path` — text file or fixture JSON
- `--you-label "你"` `--partner-label "TA"` — sender labels (auto-detect if omitted)
- `--lang {zh,en}` — output language
- `--format {markdown,json}` — output format
- `--granger-lags 3` — Granger F-test lag count
- `--out path` — write to file (default stdout)

## Demo (no input needed)

```bash
python scripts/smoke_test.py
```

Runs the pipeline against 17 bundled fixtures and writes `sample_outputs/sample-report.md` and `.json`.

## How It Works

```
chat-log text → parse(format) → ChatStream(timestamps, senders)
                                       │
                                       ▼
                             validate (reject if N<10)
                                       │
                       ┌───────────────┼────────────┬─────────────┐
                       ▼               ▼            ▼             ▼
                    C1 K-S          C2 binomial   C3 FFT       C4 AIC
                       │               │            │             │
                       └───────────────┼────────────┴─────────────┘
                                       ▼
                               C5 M/M/1 ρ + C7 Granger
                                       │
                                       ▼
                            ForensicsReport (Markdown / JSON / SVG)
```

## Privacy

- HTTP server binds to `127.0.0.1` only.
- No outbound network calls anywhere in the codebase.
- Message text is **never stored** — only timestamps + senders + text-length.
- No telemetry. No analytics.
- Synthetic-fixture default landing — no real data needed to see output.

## Limitations

- Works on observable timestamps, not message semantics. We do not analyze what was said, only when.
- Statistical power requires ≥30 reply-delay events for a confident K-S verdict.
- Granger causality results below 100 hour-bins are diagnostic only.
- 微信/QQ export format may drift across versions; manual-paste fallback always works.
- This is a **half-serious meme tool**. Conclusions describe data patterns; they are not relationship advice.

## License

MIT.

## Citations

- Barabási, A.-L. (2005). The origin of bursts and heavy tails in human dynamics. *Nature*, 435, 207–211.
- Kleinrock, L. (1975). *Queueing Systems, Volume I: Theory.* Wiley.
- Granger, C. W. J. (1969). Investigating Causal Relations by Econometric Models and Cross-spectral Methods. *Econometrica*, 37(3), 424–438.
- Massey, F. J. (1951). The Kolmogorov-Smirnov Test for Goodness of Fit. *JASA*, 46(253), 68–78.
- Clauset, A., Shalizi, C. R., Newman, M. E. J. (2009). Power-law distributions in empirical data. *SIAM Review*, 51(4), 661–703.
- Akaike, H. (1974). A new look at the statistical model identification. *IEEE T-AC*, 19(6), 716–723.
- Cooley, J. W., Tukey, J. W. (1965). An algorithm for the machine calculation of complex Fourier series. *Math. Comp.*, 19, 297–301.
