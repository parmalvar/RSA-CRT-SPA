"""RSA key generation and CRT parameters."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class RSAKey:
    """RSA key with CRT extras. Private fields stay in-process; never written to disk in experiments."""

    n: int
    e: int
    d: int
    p: int
    q: int
    d_p: int
    d_q: int
    q_inv: int
    n_bits: int

    @property
    def phi(self) -> int:
        return (self.p - 1) * (self.q - 1)


def randbelow(rng: np.random.Generator, n: int) -> int:
    """Uniform integer in ``[0, n)`` for arbitrarily large ``n``."""
    if n <= 0:
        raise ValueError("n must be positive")
    if n <= 2**62:
        return int(rng.integers(0, n))
    nbytes = (n.bit_length() + 7) // 8
    while True:
        x = int.from_bytes(rng.bytes(nbytes), "big")
        if x < n:
            return x


def _rng_int(rng: np.random.Generator, bits: int) -> int:
    if bits <= 0:
        raise ValueError("bits must be positive")
    n = randbelow(rng, 1 << bits)
    n |= 1 << (bits - 1)
    n |= 1
    return n


def _is_probable_prime(n: int, rng: np.random.Generator, rounds: int = 16) -> bool:
    if n < 2:
        return False
    small = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31)
    for p in small:
        if n == p:
            return True
        if n % p == 0:
            return False
    # n-1 = 2^s * d
    d = n - 1
    s = 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for _ in range(rounds):
        a = 2 + randbelow(rng, n - 3)
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        skip = False
        for _r in range(s - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                skip = True
                break
        if skip:
            continue
        return False
    return True


def _next_prime(rng: np.random.Generator, bits: int) -> int:
    n = _rng_int(rng, bits)
    while not _is_probable_prime(n, rng):
        n += 2
        if n.bit_length() > bits:
            n = _rng_int(rng, bits)
    return n


def math_gcd(a: int, b: int) -> int:
    while b:
        a, b = b, a % b
    return abs(a)


def generate_rsa(
    n_bits: int = 512,
    e: int = 65537,
    rng: np.random.Generator | None = None,
    seed: int | None = None,
) -> RSAKey:
    """Generate a modulus of ``n_bits`` (two primes of ``n_bits // 2``)."""
    if n_bits < 16 or n_bits % 2:
        raise ValueError("n_bits must be an even integer >= 16")
    if rng is None:
        rng = np.random.default_rng(seed)
    half = n_bits // 2
    while True:
        p = _next_prime(rng, half)
        q = _next_prime(rng, half)
        if p == q:
            continue
        if p < q:
            p, q = q, p
        phi = (p - 1) * (q - 1)
        if math_gcd(e, phi) != 1:
            continue
        n = p * q
        if n.bit_length() != n_bits:
            continue
        d = pow(e, -1, phi)
        d_p = d % (p - 1)
        d_q = d % (q - 1)
        q_inv = pow(q, -1, p)
        return RSAKey(
            n=n,
            e=e,
            d=d,
            p=p,
            q=q,
            d_p=d_p,
            d_q=d_q,
            q_inv=q_inv,
            n_bits=n_bits,
        )
