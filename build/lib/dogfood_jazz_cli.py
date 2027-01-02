"""Reproducible session & full-length themed album renderer CLI for dogfood-jazz-sessions."""

from __future__ import annotations

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import shutil
import subprocess
import sys

from jazz_improv import (
    PRESETS,
    THEMED_SESSIONS,
    compose_full_arrangement,
    improvise_jazz,
)

_LAZY_DSP_ATTRS: dict[str, tuple[str, str | None]] = {
    "np": ("numpy", None),
    "BassNote": ("rhythm_dsp", "BassNote"),
    "DrumHit": ("rhythm_dsp", "DrumHit"),
    "GuitarNote": ("rhythm_dsp", "GuitarNote"),
    "HornNote": ("rhythm_dsp", "HornNote"),
    "HornSectionSampler": ("rhythm_dsp", "HornSectionSampler"),
    "JazzVocalSynthesizer": ("rhythm_dsp", "JazzVocalSynthesizer"),
    "PianoNote": ("rhythm_dsp", "PianoNote"),
    "SalamanderGrandSampler": ("rhythm_dsp", "SalamanderGrandSampler"),
    "StereoStem": ("rhythm_dsp", "StereoStem"),
    "VocalCueReceipt": ("rhythm_dsp", "VocalCueReceipt"),
    "VocalCueSpec": ("rhythm_dsp", "VocalCueSpec"),
    "apply_vocal_midrange_duck": ("rhythm_dsp", "apply_vocal_midrange_duck"),
    "load_character_roster": ("rhythm_dsp.characters", "load_character_roster"),
    "mix_quartet": ("rhythm_dsp", "mix_quartet"),
    "render_brushed_drums": ("rhythm_dsp", "render_brushed_drums"),
    "render_hammond_b3": ("rhythm_dsp", "render_hammond_b3"),
    "render_jazz_trumpet": ("rhythm_dsp", "render_jazz_trumpet"),
    "render_nylon_guitar": ("rhythm_dsp", "render_nylon_guitar"),
    "render_tenor_sax": ("rhythm_dsp", "render_tenor_sax"),
    "render_upright_bass": ("rhythm_dsp", "render_upright_bass"),
    "render_warm_pad": ("rhythm_dsp", "render_warm_pad"),
    "resolve_character_voice": ("rhythm_dsp.characters", "resolve_character_voice"),
    "write_wav_stereo": ("rhythm_dsp", "write_wav_stereo"),
}


def __getattr__(name: str) -> object:
    spec = _LAZY_DSP_ATTRS.get(name)
    if spec is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    from importlib import import_module

    module_name, attr_name = spec
    mod = import_module(module_name)
    value = mod if attr_name is None else getattr(mod, attr_name)
    globals()[name] = value
    return value


def _ensure_dsp_imports() -> None:
    """Populate lazy DSP symbols in module globals without overwriting patched attributes."""
    g = globals()
    for name in _LAZY_DSP_ATTRS:
        if name not in g:
            __getattr__(name)


def _encode_mp3(wav_path: Path, mp3_path: Path) -> Path:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError(
            f"ffmpeg executable not found in PATH while encoding {wav_path} -> {mp3_path}"
        )
    cmd = [
        ffmpeg,
        "-y",
        "-loglevel",
        "error",
        "-nostdin", "-threads", "1", "-filter_threads", "1",
        "-i",
        str(wav_path),
        "-threads", "1",
        "-codec:a",
        "libmp3lame",
        "-b:a",
        "256k",
        str(mp3_path),
    ]
    res = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=90)
    if res.returncode != 0:
        stderr = (res.stderr or "").strip() or "(no stderr output)"
        raise RuntimeError(
            f"ffmpeg exited with status {res.returncode} while encoding {wav_path} -> {mp3_path}: {stderr}"
        )
    return mp3_path


def render_themed_session(
    session_key: str,
    out_dir: Path,
    seed: int | None = None,
    with_vocals: bool = True,
    write_stems: bool = True,
    form: str | None = None,
) -> dict[str, object]:
    """Render a themed composition, including instrumental trading sessions."""
    if session_key == "010":
        from rhythm_dsp.trade_render import render_trade

        arr = compose_full_arrangement(session_key, seed, form=form)
        return render_trade(arr, out_dir, form or "album", write_stems, _encode_mp3)
    if form is not None:
        raise ValueError("--form applies only to session 010")
    _ensure_dsp_imports()

    out_dir.mkdir(parents=True, exist_ok=True)
    arr = compose_full_arrangement(session_key=session_key, seed_override=seed)
    style = arr.preset.style
    dur = arr.total_duration_sec
    sr = 44_100
    n_total = max(1, int(round(dur * sr)))

    # 1. Write reproducible SMF-1 MIDI files
    piano_mid = out_dir / f"{arr.theme.slug}_piano.mid"
    quartet_mid = out_dir / f"{arr.theme.slug}_quartet.mid"
    piano_mid.write_bytes(arr.piano_only_midi_bytes())
    quartet_mid.write_bytes(arr.quartet_midi_bytes())

    # 2. Convert microtimed tracks into DSP events
    solo_piano_notes = [
        PianoNote(
            start_sec=e.start_sec,
            duration_sec=e.duration_sec,
            midi=e.midi,
            velocity=e.velocity,
            sustain_tail_sec=0.80 if style == "gospel_ballad" else (0.72 if style == "modal_ballad" else 0.38),
        )
        for e in arr.piano_solo_timed
    ]
    comp_piano_notes = [
        PianoNote(
            start_sec=e.start_sec,
            duration_sec=e.duration_sec,
            midi=e.midi,
            velocity=e.velocity,
            sustain_tail_sec=0.98 if style == "gospel_ballad" else (0.92 if style == "modal_ballad" else 0.42),
        )
        for e in arr.comp_timed
    ]
    bass_acc_notes = [
        BassNote(e.start_sec, e.duration_sec, e.midi, e.velocity)
        for e in arr.bass_accompany_timed
    ]
    bass_solo_notes = [
        BassNote(e.start_sec, e.duration_sec, e.midi, e.velocity)
        for e in arr.bass_solo_timed
    ]
    drum_hits = [
        DrumHit(e.start_sec, e.midi, e.velocity, e.duration_sec)
        for e in arr.drums_timed
    ]

    # 3. Synthesize Primary Lead/Comping Instruments:
    #    - Modal Ballad & Bebop: 16-velocity-layer Yamaha C5 Salamander Concert Grand
    #    - Euclidean Bossa ('Salt Air & Nylon'): Jobim Concert Grand melody + Gilberto Spanish Nylon-String batida comping!
    #    - Nocturnal Two-Horn Quintet ('Amber on the Ledger', 009): Salamander Concert Grand + Two-Horn Frontline + Hammond B3 Chorale glow!
    is_amber = arr.preset.preset_id == "amber_on_the_ledger"
    sampler = SalamanderGrandSampler()
    if style == "euclidean_bossa":
        solo_bossa_piano = [
            PianoNote(e.start_sec, e.duration_sec, e.midi, e.velocity, 0.54)
            for e in arr.piano_solo_timed
        ]
        solo_g_notes = [
            GuitarNote(e.start_sec, e.duration_sec, e.midi, e.velocity, is_lead=True)
            for e in arr.piano_solo_timed
        ]
        comp_g_notes = [
            GuitarNote(e.start_sec, e.duration_sec, e.midi, e.velocity, is_lead=False)
            for e in arr.comp_timed
        ]
        piano_solo_audio = (
            sampler.render(solo_bossa_piano, dur, warmth_tilt_hz=7600.0)
            + render_nylon_guitar(solo_g_notes, dur, seed=arr.theme.seed, pan=0.14) * (10.0 ** (-6.5 / 20.0))
        )
        piano_comp_audio = render_nylon_guitar(comp_g_notes, dur, seed=arr.theme.seed + 7, pan=-0.22) * (10.0 ** (-0.6 / 20.0))
        pad_audio = render_warm_pad(comp_piano_notes, dur)
        pad_gain_db = 0.6
        pad_stem_label = "pad"
    elif style == "gospel_ballad":
        piano_solo_audio = sampler.render(solo_piano_notes, dur, warmth_tilt_hz=8100.0)
        piano_comp_audio = sampler.render(comp_piano_notes, dur, warmth_tilt_hz=6600.0)
        # Gentle analog tape saturation on gospel piano bus prevents rare polyphonic grace+bell hammer
        # coincidences from spiking peak headroom by +4 dB over the rest of the ballad
        for p_arr in (piano_solo_audio, piano_comp_audio):
            pk = float(np.max(np.abs(p_arr)))
            if pk > 0.85:
                p_arr[:] = 0.85 * np.tanh(p_arr / 0.85)
        # Authentic Crescent City Hammond B3 tonewheel organ + dual-rotor Leslie 122 Chorale!
        pad_audio = render_hammond_b3(comp_piano_notes, dur, seed=arr.theme.seed)
        pad_gain_db = 2.4
        pad_stem_label = "hammond_b3_chorale"
    elif is_amber:
        piano_solo_audio = sampler.render(solo_piano_notes, dur, warmth_tilt_hz=8000.0)
        piano_comp_audio = sampler.render(comp_piano_notes, dur, warmth_tilt_hz=6600.0)
        # Warm breathing Hammond B3 Chorale glow tucked softly beneath the nocturnal quintet
        pad_audio = render_hammond_b3(comp_piano_notes, dur, seed=arr.theme.seed)
        pad_gain_db = -3.0
        pad_stem_label = "hammond_b3_chorale"
    else:
        piano_solo_audio = sampler.render(solo_piano_notes, dur, warmth_tilt_hz=8400.0)
        piano_comp_audio = sampler.render(comp_piano_notes, dur, warmth_tilt_hz=6800.0)
        pad_audio = render_warm_pad(comp_piano_notes, dur)
        has_horns_flag = bool(arr.trumpet_timed or arr.tenor_sax_timed)
        pad_gain_db = -3.5 if has_horns_flag else (4.0 if style == "modal_ballad" else 1.6)
        pad_stem_label = "pad"

    has_horns = bool(arr.trumpet_timed or arr.tenor_sax_timed)
    trumpet_audio = np.zeros((n_total, 2), dtype=np.float64)
    tenor_sax_audio = np.zeros((n_total, 2), dtype=np.float64)
    if has_horns:
        horn_sampler = HornSectionSampler()
        if arr.trumpet_timed:
            trp_notes = [
                HornNote(e.start_sec, e.duration_sec, e.midi, e.velocity)
                for e in arr.trumpet_timed
            ]
            trumpet_audio = render_jazz_trumpet(
                trp_notes, dur, sr=sr, seed=arr.theme.seed, pan=-0.22 if is_amber else -0.24, sampler=horn_sampler
            )
        if arr.tenor_sax_timed:
            ten_notes = [
                HornNote(e.start_sec, e.duration_sec, e.midi, e.velocity)
                for e in arr.tenor_sax_timed
            ]
            tenor_sax_audio = render_tenor_sax(
                ten_notes, dur, sr=sr, seed=arr.theme.seed + 17, pan=0.22 if is_amber else 0.24, sampler=horn_sampler
            )

    bass_acc_audio = render_upright_bass(bass_acc_notes, dur, seed=arr.theme.seed, pan=-0.12)
    bass_solo_audio = render_upright_bass(bass_solo_notes, dur, seed=arr.theme.seed + 101, pan=-0.04)
    # Spotlight the Upright Bass Feature Solo (+3.2 dB warm presence over standard walking accompaniment)
    bass_full_audio = bass_acc_audio + bass_solo_audio * (10.0 ** (3.2 / 20.0))

    stir = (
        0.018
        if is_amber
        else (
            0.006
            if has_horns
            else (
                0.013
                if style == "gospel_ballad"
                else (0.028 if style == "modal_ballad" else (0.012 if style == "bebop_swing" else 0.010))
            )
        )
    )
    drums_audio = render_brushed_drums(
        drum_hits,
        dur,
        bpm=arr.preset.bpm,
        seed=arr.theme.seed,
        continuous_stir_level=stir,
    )

    # 4. Synthesize & P-Center / Void-MLU schedule Kokoro-82M character vocal cues
    #    - Off-mic bandstand musicians (`carbon-keys`, `ray-wood`, `clara-nylon`, `keith-breath`)
    #      route to their saved room stems with zero piano ducking.
    #    - Deliberate in-the-mic Featured Vocalists (`celeste-ribbon`, `julian-poet`)
    #      route to the front RCA 44-BX ribbon bus with gentle -1.8 dB midrange comping ducking!
    vocal_buses_by_char: dict[str, tuple[np.ndarray, object]] = {}
    vocal_receipts: list[VocalCueReceipt] = []
    max_lead_duck_db = 0.0
    vocal_lead_mic_bus = np.zeros((n_total, 2), dtype=np.float64)

    if with_vocals and arr.vocal_windows:
        # Build union of active lead solo intervals (Piano RH + Horns + Upright Bass Solo) so voice NEVER steps on a lead note!
        lead_intervals = [
            (e.start_sec, e.start_sec + e.duration_sec)
            for e in (*arr.piano_solo_timed, *arr.bass_solo_timed, *arr.trumpet_timed, *arr.tenor_sax_timed)
        ]
        vsynth = JazzVocalSynthesizer()
        for w in arr.vocal_windows:
            spec = VocalCueSpec(
                cue_id=str(w["cue_id"]),
                archetype=str(w["archetype"]),
                text=str(w["text"]),
                target_window_start_sec=float(w["window_start_sec"]),
                target_window_end_sec=float(w["window_end_sec"]),
                chord_root_pc=int(w["chord_root_pc"]),
                chord_quality=str(w["chord_quality"]),
            )
            res = vsynth.synthesize_cue(
                spec,
                solo_intervals_sec=lead_intervals,
                bpm=arr.preset.bpm,
                k_swing=arr.preset.swing_scale,
                sr=sr,
            )
            if res is None:
                continue
            clip, rec = res
            char_cfg = resolve_character_voice(spec.archetype)
            vocal_receipts.append(rec)
            # Also register this cue's span so consecutive cues never overlap
            lead_intervals.append((rec.wav_start_sec, rec.wav_end_sec))
            s_idx = max(0, int(round(rec.wav_start_sec * sr)))
            e_idx = min(n_total, s_idx + len(clip))
            if char_cfg.id not in vocal_buses_by_char:
                vocal_buses_by_char[char_cfg.id] = (np.zeros((n_total, 2), dtype=np.float64), char_cfg)
            char_bus, _ = vocal_buses_by_char[char_cfg.id]
            char_bus[s_idx:e_idx] += clip[: e_idx - s_idx]
            if char_cfg.mic_mode == "in_the_mic_lead_vocalist":
                vocal_lead_mic_bus[s_idx:e_idx] += clip[: e_idx - s_idx]
                max_lead_duck_db = min(max_lead_duck_db, char_cfg.duck_comp_db)

    piano_combined_inst = piano_solo_audio * (10.0 ** (1.6 / 20.0)) + piano_comp_audio * (10.0 ** (-1.8 / 20.0))
    if max_lead_duck_db < 0.0 and float(np.max(np.abs(vocal_lead_mic_bus))) > 1e-6:
        piano_combined_ducked = apply_vocal_midrange_duck(piano_combined_inst, vocal_lead_mic_bus, duck_db=max_lead_duck_db, sr=sr)
        ducked_pad = apply_vocal_midrange_duck(pad_audio, vocal_lead_mic_bus, duck_db=max_lead_duck_db, sr=sr)
    else:
        piano_combined_ducked = piano_combined_inst
        ducked_pad = pad_audio

    mix_rt60 = 0.82 if is_amber else 0.78
    stem_reverb_rt60 = 0.78
    reverb_cache: dict[object, object] = {}

    try:
        if write_stems:
            stems_dir = out_dir / "stems"
            stems_dir.mkdir(exist_ok=True)
            if len(vocal_buses_by_char) == 1:
                vocal_sum = next(iter(vocal_buses_by_char.values()))[0]
            else:
                vocal_sum = np.zeros((n_total, 2), dtype=np.float64)
                for c_bus, _ in vocal_buses_by_char.values():
                    vocal_sum += c_bus
            cache_stems = stem_reverb_rt60 == mix_rt60
            for s_name, s_aud, s_rev, s_pd in (
                ("piano", piano_combined_inst, 0.21, 9.1),
                ("trumpet", trumpet_audio, 0.24, 11.4),
                ("tenor_sax", tenor_sax_audio, 0.25, 11.4),
                (pad_stem_label, pad_audio, 0.36, 9.1),
                ("bass", bass_full_audio, 0.08, 12.6),
                ("drums", drums_audio, 0.17, 7.8),
                ("vocals", vocal_sum, 0.52, 10.5),
            ):
                if float(np.max(np.abs(s_aud))) > 1e-7:
                    use_cache = reverb_cache if (cache_stems and (s_name != "vocals" or len(vocal_buses_by_char) == 1)) else None
                    sm, _ = mix_quartet(
                        [StereoStem(s_name, s_aud, 0.0, s_rev, s_pd)],
                        target_lufs=-19.0,
                        reverb_rt60=stem_reverb_rt60,
                        reverb_cache=use_cache,
                        compute_report=False,
                    )
                    write_wav_stereo(stems_dir / f"{s_name}.wav", sm)

        # 5. Master Primary Flagship Cut (Acoustic Trio/Quintet + Velvet Pad / Hammond B3 Chorale + Character Vocals!)
        drum_gain_db = -6.0 if is_amber else (-5.8 if has_horns else -6.8)
        drum_rev = 0.18 if is_amber else 0.17
        bass_gain_db = -2.6 if has_horns else -3.0
        piano_gain_db = -0.4 if is_amber else (-0.5 if has_horns else 0.0)
        piano_rev = 0.22 if is_amber else 0.21
        pad_rev = 0.38 if is_amber else 0.36
        mix_target_lufs = -16.5 if is_amber else -16.0
        horn_stems: list[StereoStem] = []
        if has_horns:
            if float(np.max(np.abs(trumpet_audio))) > 1e-7:
                horn_stems.append(
                    StereoStem(
                        "trumpet",
                        trumpet_audio,
                        gain_db=-1.0 if is_amber else -1.2,
                        reverb_send=0.25 if is_amber else 0.24,
                        predelay_ms=11.4,
                    )
                )
            if float(np.max(np.abs(tenor_sax_audio))) > 1e-7:
                horn_stems.append(
                    StereoStem(
                        "tenor_sax",
                        tenor_sax_audio,
                        gain_db=-0.8 if is_amber else -1.0,
                        reverb_send=0.26 if is_amber else 0.25,
                        predelay_ms=11.4,
                    )
                )

        flagship_stems = [
            StereoStem("piano", piano_combined_ducked, gain_db=piano_gain_db, reverb_send=piano_rev, predelay_ms=9.1),
            *horn_stems,
            StereoStem(pad_stem_label, ducked_pad, gain_db=pad_gain_db, reverb_send=pad_rev, predelay_ms=9.5),
            StereoStem("bass", bass_full_audio, gain_db=bass_gain_db, reverb_send=0.08, predelay_ms=12.6),
            StereoStem("drums", drums_audio, gain_db=drum_gain_db, reverb_send=drum_rev, predelay_ms=7.8),
        ]
        if with_vocals and vocal_receipts:
            for char_id, (char_bus, char_cfg) in vocal_buses_by_char.items():
                if float(np.max(np.abs(char_bus))) > 1e-7:
                    flagship_stems.append(
                        StereoStem(
                            f"vocal_{char_id}",
                            char_bus,
                            gain_db=float(char_cfg.direct_gain_db),
                            reverb_send=float(char_cfg.reverb_send),
                            predelay_ms=float(char_cfg.predelay_ms),
                        )
                    )

        # Smooth studio fade-out at the end of the Coda tail
        fade_sec = 2.6 if is_amber else 2.4
        fo_n = min(n_total // 6, int(fade_sec * sr))
        fade_curve = (
            (0.5 * (1.0 + np.cos(np.pi * np.arange(fo_n) / fo_n)))[:, None]
            if fo_n > 10
            else None
        )

        # Render Unplugged -> Instrumental -> Studio so shared sub-bus wet tails reuse cleanly
        # even when write_stems=False or mix_rt60 differs from stem_reverb_rt60.
        unplug_mix, unplug_report = mix_quartet(
            [
                StereoStem("piano", piano_combined_inst, gain_db=piano_gain_db, reverb_send=piano_rev, predelay_ms=9.1),
                *horn_stems,
                StereoStem("bass", bass_full_audio, gain_db=bass_gain_db, reverb_send=0.08, predelay_ms=12.6),
                StereoStem("drums", drums_audio, gain_db=drum_gain_db, reverb_send=drum_rev, predelay_ms=7.8),
            ],
            target_lufs=mix_target_lufs,
            ceiling_dbfs=-1.2,
            reverb_rt60=mix_rt60,
            reverb_cache=reverb_cache,
        )
        if fade_curve is not None:
            unplug_mix[-fo_n:] *= fade_curve
        unplug_wav = write_wav_stereo(out_dir / "master_unplugged_trio.wav", unplug_mix)
        unplug_mp3_ok = bool(_encode_mp3(unplug_wav, out_dir / "master_unplugged_trio.mp3"))

        inst_mix, inst_report = mix_quartet(
            [
                StereoStem("piano", piano_combined_inst, gain_db=piano_gain_db, reverb_send=piano_rev, predelay_ms=9.1),
                *horn_stems,
                StereoStem(pad_stem_label, pad_audio, gain_db=pad_gain_db, reverb_send=pad_rev, predelay_ms=9.5),
                StereoStem("bass", bass_full_audio, gain_db=bass_gain_db, reverb_send=0.08, predelay_ms=12.6),
                StereoStem("drums", drums_audio, gain_db=drum_gain_db, reverb_send=drum_rev, predelay_ms=7.8),
            ],
            target_lufs=mix_target_lufs,
            ceiling_dbfs=-1.2,
            reverb_rt60=mix_rt60,
            reverb_cache=reverb_cache,
        )
        if fade_curve is not None:
            inst_mix[-fo_n:] *= fade_curve
        inst_wav = write_wav_stereo(out_dir / "master_instrumental.wav", inst_mix)
        inst_mp3_ok = bool(_encode_mp3(inst_wav, out_dir / "master_instrumental.mp3"))

        master_mix, master_report = mix_quartet(
            flagship_stems,
            target_lufs=mix_target_lufs,
            ceiling_dbfs=-1.2,
            reverb_rt60=mix_rt60,
            reverb_cache=reverb_cache,
        )
        if fade_curve is not None:
            master_mix[-fo_n:] *= fade_curve
        master_wav = write_wav_stereo(out_dir / "master_studio.wav", master_mix)
        master_mp3_ok = bool(_encode_mp3(master_wav, out_dir / "master_studio.mp3"))
    finally:
        reverb_cache.clear()

    manifest: dict[str, object] = {
        "theme": asdict(arr.theme),
        "preset": asdict(arr.preset),
        "sections": [asdict(s) for s in arr.sections],
        "metrics": arr.metrics.to_dict(),
        "bass_feature_solo_notes": len(arr.bass_solo_timed),
        "trumpet_notes": len(arr.trumpet_timed),
        "tenor_sax_notes": len(arr.tenor_sax_timed),
        "vocal_cues": [r.to_dict() for r in vocal_receipts],
        "audio_master_studio": asdict(master_report),
        "audio_master_instrumental": asdict(inst_report),
        "audio_master_unplugged": asdict(unplug_report),
        "artifacts": {
            "piano_midi": piano_mid.name,
            "quartet_midi": quartet_mid.name,
            "master_studio_mp3": "master_studio.mp3" if master_mp3_ok else None,
            "master_instrumental_mp3": "master_instrumental.mp3" if inst_mp3_ok else None,
            "master_unplugged_mp3": "master_unplugged_trio.mp3" if unplug_mp3_ok else None,
        },
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def render_session(
    preset_id: str,
    out_dir: Path,
    seed: int | None = None,
    choruses: int | None = None,
    bpm: float | None = None,
    include_pad_ab: bool = True,
    write_stems: bool = True,
) -> dict[str, object]:
    """Short-form preset take renderer (kept for quick A/B prototyping)."""
    _ensure_dsp_imports()

    out_dir.mkdir(parents=True, exist_ok=True)
    take = improvise_jazz(preset_id, seed=seed, choruses=choruses, bpm=bpm)

    piano_mid = out_dir / f"{preset_id}_piano.mid"
    quartet_mid = out_dir / f"{preset_id}_quartet.mid"
    piano_mid.write_bytes(take.piano_only_midi_bytes())
    quartet_mid.write_bytes(take.quartet_midi_bytes())

    solo_piano_notes = [
        PianoNote(e.start_sec, e.duration_sec, e.midi, e.velocity, 0.68)
        for e in take.solo_timed
    ]
    comp_piano_notes = [
        PianoNote(e.start_sec, e.duration_sec, e.midi, e.velocity, 0.88)
        for e in take.comp_timed
    ]
    bass_notes = [BassNote(e.start_sec, e.duration_sec, e.midi, e.velocity) for e in take.bass_timed]
    drum_hits = [DrumHit(e.start_sec, e.midi, e.velocity, e.duration_sec) for e in take.drums_timed]

    dur = take.total_duration_sec
    sampler = SalamanderGrandSampler()
    piano_audio = (
        sampler.render(solo_piano_notes, dur, warmth_tilt_hz=8400.0) * (10.0 ** (1.5 / 20.0))
        + sampler.render(comp_piano_notes, dur, warmth_tilt_hz=6800.0) * (10.0 ** (-1.8 / 20.0))
    )
    bass_audio = render_upright_bass(bass_notes, dur, seed=take.preset.seed)
    drums_audio = render_brushed_drums(drum_hits, dur, bpm=take.preset.bpm, seed=take.preset.seed)

    reverb_cache: dict[object, object] = {}
    try:
        trio_mix, trio_report = mix_quartet(
            [
                StereoStem("piano", piano_audio, 0.0, 0.21, 9.1),
                StereoStem("bass", bass_audio, -3.2, 0.08, 12.6),
                StereoStem("drums", drums_audio, -6.8, 0.17, 7.8),
            ],
            target_lufs=-16.0,
            reverb_cache=reverb_cache,
        )
        trio_wav = write_wav_stereo(out_dir / "mix_trio.wav", trio_mix)
        _encode_mp3(trio_wav, out_dir / "mix_trio.mp3")

        if include_pad_ab:
            pad_audio = render_warm_pad(comp_piano_notes, dur)
            pad_mix, _ = mix_quartet(
                [
                    StereoStem("piano", piano_audio, 0.0, 0.21, 9.1),
                    StereoStem("pad", pad_audio, 4.0, 0.36, 9.1),
                    StereoStem("bass", bass_audio, -3.2, 0.08, 12.6),
                    StereoStem("drums", drums_audio, -6.8, 0.17, 7.8),
                ],
                target_lufs=-16.0,
                reverb_cache=reverb_cache,
                compute_report=False,
            )
            pad_wav = write_wav_stereo(out_dir / "mix_trio_pad.wav", pad_mix)
            _encode_mp3(pad_wav, out_dir / "mix_trio_pad.mp3")
    finally:
        reverb_cache.clear()

    manifest = {"preset": asdict(take.preset), "metrics": take.metrics.to_dict(), "audio_trio": asdict(trio_report)}
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render or inspect dogfood-jazz-sessions compositions and vocal characters.")
    parser.add_argument("--list-characters", action="store_true",
                        help="Print the saved bandstand & featured vocalist character roster as JSON and exit.")
    parser.add_argument("--session", choices=sorted(THEMED_SESSIONS.keys()), default=None,
                        help="Render a themed composition (001..010).")
    parser.add_argument("--form", choices=("rehearsal", "club", "album"),
                        help="Instrumental session 010 only. Defaults to the album.")
    parser.add_argument("--preset", choices=sorted(PRESETS.keys()), default="modal_ballad")
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--choruses", type=int, default=None)
    parser.add_argument("--bpm", type=float, default=None)
    parser.add_argument("--out", type=Path, default=None,
                        help="Output directory for rendered MIDI, audio masters, and manifest.json.")
    parser.add_argument("--no-vocals", action="store_true")
    parser.add_argument("--no-pad", action="store_true")
    parser.add_argument("--no-stems", action="store_true")
    args = parser.parse_args(argv)
    if args.form is not None and args.session != "010":
        parser.error("--form applies only to session 010")

    if args.list_characters:
        try:
            loader = globals().get("load_character_roster") or __getattr__("load_character_roster")
            by_id, _, ethos = loader()
        except Exception as exc:
            sys.stderr.write(
                json.dumps(
                    {
                        "code": "ROSTER_LOAD_FAILED",
                        "message": str(exc),
                        "hint": "Ensure the packaged character roster (roster/characters.json) is intact or reinstall dogfood-jazz-sessions.",
                        "retryable": False,
                    }
                )
                + "\n"
            )
            return 1
        print(
            json.dumps(
                {
                    "schema_version": "dogfood-jazz-character-roster/v1",
                    "jazz_ethos": ethos,
                    "characters": [c.to_dict() for c in by_id.values()],
                },
                indent=2,
            )
        )
        return 0

    if args.out is None:
        sys.stderr.write(
            json.dumps(
                {
                    "code": "MISSING_OUT_DIR",
                    "message": "The --out <directory> argument is required when rendering a session or preset.",
                    "hint": "Pass --out sessions/001-sodium-rain-on-fifth, or pass --list-characters to inspect the voice roster.",
                    "retryable": False,
                }
            )
            + "\n"
        )
        return 2

    try:
        if args.session is not None:
            manifest = render_themed_session(
                session_key=args.session,
                out_dir=args.out,
                seed=args.seed,
                with_vocals=not args.no_vocals,
                write_stems=not args.no_stems,
                form=args.form,
            )
            print(
                json.dumps(
                    {
                        "title": manifest["theme"]["title"],
                        "composer": manifest["theme"]["composer"],
                        "duration_sec": manifest["audio_master_studio"]["duration_sec"],
                        "vocal_cues": len(manifest["vocal_cues"]),
                        "bass_feature_solo_notes": manifest["bass_feature_solo_notes"],
                        "audio_master_studio": manifest["audio_master_studio"],
                    },
                    indent=2,
                )
            )
            return 0

        manifest = render_session(
            preset_id=args.preset,
            out_dir=args.out,
            seed=args.seed,
            choruses=args.choruses,
            bpm=args.bpm,
            include_pad_ab=not args.no_pad,
            write_stems=not args.no_stems,
        )
        print(json.dumps(manifest, indent=2))
        return 0
    except Exception as exc:
        sys.stderr.write(
            json.dumps(
                {
                    "code": "RENDER_FAILED",
                    "message": str(exc),
                    "hint": "Verify Salamander Grand V3 (.cache/salamander) and Kokoro-82M (KOKORO_MODEL_DIR) paths, or pass --no-vocals.",
                    "retryable": False,
                }
            )
            + "\n"
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
