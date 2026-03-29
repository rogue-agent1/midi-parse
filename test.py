from midi_parse import create_midi, note_name, note_number, _vlq_encode, _vlq_decode
assert note_name(60) == "C4"
assert note_name(69) == "A4"
assert note_number("C4") == 60
vlq = _vlq_encode(128)
val, _ = _vlq_decode(vlq, 0)
assert val == 128
midi = create_midi([(60, 1, 100), (64, 1, 100)])
assert midi[:4] == b"MThd"
assert b"MTrk" in midi
print("MIDI tests passed")