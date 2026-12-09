# AV Sync Checker

Zero-install tools for checking camera-to-camera and audio-to-video sync in a vMix / NDI production, using two phones.

- **Generator** (`generator/`): on stage. It flashes white and beeps on a fixed interval, all from one clock.
- **Analyzer** (`analyzer/`): in the control room. Point it at the vMix multiview and it reports the video delay (frames) for each camera and the audio delay (ms) to enter in vMix.
- **Test clips** (`test-clips/`): known-in-sync flash + beep clips for room calibration.

Plain HTML/JS, no build step. Camera, mic and wake lock need **HTTPS**, so use GitHub Pages or any HTTPS host.

## Show-day workflow

1. **Generator** on a phone or iPad: tap Start. Hold it where all cameras see the screen, with the speaker close to a stage mic that feeds the audio board.
2. **Analyzer** on a second phone, **held sideways**: Start camera + mic, then point it at the multiview. Tap the generator's screen in each camera tile (Cam 1, Cam 2, …). Keep those tiles in **one horizontal row** on the monitor (see Orientation).
3. After 5 or more events per box, the analyzer shows **frames to add per camera** and **ms to add to audio**. Enter them in vMix, reset, and confirm it reads about 0.

vMix notes: video delay is in Input Settings › Advanced (whole frames). Audio delay is in the input's Audio Settings (ms). **Video delay does not delay that input's audio.** With board audio entering on the host camera's XLR, the audio delay goes on that camera's input.

## Orientation

- **Analyzer: always sideways (landscape).** Phone camera sensors use a rolling shutter that reads lines along the sensor's long side. Sideways, the read sweeps top to bottom across the monitor, the same direction the monitor itself redraws, so tiles in one horizontal row are captured together. Upright, the sweep runs left to right, and side-by-side tiles are captured 10–30 ms apart. That shows up as a fake camera offset. The page shows a warning while the phone is upright, notes it on the results, and clears the boxes if the phone is rotated mid-run, since the frame dimensions change.
- **Generator: either way.** The flash fills the screen. Choose whatever makes the screen largest in all camera shots and puts the speaker nearest the stage mic. Hold it the same way you did during device-pair calibration, because its position in the analyzer's frame shifts the reading by a few ms.

## Calibration

The analyzer's AV number includes delays from the phones themselves and from the control-room monitor and speakers. Two calibrations remove them. Camera-to-camera results do not need either one.

| Calibration | How | Redo when |
|---|---|---|
| **Device pair** | Point the analyzer straight at the generator phone (about 30 cm), one box on its screen, 10+ events, then tap *Save device pair* | Either phone or browser changes |
| **Room** | Play `test-clips/sync-test-<fps>.mov` as a vMix input, one box on its tile, audio through the control-room speakers, 10+ events, then tap *Save room* | Monitor, its picture mode, or speakers change |

## Generator

| Element | Purpose |
|---|---|
| Full-screen white flash | Visual event; timing is taken from the **rising edge** |
| Beep (1 kHz) | Audio event; aimed at the exact display frame that shows the flash |
| Marker every 5th: 2 kHz beep, **3x longer flash**, "MARK" | Lets the analyzer pair the right flash with the right beep |
| Jitter (0–40 ms random per event) | Spreads the flash across camera-frame phases so averaging works |
| `#n` | Event sequence number |
| Big clock (`s.cc`, mod 10 s) | Manual check: freeze the multiview. The difference between two tiles' readings is their latency difference; the **lower** reading is the **later** camera. |

Each beep is scheduled with `AudioContext.getOutputTimestamp()` against the predicted on-glass time of the flash frame (vsync-snapped). Settings are saved per device. Tap while running for stats (refresh rate, audio latency, clock path).

## Analyzer: how it measures

- **Video:** `requestVideoFrameCallback` gives each camera frame's capture time. The mean brightness of each box is tracked, and a flash's start is the first bright frame, moved back by how partly-lit that frame is (sub-frame interpolation). A flash longer than 2x the flash length is a marker.
- **Audio:** an AudioWorklet demodulates the mic at the beep and marker pitches, triggers above *k* x the noise floor, and takes the 50% point of the rise as the onset (sub-sample). It needs about 25 ms of steady tone, which rejects clicks and speech.
- **Pairing:** events within half an interval of each other form one cluster. Clusters where the marker flags disagree are skipped. Results use the median, with spread from a MAD-trimmed standard deviation.
- **CSV** export has per-cluster offsets, every raw event, settings and the browser UA, for repeatability studies.

## Testing

Synthetic camera and mic feeds in headless Chromium (`--use-file-for-fake-video-capture`) with tiles lagging 0 / 1 / 3 frames at 30 fps measured **+33.3 ms** and **+100.0 ms**, sd under 0.2 ms. The test clips were checked by decoding: beep vs flash within 0.1 ms.

`tools/make_test_clip.py [fps …]` rebuilds the clips (needs numpy and ffmpeg). Audio is PCM in .mov, so there is no AAC encoder delay.
