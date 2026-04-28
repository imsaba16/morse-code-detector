import cv2
import time
import threading
import numpy as np

from camera import Camera
from vision import FaceMeshDetector
from blink_detector import BlinkDetector, EyeState
from morse_decoder import MorseDecoder

try:
    import winsound
    def beep(ms):
        threading.Thread(target=lambda: winsound.Beep(880, ms), daemon=True).start()
except ImportError:
    try:
        import os
        def beep(ms):
            freq = 880
            dur = ms / 1000.0
            os.system(f"python3 -c \"import numpy as np; import sounddevice as sd; sd.play(np.sin(2*np.pi*{freq}*np.linspace(0,{dur},{int(44100*dur)})).astype(np.float32)*0.3, 44100); sd.wait()\" &")
    except Exception:
        def beep(ms):
            pass


FONT = cv2.FONT_HERSHEY_SIMPLEX
GREEN = (0, 255, 120)
RED = (0, 80, 255)
YELLOW = (0, 220, 255)
WHITE = (230, 230, 230)
DARK = (15, 15, 15)
CYAN = (200, 255, 255)


def overlay_text(frame, text, pos, scale=0.55, color=WHITE, thickness=1):
    cv2.putText(frame, text, pos, FONT, scale, (0, 0, 0), thickness + 2, cv2.LINE_AA)
    cv2.putText(frame, text, pos, FONT, scale, color, thickness, cv2.LINE_AA)


def draw_hud(frame, ear, state, morse_buf, decoded, closure_ms, calibrating, calib_msg, fps):
    h, w = frame.shape[:2]

    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (w, 110), (10, 10, 10), -1)
    cv2.addWeighted(overlay, 0.65, frame, 0.35, 0, frame)

    overlay2 = frame.copy()
    cv2.rectangle(overlay2, (0, h - 70), (w, h), (10, 10, 10), -1)
    cv2.addWeighted(overlay2, 0.65, frame, 0.35, 0, frame)

    ear_str = f"EAR: {ear:.3f}" if ear is not None else "EAR: --"
    state_color = GREEN if state == EyeState.OPEN else RED
    state_str = state.value

    overlay_text(frame, ear_str, (12, 30), color=CYAN)
    overlay_text(frame, f"State: {state_str}", (12, 58), color=state_color)
    overlay_text(frame, f"FPS: {fps:.0f}", (w - 100, 30), color=WHITE, scale=0.5)

    if closure_ms > 0:
        kind = "DOT" if closure_ms < 600 else "DASH"
        bar_color = YELLOW if closure_ms < 600 else RED
        bar_w = min(int((closure_ms / 1200) * (w - 24)), w - 24)
        cv2.rectangle(frame, (12, 68), (12 + bar_w, 80), bar_color, -1)
        overlay_text(frame, f"{kind} ({closure_ms:.0f}ms)", (12, 95), color=bar_color, scale=0.48)

    if calibrating:
        overlay_text(frame, calib_msg, (12, h // 2), scale=0.75, color=YELLOW, thickness=2)

    morse_display = morse_buf if morse_buf else "_"
    overlay_text(frame, f"Morse: {morse_display}", (12, h - 48), color=YELLOW, scale=0.6)

    text_display = decoded[-50:] if len(decoded) > 50 else decoded
    overlay_text(frame, f"Text:  {text_display}", (12, h - 22), color=GREEN, scale=0.65, thickness=2)


class CalibrationMode:
    SHORT_COUNT = 3
    LONG_COUNT = 3

    def __init__(self, detector: BlinkDetector):
        self.detector = detector
        self.phase = "short"
        self.short_durs = []
        self.long_durs = []
        self.done = False
        self._last_state = EyeState.OPEN
        self._close_start = None

    def update(self, ear):
        now = time.time() * 1000
        if ear is None:
            return

        closed = ear < self.detector.ear_threshold
        if closed and self._last_state == EyeState.OPEN:
            self._close_start = now
        elif not closed and self._last_state == EyeState.CLOSED and self._close_start:
            dur = now - self._close_start
            self._close_start = None
            if dur >= 100:
                if self.phase == "short" and dur < 600:
                    self.short_durs.append(dur)
                    if len(self.short_durs) >= self.SHORT_COUNT:
                        self.phase = "long"
                elif self.phase == "long" and dur >= 600:
                    self.long_durs.append(dur)
                    if len(self.long_durs) >= self.LONG_COUNT:
                        self._finish()

        self._last_state = EyeState.CLOSED if closed else EyeState.OPEN

    def _finish(self):
        avg_short = sum(self.short_durs) / len(self.short_durs)
        avg_long = sum(self.long_durs) / len(self.long_durs)
        self.detector.short_threshold = int(avg_short + (avg_long - avg_short) * 0.35)
        self.done = True

    def get_message(self):
        if self.phase == "short":
            remaining = self.SHORT_COUNT - len(self.short_durs)
            return f"CALIBRATE: {remaining} short blink(s) left"
        else:
            remaining = self.LONG_COUNT - len(self.long_durs)
            return f"CALIBRATE: {remaining} long blink(s) left"


def main():
    cam = Camera()
    detector_vis = FaceMeshDetector()
    blink_det = BlinkDetector()
    morse = MorseDecoder()
    calibration = CalibrationMode(blink_det)
    calibrating = True

    prev_time = time.time()
    fps = 0.0

    print("== Morse Blink Detector ==")
    print("Calibration: 3 short blinks, then 3 long blinks")
    print("Press 'q' to quit, 'c' to recalibrate, 'r' to reset text")

    while True:
        frame = cam.read()
        if frame is None:
            continue

        now = time.time()
        fps = 0.9 * fps + 0.1 * (1.0 / max(now - prev_time, 1e-6))
        prev_time = now

        results = detector_vis.process(frame)
        ear, landmarks = detector_vis.get_ear(results, frame.shape)
        detector_vis.draw_eye_landmarks(frame, landmarks)

        calib_msg = ""
        if calibrating:
            calibration.update(ear)
            calib_msg = calibration.get_message()
            if calibration.done:
                calibrating = False
                print(f"Calibration done. Short threshold: {blink_det.short_threshold}ms")
        else:
            symbol = blink_det.update(ear)
            if symbol:
                morse.add_symbol(symbol)
                beep(150 if symbol == "." else 400)
            morse.tick()

        closure_ms = blink_det.get_closure_duration_ms() if not calibrating else 0
        state = blink_det.state if not calibrating else EyeState.OPEN

        draw_hud(
            frame, ear, state,
            morse.get_current_morse(),
            morse.get_text(),
            closure_ms,
            calibrating, calib_msg,
            fps
        )

        cv2.imshow("Morse Blink Detector", frame)

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('c'):
            calibration = CalibrationMode(blink_det)
            calibrating = True
            print("Recalibrating...")
        elif key == ord('r'):
            morse.clear()
            print("Text cleared.")

    cam.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
