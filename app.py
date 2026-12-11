import sys
from pathlib import Path
from typing import Optional

import pygetwindow as gw
from PySide6.QtCore import QSettings, QThread, Signal
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from dictionary_store import load_dictionary, save_dictionary
from keyboard_monitor import KeyboardMonitor
from text_matcher import TextMatcher


DICTIONARY_PATH = Path(__file__).resolve().with_name("dictionary.json")
DEFAULT_TARGET_WINDOW = "Notatnik"
SIMILARITY_THRESHOLD = 82


class MonitorThread(QThread):
    replacement = Signal(str, str)
    error_occurred = Signal(str)

    def __init__(self, target_window_title: str, matcher: TextMatcher):
        super().__init__()
        self.monitor = KeyboardMonitor(
            target_window_title,
            matcher,
            on_replacement=self.replacement.emit,
        )

    def run(self) -> None:
        try:
            self.monitor.run()
        except Exception as error:
            self.error_occurred.emit(str(error))

    def stop_monitoring(self) -> None:
        self.monitor.stop()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Communication Score Saver")
        self.resize(760, 560)

        self._settings = QSettings("CommunicationScoreSaver", "CommunicationScoreSaver")
        self._dictionary = load_dictionary(DICTIONARY_PATH)
        self._dictionary_dirty = False
        self._monitor_thread: Optional[MonitorThread] = None
        self._monitor_error = False

        self._build_ui()
        self._populate_dictionary()
        self._refresh_windows()

    def _build_ui(self) -> None:
        central_widget = QWidget(self)
        layout = QVBoxLayout(central_widget)

        target_layout = QHBoxLayout()
        target_layout.addWidget(QLabel("Program docelowy:"))
        self._target_window = QComboBox()
        self._target_window.setEditable(True)
        self._target_window.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self._target_window.setToolTip(
            "Wybierz otwarte okno albo wpisz fragment jego tytułu."
        )
        target_layout.addWidget(self._target_window, 1)

        refresh_button = QPushButton("Odśwież")
        refresh_button.clicked.connect(self._refresh_windows)
        target_layout.addWidget(refresh_button)
        layout.addLayout(target_layout)

        monitor_layout = QHBoxLayout()
        self._start_button = QPushButton("Uruchom")
        self._start_button.clicked.connect(self._start_monitoring)
        monitor_layout.addWidget(self._start_button)

        self._stop_button = QPushButton("Zatrzymaj")
        self._stop_button.setEnabled(False)
        self._stop_button.clicked.connect(self._stop_monitoring)
        monitor_layout.addWidget(self._stop_button)

        self._status_label = QLabel("Zatrzymano")
        monitor_layout.addWidget(self._status_label, 1)
        layout.addLayout(monitor_layout)

        layout.addWidget(QLabel("Słownik — dwuklik w komórkę pozwala edytować wpis:"))
        self._dictionary_table = QTableWidget(0, 2)
        self._dictionary_table.setHorizontalHeaderLabels(["Fraza", "Zamiennik"])
        self._dictionary_table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.Stretch
        )
        self._dictionary_table.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeMode.Stretch
        )
        self._dictionary_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )
        self._dictionary_table.setSelectionMode(
            QTableWidget.SelectionMode.ExtendedSelection
        )
        self._dictionary_table.cellChanged.connect(self._mark_dictionary_dirty)
        layout.addWidget(self._dictionary_table, 1)

        dictionary_actions = QHBoxLayout()
        add_button = QPushButton("Dodaj frazę")
        add_button.clicked.connect(self._add_dictionary_entry)
        dictionary_actions.addWidget(add_button)

        remove_button = QPushButton("Usuń zaznaczone")
        remove_button.clicked.connect(self._remove_dictionary_entries)
        dictionary_actions.addWidget(remove_button)

        save_button = QPushButton("Zapisz słownik")
        save_button.clicked.connect(self._save_dictionary_from_table)
        dictionary_actions.addWidget(save_button)
        dictionary_actions.addStretch(1)
        layout.addLayout(dictionary_actions)

        self.setCentralWidget(central_widget)

    def _refresh_windows(self) -> None:
        current_target = self._target_window.currentText()
        try:
            titles = sorted({title.strip() for title in gw.getAllTitles() if title.strip()})
        except Exception as error:
            QMessageBox.warning(
                self,
                "Nie można pobrać okien",
                f"Lista otwartych okien jest niedostępna: {error}",
            )
            titles = []

        self._target_window.clear()
        self._target_window.addItems(titles)
        saved_target = self._settings.value("target_window_title", DEFAULT_TARGET_WINDOW)
        self._target_window.setCurrentText(current_target or str(saved_target))

    def _populate_dictionary(self) -> None:
        self._dictionary_table.blockSignals(True)
        self._dictionary_table.setRowCount(len(self._dictionary))
        for row, (phrase, replacement) in enumerate(self._dictionary.items()):
            self._dictionary_table.setItem(row, 0, QTableWidgetItem(phrase))
            self._dictionary_table.setItem(row, 1, QTableWidgetItem(replacement))
        self._dictionary_table.blockSignals(False)
        self._dictionary_dirty = False

    def _mark_dictionary_dirty(self, _row: int, _column: int) -> None:
        self._dictionary_dirty = True
        self._status_label.setText("Są niezapisane zmiany słownika")

    def _add_dictionary_entry(self) -> None:
        row = self._dictionary_table.rowCount()
        self._dictionary_table.insertRow(row)
        self._dictionary_table.setItem(row, 0, QTableWidgetItem(""))
        self._dictionary_table.setItem(row, 1, QTableWidgetItem(""))
        self._dictionary_dirty = True
        self._dictionary_table.setCurrentCell(row, 0)
        self._dictionary_table.editItem(self._dictionary_table.item(row, 0))

    def _remove_dictionary_entries(self) -> None:
        rows = sorted(
            {index.row() for index in self._dictionary_table.selectionModel().selectedRows()},
            reverse=True,
        )
        if not rows:
            return

        for row in rows:
            self._dictionary_table.removeRow(row)
        self._dictionary_dirty = True
        self._status_label.setText("Są niezapisane zmiany słownika")

    def _dictionary_from_table(self) -> dict[str, str]:
        dictionary = {}
        for row in range(self._dictionary_table.rowCount()):
            phrase_item = self._dictionary_table.item(row, 0)
            replacement_item = self._dictionary_table.item(row, 1)
            phrase = phrase_item.text().strip() if phrase_item else ""
            replacement = replacement_item.text().strip() if replacement_item else ""

            if not phrase and not replacement:
                continue
            if not phrase or not replacement:
                raise ValueError(f"Wiersz {row + 1} musi zawierać frazę i zamiennik.")
            if phrase in dictionary:
                raise ValueError(f"Fraza „{phrase}” występuje w słowniku więcej niż raz.")
            dictionary[phrase] = replacement
        return dictionary

    def _save_dictionary_from_table(self) -> bool:
        try:
            dictionary = self._dictionary_from_table()
            save_dictionary(DICTIONARY_PATH, dictionary)
        except (OSError, ValueError, TypeError) as error:
            QMessageBox.warning(self, "Nie zapisano słownika", str(error))
            return False

        self._dictionary = dictionary
        self._populate_dictionary()
        self._status_label.setText("Słownik zapisany")
        return True

    def _start_monitoring(self) -> None:
        target_window = self._target_window.currentText().strip()
        if not target_window:
            QMessageBox.warning(self, "Brak programu", "Wybierz lub wpisz tytuł okna.")
            return
        if self._dictionary_dirty and not self._save_dictionary_from_table():
            return

        try:
            dictionary = self._dictionary_from_table()
        except ValueError as error:
            QMessageBox.warning(self, "Nie można uruchomić", str(error))
            return

        self._settings.setValue("target_window_title", target_window)
        matcher = TextMatcher(dictionary, SIMILARITY_THRESHOLD)
        self._monitor_error = False
        thread = MonitorThread(target_window, matcher)
        thread.replacement.connect(self._show_replacement)
        thread.error_occurred.connect(self._show_monitor_error)
        thread.finished.connect(self._monitor_finished)
        self._monitor_thread = thread
        thread.start()

        self._target_window.setEnabled(False)
        self._start_button.setEnabled(False)
        self._stop_button.setEnabled(True)
        self._status_label.setText(f"Działa dla: {target_window}")

    def _stop_monitoring(self) -> None:
        if self._monitor_thread is not None:
            self._monitor_thread.stop_monitoring()
            self._stop_button.setEnabled(False)
            self._status_label.setText("Zatrzymywanie…")

    def _monitor_finished(self) -> None:
        self._target_window.setEnabled(True)
        self._start_button.setEnabled(True)
        self._stop_button.setEnabled(False)
        self._status_label.setText(
            "Błąd działania — sprawdź komunikat"
            if self._monitor_error
            else "Zatrzymano"
        )
        self._monitor_thread = None

    def _show_monitor_error(self, message: str) -> None:
        self._monitor_error = True
        QMessageBox.critical(self, "Błąd nasłuchu", message)

    def _show_replacement(self, original: str, replacement: str) -> None:
        self._status_label.setText(f"Podmieniono: {original} → {replacement}")

    def closeEvent(self, event) -> None:
        if self._dictionary_dirty:
            result = QMessageBox.question(
                self,
                "Niezapisane zmiany",
                "Zapisać zmiany w słowniku przed zamknięciem?",
                QMessageBox.StandardButton.Save
                | QMessageBox.StandardButton.Discard
                | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Save,
            )
            if result == QMessageBox.StandardButton.Cancel:
                event.ignore()
                return
            if result == QMessageBox.StandardButton.Save:
                if not self._save_dictionary_from_table():
                    event.ignore()
                    return

        if self._monitor_thread is not None and self._monitor_thread.isRunning():
            self._monitor_thread.stop_monitoring()
            self._monitor_thread.wait()
        event.accept()


def main() -> int:
    app = QApplication(sys.argv)
    app.setOrganizationName("CommunicationScoreSaver")
    app.setApplicationName("CommunicationScoreSaver")
    try:
        window = MainWindow()
    except (OSError, ValueError, TypeError) as error:
        QMessageBox.critical(None, "Nie można uruchomić aplikacji", str(error))
        return 1

    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
