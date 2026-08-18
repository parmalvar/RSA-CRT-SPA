"""Trace buffer: opcode log plus a Messerges-style amplitude / Hamming-weight sample."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

HW_WINDOW = 64
# Extra amplitude on a multiply relative to a square (SPA distinguisher).
MULT_OFFSET = 8.0


@dataclass
class Sample:
    opcode: str  # "S" or "M"
    hw: float
    amplitude: float


@dataclass
class Trace:
    """Collect one event per modular square / multiply.

    ``amplitude`` is HW of the low ``HW_WINDOW`` bits plus ``MULT_OFFSET`` on
    multiplies, plus optional Gaussian noise. Opcode labels are the noiseless
    ground truth; the attacker in E1 sees them, in E2 sees only amplitudes.
    """

    rng: np.random.Generator | None = None
    sigma: float = 0.0
    samples: list[Sample] = field(default_factory=list)

    def emit(self, opcode: str, value: int) -> None:
        hw = float((value & ((1 << HW_WINDOW) - 1)).bit_count())
        # SPA amplitude: multiply is a higher peak (Messerges), plus noise.
        # HW is stored for plots but is not the distinguisher — random 64-bit
        # weights overlap too much to separate S from M on their own.
        amp = MULT_OFFSET if opcode == "M" else 0.0
        if self.sigma > 0 and self.rng is not None:
            amp = float(amp + self.rng.normal(0.0, self.sigma))
        else:
            amp = float(amp)
        self.samples.append(Sample(opcode=opcode, hw=hw, amplitude=amp))

    @property
    def opcodes(self) -> list[str]:
        return [s.opcode for s in self.samples]

    @property
    def amplitudes(self) -> np.ndarray:
        return np.array([s.amplitude for s in self.samples], dtype=float)
