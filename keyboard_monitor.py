import threading
from collections.abc import Callable
from typing import Optional

import keyboard
import pygetwindow as gw

from text_matcher import TextMatcher


class KeyboardMonitor:
    def __init__(
        self,
        target_window_title: str,
        matcher: TextMatcher,
        on_replacement: Optional[Callable[[str, str], None]] = None,
        poll_interval: float = 0.1,
    ):
        self.target_window_title = target_window_title
        self.matcher = matcher
        self.on_replacement = on_replacement
        self.poll_interval = poll_interval

        self._current_text = ""
        self._waiting_for_phrase_word = False
        self._keyboard_hook: Optional[Callable[[], None]] = None
        self._stop_event = threading.Event()

    def is_target_window_active(self) -> bool:
        """Checks whether the configured window is currently active."""
        active_window = gw.getActiveWindow()
        return bool(
            active_window
            and self.target_window_title.lower() in active_window.title.lower()
        )

    def run(self) -> None:
        """Monitors the active window until stop() is called."""
        try:
            while not self._stop_event.wait(self.poll_interval):
                if self.is_target_window_active():
                    if self._keyboard_hook is None:
                        self._keyboard_hook = keyboard.hook(self.on_key_event)
                elif self._keyboard_hook is not None:
                    self._unhook()
                    self._reset_buffer()
        finally:
            self._unhook()
            self._reset_buffer()

    def stop(self) -> None:
        self._stop_event.set()

    def on_key_event(self, event: keyboard.KeyboardEvent) -> bool:
        if event.event_type != keyboard.KEY_DOWN:
            return True

        if not self.is_target_window_active():
            self._reset_buffer()
            return True

        key = event.name
        if key == "space":
            text = self._current_text
            if not text:
                self._waiting_for_phrase_word = False
                return True

            if self.matcher.has_longer_phrase_prefix(text):
                self._current_text += " "
                self._waiting_for_phrase_word = True
                return True

            self._reset_buffer()
            replacement, modified = self.matcher.sanitize_message(text)
            if not modified:
                return True

            if self._replace_typed_text(text, replacement) and self.on_replacement:
                self.on_replacement(text, replacement)
            return True

        if key == "backspace":
            if self._waiting_for_phrase_word:
                self._current_text = self._current_text[:-1]
                self._waiting_for_phrase_word = self._current_text.endswith(" ")
            else:
                self._current_text = self._current_text[:-1]
        elif key in {"enter", "esc", "tab", "left", "right", "home", "end", "delete"}:
            self._reset_buffer()
        elif len(key) == 1:
            self._current_text += key
            self._waiting_for_phrase_word = False

        return True

    def _replace_typed_text(self, text: str, replacement: str) -> bool:
        try:
            keyboard.write("\b" * (len(text) + 1) + replacement + " ", delay=0.005, exact=False)
        except Exception as error:
            print(f"[BŁĄD PODMIANY] '{text}': {error}")
            return False
        return True

    def _reset_buffer(self) -> None:
        self._current_text = ""
        self._waiting_for_phrase_word = False

    def _unhook(self) -> None:
        if self._keyboard_hook is not None:
            self._keyboard_hook()
            self._keyboard_hook = None
