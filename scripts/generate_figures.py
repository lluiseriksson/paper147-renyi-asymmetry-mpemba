"""Generate 3 publication-quality 300-DPI figures for Paper 147."""

from __future__ import annotations

import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OUT_DIR = Path(__file__).resolve().parent.parent / "paper" / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "serif",
    "font.size": 10,
    "axes.titlesize": 11,
    "axes.labelsize": 10,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "legend.fontsize": 8.5,
    "figure.dpi": 300,
    "savefig.dpi": 300,
    "axes.spines.top": False,
    "axes.spines.right": False,
})


def make_fig1() -> None:
    """Fig 1: Sharp U(1)-monotonicity phase diagram + d=2 Petz limit + d=3 qutrit g(p)."""
    fig, axes = plt.subplots(1, 3, figsize=(13.6, 4.1), gridspec_kw={"width_ratios": [1.22, 1.0, 1.0]})

    # --- Panel (a): Sharp Monotonicity Phase Diagram ---
    ax = axes[0]
    y_pos = [2.0, 1.0, 0.0]
    labels = [
        r"Sandwiched $S^{(\alpha)}$",
        r"Petz $D_\alpha$",
        r"Rényi diff. $\Delta S^{(\alpha)}$",
    ]
    # Non-monotone red bars
    ax.barh(2.0, 0.5, left=0.0, height=0.36, color="#d95f5f", alpha=0.82, edgecolor="#7a1c1c", lw=0.9)
    ax.barh(2.0, 3.5, left=0.5, height=0.36, color="#2a9d8f", alpha=0.85, edgecolor="#14524a", lw=0.9)

    ax.barh(1.0, 2.0, left=0.0, height=0.36, color="#2a9d8f", alpha=0.85, edgecolor="#14524a", lw=0.9)
    ax.barh(1.0, 2.0, left=2.0, height=0.36, color="#d95f5f", alpha=0.82, edgecolor="#7a1c1c", lw=0.9)

    ax.barh(0.0, 4.0, left=0.0, height=0.36, color="#d95f5f", alpha=0.82, edgecolor="#7a1c1c", lw=0.9)
    # Single monotone point alpha = 1 for Delta S^(alpha)
    ax.plot([1.0], [0.0], marker="o", markersize=8.5, color="#2a9d8f", markeredgecolor="#0f3d37", markeredgewidth=1.4, zorder=6)

    # Vertical threshold guides
    for xth, txt in [(0.5, r"$\alpha=\frac{1}{2}$"), (1.0, r"$\alpha=1$"), (2.0, r"$\alpha=2$")]:
        ax.axvline(xth, color="#333333", ls="--", lw=0.85, alpha=0.65, zorder=1)
        ax.text(xth, 2.36, txt, ha="center", va="bottom", fontsize=8.3, color="#222222")

    # Exact rational witness markers (black diamonds on bar top edge so bar labels stay unobstructed)
    witnesses = [
        (0.25, 2.0, r"Thm 1C ($d=3$)"),
        (3.0, 1.18, r"Thm 1B ($d=2$)"),
        (0.5, 0.18, r"1A"),
        (2.0, 0.18, r"1A/1B"),
        (3.0, 0.18, r"1A"),
    ]
    for wx, wy, _ in witnesses:
        ax.plot([wx], [wy], marker="D", markersize=5.8, color="#1d3557", markeredgecolor="white", markeredgewidth=0.8, zorder=7)

    # Clean text inside bars (zero overlap with markers)
    ax.text(2.25, 2.0, r"Monotone $[1/2, \infty]$", ha="center", va="center", color="white", fontsize=8.5, fontweight="bold")
    ax.text(1.0, 1.0, r"Monotone $[0, 2]$", ha="center", va="center", color="white", fontsize=8.5, fontweight="bold")
    ax.text(3.0, 0.96, r"Fails ($\alpha>2$)", ha="center", va="center", color="white", fontsize=8.2, fontweight="bold")
    ax.text(2.55, -0.04, r"Fails $\forall \alpha \neq 1$", ha="center", va="center", color="white", fontsize=8.3, fontweight="bold")

    ax.annotate(r"$\alpha=\frac{1}{4}$ ($d=3$)", xy=(0.25, 2.18), xytext=(0.04, 2.86),
                fontsize=7.8, color="#1d3557", ha="left",
                arrowprops=dict(arrowstyle="->", color="#1d3557", lw=0.8))
    ax.annotate(r"$\alpha=3$ ($d=2$)", xy=(3.0, 1.24), xytext=(3.0, 1.56),
                fontsize=7.8, color="#1d3557", ha="center",
                arrowprops=dict(arrowstyle="->", color="#1d3557", lw=0.8))
    ax.annotate(r"Only $\alpha=1$", xy=(1.0, -0.18), xytext=(1.0, -0.58),
                fontsize=8.0, color="#14524a", ha="center", fontweight="bold",
                arrowprops=dict(arrowstyle="->", color="#14524a", lw=0.9))

    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels)
    ax.set_xlim(0.0, 4.0)
    ax.set_ylim(-0.78, 3.10)
    ax.set_xlabel(r"Rényi index $\alpha$")
    ax.set_title(r"(a) Exact $U(1)$-Monotonicity Domains")

    # --- Panel (b): Theorem 1B (d=2 Amplitude Damping Petz D_alpha) ---
    ax = axes[1]
    alphas = np.linspace(1.15, 4.0, 300)
    eta = 0.5
    exact_limit = ((alphas - 2.0) / (alphas - 1.0)) * np.log(1.0 / (1.0 - eta))

    # Finite-eps exact curve for p = 9/10 (eps = 0.1) and p = 99/100 (eps = 0.01)
    def petz_diff(al_arr: np.ndarray, eps: float, eta_v: float) -> np.ndarray:
        a = 1.0 - (1.0 - eta_v) * eps
        b = (1.0 - eta_v) * eps
        det = eta_v * (1.0 - eta_v) * eps * eps
        disc = math.sqrt(1.0 - 4.0 * det)
        lp, lm = 0.5 * (1.0 + disc), 0.5 * (1.0 - disc)
        out = np.empty_like(al_arr)
        for i, al in enumerate(al_arr):
            r00 = ((a - lm) * (lp ** al) + (lp - a) * (lm ** al)) / (lp - lm)
            r11 = ((b - lm) * (lp ** al) + (lp - b) * (lm ** al)) / (lp - lm)
            tr_eta = r00 * (a ** (1.0 - al)) + r11 * (b ** (1.0 - al))
            tr_0 = ((1.0 - eps) ** (2.0 - al)) + (eps ** (2.0 - al))
            out[i] = math.log(tr_eta / tr_0) / (al - 1.0)
        return out

    d_eps01 = petz_diff(alphas, 0.1, eta)
    d_eps001 = petz_diff(alphas, 0.01, eta)

    ax.axhline(0.0, color="#444444", lw=0.9, ls=":")
    ax.axvline(2.0, color="#7a1c1c", lw=0.9, ls="--", alpha=0.75)
    ax.fill_between(alphas, 0.0, np.maximum(exact_limit, 0.0), where=(alphas >= 2.0), color="#d95f5f", alpha=0.18)
    ax.plot(alphas, exact_limit, color="#1d3557", lw=2.0, label=r"$\epsilon \to 0^+$ limit")
    ax.plot(alphas, d_eps001, color="#2a9d8f", lw=1.6, ls="--", label=r"$\epsilon = 10^{-2}$")
    ax.plot(alphas, d_eps01, color="#e76f51", lw=1.6, ls="-.", label=r"$\epsilon = 1/10$ ($p=9/10$)")

    # Exact rational witness at alpha = 3, p = 9/10, eta = 1/2
    w_val = 0.5 * math.log((7219.0 / 361.0) / (100.0 / 9.0))
    ax.plot([3.0], [w_val], marker="D", markersize=6.5, color="#b5173b", markeredgecolor="white", lw=0, zorder=6)
    ax.annotate(r"$\frac{1}{2}\ln\frac{7219/361}{100/9}$", xy=(3.0, w_val), xytext=(2.55, 0.08),
                fontsize=8.0, color="#b5173b",
                arrowprops=dict(arrowstyle="->", color="#b5173b", lw=0.9))

    ax.set_xlim(1.15, 4.0)
    ax.set_ylim(-0.65, 0.55)
    ax.set_xlabel(r"Rényi index $\alpha$")
    ax.set_ylabel(r"$\Delta D_\alpha = D_\alpha(\mathcal{E}_\eta(\rho)) - D_\alpha(\rho)$")
    ax.set_title(r"(b) $d=2$ Petz Breakdown ($\eta=1/2$)")
    ax.legend(frameon=False, loc="lower right")

    # --- Panel (c): Theorem 1C (d=3 Qutrit g(p)) ---
    ax = axes[2]
    p_grid = np.linspace(0.75, 3.5, 300)
    B0 = np.array([[0.75, 0.25], [0.25, 0.25]])
    eigvals, eigvecs = np.linalg.eigh(B0)
    u = np.array([1.0, 1.0]) / math.sqrt(2.0)
    overlaps = (eigvecs.T @ u) ** 2
    gp = np.array([sum(overlaps[j] * ((4.0 * eigvals[j]) ** (-p)) for j in range(2)) - 0.5 for p in p_grid])

    ax.axhline(0.0, color="#444444", lw=0.9, ls=":")
    ax.axvline(2.0, color="#7a1c1c", lw=0.9, ls="--", alpha=0.75)
    ax.fill_between(p_grid, 0.0, gp, where=(p_grid >= 2.0), color="#d95f5f", alpha=0.22, label=r"Violation ($\alpha < 1/2$)")
    ax.fill_between(p_grid, 0.0, gp, where=((p_grid >= 1.0) & (p_grid <= 2.0)), color="#2a9d8f", alpha=0.20, label=r"Monotone ($\frac{1}{2} < \alpha < 1$)")
    ax.plot(p_grid, gp, color="#1d3557", lw=2.0, label=r"$g(p) = \langle u|B_0^{-p}|u\rangle/4^p - \frac{1}{2}$")
    ax.plot([1.0, 2.0], [0.0, 0.0], "o", color="#0f3d37", markersize=6.0, zorder=6)
    ax.plot([3.0], [0.25], "D", color="#b5173b", markersize=6.2, markeredgecolor="white", zorder=6)

    ax.annotate(r"$g(1)=0$", xy=(1.0, 0.0), xytext=(0.82, 0.14), fontsize=8.0, color="#0f3d37",
                arrowprops=dict(arrowstyle="->", color="#0f3d37", lw=0.8))
    ax.annotate(r"$g(2)=0$ ($\alpha=\frac{1}{2}$)", xy=(2.0, 0.0), xytext=(1.32, 0.26), fontsize=8.0, color="#7a1c1c",
                arrowprops=dict(arrowstyle="->", color="#7a1c1c", lw=0.8))
    ax.annotate(r"$g(3)=\frac{1}{4}$", xy=(3.0, 0.25), xytext=(2.42, 0.36), fontsize=8.0, color="#b5173b",
                arrowprops=dict(arrowstyle="->", color="#b5173b", lw=0.8))

    ax.set_xlim(0.75, 3.5)
    ax.set_ylim(-0.10, 0.52)
    ax.set_xlabel(r"Inverse Rényi index $p = 1/\alpha$")
    ax.set_ylabel(r"Convex witness $g(p)$")
    ax.set_title(r"(c) $d=3$ Sandwiched Threshold ($\alpha_c=1/2$)")
    ax.legend(frameon=False, loc="upper left", fontsize=7.8)

    fig.tight_layout(w_pad=2.0)
    fig.savefig(OUT_DIR / "fig1_monotonicity_phase_diagram.png", bbox_inches="tight")
    plt.close(fig)


def make_fig2() -> None:
    """Fig 2: Theorem 2 (Monotone-Forbidden Spurious QME) + Theorem 3 (Ordered-SWAP Phase Transition)."""
    fig, axes = plt.subplots(1, 2, figsize=(11.8, 4.35))

    # --- Panel (a): Theorem 2 Spurious QME vs True Monotone ---
    ax = axes[0]
    w, r1, r2, rstar = 0.75, 0.5, 1.0, 0.6
    rbar = w * r1 + (1.0 - w) * r2  # 0.625
    kappa, gamma = 0.20, 1.0
    t_grid = np.linspace(0.0, 3.6, 400)
    lam = np.exp(-kappa * t_grid)
    q = (1.0 - w) * np.exp(-gamma * t_grid)

    ds2_rho = np.log(1.0 + (lam ** 2) * (((rbar - q * r2) ** 2 + (q * r2) ** 2) / ((1.0 - q) ** 2 + q ** 2)))
    ds2_sig = np.log(1.0 + (lam ** 2) * (rstar ** 2))
    # True monotone S^(2):
    s2_rho = np.log(1.0 + (lam ** 2) * (((rbar - q * r2) ** 2) / (1.0 - q) + q * (r2 ** 2)))
    s2_sig = ds2_sig  # flat-twirl on sigma_AB(t)!

    # Exact root of 2048 q^2 - 848 q + 49 = 0 in (0, 1/4)
    q_star = (848.0 - math.sqrt(848.0 ** 2 - 4.0 * 2048.0 * 49.0)) / (2.0 * 2048.0)
    t_star = math.log((1.0 - w) / q_star) / gamma
    y_star = math.log(1.0 + math.exp(-2.0 * kappa * t_star) * (rstar ** 2))

    ax.plot(t_grid, s2_rho, color="#2a9d8f", lw=2.1, ls="-", label=r"$S^{(2)}(\rho_{AB}(t))$ (true monotone)")
    ax.plot(t_grid, ds2_rho, color="#b5173b", lw=2.1, ls="-", label=r"$\Delta S^{(2)}(\rho_{AB}(t))$ (non-monotone)")
    ax.plot(t_grid, ds2_sig, color="#1d3557", lw=2.0, ls="--", label=r"$S^{(2)}(\sigma_{AB}(t)) = \Delta S^{(2)}(\sigma_{AB}(t))$")

    ax.axvline(t_star, color="#b5173b", ls=":", lw=1.1, alpha=0.8)
    ax.plot([t_star], [y_star], marker="o", markersize=6.8, color="#b5173b", markeredgecolor="white", zorder=6)
    ax.annotate(
        rf"Spurious crossing $t_*(2) \approx {t_star:.2f}$" + "\n" + r"($\kappa$-independent)",
        xy=(t_star, y_star),
        xytext=(1.75, 0.285),
        fontsize=8.3,
        color="#b5173b",
        arrowprops=dict(arrowstyle="->", color="#b5173b", lw=0.95),
    )
    ax.annotate(
        r"No crossing in any monotone" + "\n" + r"($\sigma_{AB}(t)=\Phi_{\mathrm{kill}}(\rho_{AB}(t))$)",
        xy=(0.55, float(s2_rho[60])),
        xytext=(1.35, 0.375),
        fontsize=8.2,
        color="#14524a",
        arrowprops=dict(arrowstyle="->", color="#14524a", lw=0.9),
    )

    ax.set_xlim(0.0, 3.6)
    ax.set_ylim(0.04, 0.45)
    ax.set_xlabel(r"Time $t$ ($\gamma = 1$, $\kappa = 0.2$)")
    ax.set_ylabel(r"Asymmetry quantifier")
    ax.set_title(r"(a) Monotone-Forbidden Spurious QME (Thm. 2)")
    ax.legend(frameon=False, loc="lower left", fontsize=8.0)

    # --- Panel (b): Theorem 3 Ordered-SWAP Phase Transition at alpha_c = 1/2 ---
    ax = axes[1]
    alphas = np.linspace(0.18, 2.5, 450)
    regimes = [
        (1.0 / 16.0, r"$p = 1/16$ ($a > 2b$)", "#1d3557", "-"),
        (1.0 / 3.0, r"$p = 1/3$ ($a = 2b$)", "#2a9d8f", "--"),
        (0.4, r"$p = 2/5$ ($b < a < 2b$)", "#e76f51", "-."),
    ]
    ax.axhline(0.0, color="#444444", lw=0.9, ls=":")
    ax.axvline(0.5, color="#b5173b", lw=1.1, ls="--", alpha=0.85)
    ax.axvspan(0.18, 0.5, color="#d95f5f", alpha=0.10)
    ax.axvspan(0.5, 2.5, color="#2a9d8f", alpha=0.09)

    for pv, lbl, col, ls in regimes:
        a, b = 1.0 - pv, pv
        p1 = np.array([a * a, 2.0 * a * b, b * b])
        p2 = np.array([a * b, a * a + b * b, a * b])
        diffs = []
        for al in alphas:
            beta = 1.0 / al
            if abs(beta - 1.0) < 1e-6:
                h1 = -np.sum(p1 * np.log(p1))
                h2 = -np.sum(p2 * np.log(p2))
            else:
                h1 = np.log(np.sum(p1 ** beta)) / (1.0 - beta)
                h2 = np.log(np.sum(p2 ** beta)) / (1.0 - beta)
            diffs.append(h2 - h1)
        ax.plot(alphas, diffs, color=col, lw=2.0, ls=ls, label=lbl)

    ax.plot([0.5], [0.0], "o", color="#b5173b", markersize=6.8, markeredgecolor="white", zorder=6)
    ax.text(0.33, 0.055, r"No QME" + "\n" + r"($\alpha < \frac{1}{2}$)", ha="center", va="center", fontsize=8.3, color="#7a1c1c", fontweight="bold")
    ax.text(1.92, 0.068, r"Genuine QME" + "\n" + r"$S^{(\alpha)}(P^{(2)}) > S^{(\alpha)}(P^{(1)})$" + "\n" + r"$\forall \alpha > \frac{1}{2},\; p \in (0,\frac{1}{2})$", ha="center", va="center", fontsize=8.2, color="#14524a", fontweight="bold")
    ax.annotate(r"Exact Parseval zero $\alpha_c = \frac{1}{2}$", xy=(0.5, 0.0), xytext=(0.82, -0.025),
                fontsize=8.3, color="#b5173b",
                arrowprops=dict(arrowstyle="->", color="#b5173b", lw=0.9))

    ax.set_xlim(0.18, 2.5)
    ax.set_ylim(-0.045, 0.095)
    ax.set_xlabel(r"Rényi index $\alpha$")
    ax.set_ylabel(r"Late-time gap $S^{(\alpha)}(P^{(2)}) - S^{(\alpha)}(P^{(1)})$")
    ax.set_title(r"(b) Ordered-SWAP Phase Transition ($N_S = 2$, Thm. 3)")
    ax.legend(frameon=False, loc="lower right", fontsize=8.2)

    fig.tight_layout(w_pad=2.4)
    fig.savefig(OUT_DIR / "fig2_spurious_mpemba_and_ordered_swap.png", bbox_inches="tight")
    plt.close(fig)


def make_fig3() -> None:
    """Fig 3: Theorem 4 Single-qubit deficit geometry + sharp d=3 simultaneous breakdown."""
    fig, axes = plt.subplots(1, 2, figsize=(11.8, 4.35))

    # --- Panel (a): Single-qubit Bloch disk deficit landscape ---
    ax = axes[0]
    n_grid = 260
    z_vals = np.linspace(0.0, 0.995, n_grid)
    u_vals = np.linspace(0.0, 0.995, n_grid)
    Z, U = np.meshgrid(z_vals, u_vals)
    R2 = Z * Z + U * U
    mask = R2 <= 1.0 - 1e-6

    S = np.sqrt(np.clip(1.0 - Z * Z, 1e-9, 1.0))
    T = np.sqrt(np.clip(1.0 - R2, 0.0, 1.0))

    # Plot gap: S^(2) - max(Delta S^(1/2), Delta S^(2)) >= 0 across the entire Bloch quadrant!
    s2 = np.log(1.0 + (S * S - T * T) / S)
    ds2 = np.log((2.0 - T * T) / (2.0 - S * S))
    dshalf = np.log((1.0 + S) / (1.0 + T))
    margin = np.where(mask, s2 - np.maximum(ds2, dshalf), np.nan)

    cf = ax.contourf(Z, U, margin, levels=np.linspace(0.0, 0.20, 21), cmap="viridis", extend="max")
    cbar = fig.colorbar(cf, ax=ax, pad=0.02, shrink=0.92)
    cbar.set_label(r"$S^{(2)} - \max(\Delta S^{(1/2)}, \Delta S^{(2)}) \geq 0$", fontsize=8.8)

    # Pure state boundary semicircle (t = 0)
    th = np.linspace(0.0, math.pi / 2.0, 200)
    ax.plot(np.cos(th), np.sin(th), color="#e63946", lw=2.3, label=r"Pure ($t=0$): $S^{(\alpha)} = \Delta S^{(1/\alpha)}$")
    # Flat-twirl boundary (z = 0, s = 1)
    ax.plot([0.0, 0.0], [0.0, 1.0], color="#ffb703", lw=2.8, label=r"Flat twirl ($z=0$): $S^{(\alpha)} = D_\alpha = \Delta S^{(\alpha)}$")
    # Symmetric boundary (u = 0, t = s)
    ax.plot([0.0, 1.0], [0.0, 0.0], color="#333333", lw=2.0, ls="--", label=r"Symmetric ($r_{xy}=0$): all $= 0$")

    ax.set_xlim(-0.02, 1.03)
    ax.set_ylim(-0.02, 1.05)
    ax.set_aspect("equal")
    ax.set_xlabel(r"Longitudinal Bloch component $|z|$")
    ax.set_ylabel(r"Transverse coherence $r_{xy}$")
    ax.set_title(r"(a) Universal $d=2$ Ordering Landscape (Thm. 4)")
    ax.legend(frameon=True, facecolor="white", framealpha=0.92, edgecolor="#cccccc", loc="upper right", fontsize=7.6)

    # --- Panel (b): Sharp d=3 Simultaneous Breakdown on rho_w ---
    ax = axes[1]
    w_grid = np.linspace(0.005, 1.0, 400)
    s_half = -2.0 * np.log(1.0 - w_grid + w_grid / math.sqrt(2.0))
    s2_qutrit = np.log(1.0 + w_grid)
    ds2_qutrit = np.log((w_grid ** 2 + (1.0 - w_grid) ** 2) / (0.5 * (w_grid ** 2) + (1.0 - w_grid) ** 2))
    ds_half_qutrit = 2.0 * np.log((np.sqrt(2.0 * w_grid) + np.sqrt(1.0 - w_grid)) / (np.sqrt(w_grid) + np.sqrt(1.0 - w_grid)))

    ax.axhline(math.log(2.0), color="#555555", ls=":", lw=1.0, label=r"$K=2$ pinching ceiling $\ln 2$")
    ax.plot(w_grid, s2_qutrit, color="#1d3557", lw=2.1, label=r"$S^{(2)}(\rho_w\|\rho_{w,Q})$")
    ax.plot(w_grid, ds2_qutrit, color="#b5173b", lw=2.0, ls="--", label=r"$\Delta S^{(2)}(\rho_w)$")
    ax.plot(w_grid, s_half, color="#2a9d8f", lw=2.1, label=r"$S^{(1/2)}(\rho_w\|\rho_{w,Q})$")
    ax.plot(w_grid, ds_half_qutrit, color="#e76f51", lw=2.0, ls="-.", label=r"$\Delta S^{(1/2)}(\rho_w)$")

    # Vertical witness lines at w = 1/5 and w = 4/5
    ax.axvline(0.2, color="#6c757d", ls="--", lw=0.95, alpha=0.8)
    ax.axvline(0.8, color="#6c757d", ls="--", lw=0.95, alpha=0.8)
    ax.annotate(
        r"$w=\frac{1}{5}$:" + "\n" + r"$S^{(1/2)}>\Delta S^{(2)}$" + "\n" + r"$S^{(2)}<\Delta S^{(1/2)}$",
        xy=(0.20, 0.258),
        xytext=(0.31, 0.56),
        fontsize=7.7,
        color="#222222",
        va="top",
        ha="left",
        bbox=dict(boxstyle="round,pad=0.25", facecolor="white", alpha=0.92, edgecolor="#bbbbbb"),
        arrowprops=dict(arrowstyle="->", color="#444444", lw=0.85),
    )
    ax.annotate(
        r"$w=\frac{4}{5}$:" + "\n" + r"$S^{(1/2)}>\Delta S^{(1/2)}$" + "\n" + r"$S^{(2)}<\Delta S^{(2)}$",
        xy=(0.80, 0.535),
        xytext=(0.76, 0.16),
        fontsize=7.7,
        color="#222222",
        va="bottom",
        ha="right",
        bbox=dict(boxstyle="round,pad=0.25", facecolor="white", alpha=0.92, edgecolor="#bbbbbb"),
        arrowprops=dict(arrowstyle="->", color="#444444", lw=0.85),
    )

    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 0.74)
    ax.set_xlabel(r"Coherent weight $w$ in $\rho_w = w|+_{02}\rangle\langle +_{02}| + (1-w)|1\rangle\langle 1|$")
    ax.set_ylabel(r"Asymmetry (nats)")
    ax.set_title(r"(b) Sharp $d=3$ Breakdown of All Four Bounds (Thm. 4)")
    ax.legend(frameon=False, loc="upper left", fontsize=7.9)

    fig.tight_layout(w_pad=2.2)
    fig.savefig(OUT_DIR / "fig3_mixed_state_duality_and_d3_breakdown.png", bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    make_fig1()
    make_fig2()
    make_fig3()
    for fname in (
        "fig1_monotonicity_phase_diagram.png",
        "fig2_spurious_mpemba_and_ordered_swap.png",
        "fig3_mixed_state_duality_and_d3_breakdown.png",
    ):
        p = OUT_DIR / fname
        print(f"GENERATED {p.name} ({p.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
