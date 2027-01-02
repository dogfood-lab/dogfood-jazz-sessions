"""Zero-dependency Standard MIDI Format-1 (480 PPQN) encoder and round-trip validator."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import struct
from typing import Sequence


@dataclass(frozen=True)
class MidiNote:
    """Single MIDI note event in tick coordinates."""

    start_tick: int
    duration_tick: int
    pitch: int
    velocity: int


@dataclass(frozen=True)
class MidiTrack:
    """Single SMF-1 track assigned to one MIDI channel and GM program."""

    name: str
    channel: int  # 0..15 (9 = GM percussion)
    program: int  # 0..127
    notes: tuple[MidiNote, ...]


def _encode_vlq(val: int) -> bytes:
    if val < 0:
        raise ValueError(f"VLQ value must be non-negative, got {val}")
    buf = [val & 0x7F]
    val >>= 7
    while val > 0:
        buf.append((val & 0x7F) | 0x80)
        val >>= 7
    return bytes(reversed(buf))


def _decode_vlq(data: bytes, pos: int) -> tuple[int, int]:
    val = 0
    while True:
        b = data[pos]
        pos += 1
        val = (val << 7) | (b & 0x7F)
        if not (b & 0x80):
            return val, pos


def encode_smf1_midi(
    tracks: Sequence[MidiTrack],
    bpm: float = 120.0,
    ppqn: int = 480,
    numerator: int = 4,
    denominator: int = 4,
) -> bytes:
    """Encode multi-track Standard MIDI Format-1 bytes.

    Track 0 is the conductor chunk (tempo + time signature). Every NoteOff (0x80)
    is strictly ordered before NoteOn (0x90) at identical tick timestamps so
    repeated unison pitches never clip their successors.
    """
    mpqn = int(round(60_000_000.0 / bpm))
    denom_pow = {1: 0, 2: 1, 4: 2, 8: 3, 16: 4}.get(denominator, 2)
    t0 = b"\x00\xFF\x51\x03" + mpqn.to_bytes(3, "big")
    t0 += b"\x00\xFF\x58\x04" + bytes([numerator & 0xFF, denom_pow, 24, 8])
    t0 += b"\x00\xFF\x2F\x00"
    chunks = [b"MTrk" + struct.pack(">I", len(t0)) + t0]

    for tr in tracks:
        ch = tr.channel & 0x0F
        events: list[tuple[int, int, int, bytes]] = []
        for n in tr.notes:
            t_on = max(0, int(round(n.start_tick)))
            t_off = max(t_on + 1, int(round(n.start_tick + max(1, n.duration_tick))))
            p = max(0, min(127, int(n.pitch)))
            v = max(1, min(127, int(n.velocity)))
            # Priority: 0 = NoteOff, 1 = NoteOn (strictly prevents retrigger cutoff)
            events.append((t_on, 1, p, bytes([0x90 | ch, p, v])))
            events.append((t_off, 0, p, bytes([0x80 | ch, p, 0])))

        events.sort(key=lambda e: (e[0], e[1], e[2]))

        body = bytearray()
        nm = tr.name.encode("utf-8")
        body += b"\x00\xFF\x03" + _encode_vlq(len(nm)) + nm
        if ch != 9:  # Skip program change on GM percussion channel 10 (0-indexed 9)
            body += b"\x00" + bytes([0xC0 | ch, tr.program & 0x7F])

        prev_tick = 0
        for tick, _, _, msg in events:
            body += _encode_vlq(tick - prev_tick) + msg
            prev_tick = tick
        body += b"\x00\xFF\x2F\x00"
        chunks.append(b"MTrk" + struct.pack(">I", len(body)) + bytes(body))

    header = b"MThd" + struct.pack(">IHHH", 6, 1, len(chunks), ppqn)
    return header + b"".join(chunks)


def write_smf1_midi(
    path: str | Path,
    tracks: Sequence[MidiTrack],
    bpm: float = 120.0,
    ppqn: int = 480,
) -> Path:
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(encode_smf1_midi(tracks, bpm=bpm, ppqn=ppqn))
    return out_path


def validate_smf1_bytes(data: bytes) -> dict[str, int | float | bool]:
    """Round-trip parse and validate SMF-1 header, delta ticks, and balanced NoteOn/NoteOff."""
    if len(data) < 14 or data[:4] != b"MThd":
        raise ValueError("Invalid MThd header")
    hdr_len, fmt, n_tracks, ppqn = struct.unpack(">IHHH", data[4:14])
    if hdr_len != 6 or fmt != 1:
        raise ValueError(f"Expected Format-1 SMF header, got len={hdr_len} fmt={fmt}")

    pos = 14
    parsed_tracks = 0
    note_ons = 0
    note_offs = 0
    open_notes: dict[tuple[int, int], int] = {}
    bpm = 120.0

    for _ in range(n_tracks):
        if data[pos : pos + 4] != b"MTrk":
            raise ValueError(f"Missing MTrk magic at offset {pos}")
        trk_len = struct.unpack(">I", data[pos + 4 : pos + 8])[0]
        pos += 8
        end = pos + trk_len
        running_status = 0
        while pos < end:
            delta, pos = _decode_vlq(data, pos)
            if delta < 0:
                raise ValueError("Negative delta tick")
            status = data[pos]
            if status == 0xFF:
                meta_type = data[pos + 1]
                pos += 2
                m_len, pos = _decode_vlq(data, pos)
                payload = data[pos : pos + m_len]
                pos += m_len
                if meta_type == 0x51 and m_len == 3:
                    mpqn = int.from_bytes(payload, "big")
                    bpm = 60_000_000.0 / mpqn
            elif status in (0xF0, 0xF7):
                pos += 1
                s_len, pos = _decode_vlq(data, pos)
                pos += s_len
            else:
                if status & 0x80:
                    running_status = status
                    pos += 1
                else:
                    status = running_status
                kind = status & 0xF0
                ch = status & 0x0F
                if kind in (0xC0, 0xD0):
                    pos += 1
                elif kind in (0x80, 0x90, 0xA0, 0xB0, 0xE0):
                    d1, d2 = data[pos], data[pos + 1]
                    pos += 2
                    if kind == 0x90 and d2 > 0:
                        note_ons += 1
                        open_notes[(ch, d1)] = open_notes.get((ch, d1), 0) + 1
                    elif kind == 0x80 or (kind == 0x90 and d2 == 0):
                        note_offs += 1
                        open_notes[(ch, d1)] = open_notes.get((ch, d1), 0) - 1
                else:
                    raise ValueError(f"Unknown status byte 0x{status:02X}")
        parsed_tracks += 1

    unclosed = sum(abs(v) for v in open_notes.values())
    return {
        "valid": parsed_tracks == n_tracks and note_ons == note_offs and unclosed == 0,
        "tracks": parsed_tracks,
        "ppqn": ppqn,
        "bpm": round(bpm, 3),
        "note_ons": note_ons,
        "note_offs": note_offs,
        "unclosed_notes": unclosed,
    }
