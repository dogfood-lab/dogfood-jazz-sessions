"""Layer 4: Rotated Bjorklund Euclidean Claves, WJD Phrase/Rest Breathing Envelope,
Interactive Comping Scheduler, and Style-Aware Jazz Drum Track Generator.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from .harmony_viterbi import SymbolicNote
from .prng import Mulberry32


# GM Percussion MIDI pitches (channel 9)
GM_KICK = 36
GM_SIDE_STICK = 37
GM_BRUSH_TAP = 38
GM_SNARE_STICK = 39
GM_BRUSH_SWISH = 40
GM_HIHAT_PEDAL = 44
GM_RIDE_PING = 51
GM_RIDE_BELL = 53


def bjorklund(k: int, n: int, onset_rotation: int = 0) -> list[int]:
    """Compute Toussaint / Bjorklund Euclidean rhythm E(k, n) with cyclic onset rotation.

    `onset_rotation` shifts the bitstring cyclically so that the `onset_rotation`-th
    active onset (0-indexed) lands on step 0 (Beat 1). For example:
      bjorklund(3, 8, onset_rotation=0) -> [1, 0, 0, 1, 0, 0, 1, 0]  (Tresillo)
      bjorklund(5, 16, onset_rotation=2) -> [1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 1, 0, 0, 1, 0, 0]
        which is the canonical (3, 3, 4, 3, 3) bossa nova clave (3rd active onset rotated to step 0).
    """
    if n <= 0:
        raise ValueError("n must be positive")
    if k <= 0:
        return [0] * n
    if k >= n:
        return [1] * n

    # Standard Bjorklund iterative binary redistribution
    groups: list[list[int]] = [[1] for _ in range(k)] + [[0] for _ in range(n - k)]
    left = k
    right = n - k
    while right > 1:
        count = min(left, right)
        new_groups = [groups[i] + groups[left + i] for i in range(count)]
        if left > right:
            rem = groups[count:left]
            groups = new_groups + rem
            left = count
            right = len(rem)
        else:
            rem = groups[left + count :]
            groups = new_groups + rem
            left = count
            right = len(rem)

    pattern = [bit for g in groups for bit in g]
    if onset_rotation:
        onset_indices = [i for i, b in enumerate(pattern) if b == 1]
        shift = onset_indices[onset_rotation % len(onset_indices)]
        pattern = pattern[shift:] + pattern[:shift]
    return pattern


def inter_onset_intervals(pattern: Sequence[int]) -> list[int]:
    """Return cyclic inter-onset intervals of a binary rhythm necklace."""
    ones = [i for i, b in enumerate(pattern) if b == 1]
    if not ones:
        return []
    n = len(pattern)
    return [(ones[(i + 1) % len(ones)] - ones[i]) % n or n for i in range(len(ones))]


@dataclass(frozen=True)
class PhraseSpan:
    """Single breath-length solo phrase envelope in beat coordinates."""

    phrase_idx: int
    start_beat: float
    end_beat: float
    has_anacrusis: bool
    is_cadence: bool


def plan_phrase_structure(
    total_bars: int,
    style: str,
    rest_density: float,
    rng: Mulberry32,
) -> list[PhraseSpan]:
    """Build WJD-informed two-state Phrase/Rest spans targeting `rest_density`.

    Roughly 2/3 of phrases enter via anacrusis pickups (3&, 4, or 4&) across
    barlines, sing across 1.5-3.5 bars, resolve onto sustained tones on Beat 2/3,
    and leave explicit void-MLU breathing space for comping dialogue.
    """
    total_beats = total_bars * 4.0
    phrases: list[PhraseSpan] = []

    # Style-calibrated phrase & breath durations (in beats)
    if style == "modal_ballad":
        # Slow 82 BPM ballad: lyrical 5-10 beat phrases + generous 3.5-6.5 beat breaths
        min_len, max_len = 5.0, 9.5
        base_rest_lo, base_rest_hi = 3.5, 6.5
    elif style == "gospel_ballad":
        # 72 BPM New Orleans gospel-soul call-and-response: singing phrases + church breaths
        min_len, max_len = 4.5, 8.5
        base_rest_lo, base_rest_hi = 3.0, 5.5
    elif style == "euclidean_bossa":
        min_len, max_len = 5.5, 10.0
        base_rest_lo, base_rest_hi = 2.5, 5.0
    else:  # bebop_swing
        min_len, max_len = 6.5, 13.0
        base_rest_lo, base_rest_hi = 2.0, 4.5

    # Scale rest window smoothly around target rest_density
    rest_scale = max(0.45, min(1.85, rest_density / 0.36))
    # First phrase enters gracefully after Beat 1 or on Beat 1& / 2 (gives the trio 1-2 beats to establish the room)
    cursor = 0.5 if style in ("modal_ballad", "gospel_ballad") else (0.0 if rng.random() < 0.4 else 1.5)
    p_idx = 0

    while cursor < total_beats - 2.5:
        # Target phrase length snapped to half-beat grid
        raw_len = rng.uniform(min_len, max_len)
        # Land phrase endings naturally on Beat 2 (offset 1.0) or Beat 3 (offset 2.0) of a bar
        end_approx = min(total_beats - 0.5, cursor + raw_len)
        end_bar = int(end_approx // 4.0)
        end_beat_in_bar = 1.0 if rng.random() < 0.45 else 2.0
        end_beat = end_bar * 4.0 + end_beat_in_bar
        if end_beat <= cursor + 2.5:
            end_beat = min(total_beats - 0.25, cursor + max(3.5, round(raw_len * 2) / 2.0))
        if end_beat > total_beats - 0.25:
            end_beat = total_beats - 0.25

        in_bar = cursor % 4.0
        has_anacrusis = in_bar >= 2.5
        is_cadence = (end_beat >= total_beats - 4.0) or (int(end_beat // 4.0) % 4 == 3)
        phrases.append(PhraseSpan(p_idx, cursor, end_beat, has_anacrusis, is_cadence))
        p_idx += 1

        # Explicit void-MLU rest gap (2 to 6.5 beats), then align next entry on anacrusis ~2/3 of the time
        rest_beats = rng.uniform(base_rest_lo, base_rest_hi) * rest_scale
        raw_next = end_beat + rest_beats
        if raw_next >= total_beats - 2.5:
            break
        nxt_bar = int(raw_next // 4.0)
        if rng.random() < 0.67:
            # Anacrusis pickup across barline: 3&, 4, or 4&
            pickup = rng.choice((2.5, 3.0, 3.5))
            cand = nxt_bar * 4.0 + pickup
            if cand < end_beat + 2.0:
                cand += 4.0
            cursor = cand
        else:
            # Downbeat or beat-2 entry
            entry = rng.choice((0.0, 0.5, 1.0))
            cand = (nxt_bar + 1) * 4.0 + entry if (nxt_bar * 4.0 + entry) < end_beat + 2.0 else (nxt_bar * 4.0 + entry)
            cursor = cand

    return phrases


def _is_soloist_resting(beat: float, phrases: Sequence[PhraseSpan]) -> bool:
    for ph in phrases:
        if ph.start_beat - 0.1 <= beat <= ph.end_beat + 0.1:
            return False
    return True


def schedule_comping_rhythm(
    voicings: Sequence[tuple[int, ...]],
    phrases: Sequence[PhraseSpan],
    style: str,
    rng: Mulberry32,
) -> list[SymbolicNote]:
    """Generate chordal comping notes from Viterbi voicings using rotated Euclidean rhythms."""
    notes: list[SymbolicNote] = []
    n_bars = len(voicings)

    tresillo = bjorklund(3, 8, onset_rotation=0)        # [1,0,0,1,0,0,1,0]
    bossa_clave = bjorklund(5, 16, onset_rotation=2)    # (3,3,4,3,3)

    for bar_idx, voicing in enumerate(voicings):
        bar_beat = bar_idx * 4.0
        prev_diff = bar_idx == 0 or voicing != voicings[bar_idx - 1]

        if style == "modal_ballad":
            # Lush Bill Evans downbeat hold whenever harmony shifts (or sparse re-articulation)
            if prev_diff or rng.random() < 0.55:
                hold = 3.2 if prev_diff else 2.2
                for vi, pitch in enumerate(voicing):
                    top_boost = 6 if vi == len(voicing) - 1 else 0
                    notes.append(
                        SymbolicNote(
                            start_beat=bar_beat,
                            duration_beat=hold,
                            midi=pitch,
                            velocity=58 + top_boost,
                            role="comp_hold",
                            chord_idx=bar_idx,
                        )
                    )
            # Answering upper-4-voice rhythmic jab inside the soloist's rest gaps
            jab_beat = bar_beat + rng.choice((2.5, 3.0, 3.5))
            if _is_soloist_resting(jab_beat, phrases) and rng.random() < 0.72:
                upper = voicing[1:] if len(voicing) > 4 else voicing
                for vi, pitch in enumerate(upper):
                    top_boost = 6 if vi == len(upper) - 1 else 0
                    notes.append(
                        SymbolicNote(
                            start_beat=jab_beat,
                            duration_beat=0.65,
                            midi=pitch,
                            velocity=54 + top_boost,
                            role="comp_jab",
                            chord_idx=bar_idx,
                        )
                    )

        elif style == "gospel_ballad":
            # Crescent City church-piano comping: warm downbeat chord hold + 12/8 gospel response swell
            hold = 2.85 if prev_diff else 2.25
            for vi, pitch in enumerate(voicing):
                top_boost = 7 if vi == len(voicing) - 1 else 0
                notes.append(
                    SymbolicNote(
                        start_beat=bar_beat,
                        duration_beat=hold,
                        midi=pitch,
                        velocity=60 + top_boost,
                        role="comp_hold",
                        chord_idx=bar_idx,
                    )
                )
            ans_beat = bar_beat + rng.choice((2.5, 3.0, 3.5))
            if (_is_soloist_resting(ans_beat, phrases) or (bar_idx % 4 == 3)) and rng.random() < 0.78:
                upper = voicing[1:] if len(voicing) > 3 else voicing
                dur = 0.85 if (ans_beat - bar_beat) <= 3.0 else 0.48
                for vi, pitch in enumerate(upper):
                    top_boost = 6 if vi == len(upper) - 1 else 0
                    notes.append(
                        SymbolicNote(
                            start_beat=ans_beat,
                            duration_beat=dur,
                            midi=pitch,
                            velocity=55 + top_boost,
                            role="comp_jab",
                            chord_idx=bar_idx,
                        )
                    )

        elif style == "euclidean_bossa":
            # Guitar fingerstyle: upper chord fingers pluck rotated E(5,16) bossa clave!
            upper = voicing[1:] if len(voicing) >= 4 else voicing
            for step, active in enumerate(bossa_clave):
                if not active:
                    continue
                st = bar_beat + step * 0.25
                # Find distance to next clave onset for clean articulation
                dur = 0.42 if step in (0, 6) else 0.30
                for vi, pitch in enumerate(upper):
                    top_boost = 5 if vi == len(upper) - 1 else 0
                    vel = (62 if step in (0, 6) else 54) + top_boost
                    notes.append(
                        SymbolicNote(
                            start_beat=st,
                            duration_beat=dur,
                            midi=pitch,
                            velocity=vel,
                            role="comp_clave",
                            chord_idx=bar_idx,
                        )
                    )

        else:  # bebop_swing — stochastic E(3,8) tresillo + Charleston with ~40% thinning dropout
            use_charleston = rng.random() < 0.45
            slots = [0, 3] if use_charleston else [i for i, b in enumerate(tresillo) if b == 1]
            # Always keep at least one harmonic anchor if bar changed chord
            emitted_any = False
            for idx_s, step8 in enumerate(slots):
                st = bar_beat + step8 * 0.5
                resting = _is_soloist_resting(st, phrases)
                keep_prob = 0.78 if resting else 0.56
                if idx_s == 0 and prev_diff:
                    keep_prob = 0.85
                if rng.random() > keep_prob:
                    continue
                emitted_any = True
                is_sync = (step8 % 2) == 1
                dur = 0.60 if is_sync else 1.20
                role = "comp_jab" if is_sync else "comp_hold"
                for vi, pitch in enumerate(voicing):
                    top_boost = 6 if vi == len(voicing) - 1 else 0
                    notes.append(
                        SymbolicNote(
                            start_beat=st,
                            duration_beat=dur,
                            midi=pitch,
                            velocity=(60 if is_sync else 56) + top_boost,
                            role=role,
                            chord_idx=bar_idx,
                        )
                    )
            if not emitted_any and prev_diff:
                for vi, pitch in enumerate(voicing):
                    top_boost = 6 if vi == len(voicing) - 1 else 0
                    notes.append(
                        SymbolicNote(bar_beat, 1.35, pitch, 56 + top_boost, "comp_hold", bar_idx)
                    )

    # Final lush tonic resolution chord
    final_v = voicings[0]
    for vi, pitch in enumerate(final_v):
        top_boost = 6 if vi == len(final_v) - 1 else 0
        notes.append(
            SymbolicNote(n_bars * 4.0, 3.2, pitch, 58 + top_boost, "comp_final", n_bars - 1)
        )
    return notes


def generate_drum_track(
    total_bars: int,
    bars_per_chorus: int,
    phrases: Sequence[PhraseSpan],
    style: str,
    rng: Mulberry32,
) -> list[SymbolicNote]:
    """Generate musical GM percussion track locked to the rhythm-section swing grid."""
    hits: list[SymbolicNote] = []

    for bar in range(total_bars):
        b0 = bar * 4.0
        chorus = bar // max(1, bars_per_chorus)
        is_turnaround = (bar % max(1, bars_per_chorus)) == (bars_per_chorus - 1)

        if style == "modal_ballad":
            # Feathered kick softly on Beat 1
            hits.append(SymbolicNote(b0 + 0.0, 0.25, GM_KICK, 46, "drum_kick", bar))
            # Intimate hi-hat foot chick on Beats 2 and 4
            hits.append(SymbolicNote(b0 + 1.0, 0.20, GM_HIHAT_PEDAL, 48, "drum_hh", bar))
            hits.append(SymbolicNote(b0 + 3.0, 0.20, GM_HIHAT_PEDAL, 52, "drum_hh", bar))
            # Continuous sweeping brush accent on Beats 2 and 4
            hits.append(SymbolicNote(b0 + 1.0, 0.65, GM_BRUSH_SWISH, 50, "drum_brush", bar))
            hits.append(SymbolicNote(b0 + 3.0, 0.65, GM_BRUSH_SWISH, 54, "drum_brush", bar))

            if chorus == 0:
                # Chorus 1: whisper-intimate ballad — gentle ride kisses on chord changes + soft 2&/4&
                if bar % 2 == 0:
                    hits.append(SymbolicNote(b0 + 0.0, 0.50, GM_RIDE_PING, 50, "drum_ride", bar))
                hits.append(SymbolicNote(b0 + 2.0, 0.50, GM_RIDE_PING, 44, "drum_ride", bar))
                if rng.random() < 0.65:
                    hits.append(SymbolicNote(b0 + 3.5, 0.40, GM_RIDE_PING, 42, "drum_ride_skip", bar))
            else:
                # Chorus 2+: opens gracefully into classic dark ride spang-a-lang!
                hits.append(SymbolicNote(b0 + 0.0, 0.50, GM_RIDE_PING, 56, "drum_ride", bar))
                hits.append(SymbolicNote(b0 + 1.0, 0.45, GM_RIDE_PING, 48, "drum_ride", bar))
                hits.append(SymbolicNote(b0 + 1.5, 0.35, GM_RIDE_PING, 44, "drum_ride_skip", bar))
                hits.append(SymbolicNote(b0 + 2.0, 0.50, GM_RIDE_PING, 54, "drum_ride", bar))
                hits.append(SymbolicNote(b0 + 3.0, 0.45, GM_RIDE_PING, 48, "drum_ride", bar))
                hits.append(SymbolicNote(b0 + 3.5, 0.35, GM_RIDE_PING, 46, "drum_ride_skip", bar))

            # Interactive snare brush tap answering the soloist during rest gaps
            for tap_off in (2.5, 3.5):
                if _is_soloist_resting(b0 + tap_off, phrases) and rng.random() < 0.42:
                    hits.append(SymbolicNote(b0 + tap_off, 0.25, GM_BRUSH_TAP, 44, "drum_comp", bar))
            if is_turnaround:
                hits.append(SymbolicNote(b0 + 3.5, 0.25, GM_BRUSH_TAP, 48, "drum_turn", bar))

        elif style == "gospel_ballad":
            # Slow-drag New Orleans brushed snare + subtle Crescent City "Big Four" (1, 2&, 4) lift
            hits.append(SymbolicNote(b0 + 0.0, 0.28, GM_KICK, 46, "drum_kick", bar))
            if bar % 2 == 1 or is_turnaround:
                hits.append(SymbolicNote(b0 + 1.5, 0.24, GM_KICK, 38, "drum_big4", bar))
                hits.append(SymbolicNote(b0 + 3.0, 0.26, GM_KICK, 44, "drum_big4", bar))
                hits.append(SymbolicNote(b0 + 3.0, 0.26, GM_BRUSH_TAP, 48, "drum_big4_snare", bar))
            hits.append(SymbolicNote(b0 + 1.0, 0.20, GM_HIHAT_PEDAL, 46, "drum_hh", bar))
            hits.append(SymbolicNote(b0 + 3.0, 0.20, GM_HIHAT_PEDAL, 50, "drum_hh", bar))
            hits.append(SymbolicNote(b0 + 1.0, 0.72, GM_BRUSH_SWISH, 50, "drum_brush", bar))
            hits.append(SymbolicNote(b0 + 3.0, 0.72, GM_BRUSH_SWISH, 54, "drum_brush", bar))
            if chorus == 0:
                hits.append(SymbolicNote(b0 + 0.0, 0.55, GM_RIDE_PING, 48, "drum_ride", bar))
                hits.append(SymbolicNote(b0 + 2.0, 0.50, GM_RIDE_PING, 44, "drum_ride", bar))
                if rng.random() < 0.70:
                    hits.append(SymbolicNote(b0 + 3.5, 0.40, GM_RIDE_PING, 42, "drum_ride_skip", bar))
            else:
                for r_off, r_vel in ((0.0, 54), (1.0, 46), (1.5, 43), (2.0, 52), (3.0, 46), (3.5, 45)):
                    hits.append(SymbolicNote(b0 + r_off, 0.48, GM_RIDE_PING, r_vel, "drum_ride", bar))

        elif style == "euclidean_bossa":
            # Soft straight-16th bossa bass drum (1, 2&, 3, 4&) + rim/brush clave
            for k_off, k_vel in ((0.0, 50), (1.5, 38), (2.0, 48), (3.5, 38)):
                hits.append(SymbolicNote(b0 + k_off, 0.25, GM_KICK, k_vel, "drum_kick", bar))
            clave = bjorklund(5, 16, onset_rotation=2)
            for step, active in enumerate(clave):
                if active:
                    hits.append(SymbolicNote(b0 + step * 0.25, 0.20, GM_BRUSH_TAP, 46, "drum_clave", bar))
            for hh_off in (0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5):
                hits.append(SymbolicNote(b0 + hh_off, 0.18, GM_HIHAT_PEDAL, 40 if hh_off % 1 == 0 else 32, "drum_hh", bar))

        else:  # bebop_swing
            # Crisp driving spang-a-lang ride + 2 & 4 hi-hat chick + interactive brush taps
            hits.append(SymbolicNote(b0 + 0.0, 0.25, GM_KICK, 46, "drum_kick", bar))
            hits.append(SymbolicNote(b0 + 2.0, 0.25, GM_KICK, 40, "drum_kick", bar))
            hits.append(SymbolicNote(b0 + 1.0, 0.20, GM_HIHAT_PEDAL, 62, "drum_hh", bar))
            hits.append(SymbolicNote(b0 + 3.0, 0.20, GM_HIHAT_PEDAL, 64, "drum_hh", bar))
            for r_off, r_vel, role in (
                (0.0, 66, "drum_ride"),
                (1.0, 54, "drum_ride"),
                (1.5, 52, "drum_ride_skip"),
                (2.0, 64, "drum_ride"),
                (3.0, 54, "drum_ride"),
                (3.5, 54, "drum_ride_skip"),
            ):
                hits.append(SymbolicNote(b0 + r_off, 0.45, GM_RIDE_PING, r_vel, role, bar))
            for tap_off in (1.5, 2.5, 3.5):
                if _is_soloist_resting(b0 + tap_off, phrases) and rng.random() < 0.45:
                    hits.append(SymbolicNote(b0 + tap_off, 0.22, GM_BRUSH_TAP, 52, "drum_comp", bar))

    # Gentle resolving ride kiss + kick on final tonic beat
    hits.append(SymbolicNote(total_bars * 4.0, 0.80, GM_RIDE_PING, 56, "drum_final", total_bars - 1))
    hits.append(SymbolicNote(total_bars * 4.0, 0.40, GM_KICK, 44, "drum_final", total_bars - 1))
    return hits
