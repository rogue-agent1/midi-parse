#!/usr/bin/env python3
"""midi_parse - MIDI file parser and generator."""
import sys, struct

def write_varlen(value):
    result = []
    result.append(value & 0x7F)
    value >>= 7
    while value:
        result.append((value & 0x7F) | 0x80)
        value >>= 7
    return bytes(reversed(result))

def read_varlen(data, offset):
    value = 0
    while offset < len(data):
        b = data[offset]
        value = (value << 7) | (b & 0x7F)
        offset += 1
        if not (b & 0x80):
            break
    return value, offset

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

def note_to_midi(name):
    for i, n in enumerate(NOTE_NAMES):
        if name[:-1] == n:
            return i + 12 * (int(name[-1]) + 1)
    return 60

def midi_to_note(num):
    octave = num // 12 - 1
    return f"{NOTE_NAMES[num % 12]}{octave}"

class MidiTrack:
    def __init__(self):
        self.events = []

    def note_on(self, tick, channel, note, velocity=100):
        self.events.append((tick, 0x90 | channel, note, velocity))
        return self

    def note_off(self, tick, channel, note):
        self.events.append((tick, 0x80 | channel, note, 0))
        return self

    def to_bytes(self):
        self.events.sort(key=lambda e: e[0])
        data = bytearray()
        prev_tick = 0
        for tick, status, d1, d2 in self.events:
            delta = tick - prev_tick
            data.extend(write_varlen(delta))
            data.extend([status, d1, d2])
            prev_tick = tick
        data.extend(write_varlen(0))
        data.extend([0xFF, 0x2F, 0x00])
        header = struct.pack(">4sI", b"MTrk", len(data))
        return header + bytes(data)

def create_midi(tracks, ticks_per_beat=480):
    header = struct.pack(">4sIHHH", b"MThd", 6, 1 if len(tracks) > 1 else 0, len(tracks), ticks_per_beat)
    return header + b"".join(t.to_bytes() for t in tracks)

def test():
    assert write_varlen(0) == b"\x00"
    assert write_varlen(127) == b"\x7f"
    assert write_varlen(128) == b"\x81\x00"
    for v in [0, 1, 127, 128, 255, 16383, 2097151]:
        enc = write_varlen(v)
        dec, _ = read_varlen(enc, 0)
        assert dec == v, f"varlen roundtrip failed for {v}"
    assert note_to_midi("C4") == 60
    assert note_to_midi("A4") == 69
    assert midi_to_note(60) == "C4"
    assert midi_to_note(69) == "A4"
    t = MidiTrack()
    t.note_on(0, 0, 60, 100)
    t.note_off(480, 0, 60)
    data = t.to_bytes()
    assert data[:4] == b"MTrk"
    midi = create_midi([t])
    assert midi[:4] == b"MThd"
    assert len(midi) > 20
    print("All tests passed!")

if __name__ == "__main__":
    test() if "--test" in sys.argv else print("midi_parse: MIDI parser/generator. Use --test")
