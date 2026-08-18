"""Unit tests: round-trip, noiseless SPA, gcd, ladder pattern."""

from __future__ import annotations

import numpy as np
import pytest

from rsa_spa.attack import bit_agreement, factor_from_dp, gcd_success, parse_sam
from rsa_spa.crt import crt_decrypt, crt_exp_blind, crt_msg_blind, decrypt_ref, encrypt
from rsa_spa.keys import generate_rsa
from rsa_spa.leakage import Trace
from rsa_spa.modexp import ladder, sam, sam_always


def _toy_key():
    return generate_rsa(n_bits=64, rng=np.random.default_rng(0))


def test_roundtrip_crt_and_ref():
    key = _toy_key()
    rng = np.random.default_rng(1)
    m = 2 + int(rng.integers(0, 1000))
    c = encrypt(m, key)
    assert decrypt_ref(c, key) == m
    assert crt_decrypt(c, key) == m
    assert crt_decrypt(c, key, modexp=sam_always) == m
    assert crt_decrypt(c, key, modexp=ladder) == m


def test_noiseless_spa_recovers_dp():
    key = generate_rsa(n_bits=96, rng=np.random.default_rng(2))
    m = 42
    c = encrypt(m, key)
    tr = Trace()
    assert crt_decrypt(c, key, trace_p=tr) == m
    rec = parse_sam(tr.opcodes)
    assert rec == key.d_p
    _, _, agr = bit_agreement(key.d_p, rec)
    assert agr == pytest.approx(1.0)
    fac = factor_from_dp(key.n, key.e, rec, np.random.default_rng(3))
    assert fac in (key.p, key.q)


def test_gcd_factors_from_true_dp():
    key = generate_rsa(n_bits=96, rng=np.random.default_rng(4))
    fac = factor_from_dp(key.n, key.e, key.d_p, np.random.default_rng(5))
    assert fac in (key.p, key.q)


def test_ladder_opcode_count_independent_of_bits():
    key = generate_rsa(n_bits=64, rng=np.random.default_rng(6))
    c = encrypt(7, key)
    tr_a = Trace()
    tr_b = Trace()
    crt_decrypt(c, key, modexp=ladder, trace_p=tr_a)
    # different ciphertext → different intermediates, same opcode length = 2 * bitlen(d_p)
    c2 = encrypt(9, key)
    crt_decrypt(c2, key, modexp=ladder, trace_p=tr_b)
    assert len(tr_a.opcodes) == len(tr_b.opcodes)
    assert len(tr_a.opcodes) == 2 * key.d_p.bit_length()
    rec = parse_sam(tr_a.opcodes)
    assert rec != key.d_p


def test_sam_always_recovers_all_ones_not_dp():
    key = generate_rsa(n_bits=64, rng=np.random.default_rng(7))
    c = encrypt(11, key)
    tr = Trace()
    crt_decrypt(c, key, modexp=sam_always, trace_p=tr)
    rec = parse_sam(tr.opcodes)
    assert rec != key.d_p
    # SM for every remaining bit → all 1s of that length
    assert bin(rec)[2:] == "1" * rec.bit_length()


def test_message_blinding_still_leaks_dp_opcodes():
    key = generate_rsa(n_bits=64, rng=np.random.default_rng(8))
    c = encrypt(13, key)
    tr = Trace()
    rng = np.random.default_rng(9)
    pt = crt_msg_blind(c, key, rng, trace_p=tr)
    assert pt == 13
    assert parse_sam(tr.opcodes) == key.d_p


def test_exponent_blinding_recovers_dp_prime_gcd_still_works():
    key = generate_rsa(n_bits=96, rng=np.random.default_rng(10))
    c = encrypt(17, key)
    tr = Trace()
    rng = np.random.default_rng(11)
    pt, dp_used, _dq = crt_exp_blind(c, key, rng, k_bits=8, trace_p=tr)
    assert pt == 17
    rec = parse_sam(tr.opcodes)
    assert rec == dp_used
    assert rec != key.d_p
    assert gcd_success(key, rec, np.random.default_rng(12))
