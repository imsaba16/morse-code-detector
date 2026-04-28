import time

MORSE_TABLE = {
    ".-": "A", "-...": "B", "-.-.": "C", "-..": "D", ".": "E",
    "..-.": "F", "--.": "G", "....": "H", "..": "I", ".---": "J",
    "-.-": "K", ".-..": "L", "--": "M", "-.": "N", "---": "O",
    ".--.": "P", "--.-": "Q", ".-.": "R", "...": "S", "-": "T",
    "..-": "U", "...-": "V", ".--": "W", "-..-": "X", "-.--": "Y",
    "--..": "Z", "-----": "0", ".----": "1", "..---": "2",
    "...--": "3", "....-": "4", ".....": "5", "-....": "6",
    "--...": "7", "---..": "8", "----.": "9",
}

LETTER_GAP_MS = 1000
WORD_GAP_MS = 2000


class MorseDecoder:
    def __init__(self):
        self.current_symbols = []
        self.decoded_text = ""
        self._last_symbol_time = None
        self._letter_committed = False

    def add_symbol(self, symbol: str):
        self.current_symbols.append(symbol)
        self._last_symbol_time = time.time() * 1000
        self._letter_committed = False

    def tick(self):
        if self._last_symbol_time is None or not self.current_symbols:
            return
        elapsed = time.time() * 1000 - self._last_symbol_time
        if elapsed >= WORD_GAP_MS and not self._letter_committed:
            self._commit_letter()
            self.decoded_text += " "
            self._letter_committed = True
            self._last_symbol_time = None
        elif elapsed >= LETTER_GAP_MS and not self._letter_committed:
            self._commit_letter()
            self._letter_committed = True

    def _commit_letter(self):
        if not self.current_symbols:
            return
        code = "".join(self.current_symbols)
        char = MORSE_TABLE.get(code, "?")
        self.decoded_text += char
        self.current_symbols = []

    def get_current_morse(self):
        return "".join(self.current_symbols)

    def get_text(self):
        return self.decoded_text

    def backspace(self):
        if self.decoded_text:
            self.decoded_text = self.decoded_text[:-1]

    def clear(self):
        self.current_symbols = []
        self.decoded_text = ""
        self._last_symbol_time = None
        self._letter_committed = False
