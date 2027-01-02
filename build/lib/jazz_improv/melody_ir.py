"""Layer 2: Two-Pass Melodic Syntax, Scale-Aware Bebop Enclosures,
Schellenberg Two-Factor I-R Contour, Frieler-Zaddach 30% Tessitura Boundary,
and Layer-3 Factor Oracle Motif Recall.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Sequence

from .factor_oracle import FactorOracle, classify_duration_beats
from .harmony_viterbi import ChordSymbol, SymbolicNote
from .prng import Mulberry32
from .rhythm_euclid import PhraseSpan


@dataclass(frozen=True)
class SoloNoteEvent:
    """Annotated solo note carrying Layer-2/3/5 structural metadata for empirical dynamics."""

    start_beat: float
    duration_beat: float
    midi: int
    chord_idx: int
    phrase_idx: int
    is_phrase_start: bool
    is_phrase_end: bool
    is_enclosure_approach: bool
    is_strong_target: bool
    is_syncopated_hold: bool
    prev_leap_semitones: int
    is_motif_recall: bool


def scale_aware_enclosure(
    target_midi: int,
    chord: ChordSymbol,
    length: int,
    rng: Mulberry32,
) -> list[int]:
    """Compute a 3-note or 4-note scale-aware bebop enclosure converging onto `target_midi`.

    Fixes the hardcoded <T+2, T-1, T> non-diatonic clash on major 3rds / major 7ths:
      U_scale(T) = lowest pitch strictly above T in the active chord-scale (T+1 or T+2)
      L_chrom(T) = T - 1
    Returns ONLY the approach pitches preceding T (2 pitches for 3-note, 3 for 4-note).
    """
    scale_pcs = chord.scale_pcs
    # Lowest pitch strictly above target in active chord-scale
    u_scale = target_midi + 1 if ((target_midi + 1) % 12) in scale_pcs else target_midi + 2
    l_chrom = target_midi - 1

    if length <= 3:
        # 3-note enclosure: <U_scale(T), T-1, T>
        return [u_scale, l_chrom]

    # 4-note double chromatic enclosure
    if u_scale == target_midi + 2:
        if rng.random() < 0.65:
            # Descending upper chromatic: <T+2, T+1, T-1, T>
            return [target_midi + 2, target_midi + 1, l_chrom]
        # Oscillating enclosure: <T+2, T-1, T+1, T>
        return [target_midi + 2, l_chrom, target_midi + 1]
    # When U_scale(T) == T + 1 (e.g. M3 of Fmaj7 -> Bb4), shift double-chromatic below: <T+1, T-2, T-1, T>
    return [target_midi + 1, target_midi - 2, l_chrom]


def schellenberg_reversal(p_prev2: int | None, p_prev1: int, p_cand: int) -> float:
    """E. Glenn Schellenberg (1997) simplified Pitch Reversal: R_dir + R_ret in [-1, 2.5]."""
    if p_prev2 is None:
        return 0.0
    i1 = p_prev1 - p_prev2
    i2 = p_cand - p_prev1
    # Direction reversal around the 6-semitone tritone leap threshold
    if abs(i1) < 6:
        r_dir = 0.0
    elif i2 == 0 or (i1 * i2) < 0:
        r_dir = 1.0
    else:
        r_dir = -1.0
    # Registral return within <= 2 semitones of penultimate pitch
    r_ret = 1.5 if ((i1 * i2) < 0 and abs(p_cand - p_prev2) <= 2) else 0.0
    return r_dir + r_ret


def tessitura_boundary_penalty(p_prev: int, p_cand: int, p_min: int, p_max: int) -> float:
    """Frieler & Zaddach (2022) 30% pitch-range boundary restoring penalty."""
    span = max(1, p_max - p_min)
    low_edge = p_min + 0.30 * span
    high_edge = p_max - 0.30 * span
    if p_prev >= high_edge and p_cand > p_prev:
        return float(p_cand - p_prev) * (1.0 + (p_prev - high_edge) / (0.30 * span))
    if p_prev <= low_edge and p_cand < p_prev:
        return float(p_prev - p_cand) * (1.0 + (low_edge - p_prev) / (0.30 * span))
    return 0.0


def _pick_strong_target(
    chord: ChordSymbol,
    cursor: int,
    p_min: int,
    p_max: int,
    rng: Mulberry32,
) -> int:
    """Select strong-beat harmonic anchor: guide tones G_q (0.65) or available tensions T_q (0.35)."""
    use_guide = rng.random() < 0.65
    primary_pcs = chord.guide_pcs if use_guide else chord.tension_pcs
    fallback_pcs = chord.chord_pcs | chord.tension_pcs
    cands = [p for p in range(p_min, p_max + 1) if (p % 12) in primary_pcs]
    if not cands:
        cands = [p for p in range(p_min, p_max + 1) if (p % 12) in fallback_pcs]
    # Prefer anchors near the melodic cursor without locking rigidly to unison repeats
    scored = sorted(cands, key=lambda p: (abs(p - cursor), 1 if p == cursor else 0))
    top_k = scored[: min(3, len(scored))]
    weights = [1.0 / (1.0 + 0.35 * abs(p - cursor)) for p in top_k]
    return rng.weighted_choice(top_k, weights)


def _sample_schellenberg_pitch(
    chord: ChordSymbol,
    p_prev2: int | None,
    p_prev1: int,
    p_min: int,
    p_max: int,
    tau: float,
    rng: Mulberry32,
    next_target: int | None = None,
    steps_to_target: int | None = None,
    alpha: float = 0.45,
    beta: float = 0.85,
    gamma: float = 0.30,
) -> int:
    """Boltzmann softmax pitch sampler combining harmonic gravity, Proximity, Reversal & Boundary."""
    # Strictly exclude avoid notes A_q from sustained/eighth-note interior pool!
    cands = chord.scale_pitches_in_range(p_min, p_max, exclude_avoid=True)
    cands = [p for p in cands if abs(p - p_prev1) <= 12]
    if not cands:
        cands = chord.scale_pitches_in_range(p_min, p_max, exclude_avoid=True)

    logits: list[float] = []
    for p in cands:
        pc = p % 12
        if pc in chord.guide_pcs:
            w_harm = 1.65
        elif pc in chord.chord_pcs:
            w_harm = 1.25
        elif pc in chord.tension_pcs:
            w_harm = 1.10
        else:
            w_harm = 0.45
        # Mildly discourage stagnant immediate unison repetition inside a running line
        if p == p_prev1:
            w_harm -= 1.10

        prox = float(abs(p - p_prev1))
        rev = schellenberg_reversal(p_prev2, p_prev1, p)
        bound = tessitura_boundary_penalty(p_prev1, p, p_min, p_max)
        # Gentle melodic pull toward upcoming strong-beat target when within 2-4 steps
        pull = 0.0
        if next_target is not None and steps_to_target is not None and 1 <= steps_to_target <= 4:
            ideal = p_prev1 + (next_target - p_prev1) / (steps_to_target + 1)
            pull = -0.22 * abs(p - ideal)

        score = w_harm - alpha * prox + beta * rev - gamma * bound + pull
        logits.append(score / max(0.2, tau))

    m_log = max(logits)
    weights = [math.exp(x - m_log) for x in logits]
    return rng.weighted_choice(cands, weights)


def _step_on_chord_scale(
    base_pitch: int,
    delta_deg: int,
    chord: ChordSymbol,
    p_min: int,
    p_max: int,
) -> int:
    """Project a chord-scale-relative degree delta onto the active chord-scale (excluding avoid)."""
    scale = chord.scale_pitches_in_range(p_min, p_max, exclude_avoid=True)
    if not scale:
        return max(p_min, min(p_max, base_pitch))
    nearest_idx = min(range(len(scale)), key=lambda i: abs(scale[i] - base_pitch))
    target_idx = max(0, min(len(scale) - 1, nearest_idx + delta_deg))
    return scale[target_idx]


def _scale_degree_delta(prev_pitch: int, cur_pitch: int, chord: ChordSymbol, p_min: int, p_max: int) -> int:
    scale = chord.scale_pitches_in_range(p_min, p_max, exclude_avoid=False)
    if not scale:
        return 0
    i0 = min(range(len(scale)), key=lambda i: abs(scale[i] - prev_pitch))
    i1 = min(range(len(scale)), key=lambda i: abs(scale[i] - cur_pitch))
    return max(-6, min(6, i1 - i0))


def _build_phrase_rhythm_grid(
    phrase: PhraseSpan,
    style: str,
    rng: Mulberry32,
) -> list[tuple[float, float]]:
    """Subdivide a single PhraseSpan into idiomatic rhythmic onset/duration slots."""
    slots: list[tuple[float, float]] = []
    cur = phrase.start_beat
    end = phrase.end_beat

    while cur < end - 0.24:
        rem = end - cur
        in_bar = cur % 4.0
        # Final sustained note of the phrase (>= 1.0 beat on ballad for longmod_abs swell!)
        if rem <= (1.75 if style in ("modal_ballad", "gospel_ballad") else 1.25):
            slots.append((cur, rem))
            break

        if style == "modal_ballad":
            # Lyric 82 BPM rhythm: blend singing quarters, dotted quarters (>500ms!), & flowing eighths
            if in_bar in (0.0, 2.0) and rem >= 2.0 and rng.random() < 0.42:
                dur = rng.choice((1.0, 1.5))
            elif in_bar in (0.5, 2.5) and rem >= 1.5 and rng.random() < 0.35:
                # Syncopated offbeat anticipation held across the next beat (sync1234!)
                dur = 1.0
            else:
                dur = rng.weighted_choice((0.5, 1.0, 1.5), (0.52, 0.32, 0.16))
        elif style == "gospel_ballad":
            # 72 BPM Crescent City gospel-blues phrasing: singing sustained tones + 12/8 swung pickups
            if in_bar in (0.0, 2.0) and rem >= 2.0 and rng.random() < 0.48:
                dur = rng.choice((1.0, 1.5, 2.0)) if rem >= 2.5 else rng.choice((1.0, 1.5))
            elif in_bar in (0.5, 1.5, 2.5, 3.5) and rem >= 1.5 and rng.random() < 0.38:
                dur = 1.0
            else:
                dur = rng.weighted_choice((0.5, 1.0, 1.5), (0.46, 0.34, 0.20))
        elif style == "euclidean_bossa":
            if in_bar in (0.5, 1.5, 2.5, 3.5) and rem >= 1.5 and rng.random() < 0.42:
                dur = 1.0
            else:
                dur = rng.weighted_choice((0.5, 0.75, 1.0, 1.5), (0.48, 0.18, 0.22, 0.12))
        else:  # bebop_swing — predominantly flowing 8th-note line MLUs + syncopated quarter holds
            if in_bar in (0.5, 2.5) and rem >= 1.5 and rng.random() < 0.25:
                dur = 1.0
            else:
                dur = rng.weighted_choice((0.5, 1.0), (0.78, 0.22))

        dur = min(dur, rem)
        # Keep slots cleanly on half-beat / quarter-beat grid
        slots.append((round(cur, 4), round(dur, 4)))
        cur = round(cur + dur, 4)

    return slots


def generate_solo_melody(
    bar_chords: Sequence[ChordSymbol],
    phrases: Sequence[PhraseSpan],
    style: str,
    tau: float,
    enclosure_prob: float,
    motif_recall_prob: float,
    rng: Mulberry32,
    p_min: int | None = None,
    p_max: int | None = None,
    seed_oracle: FactorOracle | None = None,
) -> tuple[list[SoloNoteEvent], FactorOracle]:
    """Run Layer 2 + Layer 3 to generate an expressive multi-chorus solo line."""
    if p_min is None or p_max is None:
        if style == "euclidean_bossa":
            p_min, p_max = 57, 79   # A3..G5 nylon-guitar sweet spot
        elif style == "gospel_ballad":
            p_min, p_max = 60, 84   # C4..C6 warm Crescent City gospel piano register
        elif style == "modal_ballad":
            p_min, p_max = 62, 84   # D4..C6 singing ballad piano register
        else:
            p_min, p_max = 60, 84   # C4..C6 bebop piano/horn register

    oracle = FactorOracle()
    if seed_oracle is not None and len(seed_oracle.symbols) > 0:
        oracle.add_external_influence(seed_oracle.symbols)
    all_events: list[SoloNoteEvent] = []
    n_bars = len(bar_chords)

    # Start gracefully in the sweet upper-middle of the instrument range
    cursor = int(round(p_min + 0.52 * (p_max - p_min)))
    p_prev2: int | None = None
    p_prev1: int = cursor

    fo_cont_prob = {
        "modal_ballad": 0.60,
        "gospel_ballad": 0.64,
        "bebop_swing": 0.65,
        "euclidean_bossa": 0.62,
    }.get(style, 0.62)

    for phrase in phrases:
        slots = _build_phrase_rhythm_grid(phrase, style, rng)
        if not slots:
            continue

        n_slots = len(slots)
        pitches: list[int | None] = [None] * n_slots
        is_target = [False] * n_slots
        is_enclosure = [False] * n_slots
        is_recall = [False] * n_slots

        def chord_at(beat: float) -> tuple[int, ChordSymbol]:
            idx = max(0, min(n_bars - 1, int(beat // 4.0)))
            return idx, bar_chords[idx]

        # ── Pass 1: Place strong-beat harmonic targets (Beats 1 & 3, plus phrase end!) ──
        target_indices: list[int] = []
        for i, (st, dur) in enumerate(slots):
            in_bar = round(st % 4.0, 3)
            # Strong beats (1 or 3), or syncopated anticipation landing across a strong beat, or phrase ending
            is_strong = (in_bar in (0.0, 2.0)) or (i == n_slots - 1)
            if is_strong:
                c_idx, ch = chord_at(st)
                anchor = _pick_strong_target(ch, cursor, p_min, p_max, rng)
                pitches[i] = anchor
                is_target[i] = True
                target_indices.append(i)
                cursor = anchor

        # ── Backward Decoration: Scale-Aware Bebop Enclosures preceding strong targets ──
        for ti in target_indices:
            if ti < 2 or rng.random() >= enclosure_prob:
                continue
            target_pitch = pitches[ti]
            assert target_pitch is not None
            _, ch_t = chord_at(slots[ti][0])

            # Prefer 4-note double chromatic if 3 consecutive eighth slots precede target
            can_4 = (
                ti >= 3
                and pitches[ti - 1] is None
                and pitches[ti - 2] is None
                and pitches[ti - 3] is None
                and abs(slots[ti][0] - slots[ti - 3][0] - 1.5) < 0.08
            )
            can_3 = (
                ti >= 2
                and pitches[ti - 1] is None
                and pitches[ti - 2] is None
                and abs(slots[ti][0] - slots[ti - 2][0] - 1.0) < 0.08
            )
            if can_4 and rng.random() < (0.45 if style == "bebop_swing" else 0.25):
                app = scale_aware_enclosure(target_pitch, ch_t, length=4, rng=rng)
                for off_idx, p_val in enumerate(app):
                    slot_i = ti - 3 + off_idx
                    pitches[slot_i] = max(p_min, min(p_max, p_val))
                    is_enclosure[slot_i] = True
            elif can_3:
                app = scale_aware_enclosure(target_pitch, ch_t, length=3, rng=rng)
                for off_idx, p_val in enumerate(app):
                    slot_i = ti - 2 + off_idx
                    pitches[slot_i] = max(p_min, min(p_max, p_val))
                    is_enclosure[slot_i] = True

        # ── Layer 3: Factor Oracle Associative Motif Recall (from phrase 2 onward) ──
        if len(oracle) >= 5 and rng.random() < motif_recall_prob:
            # Find an open interior stretch of >=3 unassigned slots
            diat_shift = -1 if style == "bebop_swing" else rng.choice((0, -1, 1))
            motif = oracle.recall_motif(
                rng=rng,
                length=min(5, max(3, n_slots - 1)),
                continuation_prob=fo_cont_prob,
                min_lrs=1,
                diatonic_shift=diat_shift,
            )
            run_pitch = p_prev1
            for m_i, (delta_deg, _) in enumerate(motif):
                if m_i >= n_slots:
                    break
                if pitches[m_i] is not None:
                    run_pitch = pitches[m_i]  # Anchor cleanly to pre-scheduled target
                    continue
                _, ch_m = chord_at(slots[m_i][0])
                proj = _step_on_chord_scale(run_pitch, delta_deg, ch_m, p_min, p_max)
                pitches[m_i] = proj
                is_recall[m_i] = True
                run_pitch = proj

        # ── Pass 2: Forward Schellenberg Two-Factor I-R realization for remaining slots ──
        for i, (st, dur) in enumerate(slots):
            c_idx, ch = chord_at(st)
            if pitches[i] is None:
                # Look ahead to next pre-scheduled target/enclosure note for smooth contour pull
                nxt_t = None
                dist_t = None
                for j in range(i + 1, min(n_slots, i + 5)):
                    if pitches[j] is not None:
                        nxt_t = pitches[j]
                        dist_t = j - i
                        break
                pitches[i] = _sample_schellenberg_pitch(
                    chord=ch,
                    p_prev2=p_prev2,
                    p_prev1=p_prev1,
                    p_min=p_min,
                    p_max=p_max,
                    tau=tau,
                    rng=rng,
                    next_target=nxt_t,
                    steps_to_target=dist_t,
                )

            pitch = pitches[i]
            assert pitch is not None

            # Hard structural guard: never let an avoid note sustain >= 1 eighth note on non-enclosure slots
            if not is_enclosure[i] and dur >= 0.5 and (pitch % 12) in ch.avoid_pcs:
                safe = ch.scale_pitches_in_range(p_min, p_max, exclude_avoid=True)
                pitch = min(safe, key=lambda p: abs(p - pitch))
                pitches[i] = pitch

            # Record relative scale-degree atom into Factor Oracle for future self-listening!
            deg_delta = _scale_degree_delta(p_prev1, pitch, ch, p_min, p_max)
            oracle.add_letter((deg_delta, classify_duration_beats(dur)))

            # Syncopation across Beats 1-4 (sync1234): starts on an offbeat and holds past next beat
            in_bar = st % 4.0
            is_offbeat = abs((in_bar % 1.0) - 0.5) < 0.08
            crosses_beat = math.floor(st + dur - 1e-4) > math.floor(st)
            is_sync_hold = is_offbeat and crosses_beat

            prev_leap = abs(pitch - p_prev1) if (i > 0 or all_events) else 0
            all_events.append(
                SoloNoteEvent(
                    start_beat=st,
                    duration_beat=dur,
                    midi=pitch,
                    chord_idx=c_idx,
                    phrase_idx=phrase.phrase_idx,
                    is_phrase_start=(i == 0),
                    is_phrase_end=(i == n_slots - 1),
                    is_enclosure_approach=is_enclosure[i],
                    is_strong_target=is_target[i],
                    is_syncopated_hold=is_sync_hold,
                    prev_leap_semitones=prev_leap,
                    is_motif_recall=is_recall[i],
                )
            )
            p_prev2 = p_prev1
            p_prev1 = pitch
            cursor = pitch

    # Final lyrical resolution onto tonic / 5th of chord 0 at the end of the last chorus
    final_ch = bar_chords[0]
    res_pcs = frozenset({final_ch.root_pc, (final_ch.root_pc + 7) % 12}) | final_ch.guide_pcs
    res_cands = [p for p in range(p_min, p_max + 1) if (p % 12) in res_pcs]
    final_p = min(res_cands, key=lambda p: abs(p - p_prev1))
    all_events.append(
        SoloNoteEvent(
            start_beat=n_bars * 4.0,
            duration_beat=3.2,
            midi=final_p,
            chord_idx=0,
            phrase_idx=len(phrases),
            is_phrase_start=False,
            is_phrase_end=True,
            is_enclosure_approach=False,
            is_strong_target=True,
            is_syncopated_hold=False,
            prev_leap_semitones=abs(final_p - p_prev1),
            is_motif_recall=False,
        )
    )
    return all_events, oracle
