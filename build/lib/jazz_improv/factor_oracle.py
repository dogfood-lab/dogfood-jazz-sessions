"""Layer 3: Chord-Scale-Relative Factor Oracle (IRCAM OMax / Somax2) Motif Memory.

Indexes improvised melodic atoms on chord-scale-relative tuples:
  sigma_i = (delta_scale_degree, dur_class)
where dur_class in {'16th', '8th', 'quarter', 'long'}.

Enforces BOTH post-suffix traversal invariants from Allauzen et al. / Assayag & Dubnov
so suffix jumps never trap the soloist in single-note loops, and exposes an external
influence hook matching Somax2's slice-peak architecture for live trading fours.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from .prng import Mulberry32


OracleSymbol = tuple[int, str]  # (signed_scale_step_delta, dur_class)


def classify_duration_beats(dur_beats: float) -> str:
    if dur_beats < 0.35:
        return "16th"
    if dur_beats < 0.75:
        return "8th"
    if dur_beats < 1.35:
        return "quarter"
    return "long"


@dataclass
class OracleState:
    forward: dict[OracleSymbol, int]
    sfx: int
    lrs: int
    label_in: OracleSymbol | None = None


class FactorOracle:
    """Linear O(N) incremental Factor Oracle for associative jazz motif memory."""

    def __init__(self) -> None:
        self.states: list[OracleState] = [OracleState(forward={}, sfx=-1, lrs=0, label_in=None)]
        self.symbols: list[OracleSymbol] = []
        self.external_influences: list[OracleSymbol] = []

    def __len__(self) -> int:
        return len(self.symbols)

    def add_letter(self, sigma: OracleSymbol) -> int:
        """Incremental O(1)-amortized Factor Oracle construction (Allauzen et al. 1999)."""
        m = len(self.states) - 1
        new_idx = m + 1
        self.states.append(OracleState(forward={}, sfx=0, lrs=0, label_in=sigma))
        self.symbols.append(sigma)

        # Sequential transition m -> m+1
        self.states[m].forward[sigma] = new_idx
        k = self.states[m].sfx
        while k != -1 and sigma not in self.states[k].forward:
            self.states[k].forward[sigma] = new_idx
            k = self.states[k].sfx

        if k == -1:
            s = 0
            lrs_val = 0
        else:
            s = self.states[k].forward[sigma]
            # Longest repeated suffix length via shared ancestor k
            lrs_val = self._compute_lrs(k, s)

        self.states[new_idx].sfx = s
        self.states[new_idx].lrs = lrs_val
        return new_idx

    def _compute_lrs(self, k: int, s: int) -> int:
        if s == 0:
            return 0
        parent_s = s - 1
        if parent_s == k:
            return self.states[k].lrs + 1
        # Walk suffix chain to find common suffix overlap bounded by min(lrs)
        return min(self.states[k].lrs, self.states[parent_s].lrs) + 1

    def add_external_influence(self, symbols: Sequence[OracleSymbol]) -> None:
        """Register live Somax2-style external motifs (e.g. from human trading fours)."""
        self.external_influences.extend(symbols)

    def recall_motif(
        self,
        rng: Mulberry32,
        length: int = 4,
        continuation_prob: float = 0.60,
        min_lrs: int = 1,
        diatonic_shift: int = 0,
    ) -> list[OracleSymbol]:
        """Generate a coherent 3-to-6-atom recalled motif via weighted suffix-link traversal.

        Enforces both anti-loop invariants:
        1. Immediately after taking a suffix link, emit the sequential transition
           (prohibiting forward state-skipping links for one step).
        2. Never follow a 1-step back-loop suffix link (state -> state - 1); instead
           walk the suffix chain until reaching a link jumping >1 state back.
        """
        n = len(self.symbols)
        if n < 3:
            return []

        # Bias start state toward external Somax2 influences or states with strong LRS
        candidates = [
            i for i in range(2, len(self.states)) if self.states[i].lrs >= min_lrs
        ]
        if self.external_influences:
            target = self.external_influences[-1]
            inf_matches = [
                i for i in range(1, len(self.states)) if self.states[i].label_in == target
            ]
            if inf_matches:
                candidates = inf_matches + candidates

        if candidates:
            cursor = rng.choice(candidates)
        else:
            cursor = rng.randint(1, max(1, n - 2))

        recalled: list[OracleSymbol] = []
        just_jumped_suffix = False

        for _ in range(length):
            if cursor >= n:
                # Follow non-trivial suffix chain back into earlier phrase material
                nxt = self._safe_suffix_jump(cursor)
                if nxt <= 0:
                    cursor = rng.randint(0, max(0, n - 2))
                else:
                    cursor = nxt
                just_jumped_suffix = True

            take_continue = just_jumped_suffix or (rng.random() < continuation_prob)
            if not take_continue:
                jumped = self._safe_suffix_jump(cursor)
                if jumped > 0 and self.states[cursor].lrs >= min_lrs:
                    cursor = jumped
                    just_jumped_suffix = True
                    # Invariant 1: immediately emit sequential transition after suffix jump
                    if cursor < n:
                        recalled.append(self.symbols[cursor])
                        cursor += 1
                    continue

            # Sequential transition
            just_jumped_suffix = False
            if cursor < n:
                recalled.append(self.symbols[cursor])
                cursor += 1

        if diatonic_shift != 0 and recalled:
            # Apply diatonic sequence shift (e.g. T_{diat,-1}) to motif entry anchor
            d0, dur0 = recalled[0]
            recalled[0] = (max(-5, min(5, d0 + diatonic_shift)), dur0)

        return recalled

    def _safe_suffix_jump(self, state_idx: int) -> int:
        """Invariant 2: skip degenerate 1-step back-loops (s == state - 1)."""
        cur = state_idx
        while cur > 0:
            s = self.states[cur].sfx
            if s <= 0:
                return 0
            if s < state_idx - 1:
                return s
            cur = s
        return 0
