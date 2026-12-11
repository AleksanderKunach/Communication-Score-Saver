from pathlib import Path

from dictionary_store import load_dictionary
from keyboard_monitor import KeyboardMonitor
from text_matcher import TextMatcher


TARGET_WINDOW_TITLE = "Notatnik"
SIMILARITY_THRESHOLD = 82
DICTIONARY_FILE = "dictionary.json"


def report_replacement(original: str, replacement: str) -> None:
    print(f"[PODMIANA] '{original}' -> '{replacement}'")


def main() -> None:
    dictionary_path = Path(__file__).resolve().with_name(DICTIONARY_FILE)
    bad_words = load_dictionary(dictionary_path)
    matcher = TextMatcher(bad_words, SIMILARITY_THRESHOLD)
    monitor = KeyboardMonitor(
        TARGET_WINDOW_TITLE,
        matcher,
        on_replacement=report_replacement,
    )

    print(
        "Communication Score Saver uruchomiony. "
        f"Oczekuję na aktywne okno: '{TARGET_WINDOW_TITLE}'"
    )
    print("Wpisane słowo lub fraza jest podmieniane po naciśnięciu spacji. Ctrl+C kończy program.")

    try:
        monitor.run()
    except KeyboardInterrupt:
        monitor.stop()


if __name__ == "__main__":
    main()
