# Communication Score Saver

Program zamienia wyrażenia ze słownika podczas pisania. Zamiana następuje po naciśnięciu spacji i działa tylko wtedy, gdy aktywne jest wskazane okno. Program ma charakter humorystyczny.

## Wymagania

- Windows i Python 3.9 lub nowszy
- Biblioteki `keyboard`, `pygetwindow` i `rapidfuzz`

Zainstaluj biblioteki w PowerShellu:

```powershell
python -m pip install keyboard pygetwindow rapidfuzz
```

## Test w Notatniku

1. Otwórz `saver.py` i sprawdź linię 9:

	```python
	TARGET_WINDOW_TITLE = "Notatnik"
	```

	Wartość musi być fragmentem tytułu okna, w którym testujesz. Dla angielskiego Notatnika ustaw na przykład `"Notepad"`.
2. W PowerShellu, w folderze projektu, uruchom:

	```powershell
	python saver.py
	```
3. Przełącz się do wskazanego okna i wpisz pojedyncze wyrażenie ze słownika, a następnie naciśnij spację. Na przykład `kys` powinno zmienić się na `keep yourself safe`.
4. Zatrzymaj program, naciskając `Ctrl+C` w PowerShellu.

## Słownik

Plik `dictionary.json` zawiera pary: wyrażenie do wykrycia i jego zamiennik, na przykład:

```json
"kys": "keep yourself safe"
```

Możesz dodawać lub edytować pary w tym pliku. Zapisz plik i uruchom program ponownie, aby wczytał zmiany.
