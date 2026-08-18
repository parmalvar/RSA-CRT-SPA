"""SPA parser (SAM pattern) and gcd factoring finish from recovered ``d_p``."""

from __future__ import annotations

from math import gcd

import numpy as np

from .keys import RSAKey, randbelow
from .leakage import MULT_OFFSET, Trace


def parse_sam(opcodes: list[str]) -> int:
    """Recover a left-to-right SAM exponent (implicit leading 1).

    Walk S then optional M. A trailing pattern of SM-for-every-bit (dummy
    multiply or a ladder parsed as SAM) yields an all-1s integer, not ``d_p``.
    """
    if not opcodes:
        return 1
    bits = ["1"]
    i = 0
    n = len(opcodes)
    while i < n:
        op = opcodes[i]
        if op == "S":
            if i + 1 < n and opcodes[i + 1] == "M":
                bits.append("1")
                i += 2
            else:
                bits.append("0")
                i += 1
        elif op == "M":
            # Ladder emits M then S; treat as opaque constant-time pattern.
            bits.append("1")
            i += 1
        else:
            raise ValueError(f"unknown opcode {op!r}")
    return int("".join(bits), 2)


def classify_opcodes(amplitudes: np.ndarray, mu_s: float, mu_m: float) -> list[str]:
    """Nearest-mean classification of each aligned sample as S vs M."""
    out: list[str] = []
    for a in amplitudes:
        out.append("S" if abs(float(a) - mu_s) <= abs(float(a) - mu_m) else "M")
    return out


def profile_means(traces: list[Trace]) -> tuple[float, float]:
    """Profiling device: mean amplitude of true S vs true M samples."""
    s_vals: list[float] = []
    m_vals: list[float] = []
    for tr in traces:
        for sample in tr.samples:
            if sample.opcode == "S":
                s_vals.append(sample.amplitude)
            else:
                m_vals.append(sample.amplitude)
    if not s_vals or not m_vals:
        # Fall back to the known offsets if a toy exponent has no 0-bits.
        return 0.0, MULT_OFFSET
    return float(np.mean(s_vals)), float(np.mean(m_vals))


def parse_sam_noisy(trace: Trace, mu_s: float, mu_m: float) -> int:
    return parse_sam(classify_opcodes(trace.amplitudes, mu_s, mu_m))


def factor_from_dp(
    n: int,
    e: int,
    d_p: int,
    rng: np.random.Generator,
    attempts: int = 16,
) -> int | None:
    """Given ``d_p = d mod (p-1)``, return a non-trivial factor of ``n`` or None.

    For random ``a``, ``gcd(a^{e d_p} - a mod n, n)`` is ``p`` or ``q`` with
    overwhelming probability: ``a^{e d_p} ≡ a (mod p)`` but not (mod q).
    """
    if d_p <= 0 or n < 4:
        return None
    for _ in range(attempts):
        a = 2 + randbelow(rng, n - 3)
        if gcd(a, n) != 1:
            g = gcd(a, n)
            if 1 < g < n:
                return g
            continue
        x = pow(a, e * d_p, n)
        g = gcd((x - a) % n, n)
        if 1 < g < n:
            return g
    return None


def bit_agreement(true_exp: int, recovered: int) -> tuple[int, int, float]:
    """Compare MSB-aligned bit strings (pad the shorter with zeros on the left)."""
    tb, rb = bin(true_exp)[2:], bin(recovered)[2:]
    width = max(len(tb), len(rb))
    tb, rb = tb.zfill(width), rb.zfill(width)
    match = sum(x == y for x, y in zip(tb, rb))
    return match, width, match / width if width else 1.0


def spa_success(key: RSAKey, recovered: int) -> bool:
    return recovered == key.d_p


def gcd_success(key: RSAKey, recovered: int, rng: np.random.Generator) -> bool:
    fac = factor_from_dp(key.n, key.e, recovered, rng)
    return fac in (key.p, key.q)
