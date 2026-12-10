import json
import re
import time
import keyboard
import pygetwindow as gw
from rapidfuzz import fuzz

# --- KONFIGURACJA ---
TARGET_WINDOW_TITLE = "Notatnik"  # Tytuł okna programu, docelowo gry, w którym działa czat
SIMILARITY_THRESHOLD = 82       # Próg podobieństwa dla literówek (0-100)
DICTIONARY_FILE = "dictionary.json"

# Wczytanie słownika
with open(DICTIONARY_FILE, "r", encoding="utf-8") as f:
    BAD_WORDS = json.load(f)

current_word = ""
keyboard_hook = None

def normalize_text(word: str) -> str:
    """Usuwa polskie znaki, leetspeak i powtarzające się litery."""
    word = word.lower()
    
    # Polskie znaki
    pl_map = str.maketrans("ąćęłńóśźż", "acelnoszz")
    word = word.translate(pl_map)
    
    # Leetspeak (cyfry/znaki na litery)
    leet_map = str.maketrans("01345@$!", "oieasasi")
    word = word.translate(leet_map)
    
    # Usunięcie znaków interpunkcyjnych przyklejonych do słowa
    word = re.sub(r'[^a-z]', '', word)
    
    # Redukcja powtórzeń (np. "noooob" -> "nob", "kuuurwa" -> "kurwa")
    word = re.sub(r'(.)\1+', r'\1', word)
    return word

def sanitize_message(message: str) -> tuple[str, bool]:
    """Sprawdza zdanie i podmienia zakazane słowa. Zwraca (nowy_tekst, czy_zmieniono)."""
    def replace_word(match: re.Match[str]) -> str:
        raw_word = match.group(0)
        clean_word = normalize_text(raw_word)
        if not clean_word:
            return raw_word

        matched_replacement = None
        for bad_word, replacement in BAD_WORDS.items():
            clean_bad = normalize_text(bad_word)
            # Dla krótkich słów (<= 3 znaki, np. "rak", "bot", "kys") wymagamy dokładnego trafienia
            if len(clean_bad) <= 3:
                if clean_word == clean_bad:
                    matched_replacement = replacement
                    break
            else:
                # Dla dłuższych sprawdzamy podobieństwo (literówki) lub początek słowa (odmiana)
                similarity = fuzz.ratio(clean_word, clean_bad)
                if similarity >= SIMILARITY_THRESHOLD or clean_word.startswith(clean_bad):
                    matched_replacement = replacement
                    break

        return matched_replacement or raw_word

    sanitized_message = re.sub(r"\b\w+\b", replace_word, message)
    return sanitized_message, sanitized_message != message

def is_target_window_active() -> bool:
    """Sprawdza, czy okno gry jest na pierwszym planie."""
    try:
        active_window = gw.getActiveWindow()
        if active_window and TARGET_WINDOW_TITLE.lower() in active_window.title.lower():
            return True
    except Exception:
        pass
    return False

def replace_typed_word(word: str, replacement: str) -> None:
    try:
        keyboard.write("\b" * (len(word) + 1) + replacement + " ", delay=0.005, exact=False)
    except Exception as error:
        print(f"[BŁĄD PODMIANY] '{word}': {error}")

def on_key_event(event: keyboard.KeyboardEvent):
    global current_word

    if event.event_type != keyboard.KEY_DOWN:
        return True

    if not is_target_window_active():
        current_word = ""
        return True

    key = event.name
    if key == "space":
        word = current_word
        current_word = ""
        replacement, modified = sanitize_message(word)
        if not modified:
            return True

        # Usuwamy też fizyczną spację, którą niewyciszający hook przepuszcza.
        replace_typed_word(word, replacement)
        print(f"[PODMIANA] '{word}' -> '{replacement}'")
        return True

    if key == "backspace":
        current_word = current_word[:-1]
    elif key in {"enter", "esc", "tab", "left", "right", "home", "end", "delete"}:
        current_word = ""
    elif len(key) == 1:
        current_word += key

    return True

if __name__ == "__main__":
    print(f"Communication Score Saver uruchomiony. Oczekuję na aktywne okno: '{TARGET_WINDOW_TITLE}'")
    print("Wpisane słowo jest podmieniane po naciśnięciu spacji. Ctrl+C kończy program.")
    try:
        while True:
            if is_target_window_active():
                if keyboard_hook is None:
                    keyboard_hook = keyboard.hook(on_key_event)
            elif keyboard_hook is not None:
                keyboard_hook()
                keyboard_hook = None
                current_word = ""
            time.sleep(0.1)
    finally:
        if keyboard_hook is not None:
            keyboard_hook()
