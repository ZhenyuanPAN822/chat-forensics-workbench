# 聊天记录法医工作台

[English](README.md) | 中文

> 不算分,不卖鸡汤,不写"舔狗经济学",不画 K 线,不搬博弈论。
> 把你的聊天记录扔进来,给你一份**有引用的统计学结论**。
> 半严肃 meme 工具, 非心理咨询。

```bash
python app.py
# 打开 http://127.0.0.1:8780
```

## 它做什么

吃一段聊天记录(微信/QQ 导出文本,或手动粘贴),用 6 个**教科书级**统计学方法做一份"法医报告":

| 模块 | 检验 | 引用文献 |
|---|---|---|
| C1 | 回复延迟 K-S 检验 vs 指数分布 | Massey 1951; Barabási 2005 Nature |
| C2 | 主动开启 二项检验 vs 50/50 | 教科书 |
| C3 | TA 24 小时回复直方图的 DFT (FFT 频谱) | Cooley-Tukey 1965 |
| C4 | 指数 / 对数正态 / 幂律 的 AIC 比较 | Akaike 1974; Clauset 2009 |
| C5 | M/M/1 队列稳态 ρ = λ_你 / μ_TA | Kleinrock 1975 |
| C7 | Granger 因果检验 (样本量足够时启用) | Granger 1969 |

每个模块输出: 一个数值统计量、p 值、置信度 (HIGH/MEDIUM/LOW)、一句中文 + 英文 verdict。

## 为什么不是"舔狗经济学"

刻意避开了已经被玩烂的 *沉没成本经济学*、*博弈论求婚策略*、*K线/蜡烛图量化关系*。  
本工具用的是**真统计学方法**,不是拍脑袋打分:K-S 检验、二项检验、FFT、AIC、M/M/1 ρ、Granger F 都有教科书出处,结论可复现。

## 你能拿到什么

- 一份 **Markdown 法医报告** (中英双语)
- **JSON** 结构化导出 (方便接你自己的脚本)
- **3 张 SVG** (回复延迟分布 + 24 小时频谱 + M/M/1 ρ 指针) 可截屏发朋友圈
- 一句 **被论文背书的 verdict**, 比如:
  > "M/M/1 ρ = λ_你/μ_TA = 4.50/0.75 = 6.00 ≥ 1。**系统不稳定** —— 你的消息比 TA 处理得快, 队列将无限增长 (Kleinrock 1975)。数据告诉你:你的服务器(TA)处理不过来你的请求(消息)。"

## 快速开始

```bash
python app.py
```

打开 `http://127.0.0.1:8780`,点击 **"看 Demo"** 卡 — 用合成 fixture 直接跑一次,不需要你的真实数据。

要分析你自己的聊天:点 **"手动粘贴"**,粘贴格式如下:

```
[2026-04-25 23:30] 你: 在吗
[2026-04-25 23:48] TA: 在
[2026-04-26 09:15] 你: 早安
[2026-04-26 14:32] TA: 早
```

## 命令行模式

```bash
python app.py --cli --log mychat.txt --source manual --lang zh --out report.md
```

可用参数:
- `--source {auto,manual,wechat,qq}` — 聊天记录格式
- `--log` — 文件路径或 fixture JSON
- `--you-label "你"` `--partner-label "TA"` — 发送方标签 (留空自动识别)
- `--lang {zh,en}` — 输出语言
- `--format {markdown,json}` — 输出格式
- `--granger-lags 3` — Granger 滞后阶数
- `--out` — 输出文件路径 (默认 stdout)

## 不输入也能看效果

```bash
python scripts/smoke_test.py
```

会跑 17 个内置 fixture, 把示例输出写到 `sample_outputs/sample-report.md` 和 `.json`。

## 它怎么工作

```
聊天记录文本 → parse(格式) → ChatStream(时间戳, 发送方)
                                  │
                                  ▼
                         校验 (N<10 拒绝)
                                  │
                ┌─────────────────┼─────────────┬──────────────┐
                ▼                 ▼             ▼              ▼
             C1 K-S            C2 二项检验   C3 FFT         C4 AIC
                │                 │             │              │
                └─────────────────┼─────────────┴──────────────┘
                                  ▼
                          C5 M/M/1 ρ + C7 Granger
                                  │
                                  ▼
                       ForensicsReport (Markdown / JSON / SVG)
```

## 隐私

- HTTP 服务只绑定 `127.0.0.1` (本机回环)。
- 代码里**没有任何**外部网络调用。
- **不存储消息文本** — 只存时间戳、发送方、文本长度。
- 无统计、无埋点。
- 默认进入 demo (合成 fixture), 不需要你的真实数据。

## 局限

- 我们看的是**时间戳**, 不是消息内容。不分析"TA 说了什么", 只分析"TA 什么时候说"。
- K-S 检验需要 ≥30 个回复延迟样本才有效。
- Granger 在小时桶 <100 时只作诊断, 不下结论。
- 微信/QQ 的导出格式可能换版; 手动粘贴永远能用。
- **半严肃 meme 工具**。结论只描述数据模式, 不是恋爱建议。

## 许可证

MIT。

## 文献引用

- Barabási, A.-L. (2005). The origin of bursts and heavy tails in human dynamics. *Nature*, 435, 207–211.
- Kleinrock, L. (1975). *Queueing Systems, Volume I: Theory.* Wiley.
- Granger, C. W. J. (1969). Investigating Causal Relations by Econometric Models and Cross-spectral Methods. *Econometrica*, 37(3), 424–438.
- Massey, F. J. (1951). The Kolmogorov-Smirnov Test for Goodness of Fit. *JASA*, 46(253), 68–78.
- Clauset, A., Shalizi, C. R., Newman, M. E. J. (2009). Power-law distributions in empirical data. *SIAM Review*, 51(4), 661–703.
- Akaike, H. (1974). A new look at the statistical model identification. *IEEE T-AC*, 19(6), 716–723.
- Cooley, J. W., Tukey, J. W. (1965). An algorithm for the machine calculation of complex Fourier series. *Math. Comp.*, 19, 297–301.
