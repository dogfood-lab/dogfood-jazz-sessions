"""CLI entrypoint for vocal-critic (`python -m vocal_critic preflight|audit ...`)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .critic import audit_vocal_performance
from .preflight import audit_score_preflight


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="vocal-critic",
        description="5-Pillar Eyes + Ears Music Craft Critic for open-source vocal & jazz synthesis.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_pre = sub.add_parser("preflight", help="Run Pre-GPU melodic singability & harmony check on a score JSON.")
    p_pre.add_argument("--score", type=Path, required=True, help="Path to score JSON file.")

    p_aud = sub.add_parser("audit", help="Run 5-pillar acoustic, visual-flow, and optional local Ear/Eye audit.")
    p_aud.add_argument("--vocal", type=Path, required=True, help="Isolated vocal WAV path.")
    p_aud.add_argument("--backing", type=Path, default=None, help="Backing/instrumental WAV path for CQT consonance.")
    p_aud.add_argument("--mix", type=Path, default=None, help="Full mixed WAV path for local Ear models.")
    p_aud.add_argument("--score", type=Path, default=None, help="Optional score JSON for uncorrected A4=440 pitch audit.")
    p_aud.add_argument("--singer", type=str, default=None, help="Filter score phrases by singer name (e.g. solomon/celeste).")
    p_aud.add_argument("--window", type=str, default=None, help="Optional start:end window in seconds (e.g. 10:56).")
    p_aud.add_argument("--svg", type=Path, default=None, help="Optional output path for Visual Pitch-vs-Harmony SVG.")
    p_aud.add_argument("--png", type=Path, default=None, help="Optional output path for Visual Pitch-vs-Harmony PNG.")
    p_aud.add_argument("--ears", action="store_true", help="Enable local Apache-2.0 Ear models (Qwen2.5-Omni-7B + CLAP).")
    p_aud.add_argument("--eye", action="store_true", help="Enable local Ollama Vision Eye (qwen3-vl:8b-instruct on PNG).")
    p_aud.add_argument("--reference-mix", type=Path, default=None, help="Reference champion mix WAV for Pairwise A/B Ear mode.")
    p_aud.add_argument("--no-fcpe", action="store_true", help="Force pure-NumPy YIN pitch tracker (CPU-only mode).")
    p_aud.add_argument("--per", type=float, default=None, help="Optional externally measured assembled Whisper PER percent.")
    p_aud.add_argument("--title", type=str, default=None, help="Optional report title.")
    p_aud.add_argument("--out-json", type=Path, default=None, help="Optional path to save full JSON report.")

    args = parser.parse_args(argv)
    if args.cmd == "preflight":
        sc = json.loads(args.score.read_text(encoding="utf-8"))
        rep = audit_score_preflight(sc)
        print(json.dumps(rep.to_dict(), indent=2))
        return 0 if rep.verdict != "FAIL" else 1

    win = None
    if args.window:
        sep = ":" if ":" in args.window else ("," if "," in args.window else None)
        if sep is None:
            parser.error(f"Invalid --window '{args.window}': expected START:END or START,END in seconds.")
        a_s, b_s = args.window.split(sep, 1)
        try:
            win = (float(a_s), float(b_s))
        except ValueError:
            parser.error(f"Invalid --window '{args.window}': start and end must be numbers.")
        if win[1] <= win[0]:
            parser.error(f"Invalid --window '{args.window}': end must be greater than start.")
    sc = json.loads(args.score.read_text(encoding="utf-8")) if args.score else None
    rep = audit_vocal_performance(
        vocal_wav=args.vocal,
        backing_wav=args.backing,
        mix_wav=args.mix,
        score=sc,
        singer_filter=args.singer,
        window_sec=win,
        out_svg=args.svg,
        out_png=args.png,
        enable_ears=args.ears,
        enable_eye=args.eye,
        reference_mix_wav=args.reference_mix,
        use_fcpe=not args.no_fcpe,
        assembled_per_pct=args.per,
        title=args.title,
    )
    payload = json.dumps(rep.to_dict(), indent=2)
    if args.out_json:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(payload + "\n", encoding="utf-8")
    print(payload)
    return 0 if rep.verdict != "FAIL" else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
