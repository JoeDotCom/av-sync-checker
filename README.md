# AV Sync Checker

Zero-install tools for checking camera-to-camera and audio-to-video sync in a vMix / NDI production.

- **Generator** (`generator/`): open on any phone or iPad on stage. It flashes white and beeps on a fixed cadence, all from one clock.
- **Analyzer** (planned): open on a second phone in the control room and point it at the vMix multiview. It reports per-camera frame delays and an audio ms delay to enter in vMix.

Everything is plain HTML/JS with no build step. Camera, mic and wake lock need **HTTPS** (or `localhost`).

## Generator

| Element | Purpose |
|---|---|
| Full-screen white flash | Visual event; timing is taken from the **rising edge** |
| Beep (1 kHz) | Audio event; aimed at the exact display frame that shows the flash |
| Marker (2 kHz, every 5th, "MARK") | Pairs the right flash with the right beep when offsets are large |
| `#n` | Event sequence number |
| Big clock (`s.cc`, mod 10 s) | Manual check: freeze or screenshot the multiview. The difference between two tiles' readings is their latency difference; the **lower** reading is the **later** camera. |

### Timing notes

- Each beep is scheduled with `AudioContext.getOutputTimestamp()` against the predicted on-glass time of the flash frame (vsync-snapped). Within the browser's own timing model, flash vs beep agree to well under 1 ms.
- What the browser can't see (real speaker latency, panel latency) is a **constant per device**. Calibration measures it, and you enter it as **AV trim** (ms; + delays the beep).
- **Display lead** (frames) estimates draw-to-glass delay. Because a mistake here shifts the beep by the same amount, calibration absorbs it too. Just leave it alone once calibrated.
- Stats overlay (tap while running) shows refresh rate, audio latency figures and the clock path. Note these when calibrating so you can tell when a device changes behavior.

### Settings (saved per device)

Interval 2000 ms · Flash 100 ms · Beep 100 ms @ 1000 Hz · Marker 2000 Hz every 5 · Volume 0.9 · AV trim 0 · Display lead 1 frame
