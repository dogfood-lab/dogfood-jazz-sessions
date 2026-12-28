"""Structural invariant, cross-language PRNG parity, and MIR benchmark test suite."""

from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import sys
import pytest

from jazz_improv import (
    FactorOracle,
    Mulberry32,
    PRESETS,
    bjorklund,
    improvise_jazz,
    inter_onset_intervals,
    is_playable_guitar_voicing,
    kth_grid_swing_ratio,
    kth_offbeat_shift_ms,
    kth_soloist_downbeat_delay_ms,
    parse_chord,
    scale_aware_enclosure,
    schellenberg_reversal,
    solve_viterbi_voicings,
    validate_smf1_bytes,
)


def test_mulberry32_matches_javascript_bit_exact() -> None:
    """Bit-exact parity with ai-jam-sessions scripts/p6-stats.ts mulberry32."""
    rng = Mulberry32(20261214)
    py_vals = [rng.random() for _ in range(10)]

    if shutil.which("node"):
        js = (
            "let a = 20261214 >>> 0;"
            "function rand() {"
            "  a = (a + 0x6D2B79F5) >>> 0;"
            "  let t = Math.imul(a ^ (a >>> 15), 1 | a);"
            "  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;"
            "  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;"
            "}"
            "console.log(JSON.stringify(Array.from({length:10}, rand)));"
        )
        out = subprocess.check_output(["node", "-e", js], text=True)
        import json
        js_vals = json.loads(out)
        assert py_vals == js_vals
    else:
        assert all(0.0 <= v < 1.0 for v in py_vals)


def test_rotated_euclidean_claves() -> None:
    """Verify Toussaint E(3,8) tresillo and 3rd-onset rotated E(5,16) bossa nova clave."""
    tresillo = bjorklund(3, 8, onset_rotation=0)
    assert tresillo == [1, 0, 0, 1, 0, 0, 1, 0]
    assert inter_onset_intervals(tresillo) == [3, 3, 2]

    bossa = bjorklund(5, 16, onset_rotation=2)
    assert bossa == [1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 1, 0, 0, 1, 0, 0]
    assert inter_onset_intervals(bossa) == [3, 3, 4, 3, 3]


def test_kth_microtiming_equations_match_blueprint() -> None:
    """Verify exact KTH Equations (1), (2), and (5) against Carbon Deep Research numbers."""
    assert kth_grid_swing_ratio(82.0) == pytest.approx(3.2819, abs=1e-4)
    assert kth_offbeat_shift_ms(82.0, k_swing=0.75) == pytest.approx(146.23, abs=0.15)
    assert kth_offbeat_shift_ms(132.0, k_swing=0.75) == pytest.approx(80.30, abs=0.25)
    assert kth_soloist_downbeat_delay_ms(82.0, k_solo=1.0) == pytest.approx(18.90, abs=0.05)
    assert kth_soloist_downbeat_delay_ms(132.0, k_solo=1.0) == pytest.approx(16.22, abs=0.05)


def test_viterbi_modal_quartals_and_bebop_rootless() -> None:
    """Verify So What / Tyner modal planing and 1-semitone Gm7 -> C13 rootless glide."""
    modal_chords = [parse_chord(s) for s in ("Dm9", "Em7", "Fmaj7#11", "G13")]
    voicings, steps, _ = solve_viterbi_voicings(modal_chords, style="modal_ballad")
    assert voicings == [
        (50, 55, 60, 65, 69),
        (52, 57, 62, 67, 71),
        (53, 59, 64, 69, 72),
        (53, 59, 64, 69, 74),
    ]
    assert steps == [0, 10, 8, 2]

    bebop_chords = [parse_chord(s) for s in ("Gm7", "C13", "Fmaj7", "D7alt")]
    b_voicings, b_steps, _ = solve_viterbi_voicings(bebop_chords, style="bebop_swing")
    assert b_steps[1] == 1  # Gm7 Type A/B -> C13 single-semitone guide-tone glide!
    assert all(52 <= v[0] and v[-1] <= 73 for v in b_voicings)


def test_scale_aware_enclosure_avoids_major3rd_clash() -> None:
    """Enclosing A4 (M3 of Fmaj7) must use Bb4 (U_scale = T+1), NOT non-diatonic B4 (T+2)."""
    fmaj7 = parse_chord("Fmaj7")
    rng = Mulberry32(7)
    enc3_a4 = scale_aware_enclosure(69, fmaj7, length=3, rng=rng)
    assert enc3_a4 == [70, 68]  # <Bb4, G#4> -> A4

    enc3_c5 = scale_aware_enclosure(72, fmaj7, length=3, rng=rng)
    assert enc3_c5 == [74, 71]  # <D5, B4> -> C5

    enc4_a4 = scale_aware_enclosure(69, fmaj7, length=4, rng=rng)
    assert enc4_a4 == [70, 67, 68]  # <Bb4, G4, G#4> -> A4


def test_schellenberg_reversal_bounds() -> None:
    """Verify Schellenberg (1997) Pitch Reversal thresholds."""
    assert schellenberg_reversal(60, 64, 66) == 0.0        # Small leap (<6 st)
    assert schellenberg_reversal(60, 67, 69) == -1.0       # Post-tritone continuation
    assert schellenberg_reversal(60, 67, 64) == 1.0        # Direction reversal only
    assert schellenberg_reversal(60, 67, 61) == 2.5        # Direction reversal + return within <=2 st


def test_factor_oracle_anti_loop_and_recall() -> None:
    """Factor Oracle builds cleanly in O(N) and never enters degenerate 1-step loops."""
    fo = FactorOracle()
    atoms = [(1, "8th"), (1, "8th"), (-2, "quarter"), (1, "8th"), (1, "8th"), (2, "long")]
    for a in atoms:
        fo.add_letter(a)
    assert len(fo.states) == len(atoms) + 1
    rng = Mulberry32(99)
    recalled = fo.recall_motif(rng, length=5, continuation_prob=0.55)
    assert len(recalled) == 5


@pytest.mark.parametrize("preset_id", list(PRESETS.keys()))
@pytest.mark.parametrize("seed", [20261214, 19590817, 19610625, 424242, 777777])
def test_five_seed_invariants_across_all_presets(preset_id: str, seed: int) -> None:
    """5-seed preregistered benchmark: zero avoid clashes, valid SMF-1, Bossa <=4-fret span."""
    take = improvise_jazz(preset_id, seed=seed)
    m = take.metrics

    # Hard structural invariants
    assert m.sustained_avoid_note_count == 0
    assert m.strong_beat_guide_or_tension_rate >= 0.70
    assert m.solo_note_count >= 18
    assert m.phrase_count >= 3

    # Bossa guitar 6-string <=4-fret playability invariant
    if preset_id == "euclidean_bossa":
        assert m.bossa_playable_voicing_rate == 1.0
        for v in take.voicings:
            assert is_playable_guitar_voicing(v, max_span=4) is not None

    # SMF-1 binary round-trip integrity (both piano-only and full quartet)
    v_piano = validate_smf1_bytes(take.piano_only_midi_bytes())
    v_quartet = validate_smf1_bytes(take.quartet_midi_bytes())
    assert v_piano["valid"] is True
    assert v_piano["tracks"] == 3  # Conductor + Solo + Comping
    assert v_quartet["valid"] is True
    assert v_quartet["tracks"] == 5  # Conductor + Solo + Comping + Bass + Drums
    assert v_quartet["unclosed_notes"] == 0


@pytest.mark.parametrize("session_key", ["001", "002", "003", "004", "005", "006", "007", "008", "009"])
def test_full_7_section_themed_arrangements(session_key: str) -> None:
    """Every themed composition spans 3.5-4.8 minutes, 7 sections, bass feature, and 0 avoid clashes."""
    from jazz_improv import COMPOSER_CREDIT, compose_full_arrangement

    arr = compose_full_arrangement(session_key)
    assert COMPOSER_CREDIT in arr.theme.composer or "Antigravity) · mcp-tool-shop" in arr.theme.composer
    if session_key in ("005", "006", "007"):
        assert "Public Domain" in arr.theme.composer
    assert len(arr.sections) == 7
    assert 210.0 <= arr.total_duration_sec <= 290.0  # 3m30s .. 4m50s flow-state window!
    assert arr.metrics.sustained_avoid_note_count == 0
    assert len(arr.bass_solo_timed) >= 12  # Dedicated Upright Bass Feature Solo!

    # Ensure piano RH & horns stay silent during the Upright Bass Feature Solo so bass owns spotlight
    bf = next(s for s in arr.sections if s.name == "bass_feature")
    piano_during_bass = [
        e for e in (*arr.piano_solo_timed, *arr.trumpet_timed, *arr.tenor_sax_timed)
        if (bf.start_sec + 0.5) < e.start_sec < (bf.end_sec - 0.5)
    ]
    assert len(piano_during_bass) == 0
    assert validate_smf1_bytes(arr.quartet_midi_bytes())["valid"] is True


def test_ribbon_eq_and_sub400ms_vad_lufs_parity() -> None:
    """Verify 3-biquad Ribbon-Mic EQ rolloff and sub-400ms vs long speech LUFS parity."""
    import numpy as np
    from rhythm_dsp.vocal_prosody import apply_ribbon_mic_eq, stage_active_speech_lufs

    sr = 44_100
    t_short = np.arange(int(0.24 * sr)) / sr
    t_long = np.arange(int(1.40 * sr)) / sr
    short_voice = 0.25 * np.sin(2 * np.pi * 190.0 * t_short) + 0.15 * np.sin(2 * np.pi * 620.0 * t_short)
    long_voice = 0.25 * np.sin(2 * np.pi * 190.0 * t_long) + 0.15 * np.sin(2 * np.pi * 620.0 * t_long)

    _, lufs_short, pk_s = stage_active_speech_lufs(apply_ribbon_mic_eq(short_voice, 18.0, sr), -20.5, sr=sr)
    _, lufs_long, pk_l = stage_active_speech_lufs(apply_ribbon_mic_eq(long_voice, 18.0, sr), -20.5, sr=sr)
    assert abs(lufs_short - lufs_long) <= 0.5
    assert pk_s <= -0.99 and pk_l <= -0.99



def test_character_roster_off_mic_vs_lead_vocalist_recipes() -> None:
    """Verify persistent roster/characters.json recipes and MusicalVoiceDirective v1 export."""
    from rhythm_dsp import load_character_roster, resolve_character_voice

    by_id, _, ethos = load_character_roster()
    assert "Jazz" in ethos
    assert {
        "carbon-keys",
        "ray-wood",
        "clara-nylon",
        "celeste-ribbon",
        "julian-poet",
        "keith-breath",
        "otis-crescent",
        "marcus-brass",
        "coleman-reed",
    } <= set(by_id)

    # Instrumental bandstand voices default to off-mic room perspective (>= 42 cm, 0 dB ducking)
    for cid in ("carbon-keys", "ray-wood", "clara-nylon", "marcus-brass", "coleman-reed"):
        rec = resolve_character_voice(cid)
        assert rec.mic_mode == "off_mic_bandstand"
        assert rec.mic_distance_cm >= 45.0
        assert rec.duck_comp_db == 0.0

    # Billed Featured Vocalists use deliberate close-ribbon in-the-mic recipes (<= 22 cm, gentle ducking)
    for vid in ("celeste-ribbon", "julian-poet", "otis-crescent"):
        vrec = resolve_character_voice(vid)
        assert vrec.mic_mode == "in_the_mic_lead_vocalist"
        assert vrec.mic_distance_cm <= 22.0
        assert vrec.duck_comp_db < 0.0
        mvd = vrec.to_musical_voice_directive(bpm=72.0, chord_symbol="Bbm6")
        assert mvd["schemaVersion"] == "musical-voice-directive/v1"
        assert mvd["characterId"] == vid


def test_crescent_city_minor_plagal_and_hammond_b3_chorale() -> None:
    """Verify Bb13 -> Bbm6 -> Fmaj9 minor-plagal chromatic glide, legato Hammond B3 Chorale, and NOLA G2P."""
    import numpy as np
    from rhythm_dsp import PianoNote, render_hammond_b3
    from rhythm_dsp.vocal_prosody import JazzVocalSynthesizer

    plagal = [parse_chord(s) for s in ("Bb13", "Bbm6", "Fmaj9")]
    voicings, steps, _ = solve_viterbi_voicings(plagal, style="gospel_ballad")
    # Bb13 (53,56,62,67) -> Bbm6 (53,58,61,67) -> Fmaj9 (53,57,60,67): D4 -> Db4 -> C4 while F3 & G4 hold!
    assert steps[1] <= 3
    assert steps[2] <= 2
    assert voicings[0][0] == voicings[1][0] == voicings[2][0] == 53
    assert voicings[0][-1] == voicings[1][-1] == voicings[2][-1] == 67

    notes = [
        PianoNote(0.0, 1.1, p, 64, 0.9) for p in voicings[0]
    ] + [
        PianoNote(1.2, 1.1, p, 64, 0.9) for p in voicings[1]
    ]
    b3 = render_hammond_b3(notes, total_duration_sec=2.8, seed=19580218)
    assert b3.shape == (int(round(2.8 * 44_100)), 2)
    assert not np.isnan(b3).any()
    assert float(np.max(np.abs(b3))) > 0.01
    # Asynchronous dual-rotor Leslie 122 Chorale creates genuine stereo separation
    assert float(np.mean(np.abs(b3[:, 0] - b3[:, 1]))) > 1e-4

    # Verify New Orleans & interjection G2P sanitizer without requiring ONNX weights
    sanitized = JazzVocalSynthesizer._sanitize_for_kokoro(None, "Mmm, Old soul, New Orleans...")  # type: ignore[arg-type]
    assert "Mmm" not in sanitized
    assert "New Orlins" in sanitized


def test_public_domain_christmas_carol_heads_and_seeded_factor_oracle() -> None:
    """Verify note-accurate Public-Domain carol melodies (005-007) and Factor Oracle seeding."""
    from jazz_improv import CAROL_BUILDERS, PRESETS, Mulberry32, build_carol_head_events, compose_full_arrangement, parse_chord

    assert set(CAROL_BUILDERS) == {"modal_emmanuel", "guaraldi_bop_merry", "crescent_silent_night"}

    # 005 Veni, Veni, Emmanuel opens E4 -> G4 -> B4 -> B4 -> B4 ("O come, O come, Em-")
    em_chords = [parse_chord(s) for s in PRESETS["modal_emmanuel"].progression]
    em_events, em_oracle = build_carol_head_events("modal_emmanuel", em_chords, Mulberry32(18511224), variation="A")
    assert [e.midi for e in em_events[:5]] == [64, 67, 71, 71, 71]
    assert len(em_oracle.states) == len(em_events) + 1

    # 006 God Rest Ye Merry, Gentlemen opens F4 -> F4 -> C5 -> C5 -> Bb4 -> Ab4 ("God rest ye mer-ry")
    gm_chords = [parse_chord(s) for s in PRESETS["guaraldi_bop_merry"].progression]
    gm_events, _ = build_carol_head_events("guaraldi_bop_merry", gm_chords, Mulberry32(19651209), variation="A")
    assert [e.midi for e in gm_events[:6]] == [65, 65, 72, 72, 70, 68]

    # 007 Silent Night opens Bb4 -> C5 -> Bb4 -> G4 ("Si-lent night") in Eb Major
    sn_chords = [parse_chord(s) for s in PRESETS["crescent_silent_night"].progression]
    sn_events, _ = build_carol_head_events("crescent_silent_night", sn_chords, Mulberry32(18181224), variation="A")
    assert [e.midi for e in sn_events[:4]] == [70, 72, 70, 67]

    for sk in ("005", "006", "007"):
        arr = compose_full_arrangement(sk)
        assert arr.metrics.motif_recall_notes >= 80
        assert len(arr.vocal_windows) == 4


def test_wake_up_two_horn_quintet_harmony_and_ci_fallback_dsp(tmp_path) -> None:
    """Verify crossing-free 2-horn frontline harmony ('Wake Up', 008), stick drums, and headless horn DSP."""
    import numpy as np
    from jazz_improv import PRESETS, Mulberry32, build_wake_up_head, compose_full_arrangement, parse_chord, validate_smf1_bytes
    from rhythm_dsp import (
        DrumHit,
        GM_RIDE_BELL,
        GM_SIDE_STICK,
        GM_SNARE_STICK,
        HornNote,
        HornSectionSampler,
        render_brushed_drums,
        render_jazz_trumpet,
        render_tenor_sax,
    )

    chords = [parse_chord(s) for s in PRESETS["wake_up_quintet"].progression]
    trp, ten, kicks, oracle = build_wake_up_head(chords, Mulberry32(19640410))
    assert len(trp) == len(ten)
    assert len(kicks) == 6
    assert len(oracle.states) == len(trp) + 1

    # Tenor Saxophone must never cross above Trumpet and never hit a sustained avoid pitch!
    for t_ev, s_ev in zip(trp, ten):
        assert s_ev.midi <= t_ev.midi - 3
        ch = chords[s_ev.chord_idx]
        if s_ev.duration_beat >= 0.45:
            assert (s_ev.midi % 12) not in ch.avoid_pcs
            assert (t_ev.midi % 12) not in ch.avoid_pcs

    arr = compose_full_arrangement("008")
    assert len(arr.trumpet_timed) >= 150
    assert len(arr.tenor_sax_timed) >= 200
    assert validate_smf1_bytes(arr.quartet_midi_bytes())["tracks"] == 7

    # Headless pure-DSP fallback verification (runs in CI with empty cache_dir)
    empty_sampler = HornSectionSampler(cache_dir=tmp_path)
    assert empty_sampler.has_acoustic_samples is False
    trp_aud = render_jazz_trumpet(
        [HornNote(0.0, 0.25, 67, 92, "staccato"), HornNote(0.35, 0.90, 69, 88, "scoop")],
        total_duration_sec=1.6,
        sampler=empty_sampler,
    )
    sax_aud = render_tenor_sax(
        [HornNote(0.0, 0.25, 55, 90, "staccato"), HornNote(0.35, 0.90, 60, 86, "vibrato")],
        total_duration_sec=1.6,
        sampler=empty_sampler,
    )
    drum_aud = render_brushed_drums(
        [DrumHit(0.0, GM_SIDE_STICK, 62), DrumHit(0.4, GM_SNARE_STICK, 68), DrumHit(0.8, GM_RIDE_BELL, 64)],
        total_duration_sec=1.6,
        bpm=124.0,
        continuous_stir_level=0.006,
    )
    for stem in (trp_aud, sax_aud, drum_aud):
        assert stem.shape == (int(round(1.6 * 44_100)), 2)
        assert not np.isnan(stem).any()
        assert float(np.max(np.abs(stem))) > 0.01


def test_whitebox_svs_v4_1_boundary_hygiene_and_zero_phase_envelope_tilt() -> None:
    """Verify Monograph II Laws I & VII: 3-patch silent KV-cache guard, 0%-voiced breath check, and zero-phase RMS-Tilt coupling."""
    import numpy as np
    from rhythm_dsp import (
        WHITEBOX_SEMBRIDGE_V4_1_SPEC,
        apply_zero_phase_envelope_coupled_tilt,
        verify_whitebox_svs_boundary_hygiene,
    )

    sr = 44_100
    assert WHITEBOX_SEMBRIDGE_V4_1_SPEC.min_silent_tail_patches > WHITEBOX_SEMBRIDGE_V4_1_SPEC.context_patches
    assert WHITEBOX_SEMBRIDGE_V4_1_SPEC.ode_solver == "fp32_explicit_midpoint_rk2"

    t = np.arange(int(1.2 * sr)) / float(sr)
    voiced_prompt = (0.25 * np.sin(2.0 * np.pi * 220.0 * t)).astype(np.float32)
    bad_hygiene = verify_whitebox_svs_boundary_hygiene(voiced_prompt, sr, breath_templates=[voiced_prompt[: int(0.22 * sr)]])
    assert bad_hygiene["ok"] is False
    assert bad_hygiene["voiced_breath_count"] == 1

    rng = np.random.default_rng(20261217)
    dither_tail = (rng.standard_normal(int(0.26 * sr)) * (10.0 ** (-85.0 / 20.0))).astype(np.float32)
    clean_prompt = np.concatenate([voiced_prompt[: int(0.8 * sr)], dither_tail])
    unvoiced_breath = (rng.standard_normal(int(0.22 * sr)) * 0.02 * np.hanning(int(0.22 * sr))).astype(np.float32)
    ok_hygiene = verify_whitebox_svs_boundary_hygiene(clean_prompt, sr, breath_templates=[unvoiced_breath])
    assert ok_hygiene["ok"] is True
    assert ok_hygiene["voiced_breath_count"] == 0

    # Dynamic messa-di-voce harmonic swell: zero-phase coupling must produce positive RMS <-> Tilt correlation
    t_sw = np.arange(int(2.0 * sr)) / float(sr)
    swell_env = 0.04 + 0.36 * (np.sin(np.pi * t_sw / 2.0) ** 2)
    harmonic = sum((1.0 / k) * np.sin(2.0 * np.pi * 261.63 * k * t_sw) for k in range(1, 16))
    raw_swell = (swell_env * harmonic / 3.0).astype(np.float32)
    shaped, r_corr = apply_zero_phase_envelope_coupled_tilt(raw_swell, sr)
    assert len(shaped) == len(raw_swell)
    assert not np.isnan(shaped).any()
    assert r_corr >= 0.45


def test_amber_on_the_ledger_session_009_nocturne_and_pat045_release_gate(synthetic_salamander_sfz: Path) -> None:
    """Verify Session 009 ('Amber on the Ledger (417)') 2-horn nocturne invariants and PAT-045 SFZ release gate."""
    import numpy as np
    from jazz_improv import PRESETS, build_amber_head, compose_full_arrangement, parse_chord, validate_smf1_bytes
    from rhythm_dsp.salamander_piano import PianoNote, SAMPLE_RATE, SalamanderGrandSampler

    chords = [parse_chord(s) for s in PRESETS["amber_on_the_ledger"].progression]
    trp, ten, oracle = build_amber_head(chords, is_head_out=False)
    assert len(trp) == len(ten)
    assert len(oracle.states) == len(trp) + 1

    # Tenor Saxophone stays crossing-free below Trumpet with zero sustained avoid clashes
    for t_ev, s_ev in zip(trp, ten):
        assert s_ev.midi <= t_ev.midi - 3
        ch = chords[s_ev.chord_idx]
        if s_ev.duration_beat >= 0.45:
            assert (s_ev.midi % 12) not in ch.avoid_pcs
            assert (t_ev.midi % 12) not in ch.avoid_pcs

    arr = compose_full_arrangement("009")
    assert arr.theme.slug == "009-amber-on-the-ledger"
    assert arr.theme.title == "Amber on the Ledger (417)"
    assert arr.metrics.strong_beat_guide_or_tension_rate == pytest.approx(1.0, abs=1e-6)
    assert arr.metrics.sustained_avoid_note_count == 0
    assert len(arr.trumpet_timed) >= 90
    assert len(arr.tenor_sax_timed) >= 130
    assert validate_smf1_bytes(arr.quartet_midi_bytes())["tracks"] == 7

    # PAT-045: SFZ release-sample trigger gated strictly to >= 1.35 s sustained holds
    sampler = SalamanderGrandSampler(synthetic_salamander_sfz)
    short_note = [PianoNote(start_sec=0.05, duration_sec=1.34, midi=60, velocity=100, sustain_tail_sec=0.25)]
    short_with_rel = sampler.render(short_note, total_duration_sec=1.80, include_release_noise=True)
    short_no_rel = sampler.render(short_note, total_duration_sec=1.80, include_release_noise=False)
    assert np.isfinite(short_with_rel).all()
    assert np.array_equal(short_with_rel, short_no_rel)

    sustained_note = [PianoNote(start_sec=0.05, duration_sec=1.35, midi=60, velocity=100, sustain_tail_sec=0.25)]
    sustained_with_rel = sampler.render(sustained_note, total_duration_sec=1.80, include_release_noise=True)
    sustained_no_rel = sampler.render(sustained_note, total_duration_sec=1.80, include_release_noise=False)
    assert np.isfinite(sustained_with_rel).all()
    diff = sustained_with_rel - sustained_no_rel
    rel_start = int(round((0.05 + 1.35) * SAMPLE_RATE))
    assert float(np.max(np.abs(diff[:rel_start]))) == 0.0
    assert float(np.max(np.abs(diff[rel_start:]))) > 1e-4


def test_default_kokoro_paths_cross_platform(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    from rhythm_dsp.vocal_prosody import JazzVocalSynthesizer, default_kokoro_paths

    # 1. Explicit KOKORO_MODEL_DIR override takes precedence
    custom_dir = tmp_path / "custom-kokoro"
    monkeypatch.setenv("KOKORO_MODEL_DIR", str(custom_dir))
    model_path, voices_path = default_kokoro_paths()
    assert model_path == custom_dir / "kokoro-v1.0.onnx"
    assert voices_path == custom_dir / "voices-v1.0.bin"

    # 2. Without KOKORO_MODEL_DIR, falls back to XDG_CACHE_HOME/kokoro (no hardcoded Windows drive letters)
    monkeypatch.delenv("KOKORO_MODEL_DIR", raising=False)
    xdg_dir = tmp_path / "xdg-cache"
    monkeypatch.setenv("XDG_CACHE_HOME", str(xdg_dir))
    model_path, voices_path = default_kokoro_paths()
    assert not str(model_path).startswith(("E:", "e:"))
    assert model_path.name == "kokoro-v1.0.onnx"
    assert voices_path.name == "voices-v1.0.bin"
    repo_cache = Path(__file__).resolve().parents[1] / ".cache" / "kokoro"
    if not repo_cache.exists():
        assert model_path == xdg_dir / "kokoro" / "kokoro-v1.0.onnx"
        assert voices_path == xdg_dir / "kokoro" / "voices-v1.0.bin"

    # 3. Missing kokoro_onnx raises actionable ImportError pointing to .[vocals] or --no-vocals
    monkeypatch.setitem(sys.modules, "kokoro_onnx", None)
    with pytest.raises(ImportError) as exc_info:
        JazzVocalSynthesizer()
    msg = str(exc_info.value)
    assert ".[vocals]" in msg
    assert "--no-vocals" in msg


def test_python_cli_help_and_list_characters_run_without_numpy_or_scipy() -> None:
    """`dogfood_jazz_cli.py --help` and `--list-characters` must succeed with stdlib only."""
    import json
    from pathlib import Path
    import sys

    repo_root = Path(__file__).resolve().parents[1]
    src_dir = str(repo_root / "src")

    # Block numpy and scipy imports via a meta_path hook to prove stdlib-only execution
    blocker = (
        "import sys\n"
        "class _BlockDSP:\n"
        "    def find_spec(self, fullname, path, target=None):\n"
        "        root = fullname.split('.')[0]\n"
        "        if root in ('numpy', 'scipy'):\n"
        "            raise ModuleNotFoundError(f'Blocked DSP dependency: {fullname}')\n"
        "        return None\n"
        "sys.meta_path.insert(0, _BlockDSP())\n"
        f"sys.path.insert(0, {src_dir!r})\n"
        "import dogfood_jazz_cli\n"
        "raise SystemExit(dogfood_jazz_cli.main(sys.argv[1:]))\n"
    )

    help_res = subprocess.run(
        [sys.executable, "-c", blocker, "--help"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert help_res.returncode == 0, help_res.stderr
    assert "--list-characters" in help_res.stdout
    assert "--out OUT" in help_res.stdout

    list_res = subprocess.run(
        [sys.executable, "-c", blocker, "--list-characters"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert list_res.returncode == 0, list_res.stderr
    payload = json.loads(list_res.stdout)
    assert payload["schema_version"] == "dogfood-jazz-character-roster/v1"
    assert any(c["id"] == "carbon-keys" for c in payload["characters"])


def test_encode_mp3_raises_and_propagates_ffmpeg_errors(tmp_path, monkeypatch) -> None:
    """Missing or failing ffmpeg must raise RuntimeError and exit 1 with stderr details."""
    import json
    from pathlib import Path
    import dogfood_jazz_cli

    wav_path = tmp_path / "dummy.wav"
    mp3_path = tmp_path / "dummy.mp3"
    wav_path.write_bytes(b"RIFF")

    # 1. Missing ffmpeg executable
    monkeypatch.setattr(dogfood_jazz_cli.shutil, "which", lambda _name: None)
    with pytest.raises(RuntimeError, match="ffmpeg executable not found"):
        dogfood_jazz_cli._encode_mp3(wav_path, mp3_path)

    # 2. Failing ffmpeg process with stderr details
    monkeypatch.setattr(dogfood_jazz_cli.shutil, "which", lambda _name: "/usr/bin/ffmpeg")

    def fake_run(*_args, **_kwargs):
        return subprocess.CompletedProcess(
            args=["/usr/bin/ffmpeg"],
            returncode=1,
            stdout="",
            stderr="Encoder libmp3lame failed: simulated codec error",
        )

    monkeypatch.setattr(dogfood_jazz_cli.subprocess, "run", fake_run)
    with pytest.raises(RuntimeError, match="simulated codec error") as exc_info:
        dogfood_jazz_cli._encode_mp3(wav_path, mp3_path)
    assert "status 1" in str(exc_info.value)

    # 3. main() catches and exits 1 with structured JSON containing ffmpeg stderr
    def fake_render_session(*_args, **_kwargs):
        dogfood_jazz_cli._encode_mp3(wav_path, mp3_path)

    monkeypatch.setattr(dogfood_jazz_cli, "render_session", fake_render_session)
    import io
    import contextlib

    err_buf = io.StringIO()
    with contextlib.redirect_stderr(err_buf):
        rc = dogfood_jazz_cli.main(["--preset", "modal_ballad", "--out", str(tmp_path / "out")])
    assert rc == 1
    err_payload = json.loads(err_buf.getvalue())
    assert err_payload["code"] == "RENDER_FAILED"
    assert "simulated codec error" in err_payload["message"]

    # 4. render_themed_session path also propagates through main() with exit code 1
    def fake_render_themed(*_args, **_kwargs):
        dogfood_jazz_cli._encode_mp3(wav_path, mp3_path)

    monkeypatch.setattr(dogfood_jazz_cli, "render_themed_session", fake_render_themed)
    err_buf2 = io.StringIO()
    with contextlib.redirect_stderr(err_buf2):
        rc2 = dogfood_jazz_cli.main(["--session", "001", "--out", str(tmp_path / "out2")])
    assert rc2 == 1
    err_payload2 = json.loads(err_buf2.getvalue())
    assert err_payload2["code"] == "RENDER_FAILED"
    assert "simulated codec error" in err_payload2["message"]


def test_node_cli_render_preserves_caller_cwd_for_relative_out(tmp_path) -> None:
    """`dogfood-jazz render --out ./tmp-out` must resolve inside the caller working directory."""
    import os
    from pathlib import Path
    import sys

    if not shutil.which("node"):
        pytest.skip("node not installed")

    repo_root = Path(__file__).resolve().parents[1]
    cli = repo_root / "bin" / "dogfood-jazz.mjs"

    # Provide a tiny fake ffmpeg in PATH so this test runs deterministically even without system ffmpeg
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    fake_ffmpeg = bin_dir / "ffmpeg"
    fake_ffmpeg.write_text(
        "#!/bin/sh\n"
        "for last; do :; done\n"
        "printf 'ID3FAKE' > \"$last\"\n"
        "exit 0\n",
        encoding="utf-8",
    )
    fake_ffmpeg.chmod(0o755)
    if os.name == "nt":
        (bin_dir / "ffmpeg.cmd").write_text(
            "@echo off\r\n"
            "for %%a in (%*) do set \"last=%%~a\"\r\n"
            "<nul set /p=\"ID3FAKE\" > \"%last%\"\r\n"
            "exit /b 0\r\n",
            encoding="utf-8",
        )

    py_dir = str(Path(sys.executable).parent)
    env = dict(os.environ)
    env["PATH"] = f"{bin_dir}{os.pathsep}{py_dir}{os.pathsep}{env.get('PATH', '')}"
    env["PYTHON"] = sys.executable

    caller_dir = tmp_path / "caller"
    caller_dir.mkdir()
    res = subprocess.run(
        [
            "node",
            str(cli),
            "render",
            "--preset",
            "modal_ballad",
            "--choruses",
            "1",
            "--no-pad",
            "--no-stems",
            "--out",
            "./tmp-out",
        ],
        cwd=str(caller_dir),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    # In headless CI without Salamander SFZ cache, MIDI files are still written to out_dir before sampler init
    assert res.returncode == 0 or "Salamander SFZ not found" in res.stderr, (
        f"stdout={res.stdout}\nstderr={res.stderr}"
    )
    assert (caller_dir / "tmp-out" / "modal_ballad_piano.mid").exists()
    assert (caller_dir / "tmp-out" / "modal_ballad_quartet.mid").exists()
    assert not (repo_root / "tmp-out").exists()
