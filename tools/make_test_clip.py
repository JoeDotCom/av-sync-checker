#!/usr/bin/env python3
"""Make a known-in-sync flash + beep clip for room calibration.

Play it as a vMix input, put one analyzer box on its tile, and save
"Room" calibration. The flash frame and the beep start on exactly the same
sample-accurate instant in the file, using the same pattern as the generator
(2 s interval, 100 ms flash/beep, every 5th event is a marker: 2 kHz beep and
a 3x longer flash).

Audio is uncompressed PCM in a .mov so there is no AAC encoder delay to
throw the sync off.

Usage: python3 tools/make_test_clip.py [fps ...]   (default: 29.97 59.94)
Needs numpy and ffmpeg.
"""
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np

W, H = 1280, 720
SECS = 60
SR = 48000
PERIOD_S, FLASH_S, TONE_S = 2.0, 0.100, 0.100
MARK_EVERY = 5
RATES = {"23.976": Fraction(24000, 1001), "25": Fraction(25), "29.97": Fraction(30000, 1001),
         "30": Fraction(30), "50": Fraction(50), "59.94": Fraction(60000, 1001), "60": Fraction(60)}


def make(label: str, out_dir: Path) -> Path:
    fps = RATES[label]
    nframes = int(SECS * fps)
    nevents = int(SECS / PERIOD_S)
    # Event k starts on the frame nearest k * PERIOD; the beep starts at that frame's exact time.
    start = [round(k * PERIOD_S * fps) for k in range(nevents)]
    flash = np.zeros(nframes, bool)
    for k, n in enumerate(start):
        dur = FLASH_S * (3 if k % MARK_EVERY == 0 else 1)
        flash[n:n + max(1, round(dur * fps))] = True

    audio = np.zeros(int(SECS * SR), np.float32)
    t = np.arange(int(TONE_S * SR)) / SR
    env = np.minimum(1, np.minimum(t / 0.001, (TONE_S - t) / 0.003))
    for k, n in enumerate(start):
        hz = 2000 if k % MARK_EVERY == 0 else 1000
        s0 = round(float(Fraction(n) / fps * SR))   # exact sample of the flash frame
        seg = 0.7 * env * np.sin(2 * np.pi * hz * t)
        audio[s0:s0 + len(seg)] += seg[: len(audio) - s0]

    out = out_dir / f"sync-test-{label}.mov"
    wav = out_dir / f".tmp-{label}.wav"
    pcm = (np.clip(audio, -1, 1) * 32767).astype("<i2")
    import wave
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())

    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
           "-i", str(wav),
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-g", str(round(fps)),
           "-c:a", "pcm_s16le", "-shortest", str(out)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    black = np.full((H, W), 16, np.uint8)
    white = np.full((H, W), 235, np.uint8)
    for f in flash:
        p.stdin.write((white if f else black).tobytes())
    p.stdin.close()
    p.wait()
    wav.unlink()
    if p.returncode:
        sys.exit(f"ffmpeg failed for {label}")
    return out


if __name__ == "__main__":
    labels = sys.argv[1:] or ["29.97", "59.94"]
    out_dir = Path(__file__).resolve().parent.parent / "test-clips"
    out_dir.mkdir(exist_ok=True)
    for lb in labels:
        print(make(lb, out_dir))
