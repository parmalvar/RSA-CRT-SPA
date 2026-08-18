"""Traced modular exponentiation: SAM, dummy-multiply, Montgomery ladder."""

from __future__ import annotations

from .leakage import Trace


def _bits_msb(exponent: int) -> str:
    if exponent < 0:
        raise ValueError("exponent must be non-negative")
    return bin(exponent)[2:] if exponent > 0 else "0"


def sam(base: int, exponent: int, modulus: int, trace: Trace | None = None) -> int:
    """Left-to-right square-and-multiply, MSB of the exponent is implicit 1.

    For each remaining bit: always square (opcode S); multiply by ``base``
    (opcode M) iff the bit is 1. This is the textbook leaky control flow.
    """
    if modulus <= 1:
        raise ValueError("modulus")
    base %= modulus
    if exponent == 0:
        return 1 % modulus
    bits = _bits_msb(exponent)
    acc = base
    for bit in bits[1:]:
        acc = (acc * acc) % modulus
        if trace is not None:
            trace.emit("S", acc)
        if bit == "1":
            acc = (acc * base) % modulus
            if trace is not None:
                trace.emit("M", acc)
    return acc


def sam_always(base: int, exponent: int, modulus: int, trace: Trace | None = None) -> int:
    """Square-and-multiply-always: dummy multiply on 0-bits (Coron-style)."""
    if modulus <= 1:
        raise ValueError("modulus")
    base %= modulus
    if exponent == 0:
        return 1 % modulus
    bits = _bits_msb(exponent)
    acc = base
    dummy = 1
    for bit in bits[1:]:
        acc = (acc * acc) % modulus
        if trace is not None:
            trace.emit("S", acc)
        tmp = (acc * base) % modulus
        if trace is not None:
            trace.emit("M", tmp)
        if bit == "1":
            acc = tmp
        else:
            dummy = tmp  # discard; keep dummy live so it is not optimized out
    _ = dummy
    return acc


def ladder(base: int, exponent: int, modulus: int, trace: Trace | None = None) -> int:
    """Montgomery ladder: one multiply and one square per exponent bit."""
    if modulus <= 1:
        raise ValueError("modulus")
    base %= modulus
    if exponent == 0:
        return 1 % modulus
    bits = _bits_msb(exponent)
    r0, r1 = 1, base
    for bit in bits:
        if bit == "0":
            r1 = (r0 * r1) % modulus
            if trace is not None:
                trace.emit("M", r1)
            r0 = (r0 * r0) % modulus
            if trace is not None:
                trace.emit("S", r0)
        else:
            r0 = (r0 * r1) % modulus
            if trace is not None:
                trace.emit("M", r0)
            r1 = (r1 * r1) % modulus
            if trace is not None:
                trace.emit("S", r1)
    return r0
