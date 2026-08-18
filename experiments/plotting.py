"""IEEE-ish vector figures for E1–E4 plus a toy opcode trace."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

COLORS = {
    "crt_sam": "#0072B2",
    "crt_msg_blind": "#E69F00",
    "crt_exp_blind": "#009E73",
    "sam_always": "#CC79A7",
    "ladder": "#D55E00",
    "full_sam": "#56B4E9",
}


def _style() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.size": 10,
            "axes.labelsize": 11,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )


def _savefig(fig, path: Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, bbox_inches="tight")
    fig.savefig(path.with_suffix(".png"), dpi=200, bbox_inches="tight")
    plt.close(fig)


def plot_toy_trace(opcodes: list[str], exponent: int, path: Path) -> None:
    _style()
    fig, ax = plt.subplots(figsize=(7.2, 2.2))
    ys = [1.0 if op == "M" else 0.35 for op in opcodes]
    ax.bar(range(len(opcodes)), ys, color=["#D55E00" if op == "M" else "#0072B2" for op in opcodes], width=0.9)
    ax.set_xticks(range(len(opcodes)))
    ax.set_xticklabels(opcodes, fontsize=8)
    ax.set_yticks([0.35, 1.0])
    ax.set_yticklabels(["S", "M"])
    ax.set_xlabel("operation index")
    ax.set_title(f"noiseless opcode trace, exponent {exponent} = {bin(exponent)}")
    fig.tight_layout()
    _savefig(fig, path)


def plot_e1(rows: list[dict], path: Path) -> None:
    _style()
    impls = ["crt_sam", "crt_msg_blind", "crt_exp_blind", "sam_always", "ladder"]
    labels = {
        "crt_sam": "CRT+SAM",
        "crt_msg_blind": "msg blind",
        "crt_exp_blind": "exp blind",
        "sam_always": "SAM-always",
        "ladder": "ladder",
    }
    sizes = sorted({int(r["n_bits"]) for r in rows})
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.2), sharey=True)
    x = np.arange(len(impls))
    for ax, bits, metric, title in (
        (axes[0], sizes[0] if sizes else 512, "spa_exact_dp", r"exact $d_p$ recovered"),
        (axes[1], sizes[0] if sizes else 512, "gcd_ok", r"gcd factors $n$"),
    ):
        # use all sizes averaged if multiple
        means = []
        for impl in impls:
            vals = [float(r[metric]) for r in rows if r["impl"] == impl]
            means.append(float(np.mean(vals)) if vals else 0.0)
        ax.bar(x, means, color=[COLORS[i] for i in impls])
        ax.set_xticks(x)
        ax.set_xticklabels([labels[i] for i in impls], rotation=25, ha="right", fontsize=8)
        ax.set_ylim(0, 1.05)
        ax.set_ylabel("success rate")
        ax.set_title(title)
        ax.grid(True, axis="y", alpha=0.25)
    fig.tight_layout()
    _savefig(fig, path)


def plot_e2(rows: list[dict], path: Path) -> None:
    _style()
    fig, ax = plt.subplots(figsize=(5.8, 3.4))
    by_sigma: dict[float, list] = defaultdict(list)
    by_sigma_gcd: dict[float, list] = defaultdict(list)
    by_sigma_ber: dict[float, list] = defaultdict(list)
    for r in rows:
        s = float(r["sigma"])
        by_sigma[s].append(float(r["spa_exact_dp"]))
        by_sigma_gcd[s].append(float(r["gcd_ok"]))
        by_sigma_ber[s].append(float(r["ber"]))
    xs = sorted(by_sigma)
    ax.plot(xs, [np.mean(by_sigma[s]) for s in xs], "o-", color=COLORS["crt_sam"], label="exact $d_p$", lw=1.8)
    ax.plot(xs, [np.mean(by_sigma_gcd[s]) for s in xs], "s--", color=COLORS["crt_exp_blind"], label="gcd factors $n$", lw=1.8)
    ax.plot(xs, [np.mean(by_sigma_ber[s]) for s in xs], "^:", color=COLORS["ladder"], label="bit-error rate", lw=1.8)
    ax.set_xlabel(r"amplitude noise $\sigma$")
    ax.set_ylabel("rate")
    ax.set_ylim(-0.05, 1.05)
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=False)
    ax.set_title("CRT+SAM, noisy SPA (aligned samples)")
    fig.tight_layout()
    _savefig(fig, path)


def plot_e3(rows: list[dict], path: Path) -> None:
    # same as E1 but keep a dedicated filename; reuse plot_e1
    plot_e1(rows, path)


def plot_e4(rows: list[dict], path: Path) -> None:
    _style()
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.2))
    impls = ["full_sam", "crt_sam"]
    labels = {"full_sam": "full SAM", "crt_sam": "CRT+SAM"}
    sizes = sorted({int(r["n_bits"]) for r in rows})
    x = np.arange(len(sizes))
    width = 0.36
    for i, impl in enumerate(impls):
        times, bits = [], []
        for nb in sizes:
            tvals = [float(r["ms"]) for r in rows if r["impl"] == impl and int(r["n_bits"]) == nb]
            bvals = [float(r["bits_leaked"]) for r in rows if r["impl"] == impl and int(r["n_bits"]) == nb]
            times.append(float(np.mean(tvals)) if tvals else 0.0)
            bits.append(float(np.mean(bvals)) if bvals else 0.0)
        axes[0].bar(x + (i - 0.5) * width, times, width, color=COLORS[impl], label=labels[impl])
        axes[1].bar(x + (i - 0.5) * width, bits, width, color=COLORS[impl], label=labels[impl])
    axes[0].set_xticks(x)
    axes[0].set_xticklabels([str(s) for s in sizes])
    axes[0].set_xlabel("modulus bits")
    axes[0].set_ylabel("decrypt time (ms)")
    axes[0].set_title("wall-clock (traced)")
    axes[0].legend(frameon=False, fontsize=8)
    axes[0].grid(True, axis="y", alpha=0.25)
    axes[1].set_xticks(x)
    axes[1].set_xticklabels([str(s) for s in sizes])
    axes[1].set_xlabel("modulus bits")
    axes[1].set_ylabel("exponent bits in the traced SAM")
    axes[1].set_title("bits offered to SPA")
    axes[1].legend(frameon=False, fontsize=8)
    axes[1].grid(True, axis="y", alpha=0.25)
    fig.tight_layout()
    _savefig(fig, path)
