"""GAME REPORT window with per-side statistics and a clickable evaluation graph."""
from PySide6.QtCore import QPointF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (QAbstractItemView, QDialog, QDialogButtonBox, QHeaderView, QLabel,
                               QTableWidget, QTableWidgetItem, QToolTip, QVBoxLayout, QWidget)

from chess_app.core.move_classifier import Quality
from chess_app.core.report import biggest_error, side_summary
from chess_app.ui import theme

CLAMP = 1000


class EvalGraph(QWidget):
    ply_selected = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.records = []
        self.hover = None
        self.setMinimumHeight(180)
        self.setMouseTracking(True)

    def set_records(self, records) -> None:
        self.records, self.hover = list(records), None
        self.update()

    def _point(self, i: int) -> QPointF | None:
        score = self.records[i].verdict.after
        if score is None:
            return None
        value = max(-CLAMP, min(CLAMP, score.value(True)))
        width = self.width() - 16
        x = 8 + width * (i / max(1, len(self.records) - 1))
        return QPointF(x, self.height() / 2 - value / CLAMP * (self.height() / 2 - 10))

    def nearest(self, x: float) -> int | None:
        if not self.records:
            return None
        step = (self.width() - 16) / max(1, len(self.records) - 1)
        return max(0, min(len(self.records) - 1, round((x - 8) / step)))

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor(theme.PANEL))
        middle = self.height() / 2
        painter.setPen(QPen(QColor(theme.LINE), 1))
        painter.drawLine(QPointF(8, middle), QPointF(self.width() - 8, middle))
        points = [self._point(i) for i in range(len(self.records))]
        painter.setPen(QPen(QColor(theme.ACCENT), 2))
        for a, b in zip(points, points[1:]):
            if a is not None and b is not None:
                painter.drawLine(a, b)
        painter.setPen(Qt.PenStyle.NoPen)
        for i, point in enumerate(points):
            if point is None:
                continue
            quality = self.records[i].verdict.quality
            notable = quality in (Quality.BRILLIANT, Quality.INACCURACY, Quality.MISTAKE,
                                  Quality.BLUNDER, Quality.MISSED_WIN)
            painter.setBrush(QColor(quality.color if notable else theme.TEXT))
            radius = 6 if i == self.hover else (4.5 if notable else 2.5)
            painter.drawEllipse(point, radius, radius)

    def mouseMoveEvent(self, event) -> None:
        self.hover = self.nearest(event.position().x())
        if self.hover is not None:
            record = self.records[self.hover]
            v = record.verdict
            text = f"{record.title}  {v.after.text() if v.after else '—'}"
            if v.quality:
                text += f"  {v.quality.label}"
            QToolTip.showText(event.globalPosition().toPoint(), text, self)
        self.update()

    def mousePressEvent(self, event) -> None:
        index = self.nearest(event.position().x())
        if index is not None:
            self.ply_selected.emit(self.records[index].index)


class GameReport(QDialog):
    ROWS = [("Середня втрата, cp", None)] + [(q.label, q) for q in Quality]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("GAME REPORT")
        self.resize(680, 820)
        layout = QVBoxLayout(self)
        self.headline = QLabel()
        self.headline.setObjectName("headline")
        self.notes = QLabel()
        self.notes.setWordWrap(True)
        self.table = QTableWidget(len(self.ROWS), 2)
        self.table.setHorizontalHeaderLabels(["White", "Black"])
        self.table.setVerticalHeaderLabels([name for name, _ in self.ROWS])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setDefaultSectionSize(26)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.graph = EvalGraph()
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.close)
        for widget in (self.headline, self.table, self.notes):
            layout.addWidget(widget, 1 if widget is self.table else 0)
        layout.addWidget(QLabel("Оцінка протягом партії (вгору: перевага білих). "
                                "Натисніть на точку, щоб перейти до ходу."))
        layout.addWidget(self.graph)
        layout.addWidget(buttons)

    def update_data(self, records, headline: str, material: int, pending: int) -> None:
        self.headline.setText(headline)
        sides = [side_summary(records, True), side_summary(records, False)]
        for row, (_, quality) in enumerate(self.ROWS):
            for column, side in enumerate(sides):
                if quality is None:
                    text = "—" if side.average_loss is None else f"{side.average_loss:.0f}"
                else:
                    text = str(side.counts.get(quality, 0))
                item = QTableWidgetItem(text)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(row, column, item)

        def named(record):
            if record is None:
                return "—"
            return f"{record.title} ({record.verdict.quality.label})"

        analysed = sum(s.analysed for s in sides)
        note = [f"Ходів (півходів): {len(records)}. Оцінено: {analysed} з {len(records)}.",
                f"Найкращий хід білих: {named(sides[0].best)}",
                f"Найкращий хід чорних: {named(sides[1].best)}",
                f"Найбільша помилка партії: {named(biggest_error(records))}",
                f"Матеріальний баланс: {material:+d} (для білих)"]
        if pending:
            note.append(f"Аналіз триває, залишилося позицій: {pending}. Звіт оновиться сам.")
        self.notes.setText("<br>".join(note))
        self.graph.set_records(records)
