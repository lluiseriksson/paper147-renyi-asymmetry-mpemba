# Paper 147: Sharp Monotonicity Boundaries, Monotone-Forbidden Spurious Quantum Mpemba Effects, Analytic Ordered-SWAP Phase Transitions, and Mixed-State Duality Laws for Rényi Entanglement Asymmetry

**Author:** Lluis Eriksson (Independent Researcher, ORCID: [0009-0006-7494-9040](https://orcid.org/0009-0006-7494-9040))  
**Date:** November 28, 2026  
**Repository:** `https://github.com/lluiseriksson/paper147-renyi-asymmetry-mpemba` (`v1.0.0`)  
**Licenses:** MIT (code and Lean 4 proofs) / CC-BY-4.0 (manuscript)

Extending Travaglino, Mazzoni, and Calabrese (arXiv:2611.34853v1), this repository contains the complete self-contained LaTeX manuscript, 20 constructive Lean 4.36.0 formal proofs, 16 AST-audited zero-float exact-rational SHA-256 certificates, 60 adversarial pytest checks, and 3 publication-quality figures proving four sharp structural theorems on Rényi entanglement asymmetry and the quantum Mpemba effect (QME).

## Core Results

1. **Theorem 1 (Exact Sharp $U(1)$-Monotonicity Phase Diagram):**
   - Exact $U(1)$-covariant monotonicity domains: $\Delta S^{(\alpha)}: \{1\}$, Petz $D_\alpha: [0,2]$, sandwiched $S^{(\alpha)}: [1/2,\infty]$.
   - **(1A)** Classical-flag escort-weight obstruction under $\operatorname{Tr}_B$ ($d=4$) defeating $\Delta S^{(\alpha)}$ for every $\alpha \neq 1$, with exact rational witnesses at $\alpha=2$ ($445>424$), $\alpha=3$ ($973>820$), and $\alpha=1/2$ ($(1/5,120/169,24/25)$).
   - **(1B)** Minimal-dimension ($d=2$) amplitude-damping breakdown of $\Delta S^{(\alpha)}$ for all $\alpha \ge 2$ ($463/373 > 50/41$) and Petz $D_\alpha$ for all $\alpha > 2$ ($7219/361 > 100/9$ via Cayley–Hamilton, exact limit $\frac{\alpha-2}{\alpha-1}\log\frac{1}{1-\eta} > 0$).
   - **(1C)** Explicit qutrit ($d=3$) breakdown of sandwiched $S^{(\alpha)}$ for every $\alpha \in (0,1/2)$ under strongly $U(1)$-symmetric pinching via strict convexity of $g(p) = \langle u|B_0^{-p}|u\rangle/4^p - 1/2$ ($g(1)=g(2)=0$), plus a 5-integer-inequality certificate at $\alpha=1/4$ ($T=815/6561$, $P=1825/3^{14}$).
2. **Theorem 2 (Monotone-Forbidden Spurious QME & $\kappa$-Invariant Crossing Law):**
   - Two-qubit Markov semigroup $\Lambda_t = \mathcal{E}_{\kappa t}^{(A)} \otimes \mathcal{D}_{\gamma t}^{(B)}$ with exact time-independent CPTP intertwining $\sigma_{AB}(t) = \Phi_{\mathrm{kill}}(\rho_{AB}(t))$ for all $t \ge 0$, forbidding any QME crossing in *every* $U(1)$-asymmetry monotone.
   - Permanent spurious QME in $\Delta S^{(2)}$ at exact $\kappa$-independent crossing time $t_*(2) = \gamma^{-1}\log((1-w)/q_*)$ (witness $(3/4,1/2,1,3/5)$ giving $2048 q^2 - 848 q + 49 = 0$), extending to every $\alpha \in (0,1)\cup(1,\infty)$.
3. **Theorem 3 (Analytic Ordered-SWAP Phase Transition at $\alpha_c = 1/2$):**
   - All-$k$ Parseval collision-entropy degeneracy at $\alpha = 1/2$ ($|\phi_{P^{(1)}}(\theta)|^2 = |\phi_{P^{(2)}}(\theta)|^2$).
   - Exact analytic resolution for $N_S = 2$ across all $p \in (0,1/2)$ and $\alpha > 0$ via Laguerre–Descartes' Rule of Signs on a 5-term Dirichlet polynomial with 3 exact zeros $\{0,1,2\}$ and at most 3 sign changes across all three base-ordering regimes.
   - Exact rational reversal witness for homogeneous $\mathrm{Bin}(2,p)$ at $\alpha = 1/5$ ($\beta = 5$): $p_1=2/5 < p_2=9/20 < 1/2$ gives $H_5(\mathrm{Bin}(2,9/20)) < H_5(\mathrm{Bin}(2,2/5))$.
4. **Theorem 4 (Mixed-State Duality Dichotomy, $d=2$ Deficits, $d=3$ Breakdown, Ceilings, & $\mathbb{Z}_K$ Replica):**
   - Pure-factorized index inversion ($S^{(\alpha)} = \Delta S^{(1/\alpha)}$) vs. flat-twirl commuting index preservation ($S^{(\alpha)} = D_\alpha = \Delta S^{(\alpha)}$).
   - Universal single-qubit ($d=2$) ordering $S^{(1/2)} \le \min(\Delta S^{(1/2)},\Delta S^{(2)})$ and $S^{(2)} \ge \max(\Delta S^{(1/2)},\Delta S^{(2)})$ via four exact polynomial deficit factorizations.
   - Simultaneous $d=3$ breakdown of all four bounds on $\rho_w = w|+_{02}\rangle\langle+_{02}| + (1-w)|1\rangle\langle 1|$ at $w=1/5$ ($578<1089$, $36<50$) and $w=4/5$ ($162<196$, $81<85$).
   - Universal $K$-sector pinching ceilings ($0 \le S^{(\alpha)}, \Delta S^{(2)} \le \log K$) and exact finite-group $\mathbb{Z}_K$ two-parameter replica charged-moment identity.

## Repository Layout

- `lean/RenyiAsymmetryMpemba.lean` — 20 constructive Lean 4.36.0 theorems (`thm01`..`thm20`), 0 external imports, 0 `sorry`, 0 `grind`, 0 `Classical.choice`, 0 warnings.
- `verification/verify_renyi_asymmetry.py` — Pure stdlib zero-float AST-audited verifier emitting 16 canonical SHA-256 certificates (`C01`..`C16`) and deterministic `MANIFEST SHA-256: 57f6d9f453cce79895bff08ac9f71c170f04dba3c41e6f4302555026ffb2a622`.
- `tests/test_adversarial.py` — 60 adversarial `pytest` checks covering positive certificates, boundary equalities, negative no-violation controls, and tamper tests.
- `scripts/generate_figures.py` — Generates the 3 publication-quality 300-DPI PNG figures in `paper/figures/`.
- `paper/main.tex`, `paper/references.bib`, `paper/main.pdf` — Self-contained LaTeX manuscript and compiled PDF.
- `airr_metadata_paper147.json` — AIRR.SCIENCE submission metadata.

## Reproducibility Commands

```bash
lean -DwarningAsError=true lean/RenyiAsymmetryMpemba.lean
python verification/verify_renyi_asymmetry.py
pytest -q tests/test_adversarial.py
python scripts/generate_figures.py
tectonic -X compile --keep-logs paper/main.tex
```
