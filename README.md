# Morse Blink Detector

Real-time Morse code input via eye blinks using webcam, MediaPipe Face Mesh, and OpenCV.

## Setup

```bash
pip install -r requirements.txt
python main.py
```

## Usage

1. **Calibration** (auto on launch): Perform 3 short blinks, then 3 long blinks when prompted.
2. **Blink to type**:
   - Short blink `< 600ms` → `.` (dot)
   - Long blink `≥ 600ms` → `-` (dash)
   - Wait `~1s` → commit letter
   - Wait `~2s` → add space
3. **Keys**:
   - `q` — quit
   - `c` — recalibrate
   - `r` — reset decoded text

## Morse Reference

| Letter | Code | Letter | Code |
|--------|------|--------|------|
| A | `.-` | N | `-.` |
| B | `-...` | O | `---` |
| C | `-.-.` | S | `...` |
| E | `.` | T | `-` |
| H | `....` | W | `.--` |

## Project Structure

```
morse_blink/
├── main.py            # Entry point + HUD rendering
├── camera.py          # Webcam capture
├── vision.py          # MediaPipe Face Mesh + EAR computation
├── blink_detector.py  # State machine: OPEN/CLOSED + symbol classification
├── morse_decoder.py   # Symbol buffer → letter/word decoder
└── requirements.txt
```

## Notes

- Requires Python 3.10+
- Tested at 25–30 FPS on a standard webcam
- Beep sound uses `sounddevice` (Linux/Mac) or `winsound` (Windows) — optional
- EAR threshold default: `0.21` — auto-adjusted after calibration
