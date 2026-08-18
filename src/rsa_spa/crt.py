"""CRT decryption (Garner) and blinded variants."""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

from .keys import RSAKey, math_gcd, randbelow
from .leakage import Trace
from .modexp import sam

Modexp = Callable[[int, int, int, Trace | None], int]


def garner(mp: int, mq: int, key: RSAKey) -> int:
    """Recombine residues with Garner's formula."""
    h = (key.q_inv * ((mp - mq) % key.p)) % key.p
    return mq + h * key.q


def crt_decrypt(
    ciphertext: int,
    key: RSAKey,
    *,
    modexp: Modexp = sam,
    trace_p: Trace | None = None,
    trace_q: Trace | None = None,
    d_p: int | None = None,
    d_q: int | None = None,
) -> int:
    """Decrypt with CRT. Default exponents are ``key.d_p`` / ``key.d_q``."""
    dp = key.d_p if d_p is None else d_p
    dq = key.d_q if d_q is None else d_q
    cp = ciphertext % key.p
    cq = ciphertext % key.q
    mp = modexp(cp, dp, key.p, trace_p)
    mq = modexp(cq, dq, key.q, trace_q)
    return garner(mp, mq, key) % key.n


def encrypt(message: int, key: RSAKey) -> int:
    return pow(message, key.e, key.n)


def decrypt_ref(ciphertext: int, key: RSAKey) -> int:
    """Untraced reference: Python ``pow`` with the full private exponent."""
    return pow(ciphertext, key.d, key.n)


def crt_msg_blind(
    ciphertext: int,
    key: RSAKey,
    rng: np.random.Generator,
    *,
    modexp: Modexp = sam,
    trace_p: Trace | None = None,
    trace_q: Trace | None = None,
) -> int:
    """Message blinding: decrypt ``c * r^e``, then multiply by ``r^{-1}``.

    Randomizes the base, not the exponent. Opcode SPA still sees ``d_p``.
    """
    r = 2 + randbelow(rng, key.n - 2)
    while math_gcd(r, key.n) != 1:
        r = 2 + randbelow(rng, key.n - 2)
    blinded = (ciphertext * pow(r, key.e, key.n)) % key.n
    m_blind = crt_decrypt(blinded, key, modexp=modexp, trace_p=trace_p, trace_q=trace_q)
    return (m_blind * pow(r, -1, key.n)) % key.n


def crt_exp_blind(
    ciphertext: int,
    key: RSAKey,
    rng: np.random.Generator,
    *,
    k_bits: int = 32,
    modexp: Modexp = sam,
    trace_p: Trace | None = None,
    trace_q: Trace | None = None,
) -> tuple[int, int, int]:
    """Exponent blinding: ``d_p' = d_p + k_p (p-1)`` (fresh k per call).

    Returns ``(plaintext, d_p_used, d_q_used)``. SPA recovers ``d_p'``, not ``d_p``.
    Fermat still gives ``a^{e d_p'} ≡ a (mod p)``, so the gcd finish can factor.
    """
    kp = 1 + randbelow(rng, (1 << k_bits) - 1)
    kq = 1 + randbelow(rng, (1 << k_bits) - 1)
    dp = key.d_p + kp * (key.p - 1)
    dq = key.d_q + kq * (key.q - 1)
    m = crt_decrypt(
        ciphertext, key, modexp=modexp, trace_p=trace_p, trace_q=trace_q, d_p=dp, d_q=dq
    )
    return m, dp, dq
