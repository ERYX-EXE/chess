from html import escape

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QCheckBox, QHBoxLayout, QLabel, QPushButton, QScrollArea,
                               QVBoxLayout, QWidget)

from chess_app.core.analysis import white_chance
from chess_app.core.statistics import material_balance
from chess_app.ui import theme


class AnalyticsPanel(QScrollArea):
    analyse_requested = Signal()
    stop_requested = Signal()
    best_toggled = Signal(bool)

    def __init__(self, show_best: bool, parent=None):
        super().__init__(parent)
        body = QWidget()
        layout = QVBoxLayout(body)
        buttons = QHBoxLayout()
        self.analyse_button = QPushButton("Аналізувати партію")
        self.stop_button = QPushButton("Зупинити")
        for button, signal in ((self.analyse_button, self.analyse_requested),
                               (self.stop_button, self.stop_requested)):
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            button.clicked.connect(lambda _=False, s=signal: s.emit())
            buttons.addWidget(button)
        layout.addLayout(buttons)
        self.best_box = QCheckBox("Стрілка найкращого ходу")
        self.best_box.setChecked(show_best)
        self.best_box.toggled.connect(self.best_toggled)
        layout.addWidget(self.best_box)
        self.engine_label, self.chance_label, self.lines_label, self.info_label = (
            QLabel(), QLabel(), QLabel(), QLabel())
        for label in (self.engine_label, self.chance_label, self.lines_label, self.info_label):
            label.setWordWrap(True)
            layout.addWidget(label)
        layout.addStretch()
        self.setWidget(body)
        self.setWidgetResizable(True)

    def update_data(self, analysis, board, opening: str, error: str, remaining: int) -> None:
        if error:
            state = f"{error}. Гра працює без аналізу; шлях до рушія — у налаштуваннях."
        elif remaining:
            state = f"Stockfish аналізує, позицій у черзі: {remaining}"
        else:
            state = "Рушій очікує"
        self.engine_label.setText(state)
        if analysis:
            white = white_chance(analysis.score)
            self.chance_label.setText(
                f"<b>White ≈ {white:.0f}% &nbsp; Black ≈ {100 - white:.0f}%</b><br>"
                f"<span style='color:{theme.MUTED}'>Орієнтовно, за оцінкою рушія; "
                "нічия не врахована.</span>")
        else:
            self.chance_label.setText("Оцінки цієї позиції ще немає")
        lines = []
        if analysis:
            for line in analysis.lines:
                lines.append(f"<p><b>{line.score.text()}</b> &nbsp;"
                             f"{escape(' '.join(line.san[:7]))}</p>")
            if analysis.score.mate is not None:
                lines.insert(0, f"<p style='color:{theme.DANGER}'><b>"
                                f"{analysis.score.headline()}</b></p>")
        self.lines_label.setText("".join(lines))
        self.info_label.setText(
            f"Дебют: {opening or '—'}<br>Матеріал: {material_balance(board):+d} (для білих)<br>"
            f"Півходів: {len(board.move_stack)}")
