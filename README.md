# Communication Score Saver

Program zamienia wyrażenia ze słownika podczas pisania. Zamiana następuje po naciśnięciu spacji i działa tylko wtedy, gdy aktywne jest wskazane okno. Program ma charakter humorystyczny.

## Uruchamianie aplikacji

Wymagany jest Windows i Python 3.9 lub nowszy. Zainstaluj zależności i uruchom GUI:

```powershell
python -m pip install -r requirements.txt
python app.py
```

## Korzystanie

1. Wybierz otwarte okno z listy albo wpisz fragment tytułu okna. Kliknij `Odśwież`, jeśli lista nie zawiera potrzebnego okna.
2. Kliknij `Uruchom`. Podmiany działają tylko wtedy, gdy wybrane okno jest aktywne.
3. Wpisane słowo lub fraza ze słownika zostanie podmieniona po naciśnięciu spacji. Program może poczekać z podmianą pierwszego słowa, jeśli jest początkiem dłuższej frazy.
4. Kliknij `Zatrzymaj`, aby wyłączyć nasłuch.

W tabeli możesz edytować wpisy bezpośrednio, dodawać i usuwać frazy. Zmiany zapisz przyciskiem `Zapisz słownik`; aplikacja zapyta też o zapis przy zamykaniu. Wybrane okno jest zapamiętywane dla kolejnego uruchomienia.

## Słownik

Plik `dictionary.json` zawiera pary: wyrażenie do wykrycia i jego zamiennik. Obsługiwane są pojedyncze słowa i frazy oddzielone spacjami, na przykład:

```json
{
  "kys": "keep yourself safe",
  "skill issue": "mechanical masterpiece"
}
```

Plik jest aktualizowany przez edytor w aplikacji.

Kod jest podzielony na moduły: `app.py` zawiera interfejs, `text_matcher.py` dopasowuje frazy, `keyboard_monitor.py` obsługuje nasłuch, a `dictionary_store.py` zapisuje i wczytuje słownik. Testy można uruchomić poleceniem `python -m unittest -v test_saver`.
