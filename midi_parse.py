#!/usr/bin/env python3
"""MIDI file parser/generator. Zero dependencies."""
import struct, sys

NOTE_NAMES = ["C","C#","D","D#","E","F","F#","G","G#","A","A#","B"]

def note_name(n):
    return f"{NOTE_NAMES[n%12]}{n//12-1}"

def note_number(name):
    name = name.strip()
    for i, n in enumerate(NOTE_NAMES):
        if name.upper().startswith(n) and len(n) == len(name)-1:
            octave = int(name[len(n):])
            return i + (octave+1)*12
    return 60

class MidiEvent:
    def __init__(self, delta, status, data=b""):
        self.delta = delta
        self.status = status
        self.data = data

    def __repr__(self):
        if self.status & 0xF0 == 0x90:
            ch = self.status & 0x0F
            note = self.data[0] if self.data else 0
            vel = self.data[1] if len(self.data) > 1 else 0
            return f"NoteOn(ch={ch}, note={note_name(note)}, vel={vel}, delta={self.delta})"
        return f"Event(status=0x{self.status:02x}, delta={self.delta})"

def _vlq_encode(value):
    result = [value & 0x7F]
    value >>= 7
    while value:
        result.append((value & 0x7F) | 0x80)
        value >>= 7
    return bytes(reversed(result))

def _vlq_decode(data, offset):
    value = 0
    while offset < len(data):
        b = data[offset]; offset += 1
        value = (value << 7) | (b & 0x7F)
        if not (b & 0x80): break
    return value, offset

def create_midi(notes, tempo=120, channel=0):
    ticks_per_beat = 480
    us_per_beat = int(60_000_000 / tempo)
    events = bytearray()
    # Tempo meta event
    events.extend(b"\x00\xFF\x51\x03")
    events.extend(struct.pack(">I", us_per_beat)[1:])
    for note, duration_beats, velocity in notes:
        if isinstance(note, str): note = note_number(note)
        ticks = int(duration_beats * ticks_per_beat)
        # Note on
        events.extend(_vlq_encode(0))
        events.extend(bytes([0x90|channel, note, velocity]))
        # Note off
        events.extend(_vlq_encode(ticks))
        events.extend(bytes([0x80|channel, note, 0]))
    # End of track
    events.extend(b"\x00\xFF\x2F\x00")
    track = b"MTrk" + struct.pack(">I", len(events)) + bytes(events)
    header = b"MThd" + struct.pack(">IHH", 6, 0, 1) + struct.pack(">H", ticks_per_beat)
    return header + track

if __name__ == "__main__":
    notes = [(60, 1, 100), (62, 1, 100), (64, 1, 100), (65, 1, 100), (67, 2, 100)]
    midi = create_midi(notes)
    with open("output.mid", "wb") as f:
        f.write(midi)
    print(f"Wrote output.mid ({len(midi)} bytes)")
