#!/usr/bin/env python3
"""Compose original, expressive demonstration music tracks (48kHz stereo WAV)
tailored to showcase Tape Echo, Phosphor Drift, Cosmic Rays, and One Ring."""

import math
import pathlib
import struct
import wave
import numpy as np

OUT_DIR = pathlib.Path("/Users/evanbeechem/Projects/9_Very-Good/media-studio/music")
OUT_DIR.mkdir(parents=True, exist_ok=True)
SR = 48000


def write_wav(path: pathlib.Path, stereo: np.ndarray):
    peak = np.max(np.abs(stereo))
    if peak > 0.92:
        stereo = stereo * (0.92 / peak)
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)
    interleaved = np.empty((pcm.shape[1] * 2,), dtype=np.int16)
    interleaved[0::2] = pcm[0]
    interleaved[1::2] = pcm[1]
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(interleaved.tobytes())


def midi_to_hz(m: float) -> float:
    return 440.0 * (2.0 ** ((m - 69.0) / 12.0))


def rhodes_note(freq: float, dur: float, vel: float = 0.7) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    # Warm FM tine + fundamental body
    mod = np.sin(2 * np.pi * freq * 14.0 * t) * np.exp(-t * 18.0) * 0.45
    tine = np.sin(2 * np.pi * freq * 2.0 * t + mod) * np.exp(-t * 6.5) * 0.25
    body = np.sin(2 * np.pi * freq * t) * np.exp(-t * 1.6) * 0.85
    warm = np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t * 3.2) * 0.12
    env = (1.0 - np.exp(-t * 140.0)) * np.exp(-np.maximum(0.0, t - (dur - 0.15)) * 24.0)
    return (body + tine + warm) * env * vel


def pluck_note(freq: float, dur: float, vel: float = 0.75, bright: float = 0.45) -> np.ndarray:
    """Karplus-Strong warm guitar/harp pluck."""
    n = int(dur * SR)
    delay = max(2, int(round(SR / freq)))
    rng = np.random.default_rng(int(freq * 100) & 0xFFFF)
    buf = (rng.uniform(-1.0, 1.0, delay) * 0.9)
    # Soften initial burst
    for _ in range(2):
        buf = 0.5 * buf + 0.5 * np.roll(buf, 1)
    out = np.zeros(n, dtype=np.float64)
    idx = 0
    decay = 0.9965 - (0.0015 * (1.0 - bright))
    prev = 0.0
    for i in range(n):
        cur = buf[idx]
        out[i] = cur
        nxt = buf[(idx + 1) % delay]
        filt = decay * (bright * cur + (1.0 - bright) * 0.5 * (cur + nxt))
        buf[idx] = 0.85 * filt + 0.15 * prev
        prev = buf[idx]
        idx = (idx + 1) % delay
    t = np.arange(n) / SR
    fade = np.minimum(1.0, t / 0.006) * np.exp(-np.maximum(0.0, t - (dur - 0.12)) * 20.0)
    return out * fade * vel


def bass_note(freq: float, dur: float, vel: float = 0.7) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    sig = (
        0.78 * np.sin(2 * np.pi * freq * t)
        + 0.28 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t * 4.5)
        + 0.10 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t * 7.0)
    )
    env = (1.0 - np.exp(-t * 90.0)) * np.exp(-t * 1.4) * np.exp(-np.maximum(0.0, t - (dur - 0.08)) * 30.0)
    return np.tanh(sig * 1.2) * env * vel


def pad_chord(freqs: list[float], dur: float, vel: float = 0.28) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros(n, dtype=np.float64)
    for idx, f in enumerate(freqs):
        det = 1.0 + (0.0018 if idx % 2 == 0 else -0.0016)
        out += 0.55 * np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * f * det * t)
        out += 0.15 * np.sin(2 * np.pi * f * 2.0 * t)
    attack = np.minimum(1.0, t / 0.65)
    release = np.exp(-np.maximum(0.0, t - (dur - 0.8)) * 3.5)
    return (out / max(1, len(freqs))) * attack * release * vel


def add_stereo(mix: np.ndarray, mono: np.ndarray, start_s: float, pan: float = 0.0, gain: float = 1.0):
    s0 = int(start_s * SR)
    if s0 >= mix.shape[1]:
        return
    s1 = min(mix.shape[1], s0 + len(mono))
    chunk = mono[: s1 - s0] * gain
    theta = (pan + 1.0) * (math.pi / 4.0)
    mix[0, s0:s1] += chunk * math.cos(theta)
    mix[1, s0:s1] += chunk * math.sin(theta)


def compose_tape_echo_demo(dur_s: float = 42.0) -> np.ndarray:
    """92 BPM F minor / Ab major neo-soul Rhodes + spacious guitar plucks (leaves room for echoes!)."""
    mix = np.zeros((2, int(dur_s * SR)), dtype=np.float64)
    beat = 60.0 / 92.0
    prog = [
        (41, [53, 60, 63, 67, 70]),  # Fm9
        (39, [51, 58, 62, 65, 70]),  # Eb6/9
        (37, [49, 56, 60, 63, 68]),  # DbMaj9
        (36, [48, 55, 58, 63, 67]),  # Cm7
    ]
    melody = [72, 75, 77, 75, 70, 72, 75, 79, 77, 75, 72, 70, 68, 72, 75, 72]
    bar = 0
    t_cur = 0.5
    while t_cur < dur_s - 2.0:
        b_root, chord = prog[bar % len(prog)]
        # Warm bass on beat 1 & 2.5
        add_stereo(mix, bass_note(midi_to_hz(b_root), beat * 2.2, 0.72), t_cur, pan=0.0, gain=0.65)
        add_stereo(mix, bass_note(midi_to_hz(b_root + 7), beat * 1.2, 0.55), t_cur + beat * 2.5, pan=0.05, gain=0.55)
        # Sparse Rhodes chord stab on beat 1 so Tape Echo blooms across beats 2-4
        for ci, m in enumerate(chord):
            pan = -0.35 + 0.7 * (ci / max(1, len(chord) - 1))
            add_stereo(mix, rhodes_note(midi_to_hz(m), beat * 2.6, 0.48), t_cur + ci * 0.018, pan=pan, gain=0.42)
        # Crisp guitar pluck motifs on beat 2 and 3.5
        m1 = melody[(bar * 2) % len(melody)]
        m2 = melody[(bar * 2 + 1) % len(melody)]
        add_stereo(mix, pluck_note(midi_to_hz(m1), beat * 1.4, 0.85, bright=0.55), t_cur + beat * 1.5, pan=-0.28, gain=0.62)
        add_stereo(mix, pluck_note(midi_to_hz(m2), beat * 1.6, 0.78, bright=0.50), t_cur + beat * 3.0, pan=0.30, gain=0.58)
        bar += 1
        t_cur += beat * 4.0
    return mix


def compose_phosphor_drift_demo(dur_s: float = 42.0) -> np.ndarray:
    """84 BPM D major harmonic intervals & quadrature synth + Rhodes for rich CRT Lissajous art."""
    mix = np.zeros((2, int(dur_s * SR)), dtype=np.float64)
    beat = 60.0 / 84.0
    prog = [
        (38, [50, 57, 62, 66, 69]),  # Dmaj7
        (35, [47, 54, 59, 62, 66]),  # Bm7
        (43, [55, 62, 66, 69, 74]),  # Gmaj9
        (45, [57, 64, 67, 71, 76]),  # A9sus4
    ]
    bar = 0
    t_cur = 0.25
    while t_cur < dur_s - 2.0:
        b_root, chord = prog[bar % len(prog)]
        bar_dur = beat * 4.0
        # Pure harmonic quadrature voices (sin left, cos/phase-offset right) -> Lissajous circles/knots
        n = int(bar_dur * SR)
        t = np.arange(n) / SR
        f0 = midi_to_hz(chord[0])
        f1 = midi_to_hz(chord[2])  # 5th/octave
        env = np.minimum(1.0, t / 0.35) * np.exp(-np.maximum(0.0, t - (bar_dur - 0.5)) * 4.0)
        l_sig = (0.55 * np.sin(2 * np.pi * f0 * t) + 0.35 * np.sin(2 * np.pi * f1 * t)) * env * 0.42
        r_sig = (0.55 * np.cos(2 * np.pi * f0 * t) + 0.35 * np.sin(2 * np.pi * f1 * 1.5 * t + 0.7)) * env * 0.42
        s0 = int(t_cur * SR)
        s1 = min(mix.shape[1], s0 + n)
        mix[0, s0:s1] += l_sig[: s1 - s0]
        mix[1, s0:s1] += r_sig[: s1 - s0]

        add_stereo(mix, bass_note(midi_to_hz(b_root), bar_dur * 0.9, 0.65), t_cur, pan=0.0, gain=0.50)
        for idx, step in enumerate([0.0, 1.0, 2.0, 3.0]):
            m = chord[(idx + bar) % len(chord)] + 12
            add_stereo(mix, rhodes_note(midi_to_hz(m), beat * 1.8, 0.55), t_cur + step * beat, pan=(-0.4 if idx % 2 == 0 else 0.4), gain=0.38)
        bar += 1
        t_cur += bar_dur
    return mix


def compose_cosmic_rays_demo(dur_s: float = 42.0) -> np.ndarray:
    """78 BPM C# minor / E major ethereal ambient plucks + lush pad swells for granular clouds."""
    mix = np.zeros((2, int(dur_s * SR)), dtype=np.float64)
    beat = 60.0 / 78.0
    prog = [
        (37, [49, 56, 61, 64, 68]),  # C#m9
        (45, [57, 64, 68, 71, 76]),  # Amaj9
        (40, [52, 59, 64, 68, 71]),  # Emaj7
        (47, [59, 66, 68, 73, 75]),  # B6/9
    ]
    arp = [0, 2, 4, 3, 1, 4, 2, 3]
    bar = 0
    t_cur = 0.3
    while t_cur < dur_s - 2.0:
        b_root, chord = prog[bar % len(prog)]
        bar_dur = beat * 4.0
        add_stereo(mix, pad_chord([midi_to_hz(m) for m in chord], bar_dur, 0.42), t_cur, pan=0.0, gain=0.55)
        add_stereo(mix, bass_note(midi_to_hz(b_root), bar_dur * 0.92, 0.65), t_cur, pan=0.0, gain=0.50)
        for step in range(8):
            note_m = chord[arp[step % len(arp)]] + (12 if step % 3 == 0 else 0)
            pan = -0.55 + 1.1 * (step / 7.0)
            add_stereo(mix, pluck_note(midi_to_hz(note_m), beat * 1.6, 0.72, bright=0.65), t_cur + step * (beat * 0.5), pan=pan, gain=0.45)
        bar += 1
        t_cur += bar_dur
    return mix


def compose_one_ring_bed(dur_s: float = 42.0) -> np.ndarray:
    """105 BPM G major uplifting modern studio groove for One Ring broadcast workflow showcase."""
    mix = np.zeros((2, int(dur_s * SR)), dtype=np.float64)
    beat = 60.0 / 105.0
    prog = [
        (43, [55, 62, 66, 69, 74]),  # Gmaj9
        (40, [52, 59, 62, 67, 71]),  # Em9
        (36, [48, 55, 59, 62, 67]),  # Cmaj9
        (38, [50, 57, 60, 64, 69]),  # D9sus4
    ]
    bar = 0
    t_cur = 0.0
    while t_cur < dur_s - 1.5:
        b_root, chord = prog[bar % len(prog)]
        bar_dur = beat * 4.0
        add_stereo(mix, pad_chord([midi_to_hz(m) for m in chord[:4]], bar_dur, 0.30), t_cur, pan=0.0, gain=0.45)
        for b_off in [0.0, 1.5, 2.5]:
            add_stereo(mix, bass_note(midi_to_hz(b_root), beat * 1.1, 0.62), t_cur + b_off * beat, pan=0.0, gain=0.52)
        for step in [0.0, 0.75, 1.5, 2.5, 3.25]:
            m = chord[int(step * 2) % len(chord)]
            add_stereo(mix, rhodes_note(midi_to_hz(m), beat * 1.1, 0.45), t_cur + step * beat, pan=0.25 if int(step) % 2 == 0 else -0.25, gain=0.35)
        bar += 1
        t_cur += bar_dur
    return mix


def main():
    tracks = {
        "tape_echo_dry.wav": compose_tape_echo_demo(42.0),
        "phosphor_drift_dry.wav": compose_phosphor_drift_demo(42.0),
        "cosmic_rays_dry.wav": compose_cosmic_rays_demo(42.0),
        "one_ring_bed.wav": compose_one_ring_bed(42.0),
    }
    for name, audio in tracks.items():
        p = OUT_DIR / name
        write_wav(p, audio)
        print(f"Composed {p} ({audio.shape[1] / SR:.1f}s)")


if __name__ == "__main__":
    main()
