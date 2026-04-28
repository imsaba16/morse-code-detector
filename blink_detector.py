import time
from enum import Enum

EAR_THRESHOLD_DEFAULT = 0.21
MIN_BLINK_MS = 100
SHORT_BLINK_MAX_MS = 600
DEBOUNCE_MS = 80


class EyeState(Enum):
    OPEN = "OPEN"
    CLOSED = "CLOSED"


class BlinkDetector:
    def __init__(self):
        self.ear_threshold = EAR_THRESHOLD_DEFAULT
        self.state = EyeState.OPEN
        self.close_start = None
        self.last_blink_end = None
        self.pending_symbol = None
        self._debounce_start = None

    def calibrate(self, short_durations, long_durations):
        if not short_durations or not long_durations:
            return
        avg_short = sum(short_durations) / len(short_durations)
        avg_long = sum(long_durations) / len(long_durations)
        self.short_threshold = int(avg_short + (avg_long - avg_short) * 0.4)

    def update(self, ear) -> str | None:
        now = time.time() * 1000
        symbol = None

        if ear is None:
            self.state = EyeState.OPEN
            self.close_start = None
            return None

        if ear < self.ear_threshold:
            if self.state == EyeState.OPEN:
                if self._debounce_start is None:
                    self._debounce_start = now
                elif (now - self._debounce_start) >= DEBOUNCE_MS:
                    self.state = EyeState.CLOSED
                    self.close_start = self._debounce_start
                    self._debounce_start = None
        else:
            self._debounce_start = None
            if self.state == EyeState.CLOSED and self.close_start is not None:
                duration = now - self.close_start
                self.state = EyeState.OPEN
                self.last_blink_end = now
                self.close_start = None

                if duration >= MIN_BLINK_MS:
                    symbol = "." if duration < SHORT_BLINK_MAX_MS else "-"

        return symbol

    def get_closure_duration_ms(self):
        if self.state == EyeState.CLOSED and self.close_start:
            return time.time() * 1000 - self.close_start
        return 0

    def ms_since_last_blink(self):
        if self.last_blink_end is None:
            return None
        return time.time() * 1000 - self.last_blink_end
