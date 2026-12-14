"""Zero-dependency bit-exact mulberry32 PRNG matching ai-jam-sessions scripts/p6-stats.ts."""

from __future__ import annotations

import math
from typing import Sequence, TypeVar

T = TypeVar("T")


class Mulberry32:
    """Deterministic 32-bit PRNG with bit-exact parity across Python and TypeScript/JS."""

    def __init__(self, seed: int = 20261214) -> None:
        self.state = seed & 0xFFFFFFFF

    def random(self) -> float:
        """Return a float in [0.0, 1.0) identical to JS mulberry32."""
        self.state = (self.state + 0x6D2B79F5) & 0xFFFFFFFF
        t = self.state
        # JS Math.imul(a, b) is signed 32-bit wrap multiplication — identical mod 2^32
        t = ((t ^ (t >> 15)) * (t | 1)) & 0xFFFFFFFF
        t = (t + (((t ^ (t >> 7)) * (t | 61)) & 0xFFFFFFFF)) ^ t
        t &= 0xFFFFFFFF
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296.0

    def uniform(self, a: float, b: float) -> float:
        return a + (b - a) * self.random()

    def randint(self, a: int, b: int) -> int:
        """Inclusive integer in [a, b]."""
        return a + int(self.random() * (b - a + 1))

    def normal(self, mean: float = 0.0, std: float = 1.0) -> float:
        """Deterministic Box-Muller normal sample."""
        u1 = max(1e-12, self.random())
        u2 = self.random()
        z0 = math.sqrt(-2.0 * math.log(u1)) * math.cos(2.0 * math.pi * u2)
        return mean + std * z0

    def choice(self, seq: Sequence[T]) -> T:
        if not seq:
            raise ValueError("Cannot choose from an empty sequence")
        idx = min(len(seq) - 1, int(self.random() * len(seq)))
        return seq[idx]

    def weighted_choice(self, items: Sequence[T], weights: Sequence[float]) -> T:
        if not items or len(items) != len(weights):
            raise ValueError("Items and weights must be non-empty and equal length")
        total = sum(max(0.0, w) for w in weights)
        if total <= 0.0:
            return items[0]
        r = self.random() * total
        acc = 0.0
        for item, w in zip(items, weights):
            acc += max(0.0, w)
            if r <= acc:
                return item
        return items[-1]
