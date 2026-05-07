"""End-to-end pipeline."""
from __future__ import annotations

from .models import ChatStream, ForensicsReport
from .modules import c1_reply_delay, c2_initiation, c3_diurnal, c4_distribution_fit, c5_queue_stability, c7_granger_causality


CITATIONS = (
    "Barabási, A.-L. (2005). The origin of bursts and heavy tails in human dynamics. Nature, 435, 207–211.",
    "Kleinrock, L. (1975). Queueing Systems, Volume I: Theory. Wiley.",
    "Granger, C. W. J. (1969). Investigating Causal Relations by Econometric Models and Cross-spectral Methods. Econometrica, 37(3), 424–438.",
    "Massey, F. J. (1951). The Kolmogorov-Smirnov Test for Goodness of Fit. Journal of the American Statistical Association, 46(253), 68–78.",
    "Clauset, A., Shalizi, C. R., Newman, M. E. J. (2009). Power-law distributions in empirical data. SIAM Review, 51(4), 661–703.",
    "Akaike, H. (1974). A new look at the statistical model identification. IEEE T-AC, 19(6), 716–723.",
    "Cooley, J. W., Tukey, J. W. (1965). An algorithm for the machine calculation of complex Fourier series. Math. Comp., 19, 297–301.",
)


def run_pipeline(stream: ChatStream, granger_lags: int = 3, run_granger: bool = True) -> ForensicsReport:
    overall_warnings = []
    if stream.n() < 10:
        overall_warnings.append(f"消息总数 {stream.n()}<10, 多数模块输出可能无效")

    modules = []
    modules.append(c1_reply_delay.run(stream))
    modules.append(c2_initiation.run(stream))
    modules.append(c3_diurnal.run(stream))
    modules.append(c4_distribution_fit.run(stream))
    modules.append(c5_queue_stability.run(stream))
    if run_granger:
        modules.append(c7_granger_causality.run(stream, lags=granger_lags))

    integration_clean = all(m.statistic is not None or "样本太少" in m.verdict_zh or "跨度过短" in m.verdict_zh or "样本不足" in m.verdict_zh for m in modules)

    return ForensicsReport(
        stream_summary=stream.to_dict(),
        modules=tuple(modules),
        citations=CITATIONS,
        overall_warnings=tuple(overall_warnings),
        integration_clean=integration_clean,
    )
