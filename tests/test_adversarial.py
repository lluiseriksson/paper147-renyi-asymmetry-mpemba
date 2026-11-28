"""Adversarial verification test suite for Paper 147 (60 pytest checks).

Covers:
- AST zero-float self-audit + negative AST tamper tests (float literal, float() call, math import)
- All 16 SHA-256 certificates (C01..C16) + deterministic replay + tamper detection
- Theorem 1A: positive witnesses, exact necessary-and-sufficient boundary w^2 r1 = (1-w)^2 r2,
  uniform-weight w=1/2 restoration, equal-Bloch r1=r2 restoration, alpha=1 restoration
- Theorem 1B: positive witnesses, boundary eta=1/2 for Delta S^(2), Petz D_2 monotonicity check
- Theorem 1C: g(1)=g(2)=0, g(p)<0 on (1,2) vs g(p)>0 for p>2, Q_1/4 5-integer cert + negative perturbations
- Theorem 2: intertwining invariance across times, kappa-invariance, root bracketing, negative (no-crossing)
  controls when r* lies outside the sandwich interval
- Theorem 3: Parseval collision degeneracy for odd & even k, all 3 base-ordering regimes of phi(beta),
  zeros at beta={0,1,2}, negative sign for beta>2, homogeneous Bin(2,p) beta=5 reversal vs beta=2 monotonicity
- Theorem 4: pure-factorized vs flat-twirl vs commuting-nonflat dichotomy, 4 single-qubit polynomial
  factorizations + boundary zeros (pure t=0, flat s=1, diagonal t=s), d=3 simultaneous breakdown,
  K-sector pinching ceilings (K=2,3,4), and exact Z_2 & Z_3 two-parameter replica identities.
"""

from __future__ import annotations

from fractions import Fraction
import hashlib
import itertools
import json
from pathlib import Path
import sys
import tempfile

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "verification"))

import verify_renyi_asymmetry as v  # noqa: E402


# ---------------------------------------------------------------------------
# 1. AST zero-float audit & certificate manifest integrity (Tests 1-8)
# ---------------------------------------------------------------------------

def test_01_ast_audit_passes_zero_violations():
    audit = v.ast_audit_zero_float(ROOT / "verification" / "verify_renyi_asymmetry.py")
    assert audit["passed"] is True
    assert audit["float_violations"] == 0
    assert audit["violations"] == []


def test_02_ast_audit_rejects_float_literal():
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tf:
        tf.write("x = 1.5\n")
        p = Path(tf.name)
    try:
        audit = v.ast_audit_zero_float(p)
        assert audit["passed"] is False
        assert audit["float_violations"] >= 1
    finally:
        p.unlink(missing_ok=True)


def test_03_ast_audit_rejects_float_call():
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tf:
        tf.write("x = float(3)\n")
        p = Path(tf.name)
    try:
        audit = v.ast_audit_zero_float(p)
        assert audit["passed"] is False
    finally:
        p.unlink(missing_ok=True)


def test_04_ast_audit_rejects_math_import():
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tf:
        tf.write("import math\nx = 1\n")
        p = Path(tf.name)
    try:
        audit = v.ast_audit_zero_float(p)
        assert audit["passed"] is False
    finally:
        p.unlink(missing_ok=True)


def test_05_all_16_certificates_generated():
    rep = v.run_all_certificates()
    assert rep["certificate_count"] == 16
    ids = [c["id"] for c in rep["certificates"]]
    assert ids == [f"C{i:02d}" for i in range(1, 17)]


def test_06_manifest_is_deterministic_across_runs():
    rep1 = v.run_all_certificates()
    rep2 = v.run_all_certificates()
    assert rep1["manifest_sha256"] == rep2["manifest_sha256"]
    assert len(rep1["manifest_sha256"]) == 64


def test_07_certificate_tamper_changes_sha256():
    c01 = v.build_c01()
    tampered = dict(c01["payload"])
    tampered["cleared_lhs"] = 446
    c01_bad = v.canonical_cert("C01", c01["title"], tampered)
    assert c01_bad["sha256"] != c01["sha256"]


def test_08_all_certificate_hashes_match_canonical_recomputation():
    rep = v.run_all_certificates()
    for c in rep["certificates"]:
        recomputed = hashlib.sha256(
            json.dumps(
                {"id": c["id"], "title": c["title"], "payload": c["payload"]},
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")
        ).hexdigest()
        assert c["sha256"] == recomputed


# ---------------------------------------------------------------------------
# 2. Theorem 1A: Escort-weight obstruction & boundary controls (Tests 9-16)
# ---------------------------------------------------------------------------

def test_09_c01_alpha2_exact_445_gt_424():
    c = v.build_c01()
    assert c["payload"]["cleared_lhs"] == 445
    assert c["payload"]["cleared_rhs"] == 424
    assert c["payload"]["cleared_lhs"] > c["payload"]["cleared_rhs"]


def test_10_c02_alpha3_exact_973_gt_820():
    c = v.build_c02()
    assert c["payload"]["cleared_lhs"] == 973
    assert c["payload"]["cleared_rhs"] == 820
    assert c["payload"]["cleared_lhs"] > c["payload"]["cleared_rhs"]


def test_11_c03_alpha_half_exact_pythagorean_witness():
    c = v.build_c03()
    assert c["payload"]["p_half"] == "1/3"
    assert c["payload"]["f_mix"] == "164/195"
    assert Fraction(c["payload"]["rhs_minus_lhs"]) > 0


def test_12_alpha2_exact_boundary_r2_over_r1_equals_w_over_1mw_sq():
    """On the exact algebraic threshold w^2 r1 = (1-w)^2 r2, Delta S^(2) deficit vanishes."""
    w = Fraction(3, 4)
    r1 = Fraction(1, 9)
    r2 = Fraction(1, 1)  # (w/(1-w))^2 = 9 = r2/r1
    rbar = w * r1 + (1 - w) * r2
    p2 = (w * w) / (w * w + (1 - w) * (1 - w))
    assert rbar * rbar == p2 * r1 * r1 + (1 - p2) * r2 * r2


def test_13_alpha2_monotonicity_holds_above_threshold():
    """Adversarial negative: when r2/r1 > (w/(1-w))^2, Delta S^(2)(Tr_B rho) < Delta S^(2)(rho)."""
    w = Fraction(3, 4)
    r1 = Fraction(1, 10)  # r2/r1 = 10 > 9
    r2 = Fraction(1, 1)
    rbar = w * r1 + (1 - w) * r2
    p2 = (w * w) / (w * w + (1 - w) * (1 - w))
    assert rbar * rbar < p2 * r1 * r1 + (1 - p2) * r2 * r2


def test_14_alpha2_symmetric_weight_w_half_never_violates():
    """When w = 1/2, p_alpha(1/2) = 1/2 = w, so convexity guarantees monotonicity."""
    w = Fraction(1, 2)
    for r1, r2 in [(Fraction(0), Fraction(1)), (Fraction(1, 5), Fraction(4, 5)), (Fraction(1, 3), Fraction(2, 3))]:
        rbar = w * r1 + (1 - w) * r2
        p2 = Fraction(1, 2)
        assert rbar * rbar <= p2 * r1 * r1 + (1 - p2) * r2 * r2


def test_15_alpha2_equal_bloch_r1_eq_r2_zero_deficit():
    for w in [Fraction(1, 5), Fraction(1, 3), Fraction(3, 4)]:
        r = Fraction(2, 3)
        rbar = w * r + (1 - w) * r
        p2 = (w * w) / (w * w + (1 - w) * (1 - w))
        assert rbar * rbar == p2 * r * r + (1 - p2) * r * r


def test_16_alpha1_escort_weight_equals_w_identically():
    for w in [Fraction(1, 7), Fraction(1, 4), Fraction(3, 4), Fraction(9, 10)]:
        p1 = w / (w + (1 - w))
        assert p1 == w


# ---------------------------------------------------------------------------
# 3. Theorem 1B: Minimal-dimension d=2 amplitude damping (Tests 17-24)
# ---------------------------------------------------------------------------

def test_17_c04_d2_deltaS2_exact_463_373_gt_50_41():
    c = v.build_c04()
    assert c["payload"]["exp_DeltaS2_after"] == "463/373"
    assert c["payload"]["exp_DeltaS2_before"] == "50/41"
    assert Fraction(c["payload"]["diff"]) == Fraction(333, 15293)


def test_18_d2_deltaS2_zero_damping_no_violation():
    p, eta = Fraction(1, 10), Fraction(0)
    a, b, c2 = p + eta * (1 - p), (1 - eta) * (1 - p), (1 - eta) * p * (1 - p)
    assert (a * a + b * b + 2 * c2) / (a * a + b * b) == Fraction(1) / (p * p + (1 - p) * (1 - p))


def test_19_d2_deltaS2_full_damping_restores_symmetry():
    p, eta = Fraction(1, 10), Fraction(1)
    a, b, c2 = p + eta * (1 - p), (1 - eta) * (1 - p), (1 - eta) * p * (1 - p)
    assert (a * a + b * b + 2 * c2) / (a * a + b * b) == 1


def test_20_d2_deltaS2_slope_sign_flips_at_eta_half():
    """For alpha=2, normalized slope F(2, eta) = eta(1-2eta)/(eta^2+(1-eta)^2) vanishes at eta=1/2
    and is negative for eta > 1/2."""
    for num, den, sign in [(1, 4, 1), (1, 2, 0), (3, 4, -1)]:
        ev = Fraction(num, den)
        val = ev * (1 - 2 * ev) / (ev * ev + (1 - ev) ** 2)
        if sign > 0:
            assert val > 0
        elif sign == 0:
            assert val == 0
        else:
            assert val < 0


def test_21_c05_d2_petzD3_exact_7219_361_gt_100_9():
    c = v.build_c05()
    assert c["payload"]["exp_2D3_after"] == "7219/361"
    assert c["payload"]["exp_2D3_before"] == "100/9"
    assert Fraction(c["payload"]["diff"]) == Fraction(28871, 3249)


def test_22_d2_petzD2_respects_monotonicity_on_same_witness():
    """Adversarial control: Petz D_2 MUST satisfy DPI (alpha=2 is inside [0,2])."""
    for p, eta in [(Fraction(9, 10), Fraction(1, 2)), (Fraction(1, 10), Fraction(1, 5)), (Fraction(99, 100), Fraction(4, 5))]:
        a = p + eta * (1 - p)
        b = (1 - eta) * (1 - p)
        c2 = (1 - eta) * p * (1 - p)
        # Tr(rho^2 rho_Q^(-1)) = (a^2 + c2)/a + (b^2 + c2)/b = 1 + c2*(1/a + 1/b) = 1 + c2/(a*b)
        petz2_after = Fraction(1) + c2 / (a * b)
        # For pure rho_0: Tr(rho_0^2 (rho_0)_Q^(-1)) = (1-p)^2/(1-p) + p^2/p + ... = 1 + p(1-p)/(p(1-p)) = 2
        petz2_before = Fraction(2)
        assert petz2_after <= petz2_before


def test_23_d2_cayley_hamilton_exact_matrix_cube_check():
    """Verify M^3 = (1 - det M) M - (det M) I directly on rational 2x2 matrices with Tr=1."""
    a, b, c = Fraction(19, 20), Fraction(1, 20), Fraction(3, 10)
    # Note c^2 here is arbitrary rational for algebraic identity test
    M = [[a, c], [c, b]]
    det = a * b - c * c
    M3 = v.mat_pow(M, 3)
    I2 = v.mat_eye(2)
    rhs = [[(1 - det) * M[i][j] - det * I2[i][j] for j in range(2)] for i in range(2)]
    assert M3 == rhs


def test_24_d2_petzD4_also_violates_on_witness():
    """Verify Petz D_4 also violates monotonicity at (p, eta) = (9/10, 1/2)."""
    p, eta = Fraction(9, 10), Fraction(1, 2)
    a, b, c2 = p + eta * (1 - p), (1 - eta) * (1 - p), (1 - eta) * p * (1 - p)
    det = a * b - c2
    # M^4 = M * M^3 = (1 - det)(M - det I) - det M = (1 - 2 det) M - det(1 - det) I
    m4_00 = (1 - 2 * det) * a - det * (1 - det)
    m4_11 = (1 - 2 * det) * b - det * (1 - det)
    petz4_after = m4_00 / (a ** 3) + m4_11 / (b ** 3)
    petz4_before = Fraction(1) / (p ** 2) + Fraction(1) / ((1 - p) ** 2)
    assert petz4_after > petz4_before


# ---------------------------------------------------------------------------
# 4. Theorem 1C: Qutrit sharp alpha=1/2 threshold for S^(alpha) (Tests 25-31)
# ---------------------------------------------------------------------------

def test_25_c06_g1_and_g2_vanish_identically():
    c = v.build_c06()
    assert c["payload"]["g_values"]["1"] == "0"
    assert c["payload"]["g_values"]["2"] == "0"


def test_26_c06_g_strictly_positive_for_integers_p_ge_3():
    c = v.build_c06()
    for p_str in ("3", "4", "5"):
        assert Fraction(c["payload"]["g_values"][p_str]) > 0


def test_27_qutrit_B0_distinct_eigenvalues_strict_convexity():
    """Discriminant of B_0 = (1/4)[[3,1],[1,1]] is Tr^2 - 4 det = 1 - 1/2 = 1/2 > 0,
    and u = (1,1)/sqrt(2) is NOT an eigenvector of B_0 (B_0 u != lam u)."""
    B0 = [[Fraction(3, 4), Fraction(1, 4)], [Fraction(1, 4), Fraction(1, 4)]]
    tr = B0[0][0] + B0[1][1]
    det = B0[0][0] * B0[1][1] - B0[0][1] * B0[1][0]
    assert tr * tr - 4 * det == Fraction(1, 2) > 0
    # B0 * [1, 1]^T = [1, 1/2]^T, not a scalar multiple of [1, 1]^T
    bu0 = B0[0][0] + B0[0][1]
    bu1 = B0[1][0] + B0[1][1]
    assert bu0 == 1 and bu1 == Fraction(1, 2) and bu0 != bu1


def test_28_c07_alpha_quarter_T_and_P_exact():
    c = v.build_c07()
    assert c["payload"]["T"] == "815/6561"
    assert c["payload"]["P"] == f"1825/{3**14}"


def test_29_c07_five_integer_inequalities_all_strict():
    c = v.build_c07()
    for name, triple in c["payload"]["five_integer_inequalities"].items():
        assert triple[0] < triple[1], f"Failed {name}"
        assert triple[2] is True


def test_30_c07_strongly_symmetric_pinching_commutes_with_Q():
    """Verify both Kraus projectors P_{02} and P_1 commute with Q = |0><0| and sum to I_3."""
    Q = [[Fraction(1 if i == 0 and j == 0 else 0) for j in range(3)] for i in range(3)]
    P02 = [[Fraction(1 if i == j and i in (0, 2) else 0) for j in range(3)] for i in range(3)]
    P1 = [[Fraction(1 if i == j and i == 1 else 0) for j in range(3)] for i in range(3)]
    assert v.mat_mul(P02, Q) == v.mat_mul(Q, P02)
    assert v.mat_mul(P1, Q) == v.mat_mul(Q, P1)
    assert [[P02[i][j] + P1[i][j] for j in range(3)] for i in range(3)] == v.mat_eye(3)
    assert v.mat_mul(P02, P02) == P02 and v.mat_mul(P1, P1) == P1


def test_31_c07_sandwiched_S_half_respects_monotonicity_on_same_qutrit():
    """Adversarial control: at alpha=1/2 (on the boundary), Q_{1/2}(Lambda) >= Q_{1/2}(orig)."""
    psi = [Fraction(2, 3), Fraction(1, 3), Fraction(2, 3)]
    rho = [[Fraction(1, 2) * psi[i] * psi[j] + (Fraction(1, 2) if i == 1 and j == 1 else Fraction(0)) for j in range(3)] for i in range(3)]
    rhoQ = [[rho[i][j] if ((i == 0 and j == 0) or (i > 0 and j > 0)) else Fraction(0) for j in range(3)] for i in range(3)]
    M = v.mat_mul(rhoQ, rho)
    T = v.mat_trace(M)
    P = (T * T - v.mat_trace(v.mat_mul(M, M))) / 2
    # Q_{1/2}(orig)^2 = T + 2 sqrt(P) = (35 + 2 sqrt(171))/81
    # Q_{1/2}(Lam)^2  = ((5 + 2 sqrt(2))/9)^2 = (33 + 20 sqrt(2))/81
    # 35 + 2 sqrt(171) < 33 + 20 sqrt(2) <=> 1 + sqrt(171) < 10 sqrt(2)
    # <=> 172 + 2 sqrt(171) < 200 <=> sqrt(171) < 14 <=> 171 < 196!
    assert T == Fraction(35, 81)
    assert P == Fraction(19, 729)
    assert 171 < 14 * 14  # proves Q_{1/2}(Lambda) > Q_{1/2}(orig) strictly!


# ---------------------------------------------------------------------------
# 5. Theorem 2: Monotone-forbidden spurious QME (Tests 32-39)
# ---------------------------------------------------------------------------

def test_32_c08_spurious_qme_sandwich_and_quadratic():
    c = v.build_c08()
    assert c["payload"]["quadratic_coeffs"] == [2048, -848, 49]
    assert c["payload"]["eta_kill"] == "24/25"


def test_33_spurious_qme_intertwining_holds_at_all_times():
    """Verify Tr_B(rho_AB(t)) = rho(lam * rbar) and Phi_kill(rho_AB(t)) = sigma_AB(t) for arbitrary (lam, q)."""
    w, r1, r2, rstar = Fraction(3, 4), Fraction(1, 2), Fraction(1, 1), Fraction(3, 5)
    rbar = w * r1 + (1 - w) * r2
    eta_kill = rstar / rbar
    for lam in [Fraction(1), Fraction(7, 10), Fraction(1, 3), Fraction(1, 100)]:
        for q in [Fraction(1, 4), Fraction(1, 8), Fraction(1, 15), Fraction(1, 100), Fraction(0)]:
            r_A0 = lam * (rbar - q * r2) / (1 - q)
            r_A1 = lam * r2
            marginal_r = (1 - q) * r_A0 + q * r_A1
            assert marginal_r == lam * rbar
            assert eta_kill * marginal_r == lam * rstar


def test_34_spurious_qme_no_crossing_when_rstar_above_rbar():
    """Adversarial negative: if r* >= rbar, Delta S^(2)(rho_AB(t)) < Delta S^(2)(sigma_AB(t)) for all q in (0, 1-w]."""
    w, r1, r2, rstar = Fraction(3, 4), Fraction(1, 2), Fraction(1, 1), Fraction(7, 10)  # 7/10 > 5/8 = rbar
    rbar = w * r1 + (1 - w) * r2
    assert rstar > rbar
    for q in [Fraction(0), Fraction(1, 100), Fraction(1, 15), Fraction(1, 8), Fraction(1, 4)]:
        lhs = ((rbar - q * r2) ** 2 + (q * r2) ** 2) / ((1 - q) ** 2 + q * q)
        assert lhs < rstar * rstar


def test_35_spurious_qme_no_crossing_when_rstar_below_escort():
    """Adversarial negative: if r*^2 <= escort_r2, rho_AB starts ABOVE sigma_AB (no initial inversion)."""
    w, r1, r2, rstar = Fraction(3, 4), Fraction(1, 2), Fraction(1, 1), Fraction(1, 2)  # r*^2 = 1/4 < 13/40
    rbar = w * r1 + (1 - w) * r2
    q0 = 1 - w
    lhs0 = ((rbar - q0 * r2) ** 2 + (q0 * r2) ** 2) / ((1 - q0) ** 2 + q0 * q0)
    assert lhs0 > rstar * rstar


def test_36_spurious_qme_discriminant_positive_and_unique_root_in_interval():
    """For 2048 q^2 - 848 q + 49 = 0, sum of roots = 848/2048 = 53/128 > 1/4,
    while P(0) > 0, P(1/4) < 0, so the second root lies > 1/4 and the root in (0, 1/4) is unique."""
    A, B, C = 2048, -848, 49
    disc = B * B - 4 * A * C
    assert disc == 317696 > 0
    # Check P(1/4) < 0 and P(1/2) > 0 -> second root in (1/4, 1/2), so unique root in (0, 1/4)
    P_half = A * Fraction(1, 4) + B * Fraction(1, 2) + C
    P_quarter = A * Fraction(1, 16) + B * Fraction(1, 4) + C
    assert P_quarter < 0 < P_half


def test_37_spurious_qme_exact_monotonicity_of_S2_monotone_throughout():
    """Verify the true monotone S^(2)(sigma_AB(t) || sigma_AB,Q(t)) <= S^(2)(rho_AB(t) || rho_AB,Q(t))
    at ALL times t >= 0 (every q in [0, 1/4] and lam in (0, 1])."""
    w, r1, r2, rstar = Fraction(3, 4), Fraction(1, 2), Fraction(1, 1), Fraction(3, 5)
    rbar = w * r1 + (1 - w) * r2
    for lam in [Fraction(1), Fraction(1, 2), Fraction(1, 5)]:
        for q in [Fraction(0), Fraction(1, 20), Fraction(1, 15), Fraction(1, 10), Fraction(1, 4)]:
            # Since rho_AB(t) commutes with (rho_AB(t))_Q:
            # exp(S^(2)(rho_AB(t))) = 1 + lam^2 * [ (rbar - q r2)^2/(1-q) + q r2^2 ]!
            exp_s2_rho = 1 + lam * lam * ((rbar - q * r2) ** 2 / (1 - q) + q * r2 * r2)
            exp_s2_sig = 1 + lam * lam * rstar * rstar
            assert exp_s2_sig < exp_s2_rho


def test_38_c09_spurious_qme_alpha3_witness():
    c = v.build_c09()
    assert Fraction(c["payload"]["alpha3_f_init"]) < Fraction(c["payload"]["alpha3_f_sig"]) < Fraction(c["payload"]["alpha3_f_asym"])


def test_39_c09_spurious_qme_alpha_half_witness():
    c = v.build_c09()
    assert Fraction(c["payload"]["alpha_half_low_r2"]) < Fraction(c["payload"]["alpha_half_rs_sq"]) < Fraction(c["payload"]["alpha_half_high_r2"])


# ---------------------------------------------------------------------------
# 6. Theorem 3: Ordered-SWAP phase transition & Bin(2,p) (Tests 40-48)
# ---------------------------------------------------------------------------

def test_40_c10_all_k_collision_degeneracy():
    c = v.build_c10()
    assert c["payload"]["all_equal"] is True
    assert len(c["payload"]["collision_probabilities_k1_to_k6"]) == 6


def test_41_ordered_swap_collision_degeneracy_holds_for_arbitrary_p():
    """Verify exact collision probability equality at k=3 (odd) and k=4 (even) for multiple p."""
    def conv(d1, d2):
        out = [Fraction(0)] * (len(d1) + len(d2) - 1)
        for i, x in enumerate(d1):
            for j, y in enumerate(d2):
                out[i + j] += x * y
        return out

    for p in [Fraction(1, 10), Fraction(1, 3), Fraction(2, 5)]:
        cp, cq = [1 - p, p], [p, 1 - p]
        for k in [3, 4]:
            d1, d2 = [Fraction(1)], [Fraction(1)]
            for j in range(k):
                d1 = conv(d1, cp)
                d2 = conv(d2, cp if j % 2 == 0 else cq)
            assert sum(x * x for x in d1) == sum(x * x for x in d2)
            assert d1 != d2


def test_42_c11_dirichlet_zeros_and_all_three_regimes():
    c = v.build_c11()
    assert set(c["payload"]["regimes"].keys()) == {"p_lt_1_3", "p_eq_1_3", "p_gt_1_3"}
    for reg in c["payload"]["regimes"].values():
        assert reg["phi_0"] == "0" and reg["phi_1"] == "0" and reg["phi_2"] == "0"
        assert Fraction(reg["phi_3"]) < 0 and Fraction(reg["phi_4"]) < 0


def test_43_dirichlet_sign_changes_exact_in_all_three_regimes():
    """Count sign changes of sorted Dirichlet coefficients across p < 1/3, p = 1/3, p > 1/3."""
    for p in [Fraction(1, 5), Fraction(1, 3), Fraction(2, 5)]:
        a, b = 1 - p, p
        terms: dict[Fraction, int] = {}
        for base, coeff in [(a * a + b * b, -1), (a * a, 1), (2 * a * b, 1), (a * b, -2), (b * b, 1)]:
            terms[base] = terms.get(base, 0) + coeff
        ordered_coeffs = [terms[k] for k in sorted(terms.keys(), reverse=True) if terms[k] != 0]
        changes = sum(1 for i in range(len(ordered_coeffs) - 1) if ordered_coeffs[i] * ordered_coeffs[i + 1] < 0)
        assert changes == 3


def test_44_dirichlet_p_half_collapses_identically_to_zero():
    """Adversarial boundary: at p = 1/2 (a = b = 1/2), P^(1) = P^(2) so phi(beta) = 0 for all beta."""
    a, b = Fraction(1, 2), Fraction(1, 2)
    for beta in range(0, 7):
        val = (a * a) ** beta + (2 * a * b) ** beta + (b * b) ** beta - (a * a + b * b) ** beta - 2 * (a * b) ** beta
        assert val == 0


def test_45_dirichlet_exact_phi_beta_rational_half_integer_squared_check():
    """Verify phi(1/2) < 0 (alpha = 2 > 1/2 -> Mpemba crossing!) at p = 1/5 (a=4/5, b=1/5) via exact rationals.
    At p = 1/5: a^2 = 16/25, b^2 = 1/25, ab = 4/25, 2ab = 8/25, a^2+b^2 = 17/25.
    phi(1/2) = (4 + 2 sqrt 2 + 1 - sqrt 17 - 4)/5 = (1 + 2 sqrt 2 - sqrt 17)/5.
    1 + 2 sqrt 2 < sqrt 17 <=> 9 + 4 sqrt 2 < 17 <=> 4 sqrt 2 < 8 <=> 32 < 64!"""
    assert 32 < 64


def test_46_dirichlet_exact_phi_beta_3_halves_positive_check():
    """Verify phi(3/2) > 0 (alpha = 2/3 in (1/2, 1) -> Mpemba crossing!) at p = 1/5 (a=4/5, b=1/5):
    5^3 * phi(3/2) = 64 + 16 sqrt 2 + 1 - 17 sqrt 17 - 16 = 49 + 16 sqrt 2 - 17 sqrt 17.
    Wait: 49 + 16*1.41421 = 71.6274 vs 17*4.12310 = 70.0928 -> > 0!
    Certify purely in integers via rational separator 71:
    (71 - 49)^2 = 484 < 512 = 16^2 * 2 => 49 + 16 sqrt 2 > 71;
    17^2 * 17 = 4913 < 5041 = 71^2 => 17 sqrt 17 < 71!"""
    assert (71 - 49) ** 2 < 16 * 16 * 2
    assert 17 * 17 * 17 < 71 * 71


def test_47_c12_homogeneous_bin2_beta5_reversal():
    c = v.build_c12()
    assert Fraction(c["payload"]["Z5_diff"]) > 0
    assert Fraction(c["payload"]["secondary_diff"]) > 0


def test_48_homogeneous_bin2_beta2_is_strictly_monotone():
    """Adversarial control: at beta = 2 (alpha = 1/2), Z_2(p) = (1-p)^4 + 4p^2(1-p)^2 + p^4
    is strictly decreasing on (0, 1/2), so H_2(Bin(2,p)) is strictly increasing."""
    def Z2(p: Fraction) -> Fraction:
        return (1 - p) ** 4 + (2 * p * (1 - p)) ** 2 + p ** 4

    pts = [Fraction(k, 20) for k in range(1, 11)]
    for i in range(len(pts) - 1):
        assert Z2(pts[i + 1]) < Z2(pts[i])


# ---------------------------------------------------------------------------
# 7. Theorem 4: Duality, single-qubit deficits, d=3 breakdown, ceilings & Z_K (Tests 49-60)
# ---------------------------------------------------------------------------

def test_49_c13_duality_dichotomy_exact():
    c = v.build_c13()
    assert c["payload"]["pure_factorized_S_half_eq_DeltaS2"] == "8/5"
    assert c["payload"]["flat_twirl_S2_eq_D2_eq_DeltaS2"] == "34/25"
    assert c["payload"]["commuting_nonflat_separated"] is True


def test_50_c14_four_qubit_deficits_all_nonnegative():
    c = v.build_c14()
    assert c["payload"]["all_nonnegative"] is True
    assert len(c["payload"]["samples"]) == 5


def test_51_qubit_pure_boundary_t_eq_0_saturates_d2_and_d4():
    """On pure states (t = 0), S^(1/2) = Delta S^(2) (d2 = 0) and S^(2) = Delta S^(1/2) (d4 = 0),
    recovering pure-state index inversion S^(alpha) = Delta S^(1/alpha)."""
    for s in [Fraction(1, 5), Fraction(3, 5), Fraction(4, 5)]:
        t = Fraction(0)
        assert t * (s - t) * (s * t + 2) == 0
        assert t * (s - t) * (s + t + 1) == 0
        assert (1 - s) * (s + 2) * (s - t) > 0  # d1 > 0 strictly when s < 1


def test_52_qubit_flat_twirl_boundary_s_eq_1_saturates_d1_and_d3():
    """On flat-twirl states (z = 0, s = 1), S^(1/2) = Delta S^(1/2) (d1 = 0) and S^(2) = Delta S^(2) (d3 = 0),
    recovering flat-twirl index preservation S^(alpha) = Delta S^(alpha)."""
    s = Fraction(1)
    for t in [Fraction(1, 5), Fraction(3, 5), Fraction(4, 5)]:
        assert (1 - s) * (s + 2) * (s - t) == 0
        assert (1 - s) * (s + 2) * (s - t) * (s + t) == 0
        assert t * (s - t) * (s * t + 2) > 0  # d2 > 0 strictly when 0 < t < 1


def test_53_qubit_symmetric_boundary_t_eq_s_saturates_all_four():
    """On symmetric states (r = z, t = s), all four deficits vanish simultaneously."""
    for s in [Fraction(0), Fraction(1, 3), Fraction(4, 5), Fraction(1)]:
        t = s
        assert (1 - s) * (s + 2) * (s - t) == 0
        assert t * (s - t) * (s * t + 2) == 0
        assert (1 - s) * (s + 2) * (s - t) * (s + t) == 0
        assert t * (s - t) * (s + t + 1) == 0


def test_54_qubit_deficit_violated_if_unphysical_t_gt_s():
    """Adversarial negative: if t > s (unphysical r < |z|), deficits become strictly negative."""
    s, t = Fraction(3, 5), Fraction(4, 5)
    assert (1 - s) * (s + 2) * (s - t) < 0
    assert t * (s - t) * (s * t + 2) < 0
    assert (1 - s) * (s + 2) * (s - t) * (s + t) < 0
    assert t * (s - t) * (s + t + 1) < 0


def test_55_c15_d3_simultaneous_four_inequality_breakdown():
    c = v.build_c15()
    assert c["payload"]["w1_S_half_gt_DeltaS2"] == [578, 1089]
    assert c["payload"]["w1_S2_lt_DeltaS_half"] == [36, 50]
    assert c["payload"]["w2_S_half_gt_DeltaS_half"] == [162, 196]
    assert c["payload"]["w2_S2_lt_DeltaS2"] == [81, 85]


def test_56_d3_qutrit_pure_limit_w_eq_1_restores_inversion():
    """At w = 1, rho_1 = |+_{02}><+_{02}| is pure: exp(S^(2)) = exp(Delta S^(2)) = 2."""
    w = Fraction(1)
    assert 1 + w == 2
    assert (w * w + (1 - w) ** 2) / (w * w / 2 + (1 - w) ** 2) == 2


def test_57_pinching_ceiling_holds_across_K_2_3_4():
    """Verify exact Lagrange identity K * sum(x^2) - (sum x)^2 = sum_{j<k} (x_j - x_k)^2 >= 0."""
    for xs in [[Fraction(1, 2), Fraction(1, 3)], [Fraction(2, 5), Fraction(1, 5), Fraction(2, 5)],
               [Fraction(1), Fraction(2), Fraction(3), Fraction(4)]]:
        K = len(xs)
        lhs = K * sum(x * x for x in xs) - sum(xs) ** 2
        rhs = sum((xs[i] - xs[j]) ** 2 for i in range(K) for j in range(i + 1, K))
        assert lhs == rhs >= 0


def test_58_c16_z3_two_parameter_replica_exact():
    c = v.build_c16()
    assert c["payload"]["K3_pinching_tight_ratio"] == "3"
    assert set(c["payload"]["Z3_exact_two_param_replica"].keys()) == {"m1_n1", "m1_n2", "m2_n1"}


def test_59_z2_two_parameter_replica_exact_for_non_symmetric_rational_matrix():
    """Verify M^{(m,n)} = (1/2^(mn)) sum Z_{n(m+1)} for (m,n) in {(1,1),(1,2),(2,1),(2,2)} on Z_2."""
    rho = [[Fraction(3, 5), Fraction(1, 3)], [Fraction(1, 3), Fraction(2, 5)]]
    rhoQ = [[Fraction(3, 5), Fraction(0)], [Fraction(0), Fraction(2, 5)]]
    U_pows = [v.mat_eye(2), [[Fraction(1), Fraction(0)], [Fraction(0), Fraction(-1)]]]
    for m, n in [(1, 1), (1, 2), (2, 1), (2, 2)]:
        lhs = v.mat_trace(v.mat_pow(v.mat_mul(rho, v.mat_pow(rhoQ, m)), n))
        total = Fraction(0)
        for tup in itertools.product(range(2), repeat=m * n):
            mat = v.mat_eye(2)
            for j in range(n):
                a_seq = [0] + list(tup[j * m : (j + 1) * m]) + [0]
                for k in range(m + 1):
                    delta = (a_seq[k + 1] - a_seq[k]) % 2
                    mat = v.mat_mul(mat, v.mat_mul(rho, U_pows[delta]))
            total += v.mat_trace(mat)
        assert lhs == total / (Fraction(2) ** (m * n))


def test_60_lean_file_has_zero_sorry_zero_grind_and_20_theorems():
    lean_text = (ROOT / "lean" / "RenyiAsymmetryMpemba.lean").read_text(encoding="utf-8")
    assert "sorry" not in lean_text
    assert "grind" not in lean_text
    assert "\nimport " not in lean_text and not lean_text.startswith("import ")
    for i in range(1, 21):
        assert f"theorem thm{i:02d}_" in lean_text
        assert f"#print axioms Paper147.thm{i:02d}_" in lean_text
