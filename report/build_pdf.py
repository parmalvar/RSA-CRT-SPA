"""Build report.pdf and poster.pdf with fpdf2."""

from __future__ import annotations

from pathlib import Path

from fpdf import FPDF

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
FIG = REPO / "figures"
FONTS = Path("/System/Library/Fonts/Supplemental")


def _register(pdf: FPDF) -> None:
    pdf.add_font("TNRoman", "", str(FONTS / "Times New Roman.ttf"))
    pdf.add_font("TNRoman", "B", str(FONTS / "Times New Roman Bold.ttf"))
    pdf.add_font("TNRoman", "I", str(FONTS / "Times New Roman Italic.ttf"))
    pdf.add_font("TNRoman", "BI", str(FONTS / "Times New Roman Bold Italic.ttf"))


class _MC(FPDF):
    def multi_cell(self, *args, **kwargs):  # type: ignore[override]
        kwargs.setdefault("new_x", "LMARGIN")
        kwargs.setdefault("new_y", "NEXT")
        return super().multi_cell(*args, **kwargs)


class Paper(_MC):
    def footer(self) -> None:
        self.set_y(-14)
        self.set_font("TNRoman", "", 9)
        self.set_text_color(60, 60, 60)
        self.cell(0, 8, str(self.page_no()), align="C")
        self.set_text_color(0, 0, 0)


def _h(pdf, text: str) -> None:
    pdf.ln(3)
    pdf.set_xy(pdf.l_margin, pdf.get_y())
    pdf.set_font("TNRoman", "B", 11)
    pdf.multi_cell(pdf.epw, 6, text.upper())
    pdf.set_font("TNRoman", "", 10)
    pdf.ln(1)


def _h3(pdf, text: str) -> None:
    pdf.ln(1)
    pdf.set_xy(pdf.l_margin, pdf.get_y())
    pdf.set_font("TNRoman", "I", 10.5)
    pdf.multi_cell(pdf.epw, 5.5, text)
    pdf.set_font("TNRoman", "", 10)


def _p(pdf, text: str) -> None:
    pdf.set_xy(pdf.l_margin, pdf.get_y())
    pdf.set_font("TNRoman", "", 10)
    pdf.multi_cell(pdf.epw, 5.2, text)
    pdf.ln(1.5)


def _fig(pdf, name: str, caption: str, h: float = 62) -> None:
    if pdf.get_y() + h + 16 > pdf.page_break_trigger:
        pdf.add_page()
    pdf.ln(2)
    pdf.image(str(FIG / name), x=pdf.l_margin, w=pdf.epw, h=h)
    pdf.set_xy(pdf.l_margin, pdf.get_y())
    pdf.set_font("TNRoman", "I", 8.5)
    pdf.multi_cell(pdf.epw, 4.2, caption)
    pdf.set_font("TNRoman", "", 10)
    pdf.ln(1.2)


def _tbl(pdf, headers: list[str], rows: list[list[str]], col_ws: list[float]) -> None:
    pdf.ln(1)
    pdf.set_font("TNRoman", "B", 8.5)
    pdf.set_fill_color(232, 241, 250)
    x0 = pdf.l_margin
    pdf.set_xy(x0, pdf.get_y())
    for w, h in zip(col_ws, headers):
        pdf.cell(w, 6, h, border=1, fill=True)
    pdf.ln()
    pdf.set_font("TNRoman", "", 8.5)
    fill = False
    for row in rows:
        pdf.set_fill_color(247, 247, 247)
        for w, cell in zip(col_ws, row):
            pdf.cell(w, 5.6, cell, border=1, fill=fill)
        pdf.ln()
        fill = not fill
    pdf.set_font("TNRoman", "", 10)
    pdf.ln(2)


def build_report() -> Path:
    pdf = Paper(format="A4", unit="mm")
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.set_margins(18, 16, 18)
    _register(pdf)
    pdf.add_page()

    pdf.set_font("TNRoman", "B", 15)
    pdf.set_xy(pdf.l_margin, pdf.get_y())
    pdf.multi_cell(
        pdf.epw,
        7,
        "One Simulated Trace Is Enough \u2014 Until the Control Flow Is Constant: SPA of Textbook RSA-CRT",
        align="C",
    )
    pdf.set_xy(pdf.l_margin, pdf.get_y() + 2)
    pdf.set_font("TNRoman", "", 11)
    pdf.multi_cell(pdf.epw, 5.5, "Parniyan Malekzadeh Varnousfaderani", align="C")
    pdf.set_xy(pdf.l_margin, pdf.get_y())
    pdf.set_font("TNRoman", "I", 10)
    pdf.multi_cell(
        pdf.epw,
        5,
        "Department of Electrical and Computer Engineering, Isfahan University of Technology, Isfahan, Iran",
        align="C",
    )
    pdf.set_xy(pdf.l_margin, pdf.get_y())
    pdf.set_font("TNRoman", "", 10)
    pdf.multi_cell(pdf.epw, 5, "parnian.malekzadeh1@gmail.com", align="C")
    pdf.ln(3)
    pdf.set_xy(pdf.l_margin, pdf.get_y())
    pdf.set_font("TNRoman", "B", 10)
    pdf.multi_cell(pdf.epw, 5, "Abstract", align="C")
    _p(
        pdf,
        "RSA decryption on embedded tokens uses the Chinese Remainder Theorem so that two half-size "
        "exponentiations replace one full one. If those exponentiations are textbook square-and-multiply, "
        "a simple power analysis (SPA) of the square versus multiply pattern recovers the secret CRT "
        "exponent dp from a single trace. This paper is a seeded Python re-implementation of that attack, "
        "not a new technique and not a hardware capture: keys and messages stay in-process. On 1024-bit "
        "moduli, noiseless opcode SPA recovered dp in 100% of trials (seeds {0,...,4}) and factored n by "
        "gcd(a^{e dp} \u2212 a, n). Dummy multiplies and a Montgomery ladder made that distinguisher fail. "
        "Message blinding did not, because it randomizes the base rather than the exponent. Exponent "
        "blinding hid the short dp but the recovered dp' = dp + k(p\u22121) still factored n. All figures "
        "come from the simulator. We do not claim a new SPA, a ChipWhisperer capture, or an attack on "
        "OpenSSL.",
    )
    pdf.set_font("TNRoman", "I", 10)
    pdf.set_xy(pdf.l_margin, pdf.get_y())
    pdf.multi_cell(
        pdf.epw,
        4.8,
        "Keywords: RSA-CRT, simple power analysis, square-and-multiply, blinding, Montgomery ladder",
    )

    _h(pdf, "I. Introduction")
    _p(
        pdf,
        "CRT is why RSA decrypt is fast on cards: mp = c^{dp} mod p, mq = c^{dq} mod q, then Garner's "
        "recombination. Square-and-multiply leaks each remaining bit of dp if a multiply is visible after "
        "a square. That observation is textbook (Messerges et al., 1999). What a committee cannot see from "
        "a homework sheet is a reproducible table: does one trace actually recover dp and factor n, and "
        "which of the usual countermeasures stop that distinguisher rather than a different one (DPA)? "
        "This paper supplies that table.",
    )
    _p(
        pdf,
        "The threat model is an attacker who obtains one (or a few) simulated power traces of a single "
        "CRT decrypt, with known public (n, e) and known sample alignment. The attacker does not choose "
        "the ciphertext (this is SPA, not chosen-ciphertext DPA), does not inject faults, and does not "
        "see the private factors. Success is recovering an integer x such that gcd(a^{e x} \u2212 a mod n, n) "
        "is a nontrivial factor, or, more strictly, recovering the short CRT exponent dp itself. Those "
        "two metrics diverge under exponent blinding, which is the most useful negative result in the "
        "table.",
    )
    _p(
        pdf,
        "Contribution (honest, undergraduate-sized): a clean, seeded re-implementation of textbook SPA "
        "on RSA-CRT plus a head-to-head of unprotected CRT, message blinding, exponent blinding, "
        "square-and-multiply-always, and a Montgomery ladder. The author's Fundamentals of Cryptography "
        "coursework and TA work are background, not the contribution; this repository is the evaluation. "
        "Traces are simulated only: no ChipWhisperer, no laptop timing, no real tokens.",
    )

    _h(pdf, "II. Related Work")
    _p(
        pdf,
        "Messerges, Dabbish, and Sloan investigated SPA of modular exponentiation on smart cards: the "
        "multiply after a square is visible in the power trace, so the exponent bits fall out [1]. Kocher, "
        "Jaffe, and Jun introduced differential power analysis [2]; we stay at SPA (one or a few traces, "
        "control-flow or amplitude), not DPA or CPA. Coron (CHES 1999) proposed message blinding, exponent "
        "blinding, and dummy operations as resistance against power analysis of elliptic-curve scalar "
        "multiplication [3]; the same three ideas are the standard checklist for RSA exponentiation, and "
        "they are the three we implement. The Montgomery ladder [5] gives a constant multiply-square "
        "pattern per bit and is the fourth countermeasure in the table. Kocher's earlier timing attack [6] "
        "is the ancestor of all of this; we do not measure wall-clock of pow, only the opcode string a "
        "SPA parser would see.",
    )
    _p(
        pdf,
        "Boneh, DeMillo, and Lipton's Bellcore attack [4] is a fault attack on CRT recombination: a "
        "single faulty mp (or mq) plus a correct ciphertext yields a factor of n. It is cited only as a "
        "different way CRT can fail; it is not implemented. Extra-reduction leaks in Montgomery "
        "multiplication, cache-timing of sliding windows, and horizontal attacks on a single trace with "
        "a real probe are related and out of scope. We do not claim a new SPA technique.",
    )

    _h(pdf, "III. RSA-CRT and the implementations")
    _p(
        pdf,
        "Keygen produces n = pq of 512 or 1024 bits, e = 65537, d = e^{-1} mod (p\u22121)(q\u22121), "
        "dp = d mod (p\u22121), dq = d mod (q\u22121), qinv = q^{-1} mod p. Primes are drawn with "
        "Miller\u2013Rabin (deterministic bases sufficient for these sizes). Encryption is Python pow. "
        "The untraced reference decrypt is also pow(c, d, n). Decryption under test is always CRT unless "
        "E4's full-SAM baseline. Garner's recombination is h = qinv (mp \u2212 mq) mod p, then "
        "m = mq + h q. Only the two modular exponentiations are instrumented; Garner is not on the "
        "trace, because the SPA distinguisher of interest is the exponentiation control flow.",
    )
    _p(
        pdf,
        "Five private paths share the same public key and the same messages; only the exponentiation "
        "changes. (i) crt_sam: CRT with left-to-right square-and-multiply for both dp and dq. "
        "(ii) crt_msg_blind: c' = c r^e mod n, CRT-decrypt, then multiply by r^{-1}; r is coprime to n "
        "and fresh per decrypt. (iii) crt_exp_blind: dp' = dp + k(p\u22121) and dq' = dq + k'(q\u22121) "
        "with independent 32-bit k, k' per decrypt. (iv) sam_always: dummy multiply on 0-bits "
        "(Coron-style), used as the CRT modexp. (v) ladder: Montgomery ladder, constant SM per bit "
        "including the leading 1. Implementations (iv) and (v) are also run under CRT so that E3 "
        "compares like with like: one decrypt, one trace of the p-side exponentiation.",
    )
    pdf.set_fill_color(247, 247, 247)
    pdf.set_font("TNRoman", "", 8.5)
    pdf.set_xy(pdf.l_margin, pdf.get_y())
    pdf.multi_cell(
        pdf.epw,
        4.0,
        "SAM(base, exponent, modulus):\n"
        "    bits \u2190 binary(exponent)     # MSB first, starts with 1\n"
        "    acc \u2190 base mod modulus\n"
        "    for b in bits[1:]:\n"
        "        acc \u2190 acc^2 mod modulus;  emit S, acc\n"
        "        if b = 1:\n"
        "            acc \u2190 acc * base mod modulus;  emit M, acc\n"
        "    return acc",
        fill=True,
    )
    pdf.set_font("TNRoman", "", 10)
    pdf.ln(1.5)
    _p(
        pdf,
        "Left-to-right SAM uses an implicit leading 1: acc starts at the base; for each remaining bit "
        "we square (opcode S) and, if the bit is 1, multiply by the base (opcode M). That bit order is "
        "the contract between the tracer and the parser: recovering bits[1:] and prepending 1 reconstructs "
        "the exponent. Square-and-multiply-always always emits M after S and keeps the product only on "
        "1-bits; the dummy product is assigned to a live variable so a compiler would not delete it "
        "(Python does not, but the model should). The Montgomery ladder holds (R0, R1) and, for each "
        "bit including the leading 1, does one multiply and one square, swapping which register is "
        "updated. Opcode string length is then 2 \u00b7 bitlen(exponent), independent of Hamming weight.",
    )
    _p(
        pdf,
        "Each modular square or multiply appends one sample: opcode plus the Hamming weight of the "
        "result modulo 2^{64} (a fixed window so that bit_count on a 1024-bit integer does not dominate "
        "the plot). Optional additive N(0, \u03c3^{2}) is applied to the amplitude, not to the stored HW. "
        "One decrypt yields one p-side trace for the attack; the q-side is computed so that decryption "
        "is correct, but SPA is run on the p-side because one CRT exponent is enough to factor n.",
    )

    _h(pdf, "IV. SPA and the gcd finish")
    _p(
        pdf,
        "The noiseless parser walks S then optional M and prepends a leading 1. A multiply after a "
        "square is a 1-bit; a square after a square is a 0-bit. Dummy-multiply and a ladder parsed as "
        "SAM yield an all-1s integer (or a constant-pattern integer), not dp. After a candidate exponent "
        "x is recovered, the algebraic finish picks random a in [2, n) and returns "
        "gcd(a^{e x} \u2212 a mod n, n). If x \u2261 d (mod p\u22121), Fermat gives a^{e x} \u2261 a (mod p) "
        "but typically not (mod q), so the gcd is p. That identity also holds for x = dp + k(p\u22121), "
        "which is why exponent blinding is a parser-level countermeasure and not a factoring-level one. "
        "The appendix writes the congruence out.",
    )
    _p(
        pdf,
        "Noisy SPA (E2) models a multiply as a higher amplitude peak (offset 8) plus Gaussian noise. "
        "Hamming weight of the intermediate is stored for plots but is not the distinguisher: random "
        "64-bit weights overlap too much to separate S from M. An early HW-only amplitude had BER "
        "about 0.17 already at sigma = 0. Messerges-style SPA on cards is a multiply peak (extra datapath "
        "activity), not a population difference in Hamming weight. The attacker is given sample "
        "alignment (a trigger), as SPA papers assume. A profiled nearest-mean classifier labels each "
        "sample from a training device with known opcodes; the SAM parser then runs on the labels. "
        "Profiling is more power than purely non-profiled SPA, and it is stated as such.",
    )

    _h(pdf, "V. Experimental Setup")
    _p(
        pdf,
        "Seeds {0,1,2,3,4}. Moduli 512 and 1024 bits (Miller-Rabin keygen). Each trial draws a fresh "
        "key and message. Success: (i) recovered integer equals dp; (ii) gcd returns p or q. Software: "
        "Python 3.10+, NumPy, Matplotlib. Reproduce: python -m experiments.run_all --outdir results. "
        "A laptop finishes E1-E4 in under a minute. Key sizes are small enough that the tables are "
        "about the distinguisher, not about Python bigint speed; 2048-bit noiseless opcode SPA would "
        "be the same story at a longer runtime and is omitted from the paper tables.",
    )
    _tbl(
        pdf,
        ["Parameter", "Value"],
        [
            ["Seeds", "{0, 1, 2, 3, 4}"],
            ["Modulus sizes", "512, 1024 bits"],
            ["Public exponent e", "65537"],
            ["Leakage (E1/E3)", "noiseless opcode log {S, M}"],
            ["Leakage (E2)", "M peak offset 8 + Gaussian noise"],
            ["E2 sigma grid", "0, 1, 2, 4, 8, 12, 16, 24"],
            ["HW window", "result mod 2^64"],
            ["Exp.-blind k", "32 random bits, fresh per decrypt"],
            ["Alignment", "given (one sample per operation)"],
            ["SPA target", "p-side CRT exponentiation"],
        ],
        [55, 119],
    )

    _fig(
        pdf,
        "toy_trace.png",
        "Fig. 1. Noiseless opcode trace of SAM on a 8-bit toy exponent 0b10110011. S = square, M = multiply. "
        "The SM / S pattern is the exponent (leading 1 implicit).",
        h=48,
    )

    _h(pdf, "VI. Results")
    _h3(pdf, "A. E1 / E3: noiseless opcode SPA and countermeasures")
    _p(
        pdf,
        "Figure 2 averages seeds and both key sizes. Unprotected CRT+SAM recovers dp and factors n in "
        "every trial (100%). Message blinding matches that: opcode control flow still depends on dp. "
        "Dummy multiply and the Montgomery ladder never match dp (0%). Exponent blinding never matches "
        "the short dp (the parser returns dp'), but gcd on that dp' still factors n in 100% of trials "
        "\u2014 an honest failure of 'blinding' as a complete SPA story if the attacker uses the algebraic "
        "finish rather than asking for the original dp bits.",
    )
    _tbl(
        pdf,
        ["Implementation", "exact dp (512)", "gcd (512)", "exact dp (1024)", "gcd (1024)"],
        [
            ["crt_sam", "1.00", "1.00", "1.00", "1.00"],
            ["crt_msg_blind", "1.00", "1.00", "1.00", "1.00"],
            ["crt_exp_blind", "0.00", "1.00", "0.00", "1.00"],
            ["sam_always", "0.00", "0.00", "0.00", "0.00"],
            ["ladder", "0.00", "0.00", "0.00", "0.00"],
        ],
        [38, 34, 30, 38, 34],
    )
    pdf.set_font("TNRoman", "I", 8.5)
    pdf.set_xy(pdf.l_margin, pdf.get_y() - 1)
    pdf.multi_cell(
        pdf.epw,
        4.0,
        "Table I. E1 means over seeds {0-4}. Exact dp is 1 iff the parser output equals the short CRT "
        "exponent. gcd is 1 iff factor_from_dp returns p or q. Message blinding equals unprotected SAM. "
        "Exponent blinding splits the two metrics.",
    )
    pdf.set_font("TNRoman", "", 10)
    pdf.ln(1.2)
    _fig(
        pdf,
        "e1_spa_success.png",
        "Fig. 2. E1/E3: success rate of exact dp recovery (left) and of gcd factoring with the recovered "
        "exponent (right). Message blinding is not an SPA countermeasure. Exponent blinding hides dp but "
        "not the gcd finish. Dummy multiply and the ladder stop both.",
        h=70,
    )
    _h3(pdf, "B. E2: noise")
    _p(
        pdf,
        "Figure 3 varies \u03c3 on the multiply peak. At \u03c3 \u2264 1 the bit-error rate is 0 and gcd "
        "succeeds on every trial. At \u03c3 = 2 the BER is already 2.4% \u2014 a handful of mislabeled "
        "operations \u2014 which desynchronizes the SAM parser, so exact dp and gcd both drop to 0. The "
        "algebraic finish is brittle: one wrong bit of dp is enough. That is the opposite of DPA, where "
        "more traces average noise away; here SPA is a one-trace control-flow attack that dies as soon "
        "as the opcode string is wrong.",
    )
    _tbl(
        pdf,
        ["sigma", "mean BER", "exact dp", "gcd success"],
        [
            ["0", "0.000", "1.00", "1.00"],
            ["1", "0.000", "1.00", "1.00"],
            ["2", "0.024", "0.00", "0.00"],
            ["4", "0.154", "0.00", "0.00"],
            ["8", "0.337", "0.00", "0.00"],
            ["24", "0.441", "0.00", "0.00"],
        ],
        [30, 48, 48, 48],
    )
    pdf.set_font("TNRoman", "I", 8.5)
    pdf.set_xy(pdf.l_margin, pdf.get_y() - 1)
    pdf.multi_cell(
        pdf.epw,
        4.0,
        "Table II. E2 on 512-bit CRT+SAM, means over five seeds. BER is the fraction of mislabeled "
        "operations under nearest-mean classification. The jump from sigma = 1 to sigma = 2 is the "
        "SPA cliff: a few errors desynchronize the SAM walk.",
    )
    pdf.set_font("TNRoman", "", 10)
    pdf.ln(1.2)
    _fig(
        pdf,
        "e2_noise.png",
        "Fig. 3. E2 on 512-bit CRT+SAM. Multiply-peak SPA with profiled nearest-mean classification. "
        "Factoring tracks exact dp: it stays at 1 until the first bit errors, then collapses.",
        h=70,
    )
    _h3(pdf, "C. E4: CRT vs full RSA")
    _p(
        pdf,
        "Figure 4 times one traced decrypt. At 1024 bits, CRT+SAM is about 2.8 ms versus 7.3 ms for "
        "SAM modulo n, and SPA sees about 510 exponent bits instead of 1022. The shorter exponent is "
        "still enough to factor. CRT is faster and no safer against this distinguisher.",
    )
    _fig(
        pdf,
        "e4_crt_vs_full.png",
        "Fig. 4. E4: traced wall-clock (left) and exponent bits offered to SPA (right). CRT is faster "
        "and leaks a shorter exponent that still factors n.",
        h=68,
    )
    _p(
        pdf,
        "Failure cases (observed). (i) Hamming-weight leakage alone does not separate S from M; an "
        "early E2 draft with HW-only amplitude had BER 0.17 already at \u03c3 = 0. (ii) Message blinding "
        "looks like a countermeasure in a DPA checklist and does nothing to opcode SPA. (iii) Exponent "
        "blinding of the form dp + k(p\u22121) is not a gcd countermeasure. (iv) The noisy attacker is "
        "given alignment; without a trigger the parser is not specified.",
    )

    _h(pdf, "VII. Limitations")
    _p(
        pdf,
        "The detector is a simulated peak, not a probe on a die. There is no OS jitter, no compiler, "
        "no Montgomery modular multiplier extra-reduction leak, and no DPA. We do not attack OpenSSL, "
        "a YubiKey, or anyone's smart card. Key sizes stop at 1024 bits for the tables; 2048 would not "
        "change the noiseless opcode story. Scaling to a real trace would need a trigger, a device, "
        "and a different paper. The noisy attacker is given operation boundaries; a real capture would "
        "have to segment the trace first, and that problem is not solved here. Dummy multiply in "
        "software is not the same as a constant-time hardware multiplier that always consumes the same "
        "energy; we only claim that the opcode string no longer equals dp. Message blinding as "
        "implemented randomizes the base before CRT; some cards blind after the reduction mod p, which "
        "does not change the opcode conclusion. Exponent blinding uses a 32-bit k; a tiny k would "
        "still hide dp from exact match while remaining congruent modulo (p-1), so the gcd finish "
        "would still work.",
    )

    _h(pdf, "VIII. Conclusion")
    _p(
        pdf,
        "A single simulated SPA trace of unprotected RSA-CRT recovered dp and factored 1024-bit n in "
        "every trial; message blinding did not stop that distinguisher; dummy multiply and a Montgomery "
        "ladder did; exponent blinding hid dp but not the gcd finish. The implementation, seeds, CSVs, "
        "and figures are public.",
    )

    _h(pdf, "Appendix: why gcd(a^{e dp} \u2212 a, n) is p")
    _p(
        pdf,
        "Write edp = 1 + t(p\u22121) because dp = d mod (p\u22121) and ed \u2261 1 (mod p\u22121). Then "
        "a^{e dp} = a \u00b7 (a^{p\u22121})^t \u2261 a \u00b7 1^t \u2261 a (mod p) for gcd(a,p)=1 by Fermat. "
        "The same exponent is essentially random modulo (q-1), so a^{e dp} is not congruent to a (mod q) except with "
        "negligible probability. Therefore p divides a^{e dp}\u2212a and q usually does not, and the gcd "
        "with n is p. Replacing dp by dp + k(p\u22121) does not change the residue modulo (p\u22121), so "
        "the same argument applies to exponent blinding. That is why E3 reports gcd success 1.0 for "
        "crt_exp_blind even though the recovered integer is not dp. Stopping SPA at the parser "
        "(dummy multiply, ladder) is what actually prevents the finish: the parser never outputs an "
        "integer congruent to d modulo p\u22121.",
    )
    _p(
        pdf,
        "A 16-bit toy check is in tests/: generate_rsa(64) is too small for 65537 sometimes skipped "
        "by the coprime check; 96-bit fixtures in the unit tests recover dp exactly from a noiseless "
        "trace and factor n in one gcd. Those tests are the contract that E1's 512/1024-bit tables "
        "are the same algorithm, not a different attack.",
    )
    _p(
        pdf,
        "Reproducibility. python -m experiments.run_all --outdir results writes results/e1.csv through "
        "e4.csv, results/headline.json, and figures/*.pdf. The default seed list is 0..4. Unit tests "
        "in tests/test_crypto.py check: CRT round-trip equals pow(c,d,n); noiseless parse_sam equals "
        "dp; factor_from_dp returns p or q; ladder opcode length is independent of the exponent's "
        "Hamming weight; dummy-multiply opcode length is 2*(bitlen-1). Blinding randomness comes from "
        "NumPy generators keyed by the experiment seed. Private keys are not shipped; they are generated "
        "per run. A 96-bit fixture is generated inside the tests, not stored.",
    )

    _h(pdf, "References")
    refs = [
        "[1] T. S. Messerges, E. A. Dabbish, and R. H. Sloan, \u201cInvestigations of power analysis attacks on smartcards,\u201d in Proc. USENIX Workshop on Smartcard Technology, 1999.",
        "[2] P. Kocher, J. Jaffe, and B. Jun, \u201cDifferential power analysis,\u201d in Proc. CRYPTO, 1999, pp. 388\u2013397.",
        "[3] J.-S. Coron, \u201cResistance against differential power analysis for elliptic curve cryptosystems,\u201d in Proc. CHES, 1999, pp. 292\u2013302.",
        "[4] D. Boneh, R. A. DeMillo, and R. J. Lipton, \u201cOn the importance of checking cryptographic protocols for faults,\u201d in Proc. EUROCRYPT, 1997, pp. 37\u201351.",
        "[5] P. L. Montgomery, \u201cSpeeding the Pollard and elliptic curve methods of factorization,\u201d Math. Comp., vol. 48, no. 177, pp. 243\u2013264, 1987.",
        "[6] P. Kocher, \u201cTiming attacks on implementations of Diffie\u2013Hellman, RSA, DSS, and other systems,\u201d in Proc. CRYPTO, 1996, pp. 104\u2013113.",
    ]
    pdf.set_font("TNRoman", "", 9.5)
    for r in refs:
        pdf.set_xy(pdf.l_margin, pdf.get_y())
        pdf.multi_cell(pdf.epw, 4.6, r)
        pdf.ln(0.6)

    out = HERE / "report.pdf"
    pdf.output(str(out))
    return out


def build_poster() -> Path:
    pdf = _MC(orientation="L", format="A4", unit="mm")
    pdf.set_auto_page_break(auto=False, margin=8)
    _register(pdf)
    pdf.add_page()
    pdf.set_fill_color(0, 51, 102)
    pdf.rect(0, 0, 297, 22, "F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_xy(8, 4)
    pdf.set_font("TNRoman", "B", 16)
    pdf.cell(210, 8, "One simulated trace is enough \u2014 until the control flow is constant")
    pdf.set_xy(8, 13)
    pdf.set_font("TNRoman", "", 11)
    pdf.cell(210, 6, "SPA of textbook RSA-CRT, and which countermeasures actually stop it")
    pdf.set_xy(215, 4)
    pdf.set_font("TNRoman", "", 9)
    pdf.multi_cell(
        75,
        4.5,
        "Parniyan Malekzadeh Varnousfaderani\nIsfahan University of Technology\nCHES / COSADE student poster",
        align="R",
    )
    pdf.set_text_color(0, 0, 0)
    pdf.set_fill_color(232, 241, 250)
    pdf.rect(0, 22, 297, 14, "F")
    pdf.set_xy(8, 23.5)
    pdf.set_font("TNRoman", "", 10)
    pdf.multi_cell(
        280,
        4.3,
        "Takeaway. A single noiseless SPA trace of unprotected RSA-CRT recovered dp on 100% of 1024-bit "
        "trials and factored n via gcd. Dummy multiply and a Montgomery ladder: 0%. Message blinding still "
        "leaked dp. Exponent blinding hid dp but the recovered dp' still factored n.",
    )
    y0 = 40
    col_w = 90
    gap = 5
    xs = [8, 8 + col_w + gap, 8 + 2 * (col_w + gap)]

    def col_title(x, y, t):
        pdf.set_xy(x, y)
        pdf.set_font("TNRoman", "B", 12)
        pdf.set_text_color(0, 51, 102)
        pdf.cell(col_w, 6, t)
        pdf.set_draw_color(0, 51, 102)
        pdf.line(x, y + 6.5, x + col_w, y + 6.5)
        pdf.set_text_color(0, 0, 0)
        return y + 8

    x = xs[0]
    y = col_title(x, y0, "Attack")
    pdf.set_xy(x, y)
    pdf.set_font("TNRoman", "", 9)
    pdf.multi_cell(
        col_w,
        4.0,
        "CRT decrypt: two half-size SAM exponentiations. Opcode SPA: S then optional M recovers dp "
        "(leading 1 implicit). Finish: gcd(a^{e dp} \u2212 a, n) = p.\n\n"
        "Simulated traces only. Not ChipWhisperer, not OpenSSL, not a new SPA. "
        "Messerges 1999 / Coron 1999 implemented and tabulated.",
    )
    y = pdf.get_y() + 3
    y = col_title(x, y, "Countermeasures")
    pdf.set_xy(x, y)
    pdf.set_font("TNRoman", "", 9)
    pdf.multi_cell(
        col_w,
        4.0,
        "SAM-always (dummy M): parser sees all 1s.\n"
        "Montgomery ladder: constant SM.\n"
        "Message blinding: randomizes the base \u2014 opcode SPA still gets dp.\n"
        "Exponent blinding dp' = dp + k(p\u22121): parser gets dp', gcd still works.",
    )

    x = xs[1]
    y = col_title(x, y0, "E1 / E3 \u2014 success")
    pdf.image(str(FIG / "e1_spa_success.png"), x=x, y=y, w=col_w, h=50)
    y = y + 52
    pdf.set_xy(x, y)
    pdf.set_font("TNRoman", "", 8.5)
    pdf.multi_cell(col_w, 3.8, "Left: exact dp. Right: gcd factors n. Seeds {0\u20134}, 512 and 1024 bits.")
    y = pdf.get_y() + 2
    y = col_title(x, y, "E2 \u2014 noise")
    pdf.image(str(FIG / "e2_noise.png"), x=x, y=y, w=col_w, h=42)
    y = y + 44
    pdf.set_xy(x, y)
    pdf.set_font("TNRoman", "", 8.5)
    pdf.multi_cell(col_w, 3.8, "Multiply-peak + Gaussian. One bit error kills the gcd finish (\u03c3 = 2).")

    x = xs[2]
    y = col_title(x, y0, "Headline")
    pdf.set_xy(x, y)
    pdf.set_font("TNRoman", "B", 26)
    pdf.set_text_color(0, 51, 102)
    pdf.cell(col_w, 12, "100%")
    pdf.set_text_color(0, 0, 0)
    y += 12
    pdf.set_xy(x, y)
    pdf.set_font("TNRoman", "", 9)
    pdf.multi_cell(
        col_w,
        4.0,
        "noiseless SPA recovers dp and factors 1024-bit n (CRT+SAM)\n"
        "ladder / dummy: 0% exact dp\n"
        "msg blind: 100% leak  \u00b7  exp blind: gcd still 100%",
    )
    y = pdf.get_y() + 3
    y = col_title(x, y, "E4 \u2014 CRT vs full")
    pdf.image(str(FIG / "e4_crt_vs_full.png"), x=x, y=y, w=col_w, h=42)
    y = y + 44
    pdf.set_xy(x, y)
    pdf.set_font("TNRoman", "", 8.5)
    pdf.multi_cell(
        col_w,
        3.8,
        "CRT is faster (~2.8 vs 7.3 ms at 1024) and leaks a shorter exponent that still factors n.",
    )
    y = pdf.get_y() + 2
    y = col_title(x, y, "Limits")
    pdf.set_xy(x, y)
    pdf.set_font("TNRoman", "", 9)
    pdf.multi_cell(
        col_w,
        4.0,
        "Not a probe. Alignment given. No DPA, no real tokens. FOC/TA is background.",
    )

    pdf.set_xy(8, 200)
    pdf.set_font("TNRoman", "", 8)
    pdf.set_text_color(70, 70, 70)
    pdf.multi_cell(
        280,
        4,
        "github.com/parmalvar/RSA-CRT-SPA   \u00b7   Cite Messerges 1999, Kocher 1999, Coron 1999   \u00b7   "
        "Reproduce: python -m experiments.run_all --outdir results",
    )
    out = HERE / "poster.pdf"
    pdf.output(str(out))
    return out


def main() -> None:
    r = build_report()
    p = build_poster()
    from pypdf import PdfReader

    print(f"report {r} pages={len(PdfReader(str(r)).pages)}")
    print(f"poster {p} pages={len(PdfReader(str(p)).pages)}")


if __name__ == "__main__":
    main()
