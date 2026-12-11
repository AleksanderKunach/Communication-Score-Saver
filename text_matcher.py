import re
from collections.abc import Mapping

from rapidfuzz import fuzz


def normalize_text(word: str) -> str:
    """Usuwa polskie znaki, leetspeak i powtarzające się litery."""
    word = word.lower()

    pl_map = str.maketrans("ąćęłńóśźż", "acelnoszz")
    word = word.translate(pl_map)

    leet_map = str.maketrans("01345@$!", "oieasasi")
    word = word.translate(leet_map)

    word = re.sub(r"[^a-z]", "", word)
    word = re.sub(r"(.)\1+", r"\1", word)
    return word


class TextMatcher:
    def __init__(self, bad_words: Mapping[str, str], similarity_threshold: int = 82):
        self.bad_words = dict(bad_words)
        self.similarity_threshold = similarity_threshold

    def has_longer_phrase_prefix(self, text: str) -> bool:
        """Checks whether the typed words can still become a dictionary phrase."""
        typed_words = [normalize_text(word) for word in re.findall(r"\b\w+\b", text)]
        if not typed_words:
            return False

        for phrase in self.bad_words:
            phrase_words = [normalize_text(word) for word in phrase.split()]
            if len(phrase_words) <= len(typed_words):
                continue

            prefix_matches = True
            for typed_word, phrase_word in zip(typed_words, phrase_words):
                if typed_word == phrase_word:
                    continue
                if len(phrase_word) <= 3 or fuzz.ratio(typed_word, phrase_word) < self.similarity_threshold:
                    prefix_matches = False
                    break
            if prefix_matches:
                return True
        return False

    def sanitize_message(self, message: str) -> tuple[str, bool]:
        """Replaces dictionary entries in a message and reports whether it changed."""
        words = list(re.finditer(r"\b\w+\b", message))
        phrases = []
        for bad_phrase, replacement in self.bad_words.items():
            phrase_words = [normalize_text(word) for word in bad_phrase.split()]
            if len(phrase_words) > 1 and all(phrase_words):
                phrases.append((phrase_words, replacement))
        phrases.sort(key=lambda phrase: len(phrase[0]), reverse=True)

        pieces = []
        cursor = 0
        word_index = 0
        while word_index < len(words):
            matched_end = None
            matched_replacement = None

            for phrase_words, replacement in phrases:
                phrase_end = word_index + len(phrase_words)
                if phrase_end > len(words):
                    continue

                phrase_matches = True
                clean_words = []
                for offset in range(len(phrase_words)):
                    current_match = words[word_index + offset]
                    if offset and not message[words[word_index + offset - 1].end():current_match.start()].isspace():
                        phrase_matches = False
                        break
                    clean_word = normalize_text(current_match.group(0))
                    clean_words.append(clean_word)
                    if not clean_word:
                        phrase_matches = False
                        break

                if phrase_matches:
                    clean_phrase = " ".join(clean_words)
                    dictionary_phrase = " ".join(phrase_words)
                    phrase_matches = (
                        clean_phrase == dictionary_phrase
                        or fuzz.ratio(clean_phrase, dictionary_phrase) >= self.similarity_threshold
                    )

                if phrase_matches:
                    matched_end = phrase_end
                    matched_replacement = replacement
                    break

            if matched_end is not None:
                first_word = words[word_index]
                last_word = words[matched_end - 1]
                pieces.append(message[cursor:first_word.start()])
                pieces.append(matched_replacement)
                cursor = last_word.end()
                word_index = matched_end
                continue

            word = words[word_index]
            raw_word = word.group(0)
            clean_word = normalize_text(raw_word)
            replacement = None
            if clean_word:
                for bad_word, bad_replacement in self.bad_words.items():
                    clean_bad = normalize_text(bad_word)
                    if " " in bad_word:
                        continue
                    if len(clean_bad) <= 3:
                        if clean_word == clean_bad:
                            replacement = bad_replacement
                            break
                    else:
                        similarity = fuzz.ratio(clean_word, clean_bad)
                        if similarity >= self.similarity_threshold or clean_word.startswith(clean_bad):
                            replacement = bad_replacement
                            break

            pieces.append(message[cursor:word.start()])
            pieces.append(replacement or raw_word)
            cursor = word.end()
            word_index += 1

        pieces.append(message[cursor:])
        sanitized_message = "".join(pieces)
        return sanitized_message, sanitized_message != message
