from PySide6.QtCore import QEasingCurve, QRectF, Qt, QVariantAnimation
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath
from PySide6.QtWidgets import QWidget

from chess_app.core.analysis import Score, white_chance
from chess_app.ui import theme


class EvaluationBar(QWidget):
    """White's share of the bar; the score is always from White's point of view."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.score: Score | None = None
        self.flipped = False
        self.level = 0.5
        self._target = 0.5
        self._animation = QVariantAnimation(self)
        self._animation.setDuration(450)
        self._animation.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self._animation.valueChanged.connect(self._set_level)
        self.setFixedWidth(64)

    def _set_level(self, value) -> None:
        self.level = float(value)
        self.update()

    def set_score(self, score: Score | None, flipped: bool) -> None:
        self.score, self.flipped = score, flipped
        target = 0.5
        if score is not None:
            target = white_chance(score) / 100
            if score.mate is None:
                target = min(0.96, max(0.04, target))
        if target != self._target:
            self._target = target
            self._animation.stop()
            self._animation.setStartValue(self.level)
            self._animation.setEndValue(target)
            self._animation.start()
        self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        bar = QRectF(18, 2, 28, self.height() - 52)
        clip = QPainterPath()
        clip.addRoundedRect(bar, 7, 7)
        painter.save()
        painter.setClipPath(clip)
        painter.fillRect(bar, QColor("#3a3e46"))
        height = bar.height() * self.level
        top = bar.top() if self.flipped else bar.bottom() - height
        painter.fillRect(QRectF(bar.left(), top, bar.width(), height), QColor("#ece6d8"))
        painter.fillRect(QRectF(bar.left(), bar.center().y() - 1, bar.width(), 2),
                         QColor(theme.ACCENT))
        painter.restore()

        side, value = "—", ""
        if self.score is not None:
            if self.score.mate is not None:
                side = "MATE"
                value = f"IN {self.score.mate}" if self.score.mate else self.score.text()
            else:
                side = "WHITE" if (self.score.cp or 0) >= 0 else "BLACK"
                value = self.score.text()
        font = QFont(self.font())
        font.setPixelSize(11)
        painter.setFont(font)
        painter.setPen(QColor(theme.MUTED))
        painter.drawText(QRectF(0, self.height() - 44, self.width(), 18),
                         Qt.AlignmentFlag.AlignCenter, side)
        font.setPixelSize(15)
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QColor(theme.TEXT))
        painter.drawText(QRectF(0, self.height() - 26, self.width(), 22),
                         Qt.AlignmentFlag.AlignCenter, value)
