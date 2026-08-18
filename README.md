# RSA-CRT SPA

Simulated simple power analysis of textbook RSA-CRT (square-and-multiply vs blinding/ladder).

This is **not** a ChipWhisperer capture, not an attack on OpenSSL or a smart card, and not a rewrite of Fundamentals of Cryptography homework. Keys and messages are generated in-process. The contribution is a seeded evaluation: recover \(d_p\) from one simulated SPA trace, factor \(n\) with a gcd, and see which countermeasures actually stop that distinguisher.

Canonical references: Messerges, Dabbish, Sloan (USENIX Smartcard 1999); Kocher, Jaffe, Jun (CRYPTO 1999); Coron (CHES 1999).

## Headline result

A single noiseless opcode trace of unprotected RSA-CRT recovered \(d_p\) on **100%** of 1024-bit trials (seeds `{0–4}`) and factored \(n\) via \(\gcd(a^{e d_p}-a, n)\). A Montgomery ladder and dummy multiply made that distinguisher fail (**0%** exact \(d_p\)). Message blinding still leaked \(d_p\) (it randomizes the *base*). Exponent blinding hid \(d_p\) but the recovered \(d_p' = d_p + k(p-1)\) still factored \(n\).

Figures: [`report/report.pdf`](report/report.pdf) (~6 pages), [`report/poster.pdf`](report/poster.pdf).

## Reproduce

```bash
python3 -m pip install -r requirements.txt
python3 -m pytest tests/ -q
python3 -m experiments.run_all --outdir results
```

Default seeds `{0,1,2,3,4}`. 512- and 1024-bit moduli. A laptop finishes E1–E4 in under a minute.

## Layout

```
src/rsa_spa/     keys, traced SAM / dummy / ladder, CRT, leakage, SPA+gcd
experiments/     python -m experiments.run_all --exp e1
tests/           round-trip, noiseless SPA, gcd, ladder pattern
figures/         E1–E4 + toy opcode trace
results/         CSVs + headline.json
report/          ~6 page English paper + CHES-style poster
```

## Implementations

| Name | What it does | Opcode SPA |
|---|---|---|
| `crt_sam` | CRT + left-to-right square-and-multiply | recovers \(d_p\) |
| `crt_msg_blind` | \(c' = c r^{e}\), decrypt, \(\times r^{-1}\) | still recovers \(d_p\) |
| `crt_exp_blind` | \(d_p' = d_p + k(p-1)\) | recovers \(d_p'\), gcd still works |
| `sam_always` | dummy multiply on 0-bits | all-1s, not \(d_p\) |
| `ladder` | Montgomery ladder | constant SM, not \(d_p\) |

## Limitations

Simulated amplitude is not a probe on a die. The noisy attacker is given sample alignment (a trigger). No DPA, no OS jitter, no real tokens.
