import os
import json
import tempfile
from collections.abc import Mapping
from pathlib import Path


def load_dictionary(path: Path) -> dict[str, str]:
    with path.open("r", encoding="utf-8") as dictionary_file:
        dictionary = json.load(dictionary_file)

    if not isinstance(dictionary, dict):
        raise ValueError("Słownik musi być obiektem JSON z parami fraza-zamiennik.")
    if not all(
        isinstance(phrase, str) and isinstance(replacement, str)
        for phrase, replacement in dictionary.items()
    ):
        raise ValueError("Każdy wpis słownika musi zawierać tekstową frazę i tekstowy zamiennik.")

    return dictionary


def save_dictionary(path: Path, dictionary: Mapping[str, str]) -> None:
    if not all(
        isinstance(phrase, str) and isinstance(replacement, str)
        for phrase, replacement in dictionary.items()
    ):
        raise ValueError("Każdy wpis słownika musi zawierać tekstową frazę i tekstowy zamiennik.")

    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            "w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as dictionary_file:
            temporary_path = Path(dictionary_file.name)
            json.dump(dict(dictionary), dictionary_file, ensure_ascii=False, indent=2)
            dictionary_file.write("\n")
            dictionary_file.flush()
            os.fsync(dictionary_file.fileno())

        os.replace(temporary_path, path)
    except Exception:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()
        raise
