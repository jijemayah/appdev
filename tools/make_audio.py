"""Writes all the ORIGINAL music and sounds as WAV files, using only Python.

    python tools/make_audio.py

Tala's theme is the four notes E G D C. It hides in most of the tracks and is only
played in full at the assembly.
"""

import array
import math
import random
import wave
from pathlib import Path

RATE = 22050
OUT = Path(__file__).resolve().parent.parent / "assets" / "audio"
NOTES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def freq(name):
    letter, rest = name[0], name[1:]
    semi = NOTES[letter]
    if rest[0] == "#":
        semi, rest = semi + 1, rest[1:]
    elif rest[0] == "b":
        semi, rest = semi - 1, rest[1:]
    return 440 * 2 ** ((semi + 12 * (int(rest) + 1) - 69) / 12)


def tone(buf, start, length, hz, volume, wave_kind, decay):
    """Mix one note into buf. Wraps around the end, so loops have no gap."""
    n, size = int(length * RATE), len(buf)
    begin = int(start * RATE)
    step = hz / RATE
    phase = 0.0
    env = volume
    fall = math.exp(-decay / RATE)
    release = max(1, int(0.02 * RATE))
    for i in range(n):
        if wave_kind == "tri":
            v = 4 * abs(phase - 0.5) - 1
        elif wave_kind == "pulse":
            v = 0.6 if phase < 0.25 else -0.2
        else:
            v = math.sin(6.283185 * phase)
        a = env
        if i < 90:
            a *= i / 90
        if n - i < release:
            a *= (n - i) / release
        buf[(begin + i) % size] += v * a
        phase += step
        if phase >= 1:
            phase -= 1
        env *= fall


def write(name, buf, peak=0.8):
    top = max(1e-6, max(abs(v) for v in buf))
    scale = 32767 * peak / top
    data = array.array("h", (int(v * scale) for v in buf))
    OUT.mkdir(parents=True, exist_ok=True)
    with wave.open(str(OUT / f"{name}.wav"), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(data.tobytes())


def song(name, bpm, chords, melody, lead="pulse", arp=True, bass="tri", beats_per_bar=4, peak=0.6,
         lead_decay=2.2):
    """chords: one per bar, such as "C3 E3 G3". melody: "E5:1 -:1 G5:.5"."""
    beat = 60 / bpm
    buf = [0.0] * int(len(chords) * beats_per_bar * beat * RATE)
    for bar, chord in enumerate(chords):
        t0 = bar * beats_per_bar * beat
        names = chord.split()
        root = freq(names[0]) / 2
        tone(buf, t0, beat * 1.8, root, 0.34, bass, 1.4)
        if beats_per_bar == 4:
            tone(buf, t0 + 2 * beat, beat * 1.8, root, 0.26, bass, 1.4)
        if arp:
            for i in range(beats_per_bar * 2):
                tone(buf, t0 + i * beat / 2, beat * 0.9, freq(names[i % len(names)]) * 2, 0.10,
                     "sin", 3)
        else:
            for n in names:
                tone(buf, t0, beat * beats_per_bar, freq(n), 0.12, "sin", 0.6)
    t = 0.0
    for token in melody.split():
        note, beats = token.split(":")
        beats = float(beats)
        if note != "-":
            tone(buf, t * beat, beats * beat * 1.05, freq(note), 0.24, lead, lead_decay)
            tone(buf, t * beat + 0.14, beats * beat, freq(note), 0.06, "sin", lead_decay)
        t += beats
    expected = len(chords) * beats_per_bar
    assert abs(t - expected) < 1e-6, f"{name}: melody has {t} beats, chords have {expected}"
    write(name, buf, peak)


def music():
    C, Am, F, G, Em, Dm = "C3 E3 G3", "A2 C3 E3", "F2 A2 C3", "G2 B2 D3", "E2 G2 B2", "D3 F3 A3"
    song("title", 72, [C, Am, F, G, C, Em, F, G],
         "E5:1 G5:1 D5:1 C5:1  -:2 A4:1 C5:1  A4:1 C5:1 F5:1.5 E5:.5  D5:3 -:1 "
         "E5:1 G5:1 D5:1 C5:1  B4:1 G4:1 -:2  A4:1 C5:1 E5:1 D5:1  D5:4", lead="sin")
    song("hall", 92, [C, F, C, G, Am, F, C, G],
         "G4:1 C5:1 E5:1 D5:.5 C5:.5  A4:2 -:1 C5:1  E5:1 G5:1 D5:1 C5:1  D5:3 -:1 "
         "C5:1 A4:1 C5:1 E5:1  F5:1.5 E5:.5 C5:2  E5:.5 D5:.5 C5:1 G4:2  B4:1 D5:1 G4:2", lead="tri")
    song("canteen", 126, [C, C, F, F, G, G, C, G],
         "E5:.5 E5:.5 G5:.5 E5:.5 C5:1 -:1  E5:.5 G5:.5 A5:.5 G5:.5 E5:1 -:1 "
         "F5:.5 F5:.5 A5:.5 F5:.5 C5:1 -:1  A5:.5 G5:.5 F5:.5 E5:.5 D5:1 -:1 "
         "G5:.5 F5:.5 D5:.5 B4:.5 D5:1 -:1  G4:.5 B4:.5 D5:.5 F5:.5 G5:1 -:1 "
         "E5:.5 G5:.5 D5:.5 C5:.5 E5:1 C5:1  D5:1 B4:1 G4:1 -:1", lead_decay=4)
    song("classrooms", 104, [C, Am, Dm, G, C, Am, F, G],
         "C5:1 E5:1 G5:1  A5:1 G5:1 E5:1  F5:1 E5:1 D5:1  B4:2 -:1 "
         "E5:1 G5:1 D5:1  C5:2 A4:1  A4:1 C5:1 F5:1  D5:2 -:1", lead="tri", beats_per_bar=3)
    song("council", 108, [Am, Am, Dm, Am, F, G, Am, "E2 G#2 B2"],
         "A4:.5 -:.5 A4:.5 -:.5 C5:1 B4:.5 A4:.5  E5:1 -:1 C5:1 -:1 "
         "D5:.5 -:.5 F5:.5 -:.5 E5:1 D5:.5 C5:.5  A4:2 -:2 "
         "C5:.5 -:.5 F5:.5 -:.5 A5:1 G5:.5 F5:.5  G5:1 D5:1 B4:1 -:1 "
         "E5:.5 G5:.5 D5:.5 C5:.5 A4:2  B4:1 G#4:1 E4:1 -:1", lead_decay=5)
    song("faculty", 66, [Am, F, C, Em, Am, F, Dm, "E2 G#2 B2"],
         "E5:1.5 D5:.5 C5:2  A4:3 -:1  G4:1 C5:1 E5:1 D5:1  B4:3 -:1 "
         "E5:1 G5:1 D5:1 C5:1  A4:3 -:1  F4:1 A4:1 D5:1 C5:1  B4:3 -:1", lead="sin", arp=False)
    song("library", 58, [Am, Em, F, C, Am, Em, F, Em],
         "E5:2 G5:2  D5:2 -:2  C5:2 A4:2  G4:3 -:1  A4:1 C5:1 E5:2  D5:2 B4:2  "
         "C5:1 A4:1 F4:2  E4:3 -:1", lead="sin", lead_decay=1.2)
    song("finale", 80, [C, G, Am, F, C, G, F, C, Am, Em, F, G, C, G, F, C],
         "E5:1 G5:1 D5:1 C5:1  D5:2 B4:1 D5:1  C5:1 E5:1 A5:1.5 G5:.5  F5:3 E5:1 "
         "E5:1 G5:1 D5:1 C5:1  D5:1 G5:1 B5:2  A5:1 G5:1 F5:1 E5:1  C5:3 -:1 "
         "A4:1 C5:1 E5:2  G5:1 E5:1 B4:2  A4:1 C5:1 F5:2  G5:1 F5:1 D5:2 "
         "E5:1 G5:1 D5:1 C5:1  D5:1 G5:1 B5:2  A5:1 C6:1 G5:1 E5:1  C5:4", lead="tri")
    buf = [0.0] * (RATE * 16)
    for t, n in ((0, "C3"), (4, "B2"), (8, "C3"), (12, "Bb2")):
        tone(buf, t, 5, freq(n), 0.3, "sin", 0.3)
        tone(buf, t, 5, freq(n) * 1.007, 0.3, "sin", 0.3)
    tone(buf, 6, 3, freq("E5"), 0.06, "sin", 1)
    tone(buf, 13, 3, freq("G5"), 0.05, "sin", 1)
    write("blank", buf, 0.45)


def jingle(name, notes, kind="pulse", peak=0.6, decay=7, tail=0.25):
    """notes: (start seconds, length seconds, note)"""
    end = max(t + d for t, d, _ in notes) + tail
    buf = [0.0] * int(end * RATE)
    for t, d, n in notes:
        tone(buf, t, d, freq(n), 0.3, kind, decay)
    write(name, buf, peak)


def noise(name, seconds, start_hz, end_hz, peak=0.5, seed=1):
    rng = random.Random(seed)
    n = int(seconds * RATE)
    buf, value = [], 0.0
    hold, count = 1, 0
    for i in range(n):
        t = i / n
        if count <= 0:
            value = rng.uniform(-1, 1)
            hz = start_hz + (end_hz - start_hz) * t
            hold = max(1, int(RATE / hz))
            count = hold
        count -= 1
        buf.append(value * (1 - t) ** 1.5 * min(1, i / 200))
    write(name, buf, peak)


def sounds():
    jingle("move", [(0, .04, "E5")], peak=.25, tail=.02)
    jingle("confirm", [(0, .06, "G5"), (.05, .09, "C6")], peak=.35, tail=.03)
    jingle("cancel", [(0, .06, "E5"), (.05, .09, "A4")], peak=.3, tail=.03)
    jingle("correct", [(0, .1, "C5"), (.08, .1, "E5"), (.16, .1, "G5"), (.24, .3, "C6")], peak=.5)
    jingle("wrong", [(0, .14, "E4"), (.13, .14, "Eb4"), (.26, .24, "D4")], "tri", peak=.5)
    jingle("clue", [(0, .08, "A5"), (.07, .2, "E6")], "sin", peak=.4)
    jingle("level", [(0, .1, "C5"), (.09, .1, "G5"), (.18, .1, "E5"), (.27, .1, "G5"), (.36, .4, "C6")],
           peak=.5, decay=4)
    jingle("save", [(0, .5, "E5"), (.12, .5, "G5"), (.24, .5, "D6"), (.36, .8, "C6")], "sin", peak=.5, decay=3)
    jingle("chapter", [(0, .3, "E5"), (.25, .3, "G5"), (.5, .3, "D5"), (.75, .9, "C5"), (.75, .9, "E4"),
                       (.75, .9, "G4")], "tri", peak=.6, decay=2.5)
    jingle("pop", [(0, .05, "C5"), (.04, .07, "A5")], "sin", peak=.45, tail=.02)
    jingle("item", [(0, .08, "G5"), (.07, .08, "B5"), (.14, .25, "D6")], peak=.4)
    jingle("release", [(i * .06, .4, n) for i, n in enumerate(
        ["C4", "E4", "G4", "B4", "C5", "E5", "G5", "B5", "C6", "E6", "G6"])], "sin", peak=.55, decay=3)
    noise("page", .28, 9000, 3000, .3)
    noise("door", .3, 900, 300, .45, 2)
    noise("rumble", 1.1, 220, 60, .7, 3)
    noise("flicker", .35, 5000, 800, .3, 4)
    for i, n in enumerate(("C4", "G3", "C4", "E4", "G4", "B4", "E5")):
        jingle(f"voice{i}", [(0, .045, n)], "pulse" if i < 6 else "sin", peak=.22, tail=.01, decay=12)


if __name__ == "__main__":
    sounds()
    music()
    total = sum(p.stat().st_size for p in OUT.glob("*.wav"))
    print(f"{len(list(OUT.glob('*.wav')))} files, {total / 1e6:.1f} MB")
