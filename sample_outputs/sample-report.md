# 聊天记录法医报告

- 数据格式: json-fixture
- 时间跨度: 2026-04-01T13:50:52.424590 → 2026-04-04T19:51:47.892910 (78.0 小时)
- 消息总数: 120 (你 96, TA 24)

## 模块 C1

K-S 检验拒绝指数分布 (D=0.359 > 临界值 0.294, p≈0.00818)。你的回复延迟呈重尾突发模式 (Barabási 2005)。

*置信度:* **LOW**

警告:
- 样本仅 20 个回复延迟,K-S 检验功效低

## 模块 C2

样本太少 (仅 1 个对话起点),无法做开启不平衡检验

*置信度:* **LOW**

警告:
- 仅识别出 1 个对话起点 (≥6小时间隔),样本量较小

## 模块 C3

频谱主峰 m=6 (周期 4.0 小时), 高频回复模式; 直方图最高位于 11 时。

*置信度:* **LOW**

## 模块 C4

AIC 最佳拟合: 幂律分布 (Δ指数=38.3, Δ对数正态=26.7)。教科书级 Barabási 重尾突发模式 — 你确实把对话推向了高度不均衡的节奏。

*置信度:* **LOW**

警告:
- 样本仅 20 个延迟, AIC 比较不稳定

## 模块 C5

M/M/1 ρ = 1.23/0.31 = 4.00 ≥ 1。**系统不稳定** —— 你的消息比 TA 处理得快, 队列将无限增长 (Kleinrock 1975)。 数据告诉你: 你的服务器(TA)处理不过来你的请求(消息)。

*置信度:* **MEDIUM**

## 模块 C7

Granger F=1.80 (p=0.155, p=3 滞后)。样本不足 (n=79<100), 仅作诊断, 不下结论 (Granger 1969)。

*置信度:* **LOW**

警告:
- 小时桶 79<100, Granger 结论置信度 LOW

## 文献引用
- Barabási, A.-L. (2005). The origin of bursts and heavy tails in human dynamics. Nature, 435, 207–211.
- Kleinrock, L. (1975). Queueing Systems, Volume I: Theory. Wiley.
- Granger, C. W. J. (1969). Investigating Causal Relations by Econometric Models and Cross-spectral Methods. Econometrica, 37(3), 424–438.
- Massey, F. J. (1951). The Kolmogorov-Smirnov Test for Goodness of Fit. Journal of the American Statistical Association, 46(253), 68–78.
- Clauset, A., Shalizi, C. R., Newman, M. E. J. (2009). Power-law distributions in empirical data. SIAM Review, 51(4), 661–703.
- Akaike, H. (1974). A new look at the statistical model identification. IEEE T-AC, 19(6), 716–723.
- Cooley, J. W., Tukey, J. W. (1965). An algorithm for the machine calculation of complex Fourier series. Math. Comp., 19, 297–301.

---
本工具基于公开统计学方法,半严肃,仅作参考,非心理咨询。结论仅描述数据,不评判任何关系。