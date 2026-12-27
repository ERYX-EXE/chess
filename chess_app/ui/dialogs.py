from dataclasses import replace

from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox,
                               QFileDialog, QFormLayout, QHBoxLayout, QLineEdit, QPushButton,
                               QSpinBox, QVBoxLayout)

from chess_app.services.settings_manager import BOARD_THEMES, LIMITS, PIECE_SETS, Settings

THEME_NAMES = {"walnut": "Горіх", "slate": "Сланець", "forest": "Ліс"}
SET_NAMES = {"classic": "Класичні", "modern": "Сучасні"}


def _spin(value, name):
    box = QDoubleSpinBox() if name == "analysis_seconds" else QSpinBox()
    box.setRange(*LIMITS[name])
    box.setValue(value)
    return box


def _buttons(dialog, layout):
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                               | QDialogButtonBox.StandardButton.Cancel)
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    layout.addWidget(buttons)


class SettingsDialog(QDialog):
    CHECKS = (("show_moves", "Підсвічувати доступні ходи"), ("auto_flip", "Автоповорот дошки"),
              ("animations", "Анімації"), ("sounds", "Звуки"),
              ("auto_analyse", "Аналізувати кожен хід автоматично"))
    NUMBERS = (("minutes", "Час партії, хв (0 = без годинника)"), ("increment", "Додаток за хід, с"),
               ("depth", "Глибина аналізу"), ("analysis_seconds", "Ліміт часу на позицію, с"),
               ("multipv", "Кількість варіантів (MultiPV)"))
    THRESHOLDS = (("excellent", "Поріг EXCELLENT, cp"), ("good", "Поріг GOOD, cp"),
                  ("inaccuracy", "Поріг INACCURACY, cp"), ("mistake", "Поріг MISTAKE, cp"))

    def __init__(self, settings: Settings, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.setWindowTitle("Налаштування")
        layout = QVBoxLayout(self)
        form = QFormLayout()
        layout.addLayout(form)
        self.theme, self.pieces = QComboBox(), QComboBox()
        for box, keys, names, current in ((self.theme, BOARD_THEMES, THEME_NAMES, settings.theme),
                                          (self.pieces, PIECE_SETS, SET_NAMES, settings.piece_set)):
            for key in keys:
                box.addItem(names[key], key)
            box.setCurrentIndex(keys.index(current))
        form.addRow("Тема дошки", self.theme)
        form.addRow("Фігури", self.pieces)
        self.checks = {}
        for name, label in self.CHECKS:
            self.checks[name] = QCheckBox(label)
            self.checks[name].setChecked(getattr(settings, name))
            form.addRow(self.checks[name])
        self.numbers = {}
        for name, label in self.NUMBERS:
            self.numbers[name] = _spin(getattr(settings, name), name)
            form.addRow(label, self.numbers[name])
        self.engine = QLineEdit(settings.engine_path)
        self.engine.setPlaceholderText("Порожньо: шукати автоматично")
        browse = QPushButton("Вибрати…")
        browse.clicked.connect(self._browse)
        row = QHBoxLayout()
        row.addWidget(self.engine)
        row.addWidget(browse)
        form.addRow("Шлях до Stockfish", row)
        self.thresholds = {}
        for name, label in self.THRESHOLDS:
            box = QSpinBox()
            box.setRange(1, 2000)
            box.setValue(settings.thresholds[name])
            self.thresholds[name] = box
            form.addRow(label, box)
        _buttons(self, layout)

    def _browse(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Виберіть stockfish.exe")
        if path:
            self.engine.setText(path)

    def result_settings(self) -> Settings:
        return replace(
            self.settings, theme=self.theme.currentData(), piece_set=self.pieces.currentData(),
            engine_path=self.engine.text().strip().strip('"'),
            thresholds={**self.settings.thresholds,
                        **{k: box.value() for k, box in self.thresholds.items()}},
            **{k: box.isChecked() for k, box in self.checks.items()},
            **{k: box.value() for k, box in self.numbers.items()})


class NewGameDialog(QDialog):
    def __init__(self, settings: Settings, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Нова партія")
        layout = QVBoxLayout(self)
        form = QFormLayout()
        layout.addLayout(form)
        self.side = QComboBox()
        self.side.addItem("Білі внизу", "white")
        self.side.addItem("Чорні внизу", "black")
        self.minutes = _spin(settings.minutes, "minutes")
        self.increment = _spin(settings.increment, "increment")
        form.addRow("Орієнтація дошки", self.side)
        form.addRow("Хвилин на партію (0 = без годинника)", self.minutes)
        form.addRow("Додаток за хід, с", self.increment)
        _buttons(self, layout)

    def values(self) -> tuple[str, int, int]:
        return self.side.currentData(), self.minutes.value(), self.increment.value()
