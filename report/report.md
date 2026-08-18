# One simulated trace is enough — until the control flow is constant

**SPA of textbook RSA-CRT, and which countermeasures actually stop it**

Parniyan Malekzadeh Varnousfaderani  
Department of Electrical and Computer Engineering, Isfahan University of Technology, Isfahan, Iran  
`parnian.malekzadeh1@gmail.com`

Markdown companion to [`report.pdf`](report.pdf) (CHES / COSADE student style, 6 pages). Poster: [`poster.pdf`](poster.pdf). IEEEtran source: [`report.tex`](report.tex).

## Abstract

RSA decryption on embedded tokens uses the Chinese Remainder Theorem so that two half-size exponentiations replace one full one. If those exponentiations are textbook square-and-multiply, a simple power analysis (SPA) of the square versus multiply pattern recovers the secret CRT exponent \(d_p\) from a single trace. This paper is a seeded Python re-implementation of that attack, not a new technique and not a hardware capture: keys and messages stay in-process. On 1024-bit moduli, noiseless opcode SPA recovered \(d_p\) in 100% of trials (seeds \(\{0,\ldots,4\}\)) and factored \(n\) by \(\gcd(a^{e d_p}-a, n)\). Dummy multiplies and a Montgomery ladder made that distinguisher fail. Message blinding did not, because it randomizes the base rather than the exponent. Exponent blinding hid the short \(d_p\) but the recovered \(d_p' = d_p + k(p-1)\) still factored \(n\). All figures come from the simulator. We do not claim a new SPA, a ChipWhisperer capture, or an attack on OpenSSL.

**Keywords:** RSA-CRT, simple power analysis, square-and-multiply, blinding, Montgomery ladder.

## 1. Introduction

CRT is why RSA decrypt is fast on cards: \(m_p = c^{d_p} \bmod p\), \(m_q = c^{d_q} \bmod q\), then Garner's recombination. Square-and-multiply leaks each remaining bit of \(d_p\) if a multiply is visible after a square. That observation is textbook (Messerges et al., 1999). What a committee cannot see from a homework sheet is a reproducible table: does one trace actually recover \(d_p\) and factor \(n\), and which of the usual countermeasures stop that distinguisher rather than a different one (DPA)? This paper supplies that table.

The threat model is an attacker who obtains one (or a few) simulated power traces of a single CRT decrypt, with known public \((n,e)\) and known sample alignment. The attacker does not choose the ciphertext (this is SPA, not chosen-ciphertext DPA), does not inject faults, and does not see the private factors. Success is recovering an integer \(x\) such that \(\gcd(a^{e x}-a \bmod n, n)\) is a nontrivial factor, or, more strictly, recovering the short CRT exponent \(d_p\) itself. Those two metrics diverge under exponent blinding, which is the most useful negative result in the table.

Contribution (honest, undergraduate-sized): a clean, seeded re-implementation of textbook SPA on RSA-CRT plus a head-to-head of unprotected CRT, message blinding, exponent blinding, square-and-multiply-always, and a Montgomery ladder. The author's Fundamentals of Cryptography coursework and TA work are background, not the contribution; this repository is the evaluation. Traces are simulated only: no ChipWhisperer, no laptop timing, no real tokens.

## 2. Related work

Messerges, Dabbish, and Sloan investigated SPA of modular exponentiation on smart cards: the multiply after a square is visible in the power trace, so the exponent bits fall out [1]. Kocher, Jaffe, and Jun introduced differential power analysis [2]; we stay at SPA (one or a few traces, control-flow or amplitude), not DPA or CPA. Coron (CHES 1999) proposed message blinding, exponent blinding, and dummy operations [3]; the same three ideas are the standard checklist for RSA exponentiation, and they are the three we implement. The Montgomery ladder [5] gives a constant multiply-square pattern per bit and is the fourth countermeasure in the table. Kocher's earlier timing attack [6] is the ancestor of all of this; we do not measure wall-clock of `pow`, only the opcode string a SPA parser would see.

Boneh, DeMillo, and Lipton's Bellcore attack [4] is a fault attack on CRT recombination: a single faulty \(m_p\) (or \(m_q\)) plus a correct ciphertext yields a factor of \(n\). It is cited only as a different way CRT can fail; it is not implemented. Extra-reduction leaks in Montgomery multiplication, cache-timing of sliding windows, and horizontal attacks on a single trace with a real probe are related and out of scope. We do not claim a new SPA technique.

## 3. RSA-CRT and the implementations

Keygen produces \(n=pq\) of 512 or 1024 bits, \(e=65537\), \(d=e^{-1} \bmod (p-1)(q-1)\), \(d_p = d \bmod (p-1)\), \(d_q = d \bmod (q-1)\), \(q_{\mathrm{inv}} = q^{-1} \bmod p\). Encryption is Python `pow`. The untraced reference decrypt is `pow(c, d, n)`. Decryption under test is always CRT unless E4's full-SAM baseline. Garner's recombination is \(h = q_{\mathrm{inv}}(m_p-m_q) \bmod p\), then \(m = m_q + h q\). Only the two modular exponentiations are instrumented.

Five private paths share the same public key and the same messages:

| Name | What it does | Opcode SPA |
|---|---|---|
| `crt_sam` | CRT + left-to-right SAM | recovers \(d_p\) |
| `crt_msg_blind` | \(c'=c r^{e}\), decrypt, \(\times r^{-1}\) | still recovers \(d_p\) |
| `crt_exp_blind` | \(d_p'=d_p+k(p-1)\) | recovers \(d_p'\), gcd still works |
| `sam_always` | dummy multiply on 0-bits | all-1s, not \(d_p\) |
| `ladder` | Montgomery ladder | constant SM, not \(d_p\) |

Left-to-right SAM uses an implicit leading 1: `acc` starts at the base; for each remaining bit we square (opcode S) and, if the bit is 1, multiply by the base (opcode M). Square-and-multiply-always always emits M after S and keeps the product only on 1-bits. The Montgomery ladder emits one multiply and one square per exponent bit, including the leading 1.

Each modular square or multiply appends one sample: opcode plus the Hamming weight of the result modulo \(2^{64}\). Optional additive \(\mathcal{N}(0,\sigma^2)\) is applied to the amplitude. SPA is run on the \(p\)-side trace because one CRT exponent is enough to factor \(n\).

## 4. SPA and the gcd finish

The noiseless parser walks S then optional M and prepends a leading 1. Dummy-multiply and a ladder parsed as SAM yield an all-1s integer, not \(d_p\). After a candidate exponent \(x\) is recovered, the algebraic finish picks random \(a \in [2,n)\) and returns \(\gcd(a^{e x}-a \bmod n, n)\). If \(x \equiv d \pmod{p-1}\), Fermat gives \(a^{e x} \equiv a \pmod{p}\) but typically not \(\pmod{q}\), so the gcd is \(p\). That identity also holds for \(x = d_p + k(p-1)\).

Noisy SPA (E2) models a multiply as a higher amplitude peak (offset 8) plus Gaussian noise. Hamming weight of the 64-bit window does not separate S from M (early E2: BER \(\approx 0.17\) at \(\sigma=0\)). The attacker is given sample alignment. A profiled nearest-mean classifier labels each sample; the SAM parser runs on the labels.

## 5. Setup

Seeds \(\{0,1,2,3,4\}\). Moduli 512 and 1024 bits. Success: exact recovered integer equals \(d_p\); gcd returns \(p\) or \(q\). Reproduce: `python -m experiments.run_all --outdir results`.

## 6. Results

**E1/E3 (noiseless).** CRT+SAM and message blinding: 100% exact \(d_p\) and 100% gcd on both key sizes. Dummy multiply and ladder: 0%. Exponent blinding: 0% exact \(d_p\), 100% gcd on the recovered \(d_p'\).

**E2.** At \(\sigma\le 1\) (offset 8), BER is 0 and gcd succeeds. At \(\sigma=2\), mean BER is already 2.4% — enough to desynchronize the SAM parser, so exact \(d_p\) and gcd both drop to 0. One bit error is fatal for the algebraic finish.

**E4.** Traced CRT+SAM decrypt at 1024 bits is about 2.8 ms versus 7.3 ms for full SAM modulo \(n\), and SPA sees about 510 bits instead of 1022 — still enough to factor.

**Failure cases.** Hamming weight of the intermediate alone does not separate S from M. Message blinding is a DPA countermeasure, not an SPA one. Exponent blinding of the form \(d_p+k(p-1)\) does not stop the gcd finish. The noisy attacker is given alignment.

## 7. Limitations

The detector is a simulated peak, not a probe on a die. There is no OS jitter, no extra-reduction leak, and no DPA. We do not attack OpenSSL, a YubiKey, or anyone's smart card. Alignment is given. Dummy multiply in Python is not a constant-energy hardware multiplier; we only claim that the opcode string no longer equals \(d_p\).

## 8. Conclusion

A single simulated SPA trace of unprotected RSA-CRT recovered \(d_p\) and factored 1024-bit \(n\) in every trial; message blinding did not stop that distinguisher; dummy multiply and a Montgomery ladder did; exponent blinding hid \(d_p\) but not the gcd finish. The implementation, seeds, CSVs, and figures are public.

## Appendix: why \(\gcd(a^{e d_p}-a, n)\) is \(p\)

Write \(e d_p = 1 + t(p-1)\) because \(d_p = d \bmod (p-1)\) and \(ed \equiv 1 \pmod{p-1}\). Then \(a^{e d_p} = a \cdot (a^{p-1})^t \equiv a \pmod{p}\) for \(\gcd(a,p)=1\) by Fermat. The same exponent is essentially random modulo \(q-1\), so \(a^{e d_p} \not\equiv a \pmod{q}\) except with negligible probability. Replacing \(d_p\) by \(d_p+k(p-1)\) does not change the residue modulo \(p-1\), so the same argument applies to exponent blinding.

## References

1. T. S. Messerges, E. A. Dabbish, R. H. Sloan, “Investigations of power analysis attacks on smartcards,” USENIX Smartcard, 1999.
2. P. Kocher, J. Jaffe, B. Jun, “Differential power analysis,” CRYPTO 1999.
3. J.-S. Coron, “Resistance against differential power analysis for elliptic curve cryptosystems,” CHES 1999.
4. D. Boneh, R. A. DeMillo, R. J. Lipton, “On the importance of checking cryptographic protocols for faults,” EUROCRYPT 1997.
5. P. L. Montgomery, “Speeding the Pollard and elliptic curve methods of factorization,” *Math. Comp.*, 1987.
6. P. Kocher, “Timing attacks on implementations of Diffie–Hellman, RSA, DSS, and other systems,” CRYPTO 1996.
