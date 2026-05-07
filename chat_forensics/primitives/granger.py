"""Granger causality F-test on lagged time series.

Reference: Granger, C. W. J. (1969). Investigating Causal Relations by
Econometric Models and Cross-spectral Methods. Econometrica, 37(3), 424-438.

Tests H0: x does NOT Granger-cause y by comparing restricted and unrestricted
OLS regressions of y on its own lags vs y on its own lags + x's lags.
F = ((RSS_R - RSS_U) / p) / (RSS_U / (N - 2p - 1))
"""
from __future__ import annotations

import math


def _ols_rss(X: list[list[float]], y: list[float]) -> float:
    """Solve OLS normal equations and return residual sum of squares.

    (X^T X) beta = X^T y; via Gaussian elimination (small p).
    """
    n = len(y)
    p = len(X[0]) if X and X[0] else 0
    # Build XtX (p x p) and Xty (p)
    XtX = [[0.0] * p for _ in range(p)]
    Xty = [0.0] * p
    for i in range(n):
        for a in range(p):
            Xty[a] += X[i][a] * y[i]
            for b in range(p):
                XtX[a][b] += X[i][a] * X[i][b]
    # Solve XtX beta = Xty by Gaussian elimination with partial pivoting
    A = [row[:] + [Xty[i]] for i, row in enumerate(XtX)]
    for col in range(p):
        # pivot
        piv = max(range(col, p), key=lambda r: abs(A[r][col]))
        A[col], A[piv] = A[piv], A[col]
        if abs(A[col][col]) < 1e-14:
            return float("inf")  # singular
        # eliminate
        for r in range(p):
            if r == col:
                continue
            factor = A[r][col] / A[col][col]
            for c in range(col, p + 1):
                A[r][c] -= factor * A[col][c]
    beta = [A[i][p] / A[i][i] for i in range(p)]
    # RSS
    rss = 0.0
    for i in range(n):
        yhat = sum(X[i][a] * beta[a] for a in range(p))
        rss += (y[i] - yhat) ** 2
    return rss


def _f_pvalue(F: float, df1: int, df2: int) -> float:
    """Approximate p-value for F-distribution via incomplete beta.

    Uses series expansion for the regularized incomplete beta. Accurate enough
    for diagnostic use; not for publication-grade inference.
    """
    if F <= 0 or df1 <= 0 or df2 <= 0:
        return 1.0
    # x = df2 / (df2 + df1 * F); p = I_x(df2/2, df1/2)
    x = df2 / (df2 + df1 * F)
    a = df2 / 2.0
    b = df1 / 2.0
    # Use continued fraction for I_x(a,b) via Numerical Recipes betacf
    # Then I_x(a,b) = x^a (1-x)^b / (a B(a,b)) * cf
    # Simpler: numerical integration of beta pdf
    # We'll use an N-point Simpson's rule on [0, x]
    N = 512
    if N % 2 == 1:
        N += 1
    h = x / N
    def integrand(t):
        if t <= 0 or t >= 1:
            return 0.0
        return t ** (a - 1) * (1 - t) ** (b - 1)
    s = integrand(0.0) + integrand(x)
    for i in range(1, N):
        coef = 4.0 if i % 2 == 1 else 2.0
        s += coef * integrand(i * h)
    integral = s * h / 3.0
    # Beta function B(a,b)
    log_beta = math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)
    beta = math.exp(log_beta)
    p = max(0.0, min(1.0, integral / beta))
    return p


def granger_test(x: list[float], y: list[float], p: int = 3) -> dict:
    """Test if x Granger-causes y at lag p.

    Returns: {f_stat, p_value, p (lags), n_used, rss_restricted, rss_unrestricted}
    """
    n = len(y)
    if n != len(x):
        raise ValueError("x and y must have same length")
    if n <= 2 * p + 2:
        return {
            "f_stat": float("nan"), "p_value": 1.0, "lags": p,
            "n_used": 0, "rss_restricted": float("nan"), "rss_unrestricted": float("nan"),
            "insufficient": True,
        }
    # Build restricted matrix: const + y lags
    # Build unrestricted: const + y lags + x lags
    n_eff = n - p
    Y = y[p:]
    X_r = [[1.0] + [y[t - 1 - i] for i in range(p)] for t in range(p, n)]
    X_u = [[1.0] + [y[t - 1 - i] for i in range(p)] + [x[t - 1 - i] for i in range(p)] for t in range(p, n)]
    rss_r = _ols_rss(X_r, Y)
    rss_u = _ols_rss(X_u, Y)
    if rss_u <= 0 or rss_r == float("inf") or rss_u == float("inf"):
        return {
            "f_stat": float("nan"), "p_value": 1.0, "lags": p, "n_used": n_eff,
            "rss_restricted": rss_r, "rss_unrestricted": rss_u, "singular": True,
        }
    df1 = p
    df2 = n_eff - 2 * p - 1
    if df2 <= 0:
        return {
            "f_stat": float("nan"), "p_value": 1.0, "lags": p, "n_used": n_eff,
            "rss_restricted": rss_r, "rss_unrestricted": rss_u, "insufficient_dof": True,
        }
    f_stat = ((rss_r - rss_u) / df1) / (rss_u / df2)
    pval = _f_pvalue(f_stat, df1, df2) if f_stat > 0 else 1.0
    return {
        "f_stat": f_stat,
        "p_value": pval,
        "lags": p,
        "n_used": n_eff,
        "rss_restricted": rss_r,
        "rss_unrestricted": rss_u,
    }
