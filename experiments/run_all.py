"""Run E1–E4 and write CSVs / figures.

Usage (from the repository root)::

    python -m experiments.run_all --outdir results
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from rsa_spa.attack import (  # noqa: E402
    bit_agreement,
    factor_from_dp,
    parse_sam,
    parse_sam_noisy,
    profile_means,
)
from rsa_spa.crt import (  # noqa: E402
    crt_decrypt,
    crt_exp_blind,
    crt_msg_blind,
    encrypt,
)
from rsa_spa.keys import generate_rsa, randbelow  # noqa: E402
from rsa_spa.leakage import Trace  # noqa: E402
from rsa_spa.modexp import ladder, sam, sam_always  # noqa: E402

from experiments.plotting import plot_e1, plot_e2, plot_e4, plot_toy_trace  # noqa: E402

DEFAULT_SEEDS = (0, 1, 2, 3, 4)
KEY_BITS_PAPER = (512, 1024)


def _write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def _random_message(key, rng) -> int:
    return 2 + randbelow(rng, min(key.n - 3, 10**6))


def _run_impl(name: str, key, ciphertext: int, rng: np.random.Generator, sigma: float = 0.0):
    """Return (plaintext, trace_p, exponent_actually_used_on_p)."""
    tr = Trace(rng=rng, sigma=sigma)
    if name == "crt_sam":
        pt = crt_decrypt(ciphertext, key, modexp=sam, trace_p=tr)
        return pt, tr, key.d_p
    if name == "crt_msg_blind":
        pt = crt_msg_blind(ciphertext, key, rng, modexp=sam, trace_p=tr)
        return pt, tr, key.d_p
    if name == "crt_exp_blind":
        pt, dp_used, _ = crt_exp_blind(ciphertext, key, rng, k_bits=32, modexp=sam, trace_p=tr)
        return pt, tr, dp_used
    if name == "sam_always":
        pt = crt_decrypt(ciphertext, key, modexp=sam_always, trace_p=tr)
        return pt, tr, key.d_p
    if name == "ladder":
        pt = crt_decrypt(ciphertext, key, modexp=ladder, trace_p=tr)
        return pt, tr, key.d_p
    if name == "full_sam":
        # one exponentiation modulo n with the full d
        from rsa_spa.modexp import sam as sam_fn

        pt = sam_fn(ciphertext, key.d, key.n, tr)
        return pt, tr, key.d
    raise ValueError(name)


def run_e1(outdir: Path, figdir: Path, seeds: tuple[int, ...]) -> list[dict]:
    rows: list[dict] = []
    impls = ("crt_sam", "crt_msg_blind", "crt_exp_blind", "sam_always", "ladder")
    for seed in seeds:
        rng = np.random.default_rng(seed)
        for n_bits in KEY_BITS_PAPER:
            key = generate_rsa(n_bits, rng=rng)
            m = _random_message(key, rng)
            c = encrypt(m, key)
            for impl in impls:
                pt, tr, used = _run_impl(impl, key, c, rng, sigma=0.0)
                rec = parse_sam(tr.opcodes)
                spa_dp = int(rec == key.d_p)
                fac = factor_from_dp(key.n, key.e, rec, rng)
                gcd_ok = int(fac in (key.p, key.q))
                _m, width, agr = bit_agreement(key.d_p, rec)
                rows.append(
                    {
                        "exp": "E1",
                        "seed": seed,
                        "n_bits": n_bits,
                        "impl": impl,
                        "spa_exact_dp": spa_dp,
                        "gcd_ok": gcd_ok,
                        "bit_agreement": agr,
                        "recovered_equals_used": int(rec == used),
                        "dp_bits": key.d_p.bit_length(),
                        "recovered_bits": rec.bit_length(),
                        "n_ops": len(tr.opcodes),
                        "decrypt_ok": int(pt == m),
                    }
                )
    _write_csv(outdir / "e1.csv", rows)
    plot_e1(rows, figdir / "e1_spa_success.pdf")
    return rows


def run_e2(outdir: Path, figdir: Path, seeds: tuple[int, ...]) -> list[dict]:
    rows: list[dict] = []
    sigmas = (0.0, 1.0, 2.0, 4.0, 8.0, 12.0, 16.0, 24.0)
    n_bits = 512
    n_profile = 3
    for seed in seeds:
        rng = np.random.default_rng(seed)
        key = generate_rsa(n_bits, rng=rng)
        # profiling traces at the same sigma (clone device, known opcodes)
        for sigma in sigmas:
            prof: list[Trace] = []
            for _ in range(n_profile):
                m = _random_message(key, rng)
                c = encrypt(m, key)
                tr = Trace(rng=rng, sigma=sigma)
                crt_decrypt(c, key, modexp=sam, trace_p=tr)
                prof.append(tr)
            mu_s, mu_m = profile_means(prof)
            m = _random_message(key, rng)
            c = encrypt(m, key)
            attack_tr = Trace(rng=rng, sigma=sigma)
            crt_decrypt(c, key, modexp=sam, trace_p=attack_tr)
            rec = parse_sam_noisy(attack_tr, mu_s, mu_m)
            true_ops = attack_tr.opcodes
            pred_ops = []
            from rsa_spa.attack import classify_opcodes

            pred_ops = classify_opcodes(attack_tr.amplitudes, mu_s, mu_m)
            ber = sum(a != b for a, b in zip(true_ops, pred_ops)) / max(len(true_ops), 1)
            spa_dp = int(rec == key.d_p)
            fac = factor_from_dp(key.n, key.e, rec, rng)
            gcd_ok = int(fac in (key.p, key.q))
            rows.append(
                {
                    "exp": "E2",
                    "seed": seed,
                    "n_bits": n_bits,
                    "sigma": sigma,
                    "ber": ber,
                    "spa_exact_dp": spa_dp,
                    "gcd_ok": gcd_ok,
                    "mu_s": mu_s,
                    "mu_m": mu_m,
                }
            )
    _write_csv(outdir / "e2.csv", rows)
    plot_e2(rows, figdir / "e2_noise.pdf")
    return rows


def run_e3(outdir: Path, figdir: Path, seeds: tuple[int, ...], e1_rows: list[dict] | None = None) -> list[dict]:
    # E3 is the countermeasure table; reuse E1 rows at 512 bits if provided.
    if e1_rows:
        rows = [dict(r, exp="E3") for r in e1_rows if int(r["n_bits"]) == 512]
    else:
        rows = []
        tmp = run_e1(outdir, figdir, seeds)
        rows = [dict(r, exp="E3") for r in tmp if int(r["n_bits"]) == 512]
    if rows:
        _write_csv(outdir / "e3.csv", rows)
        plot_e1(rows, figdir / "e3_countermeasures.pdf")
    return rows


def run_e4(outdir: Path, figdir: Path, seeds: tuple[int, ...]) -> list[dict]:
    rows: list[dict] = []
    impls = ("full_sam", "crt_sam")
    for seed in seeds:
        rng = np.random.default_rng(seed)
        for n_bits in KEY_BITS_PAPER:
            key = generate_rsa(n_bits, rng=rng)
            m = _random_message(key, rng)
            c = encrypt(m, key)
            for impl in impls:
                t0 = time.perf_counter()
                pt, tr, used = _run_impl(impl, key, c, rng, sigma=0.0)
                ms = (time.perf_counter() - t0) * 1000.0
                rec = parse_sam(tr.opcodes)
                bits_leaked = rec.bit_length() if rec == used or impl == "crt_sam" else rec.bit_length()
                if impl == "crt_sam":
                    bits_leaked = key.d_p.bit_length() if rec == key.d_p else 0
                elif impl == "full_sam":
                    bits_leaked = key.d.bit_length() if rec == key.d else 0
                rows.append(
                    {
                        "exp": "E4",
                        "seed": seed,
                        "n_bits": n_bits,
                        "impl": impl,
                        "ms": ms,
                        "bits_leaked": bits_leaked,
                        "n_ops": len(tr.opcodes),
                        "decrypt_ok": int(pt == m),
                    }
                )
    _write_csv(outdir / "e4.csv", rows)
    plot_e4(rows, figdir / "e4_crt_vs_full.pdf")
    return rows


def run_toy(figdir: Path) -> None:
    from rsa_spa.modexp import sam as sam_fn

    exp = 0b10110011
    tr = Trace()
    sam_fn(3, exp, 97, tr)
    plot_toy_trace(tr.opcodes, exp, figdir / "toy_trace.pdf")


def _headline(e1: list[dict], e3: list[dict], outdir: Path) -> dict:
    def rate(rows, impl, metric, bits=1024):
        vals = [float(r[metric]) for r in rows if r["impl"] == impl and int(r["n_bits"]) == bits]
        return float(np.mean(vals)) if vals else float("nan")

    spa = rate(e1, "crt_sam", "spa_exact_dp", 1024)
    gcd = rate(e1, "crt_sam", "gcd_ok", 1024)
    ladder_spa = rate(e1, "ladder", "spa_exact_dp", 1024)
    always_spa = rate(e1, "sam_always", "spa_exact_dp", 1024)
    msg_spa = rate(e1, "crt_msg_blind", "spa_exact_dp", 1024)
    exp_spa = rate(e1, "crt_exp_blind", "spa_exact_dp", 1024)
    exp_gcd = rate(e1, "crt_exp_blind", "gcd_ok", 1024)
    summary = {
        "n_bits": 1024,
        "crt_sam_spa": spa,
        "crt_sam_gcd": gcd,
        "msg_blind_spa": msg_spa,
        "exp_blind_spa": exp_spa,
        "exp_blind_gcd": exp_gcd,
        "ladder_spa": ladder_spa,
        "sam_always_spa": always_spa,
        "cv_sentence": (
            "A single simulated SPA trace of unprotected RSA-CRT recovered d_p "
            "on {:.0f}% of 1024-bit trials and factored n via gcd ({:.0f}%); "
            "a Montgomery ladder and dummy multiply made that distinguisher fail "
            "({:.0f}% / {:.0f}% exact d_p). Message blinding still leaked d_p ({:.0f}%); "
            "exponent blinding hid d_p ({:.0f}% exact) but the recovered d_p' still "
            "factored n ({:.0f}%)."
        ).format(
            spa * 100,
            gcd * 100,
            ladder_spa * 100,
            always_spa * 100,
            msg_spa * 100,
            exp_spa * 100,
            exp_gcd * 100,
        ),
    }
    (outdir / "headline.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--exp", default="all", choices=["all", "e1", "e2", "e3", "e4"])
    p.add_argument("--outdir", type=Path, default=ROOT / "results")
    p.add_argument("--figdir", type=Path, default=ROOT / "figures")
    p.add_argument("--seeds", default="0,1,2,3,4")
    args = p.parse_args(argv)
    seeds = tuple(int(s) for s in args.seeds.split(",") if s.strip() != "")
    args.outdir.mkdir(parents=True, exist_ok=True)
    args.figdir.mkdir(parents=True, exist_ok=True)

    e1: list[dict] = []
    e3: list[dict] = []
    if args.exp in ("all", "e1"):
        e1 = run_e1(args.outdir, args.figdir, seeds)
    if args.exp in ("all", "e2"):
        run_e2(args.outdir, args.figdir, seeds)
    if args.exp in ("all", "e3"):
        e3 = run_e3(args.outdir, args.figdir, seeds, e1_rows=e1 or None)
    if args.exp in ("all", "e4"):
        run_e4(args.outdir, args.figdir, seeds)
    if args.exp == "all":
        run_toy(args.figdir)
        summary = _headline(e1, e3, args.outdir)
        print(summary.get("cv_sentence", ""))
    print(f"wrote {args.outdir} and {args.figdir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
