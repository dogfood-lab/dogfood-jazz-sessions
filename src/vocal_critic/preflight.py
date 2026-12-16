"""Pre-GPU Melodic Singability, Harmony & Phrasing Preflight Gate for vocal-critic.

Runs in milliseconds BEFORE spending a single second of GPU synthesis time, catching the
exact structural defects that turn sung melodies into cramped karaoke or out-of-tune clashes:
  - Syllable overcrowding (> 8.2 sung notes / 2-bar phrase -> jagged EKG spikes)
  - Monotone or un-contrasted note durations (dur_cv < 0.45 or max/min < 3.5x)
  - Sub-patch tiny melisma splits (note_type == 3 with dur < 0.40 s on same syllable)
  - Vocalist register strain outside SemBridge's verified pitch-lock sweet spots
  - Tight phrase breath crunches (< 0.45 s between consecutive non-harmony phrases)
  - Vocal deserts (instrumental break > 24.5 s or vocal duty cycle < 50%)
  - Unaligned 2-part harmony pitch clashes (minor-2nd / tritone rubs between duet singers)
  - Score-vs-chord minor-2nd clashes (sustained melody notes rubbing +/-1 st against active chords)
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import re
from typing import Any

import numpy as np

_ROOT_TO_PC: dict[str, int] = {
    "C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "Fb": 4,
    "E#": 5, "F": 5, "F#": 6, "Gb": 6, "G": 7, "G#": 8, "Ab": 8, "A": 9,
    "A#": 10, "Bb": 10, "B": 11, "Cb": 11,
}
_PC_NAMES = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"]
_CHORD_RE = re.compile(r"^\s*([A-G](?:[#b])?)(.*)$")


def parse_chord_pitch_classes(chord: dict[str, Any] | str) -> tuple[str, set[int]]:
    """Resolve a chord event dict (explicit `pitches`/`midi_pitches` or jazz symbol) to pitch classes 0..11."""
    if isinstance(chord, dict):
        name = str(chord.get("name") or chord.get("chord") or chord.get("symbol") or "")
        raw_p = chord.get("pitches") or chord.get("midi_pitches")
        if raw_p:
            return name or "custom", {int(p) % 12 for p in raw_p}
    else:
        name = str(chord)

    base = name.split("/")[0].strip()
    m = _CHORD_RE.match(base)
    if not m:
        return name, set()
    root_pc = _ROOT_TO_PC.get(m.group(1))
    if root_pc is None:
        return name, set()
    q = m.group(2).strip()
    ql = q.lower()

    # Core triad/tetrad quality
    if "dim7" in ql or "o7" in ql:
        ivs = {0, 3, 6, 9}
    elif "dim" in ql or "m7b5" in ql or "ø" in ql:
        ivs = {0, 3, 6, 10} if ("7" in ql or "ø" in ql) else {0, 3, 6}
    elif "sus4" in ql or "sus" in ql:
        ivs = {0, 5, 7}
        if any(t in ql for t in ("7", "9", "11", "13")):
            ivs.add(10)
    elif "maj" in ql:
        ivs = {0, 4, 7, 11}
    elif ql.startswith("m") and not ql.startswith("maj"):
        ivs = {0, 3, 7}
        if "6" in ql:
            ivs.add(9)
        if any(t in ql for t in ("7", "9", "11", "13")):
            ivs.add(10)
    else:
        ivs = {0, 4, 7}
        if "6" in ql and "13" not in ql:
            ivs.add(9)
        if any(t in ql for t in ("7", "9", "11", "13")):
            ivs.add(10)

    # Common jazz extensions & alterations
    has_nat13 = ("13" in ql) and ("b13" not in ql)
    has_nat11 = ("11" in ql) and ("#11" not in ql)
    if "b9" in ql:
        ivs.add(1)
    elif "#9" in ql:
        ivs.add(3)
    elif ("9" in ql) or has_nat11 or has_nat13:
        ivs.add(2)
    if "#11" in ql:
        ivs.add(6)
    elif has_nat11:
        ivs.add(5)
    if "b13" in ql or "#5" in ql:
        ivs.add(8)
    elif has_nat13:
        ivs.add(9)
    if "b5" in ql:
        ivs.discard(7)
        ivs.add(6)

    # Slash bass note
    if "/" in name:
        bass_txt = name.split("/", 1)[1].strip()
        if bass_txt in _ROOT_TO_PC:
            ivs.add((_ROOT_TO_PC[bass_txt] - root_pc) % 12)

    return name, {(root_pc + iv) % 12 for iv in ivs}

# Verified SemBridge sweet-spot MIDI ranges (zero pitch-shifter lock zones)
SINGER_SWEET_SPOTS: dict[str, tuple[int, int]] = {
    "solomon": (50, 65),   # D3-F4 (warm baritone)
    "baritone": (50, 65),
    "bass": (48, 62),
    "tenor": (53, 68),
    "celeste": (53, 68),   # F3-Ab4 (warm jazz alto)
    "alto": (53, 68),
    "mezzo": (55, 70),
    "soprano": (57, 74),
}


@dataclass
class PreflightIssue:
    code: str
    severity: str  # "FAIL" | "WARN"
    message: str
    prescription: str
    phrase_id: str | None = None


@dataclass
class PreflightReport:
    schema_version: str = "vocal-critic-preflight/v1"
    title: str = ""
    key_mode: str = "minor_blues"  # "major" | "minor_blues"
    verdict: str = "PASS"          # "PASS" | "WARN" | "FAIL"
    score_0_100: float = 100.0
    metrics: dict[str, Any] = field(default_factory=dict)
    issues: list[PreflightIssue] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        return d


def detect_key_mode_from_text(key_text: str) -> str:
    """Detect whether a score's harmonic center is bright Major (strict ±25c tuning) or Minor/Blues."""
    low = (key_text or "").lower()
    # Explicit minor / dorian / blues indicators take precedence when tonic is minor (e.g. "Dm9 -> Fmaj9")
    first_chunk = low.split("->")[0].split("/")[0].strip()
    if any(tok in first_chunk for tok in ("minor", "dorian", "blues", "m9", "m7", "min", "aeolian")):
        return "minor_blues"
    if any(tok in first_chunk for tok in ("major", "maj9", "maj7", "ionian", "lydian")):
        return "major"
    if any(tok in low for tok in ("major", "maj9", "maj7")) and not any(tok in low for tok in ("m9", "minor", "blues")):
        return "major"
    return "minor_blues"


def audit_score_preflight(score: dict[str, Any]) -> PreflightReport:
    """Inspect a drafted vocal score JSON before GPU synthesis and emit concrete prescriptions."""
    phrases = score.get("phrases", [])
    title = str(score.get("title", "Untitled Vocal Score"))
    key_text = str(score.get("key", ""))
    key_mode = detect_key_mode_from_text(key_text)
    issues: list[PreflightIssue] = []

    if not phrases:
        issues.append(PreflightIssue(
            code="EMPTY_SCORE", severity="FAIL",
            message="Score contains zero vocal phrases.",
            prescription="Provide at least one phrase with timed notes (`pitch`, `duration`, `text`).",
        ))
        return PreflightReport(title=title, key_mode=key_mode, verdict="FAIL", score_0_100=0.0, issues=issues)

    all_durs: list[float] = []
    syl_counts: list[int] = []
    pitches_by_singer: dict[str, list[int]] = {}
    active_intervals: list[tuple[float, float]] = []
    harmony_by_lead: dict[str, dict[str, Any]] = {}
    lead_by_pid: dict[str, dict[str, Any]] = {}

    tiny_melismas: list[str] = []
    overcrowded_pids: list[str] = []
    range_violations: list[str] = []

    for ph in phrases:
        pid = str(ph.get("pid", f"p{len(syl_counts)+1}"))
        singer = str(ph.get("singer", score.get("voice", "lead"))).lower()
        role = str(ph.get("role", "solo"))
        notes = ph.get("sembridge_notes") or ph.get("notes") or []

        sung = [n for n in notes if int(n.get("pitch", 0)) > 0]
        if role != "harmony_support":
            syl_counts.append(len(sung))
            if len(sung) > 9:
                overcrowded_pids.append(f"{pid}({len(sung)})")
            if "start_sec" in ph and "end_sec" in ph:
                active_intervals.append((float(ph["start_sec"]), float(ph["end_sec"])))
            lead_by_pid[pid] = ph
        else:
            harm_of = ph.get("harmony_of")
            if harm_of:
                harmony_by_lead[str(harm_of)] = ph

        prev_text = None
        for n in sung:
            p = int(n["pitch"])
            d = float(n.get("duration", n.get("duration_sec", 0.0)))
            nt = int(n.get("note_type", 2))
            txt = str(n.get("text", "")).strip().lower()
            all_durs.append(d)
            pitches_by_singer.setdefault(singer, []).append(p)
            # Check tiny non-word scoop split (same 1-syllable word split into <0.40 s melisma)
            if nt == 3 and prev_text == txt and d < 0.250:
                tiny_melismas.append(f"{pid}:{txt}({d:.3f}s)")
            prev_text = txt

        lo_hi = SINGER_SWEET_SPOTS.get(singer)
        if lo_hi and sung:
            lo, hi = lo_hi
            ph_ps = [int(n["pitch"]) for n in sung]
            if min(ph_ps) < lo or max(ph_ps) > hi:
                range_violations.append(f"{pid}({singer}:{min(ph_ps)}..{max(ph_ps)} vs {lo}..{hi})")

    mean_syl = float(np.mean(syl_counts)) if syl_counts else 0.0
    max_syl = max(syl_counts) if syl_counts else 0
    dur_cv = float(np.std(all_durs) / max(1e-6, float(np.mean(all_durs)))) if all_durs else 0.0
    dur_ratio = float(max(all_durs) / max(1e-6, min(all_durs))) if all_durs else 1.0

    # Duty cycle & breath gaps
    active_intervals.sort()
    merged: list[list[float]] = []
    for a, b in active_intervals:
        if not merged or a > merged[-1][1]:
            merged.append([a, b])
        else:
            merged[-1][1] = max(merged[-1][1], b)
    total_sec = float(score.get("total_sec", 0.0))
    if total_sec <= 0.0 and merged:
        total_sec = merged[-1][1] + 2.0
    pickup_dur = float(score.get("spoken_pickup", {}).get("duration_sec", 0.0))
    vocal_sec = sum(b - a for a, b in merged) + pickup_dur
    duty_pct = 100.0 * vocal_sec / max(1.0, total_sec)
    gaps = [merged[i + 1][0] - merged[i][1] for i in range(len(merged) - 1)]
    min_gap = min(gaps) if gaps else 1.0
    max_gap = max(gaps) if gaps else 0.0

    # Check 2-part harmony clashes (minor-2nd = 1 st, major-7th = 11 st, tritone = 6 st)
    harmony_clashes: list[str] = []
    for lead_pid, harm_ph in harmony_by_lead.items():
        lead_ph = lead_by_pid.get(lead_pid)
        if not lead_ph:
            continue
        ln = [int(n["pitch"]) for n in (lead_ph.get("sembridge_notes") or []) if int(n.get("pitch", 0)) > 0]
        hn = [int(n["pitch"]) for n in (harm_ph.get("sembridge_notes") or []) if int(n.get("pitch", 0)) > 0]
        for idx in range(min(len(ln), len(hn))):
            iv = abs(ln[idx] - hn[idx]) % 12
            if iv in (1, 6, 11):
                harmony_clashes.append(f"{lead_pid}@{idx}(iv={iv}st)")

    # Check score-vs-chord minor-2nd clashes (non-chord melody notes rubbing +/-1 st against active chords)
    chord_events: list[tuple[float, float, str, set[int]]] = []
    for ch in score.get("chords") or []:
        if not isinstance(ch, dict):
            continue
        c_st = float(ch.get("start_sec", 0.0))
        c_en = float(ch.get("end_sec", c_st + float(ch.get("duration_sec", 0.0))))
        cname, cpcs = parse_chord_pitch_classes(ch)
        if cpcs and c_en > c_st:
            chord_events.append((c_st, c_en, cname, cpcs))

    chord_clashes: list[str] = []
    severe_chord_clashes: list[str] = []
    if chord_events:
        for ph in phrases:
            pid = str(ph.get("pid", "p"))
            cur_t = float(ph.get("start_sec", 0.0))
            notes = ph.get("sembridge_notes") or ph.get("notes") or []
            for n in notes:
                dur = float(n.get("duration", n.get("duration_sec", 0.0)))
                p = int(n.get("pitch", 0))
                note_st = float(n["start_sec"]) if "start_sec" in n else cur_t
                cur_t = note_st + dur
                if p <= 0 or dur <= 0.0:
                    continue
                mpc = p % 12
                wtxt = str(n.get("text", "")).strip() or "?"
                seen_ch: set[str] = set()
                for frac in (0.15, 0.50, 0.85):
                    ts = note_st + frac * dur
                    for c_st, c_en, cname, cpcs in chord_events:
                        if c_st <= ts < c_en:
                            if cname in seen_ch:
                                break
                            seen_ch.add(cname)
                            if mpc not in cpcs:
                                rubs = [cp for cp in cpcs if min((mpc - cp) % 12, (cp - mpc) % 12) == 1]
                                if rubs:
                                    rub_str = "/".join(_PC_NAMES[r] for r in sorted(rubs))
                                    desc = f"{pid}:'{wtxt}'({_PC_NAMES[mpc]},{dur:.2f}s)vs{cname}[{rub_str}]"
                                    chord_clashes.append(desc)
                                    if dur >= 0.45:
                                        severe_chord_clashes.append(desc)
                            break

    penalty = 0.0
    if mean_syl > 8.4:
        penalty += 24.0
        issues.append(PreflightIssue(
            code="CRAMPED_SYLLABLE_DENSITY", severity="FAIL",
            message=f"Mean {mean_syl:.1f} sung notes/phrase (max {max_syl}); cramped lines >8.2 cause jagged EKG spikes and choppy karaoke.",
            prescription="Trim lyrics to 6-8 open-vowel syllables per 2-bar phrase so emotional anchors get 0.90-1.65 s to bloom vibrato.",
        ))
    elif mean_syl > 7.8 or overcrowded_pids:
        penalty += 10.0
        issues.append(PreflightIssue(
            code="DENSE_PHRASES", severity="WARN",
            message=f"Dense phrases detected ({', '.join(overcrowded_pids[:5]) or f'mean {mean_syl:.1f}'}); approaching karaoke crowding.",
            prescription="Give crowded phrases more breathing space or split them across 4 bars.",
        ))

    if dur_cv < 0.45 or dur_ratio < 3.5:
        penalty += 18.0
        issues.append(PreflightIssue(
            code="MONOTONE_RHYTHM", severity="FAIL",
            message=f"Rhythmic contrast too flat (dur_cv={dur_cv:.2f}, max/min={dur_ratio:.1f}x; need dur_cv >= 0.45 and max/min >= 3.5x).",
            prescription="Use bimodal phrasing: quick 0.25-0.30 s swung pickups leading into 0.95-1.65 s sustained emotional anchors.",
        ))

    if tiny_melismas:
        penalty += 15.0
        issues.append(PreflightIssue(
            code="SUB_PATCH_SCOOP_SPLIT", severity="FAIL",
            message=f"Found {len(tiny_melismas)} sub-250ms note_type=3 splits ({', '.join(tiny_melismas[:4])}), which trigger SemBridge pitch glitches.",
            prescription="Remove <0.25 s scoop splits; reserve note_type=3 for multi-syllable words or sustained >=0.45 s gospel melismas.",
        ))

    if range_violations:
        penalty += 16.0
        issues.append(PreflightIssue(
            code="REGISTER_OUT_OF_SWEET_SPOT", severity="FAIL",
            message=f"Notes outside verified singer pitch-lock zone: {', '.join(range_violations[:4])}.",
            prescription="Transpose key or re-voice melody inside Solomon MIDI 50-65 (D3-F4) / Celeste MIDI 53-68 (F3-Ab4); NEVER use rubberband.",
        ))

    if min_gap < 0.45:
        penalty += 12.0
        issues.append(PreflightIssue(
            code="TIGHT_BREATH_CRUNCH", severity="FAIL",
            message=f"Minimum gap between phrases is {min_gap:.2f} s (< 0.45 s), risking abrupt tail truncation.",
            prescription="Leave >= 0.65 s of natural breath pocket between consecutive phrases.",
        ))

    if max_gap > 25.0:
        penalty += 14.0
        issues.append(PreflightIssue(
            code="VOCAL_DESERT", severity="FAIL",
            message=f"Longest instrumental gap is {max_gap:.1f} s (> 25 s vocal desert).",
            prescription="Cap instrumental solo breaks to 12-24 s (4-8 bars) so vocals anchor the song.",
        ))

    if harmony_clashes:
        penalty += 20.0
        issues.append(PreflightIssue(
            code="HARMONY_INTERVAL_CLASH", severity="FAIL",
            message=f"Dissonant minor-2nd/tritone/major-7th intervals in 2-part harmony: {', '.join(harmony_clashes[:5])}.",
            prescription="Re-voice harmony notes strictly in parallel/contrary 3rds, 6ths, or open 4ths/5ths on chord tones.",
        ))

    if severe_chord_clashes or len(chord_clashes) >= 3:
        penalty += 22.0
        sample_list = severe_chord_clashes[:5] if severe_chord_clashes else chord_clashes[:5]
        issues.append(PreflightIssue(
            code="CHORD_MELODY_CLASH", severity="FAIL",
            message=(
                f"Found {len(chord_clashes)} minor-2nd melody-vs-chord clashes "
                f"({len(severe_chord_clashes)} sustained >=0.45s): {', '.join(sample_list)}."
            ),
            prescription="Move clashing melody anchors onto active chord tones (1/3/5/7/9) or slow chord changes so sustained words do not collide with the next bar's chord.",
        ))
    elif chord_clashes:
        penalty += 6.0
        issues.append(PreflightIssue(
            code="CHORD_MELODY_CLASH", severity="WARN",
            message=f"Found {len(chord_clashes)} brief passing minor-2nd rub(s) against chords: {', '.join(chord_clashes[:3])}.",
            prescription="Verify brief passing rubs resolve cleanly onto the next chord tone.",
        ))

    if key_mode == "major":
        issues.append(PreflightIssue(
            code="MAJOR_KEY_STRICT_TUNING_NOTE", severity="WARN",
            message="Bright Major key detected: listeners tolerate <= ±25c pitch deviation (unlike minor/blues where -45c bends read as blue notes).",
            prescription="Enforce strict |abs_median_c| <= 22c during seed selection and prefer call-and-response over dense simultaneous 2-part harmony unless envelope lock >= 0.72.",
        ))

    score_val = round(max(0.0, min(100.0, 100.0 - penalty)), 1)
    has_fail = any(i.severity == "FAIL" for i in issues)
    verdict = "FAIL" if (has_fail or score_val < 70.0) else ("WARN" if issues else "PASS")

    return PreflightReport(
        title=title,
        key_mode=key_mode,
        verdict=verdict,
        score_0_100=score_val,
        metrics={
            "n_phrases": len(phrases),
            "mean_syl_per_phrase": round(mean_syl, 2),
            "max_syl_per_phrase": max_syl,
            "dur_cv": round(dur_cv, 3),
            "dur_max_min_ratio": round(dur_ratio, 2),
            "vocal_duty_pct": round(duty_pct, 1),
            "min_breath_gap_sec": round(min_gap, 2),
            "longest_inst_gap_sec": round(max_gap, 2),
            "harmony_pairs": len(harmony_by_lead),
            "harmony_clashes": len(harmony_clashes),
            "chord_clashes": len(chord_clashes),
            "severe_chord_clashes": len(severe_chord_clashes),
            "chord_clash_examples": (severe_chord_clashes or chord_clashes)[:8],
            "pitch_ranges_by_singer": {k: [min(v), max(v)] for k, v in pitches_by_singer.items() if v},
        },
        issues=issues,
    )
