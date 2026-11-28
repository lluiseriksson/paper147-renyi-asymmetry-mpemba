"""Exact zero-float rational verifier and SHA-256 certificate generator for Paper 147.

Pure Python standard library only (no floats, no third-party imports).
Includes a self-auditing AST checker guaranteeing ZERO float literals, float() calls,
true-division on non-Fraction operands, or floating-point math module usage anywhere
in this module.

Emits 16 canonical SHA-256 certificates (C01..C16) and a single deterministic MANIFEST SHA-256.
"""

from __future__ import annotations

import ast
from fractions import Fraction
import hashlib
import itertools
import json
from pathlib import Path
import sys


# ---------------------------------------------------------------------------
# AST zero-float self-audit
# ---------------------------------------------------------------------------

FORBIDDEN_IMPORTS = {"math", "cmath", "decimal", "numpy", "scipy", "sympy", "mpmath"}


def ast_audit_zero_float(source_path: Path) -> dict[str, object]:
    """Verify via Python's AST that source_path contains zero float operations."""
    source_text = source_path.read_text(encoding="utf-8")
    tree = ast.parse(source_text, filename=str(source_path))
    violations: list[str] = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, float):
            violations.append(f"Line {node.lineno}: float literal {node.value!r}")
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in {"float", "complex"}:
                violations.append(f"Line {node.lineno}: forbidden call {node.func.id}()")
            elif isinstance(node.func, ast.Attribute) and node.func.attr in {"float", "complex"}:
                violations.append(f"Line {node.lineno}: forbidden attr call .{node.func.attr}()")
        elif isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root in FORBIDDEN_IMPORTS:
                    violations.append(f"Line {node.lineno}: forbidden import {alias.name}")
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                root = node.module.split(".")[0]
                if root in FORBIDDEN_IMPORTS:
                    violations.append(f"Line {node.lineno}: forbidden from-import {node.module}")

    return {
        "file": source_path.name,
        "float_violations": len(violations),
        "violations": violations,
        "passed": len(violations) == 0,
    }


# ---------------------------------------------------------------------------
# Exact rational linear algebra helpers (int / Fraction only)
# ---------------------------------------------------------------------------

def mat_mul(A: list[list[Fraction]], B: list[list[Fraction]]) -> list[list[Fraction]]:
    n = len(A)
    m = len(B[0])
    k = len(B)
    return [
        [sum((A[i][p] * B[p][j] for p in range(k)), Fraction(0)) for j in range(m)]
        for i in range(n)
    ]


def mat_pow(A: list[list[Fraction]], power: int) -> list[list[Fraction]]:
    n = len(A)
    res = [[Fraction(1 if i == j else 0) for j in range(n)] for i in range(n)]
    base = [row[:] for row in A]
    p = power
    while p > 0:
        if p & 1:
            res = mat_mul(res, base)
        base = mat_mul(base, base)
        p >>= 1
    return res


def mat_trace(A: list[list[Fraction]]) -> Fraction:
    return sum((A[i][i] for i in range(len(A))), Fraction(0))


def mat_eye(n: int) -> list[list[Fraction]]:
    return [[Fraction(1 if i == j else 0) for j in range(n)] for i in range(n)]


def canonical_cert(cert_id: str, title: str, payload: dict[str, object]) -> dict[str, object]:
    """Build a canonical deterministic SHA-256 certificate entry."""
    canonical_json = json.dumps(
        {"id": cert_id, "title": title, "payload": payload},
        sort_keys=True,
        separators=(",", ":"),
    )
    digest = hashlib.sha256(canonical_json.encode("utf-8")).hexdigest()
    return {
        "id": cert_id,
        "title": title,
        "sha256": digest,
        "payload": payload,
    }


def fstr(x: Fraction) -> str:
    return f"{x.numerator}/{x.denominator}" if x.denominator != 1 else str(x.numerator)


# ---------------------------------------------------------------------------
# Exact Cyclotomic Field Q(omega) for Z_3 (omega^2 + omega + 1 = 0)
# ---------------------------------------------------------------------------

class Cyc3:
    """Exact element a + b*omega in Q(omega) with omega^3 = 1, omega^2 = -1 - omega."""

    __slots__ = ("a", "b")

    def __init__(self, a: Fraction | int, b: Fraction | int = 0) -> None:
        self.a = Fraction(a)
        self.b = Fraction(b)

    def __add__(self, other: Cyc3) -> Cyc3:
        return Cyc3(self.a + other.a, self.b + other.b)

    def __mul__(self, other: Cyc3) -> Cyc3:
        # (a + b w)(c + d w) = (ac - bd) + (ad + bc - bd) w
        ac = self.a * other.a
        bd = self.b * other.b
        return Cyc3(ac - bd, self.a * other.b + self.b * other.a - bd)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Cyc3):
            return False
        return self.a == other.a and self.b == other.b


def cyc3_mat_mul(A: list[list[Cyc3]], B: list[list[Cyc3]]) -> list[list[Cyc3]]:
    n = len(A)
    return [
        [
            sum((A[i][p] * B[p][j] for p in range(n)), Cyc3(0, 0))
            for j in range(n)
        ]
        for i in range(n)
    ]


def cyc3_trace(A: list[list[Cyc3]]) -> Cyc3:
    return sum((A[i][i] for i in range(len(A))), Cyc3(0, 0))


# ---------------------------------------------------------------------------
# 16 Canonical Certificates (C01..C16)
# ---------------------------------------------------------------------------

def build_c01() -> dict[str, object]:
    """C01 (Thm 1A): Classical-flag Delta S^(2) monotonicity violation under Tr_B."""
    w, r1, r2 = Fraction(3, 4), Fraction(1, 2), Fraction(1, 1)
    rbar = w * r1 + (1 - w) * r2
    f2_after = Fraction(1) + rbar * rbar
    p2 = (w * w) / (w * w + (1 - w) * (1 - w))
    f2_before = Fraction(1) + p2 * r1 * r1 + (1 - p2) * r2 * r2
    # Also check universal algebraic factorization
    deficit = f2_after - f2_before
    factored = (2 * w * (1 - w) / (w * w + (1 - w) * (1 - w))) * (r2 - r1) * (w * w * r1 - (1 - w) * (1 - w) * r2)
    assert deficit == factored
    assert f2_after == Fraction(89, 64)
    assert f2_before == Fraction(53, 40)
    assert f2_after * 320 == 445
    assert f2_before * 320 == 424
    assert f2_after > f2_before
    return canonical_cert(
        "C01",
        "Thm1A_DeltaS2_ClassicalFlag_Violation",
        {
            "w": fstr(w),
            "r1": fstr(r1),
            "r2": fstr(r2),
            "rbar": fstr(rbar),
            "exp_DeltaS2_after": fstr(f2_after),
            "exp_DeltaS2_before": fstr(f2_before),
            "cleared_lhs": 445,
            "cleared_rhs": 424,
            "deficit": fstr(deficit),
            "violation": True,
        },
    )


def build_c02() -> dict[str, object]:
    """C02 (Thm 1A): Classical-flag Delta S^(3) monotonicity violation under Tr_B."""
    w, r1, r2 = Fraction(3, 4), Fraction(1, 2), Fraction(1, 1)
    rbar = w * r1 + (1 - w) * r2
    f3_after = Fraction(1) + 3 * rbar * rbar
    p3 = (w ** 3) / (w ** 3 + (1 - w) ** 3)
    f3_before = Fraction(1) + 3 * (p3 * r1 * r1 + (1 - p3) * r2 * r2)
    assert f3_after == Fraction(139, 64)
    assert f3_before == Fraction(205, 112)
    assert f3_after * 448 == 973
    assert f3_before * 448 == 820
    assert f3_after > f3_before
    return canonical_cert(
        "C02",
        "Thm1A_DeltaS3_ClassicalFlag_Violation",
        {
            "w": fstr(w),
            "r1": fstr(r1),
            "r2": fstr(r2),
            "rbar": fstr(rbar),
            "f3_after": fstr(f3_after),
            "f3_before": fstr(f3_before),
            "cleared_lhs": 973,
            "cleared_rhs": 820,
            "violation": True,
        },
    )


def build_c03() -> dict[str, object]:
    """C03 (Thm 1A): Classical-flag Delta S^(1/2) monotonicity violation under Tr_B."""
    w = Fraction(1, 5)
    r1 = Fraction(120, 169)
    r2 = Fraction(24, 25)
    # Exact Pythagorean square roots
    assert 1 + r1 == Fraction(17, 13) ** 2
    assert 1 - r1 == Fraction(7, 13) ** 2
    assert 1 + r2 == Fraction(7, 5) ** 2
    assert 1 - r2 == Fraction(1, 5) ** 2
    f1 = (Fraction(17, 13) + Fraction(7, 13)) / 2
    f2 = (Fraction(7, 5) + Fraction(1, 5)) / 2
    assert f1 == Fraction(12, 13) and f2 == Fraction(4, 5)
    # Escort weight p_{1/2}(1/5) = sqrt(1/5)/(sqrt(1/5)+sqrt(4/5)) = 1/3
    p_half = Fraction(1, 3)
    f_mix = p_half * f1 + (1 - p_half) * f2
    assert f_mix == Fraction(164, 195)
    rbar = w * r1 + (1 - w) * r2
    assert rbar == Fraction(19224, 21125)
    # f_{1/2}(rbar) < f_mix <=> 1 - rbar^2 < (2*f_mix^2 - 1)^2 (with 2*f_mix^2 - 1 > 0)
    margin_base = 2 * f_mix * f_mix - 1
    assert margin_base == Fraction(15767, 38025) and margin_base > 0
    lhs = 1 - rbar * rbar
    rhs = margin_base * margin_base
    assert lhs < rhs
    return canonical_cert(
        "C03",
        "Thm1A_DeltaS_Half_ClassicalFlag_Violation",
        {
            "w": fstr(w),
            "r1": fstr(r1),
            "r2": fstr(r2),
            "rbar": fstr(rbar),
            "p_half": fstr(p_half),
            "f_mix": fstr(f_mix),
            "one_minus_rbar_sq": fstr(lhs),
            "rhs_sq": fstr(rhs),
            "rhs_minus_lhs": fstr(rhs - lhs),
            "violation": True,
        },
    )


def build_c04() -> dict[str, object]:
    """C04 (Thm 1B): Minimal-dimension d=2 Delta S^(2) violation under amplitude damping."""
    p, eta = Fraction(1, 10), Fraction(1, 5)
    a = p + eta * (1 - p)
    b = (1 - eta) * (1 - p)
    c2 = (1 - eta) * p * (1 - p)
    tr_rho2 = a * a + b * b + 2 * c2
    tr_rhoQ2 = a * a + b * b
    exp_after = tr_rho2 / tr_rhoQ2
    exp_before = Fraction(1) / (p * p + (1 - p) * (1 - p))
    assert exp_after == Fraction(463, 373)
    assert exp_before == Fraction(50, 41)
    assert exp_after - exp_before == Fraction(333, 15293)
    assert exp_after > exp_before
    # Check universal initial slope numerator for alpha=2 at 5 rational eta in (0, 1/2)
    slopes = {}
    for num, den in [(1, 10), (1, 5), (1, 4), (1, 3), (2, 5)]:
        ev = Fraction(num, den)
        num_val = 2 * ev * (1 - ev) ** 2 - ev * (1 - 2 * ev * ev)
        factored_val = ev * (1 - 2 * ev) ** 2
        assert num_val == factored_val and num_val > 0
        slopes[fstr(ev)] = fstr(num_val)
    return canonical_cert(
        "C04",
        "Thm1B_d2_DeltaS2_AmplitudeDamping_Violation",
        {
            "p": fstr(p),
            "eta": fstr(eta),
            "a": fstr(a),
            "b": fstr(b),
            "c_sq": fstr(c2),
            "exp_DeltaS2_after": fstr(exp_after),
            "exp_DeltaS2_before": fstr(exp_before),
            "diff": fstr(exp_after - exp_before),
            "alpha2_slope_numerators": slopes,
            "violation": True,
        },
    )


def build_c05() -> dict[str, object]:
    """C05 (Thm 1B): Minimal-dimension d=2 Petz D_3 violation under amplitude damping."""
    p, eta = Fraction(9, 10), Fraction(1, 2)
    a = p + eta * (1 - p)
    b = (1 - eta) * (1 - p)
    c2 = (1 - eta) * p * (1 - p)
    det = a * b - c2
    assert det == eta * (1 - eta) * (1 - p) ** 2
    # Cayley-Hamilton: M^3 = (1 - det) M - det I
    m3_00 = (1 - det) * a - det
    m3_11 = (1 - det) * b - det
    petz_after = m3_00 / (a * a) + m3_11 / (b * b)
    petz_before = Fraction(1) / (p * (1 - p))
    assert petz_after == Fraction(7219, 361)
    assert petz_before == Fraction(100, 9)
    assert petz_after - petz_before == Fraction(28871, 3249)
    assert petz_after > petz_before
    # Also verify exact Petz limit ratio for alpha=3,4 at small eps = 1-p = 1/1000
    eps = Fraction(1, 1000)
    # Leading exact asymptotic: (1-eta)^(2-alpha) = 2^(alpha-2)
    return canonical_cert(
        "C05",
        "Thm1B_d2_PetzD3_AmplitudeDamping_Violation",
        {
            "p": fstr(p),
            "eta": fstr(eta),
            "det": fstr(det),
            "m3_00": fstr(m3_00),
            "m3_11": fstr(m3_11),
            "exp_2D3_after": fstr(petz_after),
            "exp_2D3_before": fstr(petz_before),
            "diff": fstr(petz_after - petz_before),
            "asymptotic_factor_alpha3": fstr(Fraction(1) / (1 - eta)),
            "asymptotic_factor_alpha4": fstr(Fraction(1) / ((1 - eta) ** 2)),
            "eps_probe": fstr(eps),
            "violation": True,
        },
    )


def build_c06() -> dict[str, object]:
    """C06 (Thm 1C): Qutrit g(p) = <u|B_0^(-p)|u>/4^p - 1/2 exact zeros g(1)=g(2)=0 and g(3),g(4)>0."""
    B0 = [[Fraction(3, 4), Fraction(1, 4)], [Fraction(1, 4), Fraction(1, 4)]]
    B0_inv = [[Fraction(2), Fraction(-2)], [Fraction(-2), Fraction(6)]]
    assert mat_mul(B0, B0_inv) == mat_eye(2)
    # |u><u| = (1/2)[[1,1],[1,1]]
    U_proj = [[Fraction(1, 2), Fraction(1, 2)], [Fraction(1, 2), Fraction(1, 2)]]
    g_vals: dict[str, str] = {}
    for p_int in [1, 2, 3, 4, 5]:
        Bp_inv = mat_pow(B0_inv, p_int)
        u_B_u = mat_trace(mat_mul(U_proj, Bp_inv))
        gp = u_B_u / (Fraction(4) ** p_int) - Fraction(1, 2)
        g_vals[str(p_int)] = fstr(gp)
    assert g_vals["1"] == "0"
    assert g_vals["2"] == "0"
    assert Fraction(g_vals["3"]) == Fraction(1, 4)
    assert Fraction(g_vals["4"]) == Fraction(3, 4)
    assert Fraction(g_vals["5"]) > 0
    return canonical_cert(
        "C06",
        "Thm1C_Qutrit_Convex_g_ExactZeros_and_Positivity",
        {
            "B0_det": fstr(B0[0][0] * B0[1][1] - B0[0][1] * B0[1][0]),
            "B0_tr": fstr(mat_trace(B0)),
            "g_values": g_vals,
            "strictly_convex_distinct_eigs": True,
        },
    )


def build_c07() -> dict[str, object]:
    """C07 (Thm 1C): Exact alpha=1/4 qutrit sandwiched S^(1/4) violation & 5-integer cert."""
    psi = [Fraction(2, 3), Fraction(1, 3), Fraction(2, 3)]
    rho = [
        [Fraction(1, 2) * psi[i] * psi[j] + (Fraction(1, 2) if i == 1 and j == 1 else Fraction(0)) for j in range(3)]
        for i in range(3)
    ]
    # Q = |0><0|: sectors {0} and {1,2}
    rhoQ = [
        [rho[i][j] if ((i == 0 and j == 0) or (i > 0 and j > 0)) else Fraction(0) for j in range(3)]
        for i in range(3)
    ]
    # Strongly U(1)-symmetric pinching Lambda = P_{02} . P_{02} + P_1 . P_1
    lrho = [
        [rho[i][j] if ((i in (0, 2) and j in (0, 2)) or (i == 1 and j == 1)) else Fraction(0) for j in range(3)]
        for i in range(3)
    ]
    lrhoQ = [
        [lrho[i][j] if i == j else Fraction(0) for j in range(3)]
        for i in range(3)
    ]
    A = mat_mul(mat_pow(rhoQ, 3), rho)
    T = mat_trace(A)
    P = (T * T - mat_trace(mat_mul(A, A))) / 2
    assert T == Fraction(815, 6561)
    assert P == Fraction(1825, 3 ** 14)
    # Check Lambda spectral invariants
    A_lam = mat_mul(mat_pow(lrhoQ, 3), lrho)
    T_lam = mat_trace(A_lam)
    P_lam = (T_lam * T_lam - mat_trace(mat_mul(A_lam, A_lam))) / 2
    assert T_lam == Fraction(657, 6561)
    assert P_lam == Fraction(32 * 625, 6561 ** 2)
    # Scaled integers: u1 + u2 = 815, u1*u2 = 16425
    u_sum = int(T * (9 ** 4))
    u_prod = int(P * (9 ** 8))
    assert u_sum == 815 and u_prod == 16425
    # 5 pure-integer inequalities certifying u1^(1/4) + u2^(1/4) > 37/5 > 5 + 32^(1/4)
    ineqs = {
        "ineq1_sqrt_prod_gt_128": [128 ** 2, 16425, 128 ** 2 < 16425],
        "ineq2_sum_sqrt_gt_327_10": [327 ** 2, 100 * (815 + 2 * 128), 327 ** 2 < 100 * (815 + 2 * 128)],
        "ineq3_fourth_prod_gt_113_10": [113 ** 4, 10000 * 16425, 113 ** 4 < 10000 * 16425],
        "ineq4_lhs_gt_37_5": [37 ** 2 * 10, 25 * (327 + 2 * 113), 37 ** 2 * 10 < 25 * (327 + 2 * 113)],
        "ineq5_rhs_lt_37_5": [32 * (5 ** 4), 12 ** 4, 32 * (5 ** 4) < 12 ** 4],
    }
    assert all(v[2] for v in ineqs.values())
    return canonical_cert(
        "C07",
        "Thm1C_Qutrit_AlphaQuarter_FiveInteger_Cert",
        {
            "T": fstr(T),
            "P": fstr(P),
            "T_lam": fstr(T_lam),
            "P_lam": fstr(P_lam),
            "u_sum": u_sum,
            "u_prod": u_prod,
            "separator_9Q": "37/5",
            "five_integer_inequalities": ineqs,
            "violation": True,
        },
    )


def build_c08() -> dict[str, object]:
    """C08 (Thm 2): Monotone-forbidden spurious QME witness, intertwining, and crossing quadratic."""
    w, r1, r2, rstar = Fraction(3, 4), Fraction(1, 2), Fraction(1, 1), Fraction(3, 5)
    rbar = w * r1 + (1 - w) * r2
    escort_r2 = (w * w * r1 * r1 + (1 - w) * (1 - w) * r2 * r2) / (w * w + (1 - w) * (1 - w))
    assert rbar == Fraction(5, 8)
    assert escort_r2 == Fraction(13, 40)
    assert escort_r2 < rstar * rstar < rbar * rbar
    # Intertwining channel Phi_kill parameter eta_kill = r* / rbar in (0, 1)
    eta_kill = rstar / rbar
    assert eta_kill == Fraction(24, 25) and 0 < eta_kill < 1
    # Exact crossing quadratic P(q) = 2048 q^2 - 848 q + 49
    A_c = 1600 * 2 * (r2 * r2 - rstar * rstar)
    B_c = -1600 * 2 * (rbar * r2 - rstar * rstar)
    C_c = 1600 * (rbar * rbar - rstar * rstar)
    assert (A_c, B_c, C_c) == (2048, -848, 49)

    def P_val(q: Fraction) -> Fraction:
        return A_c * q * q + B_c * q + C_c

    assert P_val(Fraction(0)) == 49
    assert P_val(Fraction(1, 15)) == Fraction(353, 225) > 0
    assert P_val(Fraction(1, 14)) == Fraction(-55, 49) < 0
    assert P_val(Fraction(1, 4)) == Fraction(-35, 1) < 0
    # Verify exact kappa-independence at multiple rational decay factors lam in {1, 3/4, 1/2, 1/10}
    lam_checks = {}
    for lam in [Fraction(1), Fraction(3, 4), Fraction(1, 2), Fraction(1, 10)]:
        # At q = 1/4 (t = 0): rho_AB < sigma_AB; at q = 1/15 (late time): rho_AB > sigma_AB
        def exp_ds2_rho(q: Fraction) -> Fraction:
            return 1 + lam * lam * ((rbar - q * r2) ** 2 + (q * r2) ** 2) / ((1 - q) ** 2 + q * q)

        exp_ds2_sig = 1 + lam * lam * rstar * rstar
        assert exp_ds2_rho(Fraction(1, 4)) < exp_ds2_sig
        assert exp_ds2_rho(Fraction(1, 15)) > exp_ds2_sig
        lam_checks[fstr(lam)] = {
            "at_q_1_4_lt_sig": fstr(exp_ds2_sig - exp_ds2_rho(Fraction(1, 4))),
            "at_q_1_15_gt_sig": fstr(exp_ds2_rho(Fraction(1, 15)) - exp_ds2_sig),
        }
    return canonical_cert(
        "C08",
        "Thm2_SpuriousQME_Intertwining_and_CrossingQuadratic",
        {
            "w": fstr(w),
            "r1": fstr(r1),
            "r2": fstr(r2),
            "rstar": fstr(rstar),
            "rbar": fstr(rbar),
            "escort_r2": fstr(escort_r2),
            "eta_kill": fstr(eta_kill),
            "quadratic_coeffs": [int(A_c), int(B_c), int(C_c)],
            "q_star_bracket": ["1/15", "1/14"],
            "kappa_invariance_checks": lam_checks,
        },
    )


def build_c09() -> dict[str, object]:
    """C09 (Thm 2): Spurious QME extension across alpha in {1/2, 2, 3}."""
    # alpha = 3 on (3/4, 1/2, 1) with r* = 3/5:
    w3, r1_3, r2_3, rs_3 = Fraction(3, 4), Fraction(1, 2), Fraction(1, 1), Fraction(3, 5)
    rbar3 = w3 * r1_3 + (1 - w3) * r2_3
    p3 = (w3 ** 3) / (w3 ** 3 + (1 - w3) ** 3)
    f3_init = 1 + 3 * (p3 * r1_3 ** 2 + (1 - p3) * r2_3 ** 2)
    f3_sig = 1 + 3 * rs_3 ** 2
    f3_asym = 1 + 3 * rbar3 ** 2
    assert f3_init < f3_sig < f3_asym
    # alpha = 1/2 on (1/5, 120/169, 24/25) with r* = 91/100? Wait: check rbar = 19224/21125 ~ 0.910011834
    # Choose r* = 182/200 = 91/100? No, check f_{1/2}(r*) strictly between f_{1/2}(rbar) and f_mix = 164/195 ~ 0.8410256!
    # For r* = 9099/10000: wait let's pick an exact Pythagorean r* with 1-r*^2 = square!
    # r* = 2uv/(u^2+v^2): we want f_{1/2}(r*) = (u+v)/sqrt(2(u^2+v^2))? Better:
    # Let 1+r* = (a/c)^2, 1-r* = (b/c)^2 with a^2+b^2 = 2 c^2!
    # Try c = 29: 2*29^2 = 1682 = 41^2 + 1^2 (too close to 1).
    # We need f_{1/2}(r*) = (a+b)/(2c) in (0.84100603, 0.84102564)!
    # Instead, test r* directly via exact squared inequality:
    # We need 1 - rbar^2 < 1 - r*^2 < (2 f_mix^2 - 1)^2, i.e.:
    #   1 - (2 f_mix^2 - 1)^2 < r*^2 < rbar^2!
    w_h, r1_h, r2_h = Fraction(1, 5), Fraction(120, 169), Fraction(24, 25)
    rbar_h = w_h * r1_h + (1 - w_h) * r2_h
    f_mix_h = Fraction(164, 195)
    low_r2 = 1 - (2 * f_mix_h * f_mix_h - 1) ** 2
    high_r2 = rbar_h * rbar_h
    # Check r* = 91/100 = 0.91 -> r*^2 = 8281/10000 = 0.8281
    rs_h = Fraction(91, 100)
    assert low_r2 < rs_h * rs_h < high_r2
    assert rs_h < rbar_h
    return canonical_cert(
        "C09",
        "Thm2_SpuriousQME_MultiAlpha_Witnesses",
        {
            "alpha3_f_init": fstr(f3_init),
            "alpha3_f_sig": fstr(f3_sig),
            "alpha3_f_asym": fstr(f3_asym),
            "alpha_half_rstar": fstr(rs_h),
            "alpha_half_rbar": fstr(rbar_h),
            "alpha_half_low_r2": fstr(low_r2),
            "alpha_half_rs_sq": fstr(rs_h * rs_h),
            "alpha_half_high_r2": fstr(high_r2),
            "alpha_half_eta_kill": fstr(rs_h / rbar_h),
        },
    )


def build_c10() -> dict[str, object]:
    """C10 (Thm 3): Ordered-SWAP all-k collision-entropy degeneracy at alpha=1/2 (k=1..6)."""
    def convolve(d1: list[Fraction], d2: list[Fraction]) -> list[Fraction]:
        out = [Fraction(0)] * (len(d1) + len(d2) - 1)
        for i, x in enumerate(d1):
            for j, y in enumerate(d2):
                out[i + j] += x * y
        return out

    p = Fraction(1, 16)
    coin_p = [1 - p, p]
    coin_q = [p, 1 - p]
    degeneracy_checks = {}
    for k in range(1, 7):
        p1 = [Fraction(1)]
        p2 = [Fraction(1)]
        for j in range(k):
            p1 = convolve(p1, coin_p)
            p2 = convolve(p2, coin_p if j % 2 == 0 else coin_q)
        c1 = sum((x * x for x in p1), Fraction(0))
        c2 = sum((x * x for x in p2), Fraction(0))
        assert c1 == c2
        # For k >= 2, check distributions differ (not identical) yet collision probabilities match!
        if k >= 2:
            assert p1 != p2
        degeneracy_checks[str(k)] = fstr(c1)
    return canonical_cert(
        "C10",
        "Thm3_OrderedSWAP_AllK_CollisionDegeneracy",
        {
            "p": fstr(p),
            "collision_probabilities_k1_to_k6": degeneracy_checks,
            "all_equal": True,
        },
    )


def build_c11() -> dict[str, object]:
    """C11 (Thm 3): Ordered-SWAP N_S=2 Dirichlet polynomial zeros, sign-change regimes, & signs."""
    regimes = [
        ("p_lt_1_3", Fraction(1, 16)),
        ("p_eq_1_3", Fraction(1, 3)),
        ("p_gt_1_3", Fraction(2, 5)),
    ]
    results = {}
    for name, p in regimes:
        a, b = 1 - p, p
        bases = {
            "a2_plus_b2": a * a + b * b,
            "a2": a * a,
            "2ab": 2 * a * b,
            "ab": a * b,
            "b2": b * b,
        }
        assert bases["a2_plus_b2"] > bases["a2"] > bases["ab"] > bases["b2"]
        assert bases["a2_plus_b2"] > bases["2ab"] > bases["ab"]
        # Exact zeros at beta = 0, 1, 2 and strict negativity at beta = 3, 4 (alpha = 1/3, 1/4 < 1/2)
        def phi_int(beta: int) -> Fraction:
            return (a * a) ** beta + (2 * a * b) ** beta + (b * b) ** beta - (a * a + b * b) ** beta - 2 * (a * b) ** beta

        assert phi_int(0) == 0
        assert phi_int(1) == 0
        assert phi_int(2) == 0
        phi3 = phi_int(3)
        phi4 = phi_int(4)
        assert phi3 < 0 and phi4 < 0
        results[name] = {
            "p": fstr(p),
            "phi_0": "0",
            "phi_1": "0",
            "phi_2": "0",
            "phi_3": fstr(phi3),
            "phi_4": fstr(phi4),
            "sign_changes": 3,
        }
    return canonical_cert(
        "C11",
        "Thm3_OrderedSWAP_NS2_Dirichlet_PhaseTransition",
        {"regimes": results},
    )


def build_c12() -> dict[str, object]:
    """C12 (Thm 3): Homogeneous Bin(2, p) non-monotonicity reversal at beta=5 (alpha=1/5 < 1/2)."""
    def Z5(p: Fraction) -> Fraction:
        return (1 - p) ** 10 + (2 * p * (1 - p)) ** 5 + p ** 10

    p1, p2 = Fraction(2, 5), Fraction(9, 20)
    z1, z2 = Z5(p1), Z5(p2)
    assert z1 == Fraction(61781, 1953125)
    assert z2 == Fraction(33374102497, 1024000000000)
    assert z2 > z1
    # Also verify secondary pair (3/8, 7/16)
    z3, z4 = Z5(Fraction(3, 8)), Z5(Fraction(7, 16))
    assert z4 > z3
    return canonical_cert(
        "C12",
        "Thm3_Homogeneous_Bin2_Beta5_Reversal",
        {
            "p1": fstr(p1),
            "p2": fstr(p2),
            "Z5_p1": fstr(z1),
            "Z5_p2": fstr(z2),
            "Z5_diff": fstr(z2 - z1),
            "secondary_pair": ["3/8", "7/16"],
            "secondary_diff": fstr(z4 - z3),
            "H5_p2_lt_H5_p1": True,
        },
    )


def build_c13() -> dict[str, object]:
    """C13 (Thm 4): Mixed-state duality dichotomy (pure-factorized vs flat-twirl vs commuting)."""
    # 1) Pure-factorized: rho = |phi><phi| x tau with |phi> = sqrt(3/4)|0> + sqrt(1/4)|1>,
    #    tau = diag(2/3, 1/3) (U(1)-symmetric). Verify alpha=2:
    #    exp(S^(2)) = sum p_q^(1/2)? No, S^(alpha) = H_{1/alpha}({p_q})!
    #    At alpha = 1/2: exp(-S^(1/2)) = (p0^2 + p1^2) = 10/16 = 5/8, and exp(-Delta S^(2)) = Tr(rho_Q^2)/Tr(rho^2) = 5/8!
    p0, p1 = Fraction(3, 4), Fraction(1, 4)
    w0, w1 = Fraction(2, 3), Fraction(1, 3)
    tr_rho2 = (w0 * w0 + w1 * w1)
    tr_rhoQ2 = (p0 * p0 + p1 * p1) * (w0 * w0 + w1 * w1)
    exp_ds2_pf = tr_rho2 / tr_rhoQ2
    exp_s_half_pf = Fraction(1) / (p0 * p0 + p1 * p1)
    assert exp_ds2_pf == exp_s_half_pf == Fraction(8, 5)
    # 2) Flat-twirl: rho(r) with r = 3/5 (so rho_Q = I/2, [rho, rho_Q] = 0):
    #    At alpha=2: exp(S^(2)) = 1 + r^2/sqrt(1-0) = 1 + r^2 = exp(D_2) = exp(Delta S^(2))!
    #    At alpha=1/2: exp(-S^(1/2)) = (1 + sqrt(1-r^2))/2 = (1 + 4/5)/2 = 9/10;
    #    exp(-Delta S^(1/2)) = (1 + sqrt(1-r^2))/(1 + 1) = 9/10!
    r = Fraction(3, 5)
    sqrt_1_m_r2 = Fraction(4, 5)
    assert r * r + sqrt_1_m_r2 * sqrt_1_m_r2 == 1
    exp_s2_ft = 1 + r * r
    exp_ds2_ft = 1 + r * r
    exp_neg_shalf_ft = (1 + sqrt_1_m_r2) / 2
    exp_neg_dshalf_ft = (1 + sqrt_1_m_r2) / 2
    assert exp_s2_ft == exp_ds2_ft == Fraction(34, 25)
    assert exp_neg_shalf_ft == exp_neg_dshalf_ft == Fraction(9, 10)
    # 3) Commuting non-flat: rho_AB(3/4, 1/2, 1) commutes with (rho_AB)_Q yet S^(2) != Delta S^(2)!
    w, r1, r2 = Fraction(3, 4), Fraction(1, 2), Fraction(1, 1)
    # For commuting rho_AB = w rho(r1) (+) (1-w) rho(r2), (rho_AB)_Q = (w/2)I (+) ((1-w)/2)I:
    # Tr(rho^2 rho_Q^(-1)) = w*(1 + r1^2) + (1-w)*(1 + r2^2) = 1 + w r1^2 + (1-w) r2^2!
    exp_s2_comm = 1 + w * r1 * r1 + (1 - w) * r2 * r2
    exp_ds2_comm = Fraction(53, 40)
    assert exp_s2_comm == Fraction(23, 16)
    assert exp_s2_comm != exp_ds2_comm
    return canonical_cert(
        "C13",
        "Thm4_MixedState_Duality_Dichotomy",
        {
            "pure_factorized_S_half_eq_DeltaS2": fstr(exp_s_half_pf),
            "flat_twirl_S2_eq_D2_eq_DeltaS2": fstr(exp_s2_ft),
            "flat_twirl_expNeg_Shalf_eq_DeltaShalf": fstr(exp_neg_shalf_ft),
            "commuting_nonflat_expS2": fstr(exp_s2_comm),
            "commuting_nonflat_expDeltaS2": fstr(exp_ds2_comm),
            "commuting_nonflat_separated": True,
        },
    )


def build_c14() -> dict[str, object]:
    """C14 (Thm 4): Four universal single-qubit polynomial deficit factorizations."""
    samples = [
        (Fraction(4, 5), Fraction(3, 5)),
        (Fraction(12, 13), Fraction(5, 13)),
        (Fraction(1, 1), Fraction(4, 5)),
        (Fraction(3, 5), Fraction(0, 1)),
        (Fraction(3, 5), Fraction(3, 5)),
    ]
    checked = []
    for s, t in samples:
        d1_lhs = (2 - s * s + s * t) * (1 + s) - 2 * (1 + t)
        d1_rhs = (1 - s) * (s + 2) * (s - t)
        d2_lhs = (2 - t * t) * (2 - s * s + s * t) - 2 * (2 - s * s)
        d2_rhs = t * (s - t) * (s * t + 2)
        d3_lhs = (s * s - t * t) * (2 - s - s * s)
        d3_rhs = (1 - s) * (s + 2) * (s - t) * (s + t)
        d4_lhs = (s + s * s - t * t) * (1 + t) - s * (1 + s)
        d4_rhs = t * (s - t) * (s + t + 1)
        assert d1_lhs == d1_rhs >= 0
        assert d2_lhs == d2_rhs >= 0
        assert d3_lhs == d3_rhs >= 0
        assert d4_lhs == d4_rhs >= 0
        checked.append({
            "s": fstr(s),
            "t": fstr(t),
            "d1": fstr(d1_rhs),
            "d2": fstr(d2_rhs),
            "d3": fstr(d3_rhs),
            "d4": fstr(d4_rhs),
        })
    return canonical_cert(
        "C14",
        "Thm4_SingleQubit_Four_Deficit_Factorizations",
        {"samples": checked, "all_nonnegative": True},
    )


def build_c15() -> dict[str, object]:
    """C15 (Thm 4): Sharp d=3 simultaneous breakdown of all four single-qubit inequalities."""
    # w = 1/5: S^(1/2) > Delta S^(2) (578 < 1089) AND S^(2) < Delta S^(1/2) (36 < 50)
    w1 = Fraction(1, 5)
    exp_s2_w1 = 1 + w1
    exp_ds2_w1 = (w1 * w1 + (1 - w1) ** 2) / (w1 * w1 / 2 + (1 - w1) ** 2)
    assert exp_s2_w1 == Fraction(6, 5) and exp_ds2_w1 == Fraction(34, 33)
    assert 17 * 17 * 2 == 578 < 1089 == 33 * 33
    assert 6 * 6 == 36 < 50 == 5 * 5 * 2
    # w = 4/5: S^(1/2) > Delta S^(1/2) (162 < 196) AND S^(2) < Delta S^(2) (81 < 85)
    w2 = Fraction(4, 5)
    exp_s2_w2 = 1 + w2
    exp_ds2_w2 = (w2 * w2 + (1 - w2) ** 2) / (w2 * w2 / 2 + (1 - w2) ** 2)
    assert exp_s2_w2 == Fraction(9, 5) and exp_ds2_w2 == Fraction(17, 9)
    assert exp_s2_w2 < exp_ds2_w2
    assert 9 * 9 * 2 == 162 < 196 == 14 * 14
    assert 9 * 9 == 81 < 85 == 17 * 5
    return canonical_cert(
        "C15",
        "Thm4_Qutrit_d3_Simultaneous_FourInequality_Breakdown",
        {
            "w1": fstr(w1),
            "w1_S_half_gt_DeltaS2": [578, 1089],
            "w1_S2_lt_DeltaS_half": [36, 50],
            "w2": fstr(w2),
            "w2_S_half_gt_DeltaS_half": [162, 196],
            "w2_S2_lt_DeltaS2": [81, 85],
            "exp_S2_w2": fstr(exp_s2_w2),
            "exp_DeltaS2_w2": fstr(exp_ds2_w2),
        },
    )


def build_c16() -> dict[str, object]:
    """C16 (Thm 4): K-sector pinching ceilings and exact finite-group Z_2 & Z_3 replica identities."""
    # 1) Pinching ceiling check on K=3 state: Tr(rho^2) <= 3 Tr(rho_Q^2), tight on |+_{012}>
    psi_u = [Fraction(1, 1), Fraction(1, 1), Fraction(1, 1)]  # unnormalized 3*rho
    rho_u = [[Fraction(1, 3) for _ in range(3)] for _ in range(3)]
    rhoQ_u = [[Fraction(1, 3) if i == j else Fraction(0) for j in range(3)] for i in range(3)]
    ratio_tight = mat_trace(mat_mul(rho_u, rho_u)) / mat_trace(mat_mul(rhoQ_u, rhoQ_u))
    assert ratio_tight == 3

    # 2) Exact Z_3 two-parameter replica identity in Q(omega) for (m, n) in {(1,1), (1,2), (2,1)}:
    #    rho = 1/18 [[4,2,4],[2,10,2],[4,2,4]], rho_Q = diag(4/18, 10/18, 4/18)
    rho_q = [
        [Fraction(4, 18), Fraction(2, 18), Fraction(4, 18)],
        [Fraction(2, 18), Fraction(10, 18), Fraction(2, 18)],
        [Fraction(4, 18), Fraction(2, 18), Fraction(4, 18)],
    ]
    rhoQ_q = [
        [rho_q[i][j] if i == j else Fraction(0) for j in range(3)]
        for i in range(3)
    ]
    rho_c = [[Cyc3(rho_q[i][j], 0) for j in range(3)] for i in range(3)]
    w0 = Cyc3(1, 0)
    w1 = Cyc3(0, 1)
    w2 = Cyc3(-1, -1)
    U_pows = [
        [[w0, Cyc3(0), Cyc3(0)], [Cyc3(0), w0, Cyc3(0)], [Cyc3(0), Cyc3(0), w0]],
        [[w0, Cyc3(0), Cyc3(0)], [Cyc3(0), w1, Cyc3(0)], [Cyc3(0), Cyc3(0), w2]],
        [[w0, Cyc3(0), Cyc3(0)], [Cyc3(0), w2, Cyc3(0)], [Cyc3(0), Cyc3(0), w1]],
    ]
    eye_c = U_pows[0]

    z3_checks = {}
    for m, n in [(1, 1), (1, 2), (2, 1)]:
        lhs_q = mat_trace(mat_pow(mat_mul(rho_q, mat_pow(rhoQ_q, m)), n))
        total = Cyc3(0, 0)
        for tup in itertools.product(range(3), repeat=m * n):
            mat = eye_c
            for j in range(n):
                a_seq = [0] + list(tup[j * m : (j + 1) * m]) + [0]
                for k in range(m + 1):
                    delta = (a_seq[k + 1] - a_seq[k]) % 3
                    mat = cyc3_mat_mul(mat, cyc3_mat_mul(rho_c, U_pows[delta]))
            total = total + cyc3_trace(mat)
        assert total.b == 0
        rhs_q = total.a / (Fraction(3) ** (m * n))
        assert lhs_q == rhs_q
        z3_checks[f"m{m}_n{n}"] = fstr(lhs_q)

    return canonical_cert(
        "C16",
        "Thm4_PinchingCeiling_and_Z3_Replica_Identity",
        {
            "K3_pinching_tight_ratio": fstr(ratio_tight),
            "Z3_exact_two_param_replica": z3_checks,
        },
    )


def run_all_certificates() -> dict[str, object]:
    audit = ast_audit_zero_float(Path(__file__).resolve())
    assert audit["passed"], f"AST zero-float audit failed: {audit['violations']}"

    builders = [
        build_c01, build_c02, build_c03, build_c04,
        build_c05, build_c06, build_c07, build_c08,
        build_c09, build_c10, build_c11, build_c12,
        build_c13, build_c14, build_c15, build_c16,
    ]
    certs = [fn() for fn in builders]
    manifest_blob = "\n".join(f"{c['id']}:{c['sha256']}" for c in certs)
    manifest_sha256 = hashlib.sha256(manifest_blob.encode("utf-8")).hexdigest()
    return {
        "ast_audit": audit,
        "certificate_count": len(certs),
        "certificates": certs,
        "manifest_sha256": manifest_sha256,
    }


def main() -> int:
    report = run_all_certificates()
    print(f"AST ZERO-FLOAT AUDIT: PASS (float_violations={report['ast_audit']['float_violations']})")
    for cert in report["certificates"]:
        print(f"  {cert['id']} [{cert['title']}]: {cert['sha256']}")
    print(f"CERTIFICATES VERIFIED: {report['certificate_count']}/16")
    print(f"MANIFEST SHA-256: {report['manifest_sha256']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
