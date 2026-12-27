"""The board: custom painting, click and drag moves, promotion menu and animations."""
import chess
from PySide6.QtCore import QEasingCurve, QPointF, QRectF, QSize, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QIcon, QPainter, QPainterPath, QPen, QRadialGradient
from PySide6.QtWidgets import QApplication, QMenu, QSizePolicy, QWidget

from chess_app.ui import theme
from chess_app.ui.pieces import piece_pixmap, quality_pixmap


class ChessBoard(QWidget):
    move_requested = Signal(int, int, object, bool)  # from, to, promotion, dragged

    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.board = chess.Board()
        self.flipped = False
        self.interactive = True
        self.selected: int | None = None
        self.badge = None    # (square, Quality)
        self.arrow = None    # chess.Move
        self._press = self._drag_pos = None
        self._was_selected = False
        self._moving: list[tuple[int, int, str]] = []
        self._progress = 1.0
        self._mate = 0.0
        self._slide = self._animation(190, self._set_progress)
        self._glow = self._animation(700, self._set_mate)
        self.setMinimumSize(360, 360)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def _animation(self, duration, slot) -> QVariantAnimation:
        animation = QVariantAnimation(self)
        animation.setStartValue(0.0)
        animation.setEndValue(1.0)
        animation.setDuration(duration)
        animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        animation.valueChanged.connect(slot)
        return animation

    def _set_progress(self, value) -> None:
        self._progress = float(value)
        self.update()

    def _set_mate(self, value) -> None:
        self._mate = float(value)
        self.update()

    # ----- position -----
    def set_position(self, board: chess.Board, animate: tuple[int, int] | None = None) -> None:
        changed = board.fen() != self.board.fen()
        was_mate = self.board.is_checkmate() and not changed
        self.board = board.copy()
        if changed:
            self.selected = self._press = self._drag_pos = None
            self._slide.stop()
            self._moving, self._progress = [], 1.0
            if animate and self.settings.animations:
                self._start_slide(*animate)
        if self.board.is_checkmate():
            if not was_mate:
                self._glow.start()
        else:
            self._glow.stop()
            self._mate = 0.0
        self.update()

    def _start_slide(self, start: int, end: int) -> None:
        piece = self.board.piece_at(end)
        if not piece:
            return
        self._moving = [(start, end, piece.symbol())]
        files = (chess.square_file(start), chess.square_file(end))
        if piece.piece_type == chess.KING and abs(files[0] - files[1]) == 2:
            corner, middle = (7, 5) if 6 in files else (0, 3)
            source, target = (corner, middle) if files[1] != 4 else (middle, corner)
            rank = chess.square_rank(end)
            rook = chess.Piece(chess.ROOK, piece.color).symbol()
            self._moving.append((chess.square(source, rank), chess.square(target, rank), rook))
        self._progress = 0.0
        self._slide.start()

    def targets(self, square: int) -> set[int]:
        return {m.to_square for m in self.board.legal_moves if m.from_square == square}

    # ----- geometry -----
    def _geometry(self) -> tuple[int, int, int]:
        cell = max(1, min(self.width(), self.height()) // 8)
        return (self.width() - 8 * cell) // 2, (self.height() - 8 * cell) // 2, cell

    def square_rect(self, square: int) -> QRectF:
        x, y, cell = self._geometry()
        file, rank = chess.square_file(square), chess.square_rank(square)
        column = 7 - file if self.flipped else file
        row = rank if self.flipped else 7 - rank
        return QRectF(x + column * cell, y + row * cell, cell, cell)

    def square_at(self, pos: QPointF) -> int | None:
        x, y, cell = self._geometry()
        column, row = int((pos.x() - x) // cell), int((pos.y() - y) // cell)
        if not (0 <= column < 8 and 0 <= row < 8):
            return None
        return chess.square(7 - column if self.flipped else column, row if self.flipped else 7 - row)

    # ----- mouse -----
    def mousePressEvent(self, event) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            self.selected = None
            self.update()
            return
        square = self.square_at(event.position())
        if not self.interactive or square is None:
            return
        piece = self.board.piece_at(square)
        if self.selected is not None and square in self.targets(self.selected):
            self._request(self.selected, square)
        elif piece and piece.color == self.board.turn:
            self._was_selected = self.selected == square
            self.selected, self._press = square, event.position()
        else:
            self.selected = None
        self.update()

    def mouseMoveEvent(self, event) -> None:
        if self._press is None:
            return
        far = (event.position() - self._press).manhattanLength() >= QApplication.startDragDistance()
        if self._drag_pos is not None or far:
            self._drag_pos = event.position()
            self.update()

    def mouseReleaseEvent(self, event) -> None:
        if self._press is None:
            return
        start, dragged = self.selected, self._drag_pos is not None
        self._press = self._drag_pos = None
        square = self.square_at(event.position())
        if start is not None:
            if dragged and square in self.targets(start):
                self._request(start, square, dragged=True)
            elif not dragged and square == start and self._was_selected:
                self.selected = None
        self.update()

    def _request(self, start: int, end: int, dragged: bool = False) -> None:
        promotion = None
        if any(m.promotion for m in self.board.legal_moves
               if m.from_square == start and m.to_square == end):
            promotion = self.ask_promotion(end)
            if promotion is None:
                return
        self.selected = None
        self.move_requested.emit(start, end, promotion, dragged)

    def ask_promotion(self, square: int) -> int | None:
        menu = QMenu(self)
        menu.setObjectName("promotion")
        for kind, name in ((chess.QUEEN, "Ферзь"), (chess.ROOK, "Тура"),
                           (chess.BISHOP, "Слон"), (chess.KNIGHT, "Кінь")):
            symbol = chess.Piece(kind, self.board.turn).symbol()
            icon = QIcon(piece_pixmap(symbol, self.settings.piece_set, 48))
            menu.addAction(icon, name).setData(kind)
        chosen = menu.exec(self.mapToGlobal(self.square_rect(square).bottomLeft().toPoint()))
        return chosen.data() if chosen else None

    # ----- painting -----
    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing
                               | QPainter.RenderHint.SmoothPixmapTransform)
        x, y, cell = self._geometry()
        clip = QPainterPath()
        clip.addRoundedRect(QRectF(x, y, 8 * cell, 8 * cell), 8, 8)
        painter.setClipPath(clip)
        self._paint_squares(painter, cell)
        if self.settings.show_moves and self.selected is not None:
            self._paint_targets(painter, cell)
        self._paint_pieces(painter, cell)
        if self.arrow:
            self._paint_arrow(painter, cell)
        if self.badge and self._progress >= 1:
            rect, size = self.square_rect(self.badge[0]), max(14, int(cell * 0.34))
            painter.drawPixmap(QPointF(rect.right() - size - 1, rect.top() + 1),
                               quality_pixmap(self.badge[1], size, self.devicePixelRatioF()))
        if self._drag_pos is not None and self.selected is not None:
            piece = self.board.piece_at(self.selected)
            if piece:
                self._draw(painter, piece.symbol(),
                           self._drag_pos - QPointF(cell / 2, cell / 2), cell)
        if self.board.is_checkmate():
            band = QRectF(x, y + 3 * cell, 8 * cell, 2 * cell)
            if band.contains(self.square_rect(self.board.king(self.board.turn)).center()):
                band.translate(0, 2 * cell)  # never hide the mated king
            self._paint_mate(painter, band, cell)

    def _paint_squares(self, painter, cell) -> None:
        light, dark = (QColor(c) for c in theme.BOARDS[self.settings.theme])
        last = self.board.peek() if self.board.move_stack else None
        check = self.board.king(self.board.turn) if self.board.is_check() else None
        font = QFont(self.font())
        font.setPixelSize(max(9, int(cell * 0.16)))
        font.setBold(True)
        painter.setFont(font)
        for square in chess.SQUARES:
            rect = self.square_rect(square)
            is_light = (chess.square_file(square) + chess.square_rank(square)) % 2
            painter.fillRect(rect, light if is_light else dark)
            if last and square in (last.from_square, last.to_square):
                painter.fillRect(rect, QColor(232, 190, 56, 115))
            if square == self.selected:
                painter.fillRect(rect, QColor(90, 170, 120, 165))
            if square == check:
                if self.board.is_checkmate():
                    painter.fillRect(rect, QColor(215, 30, 25, int(120 + 120 * self._mate)))
                gradient = QRadialGradient(rect.center(), cell * 0.7)
                gradient.setColorAt(0.0, QColor(255, 30, 20, 245))
                gradient.setColorAt(1.0, QColor(255, 30, 20, 0))
                painter.fillRect(rect, QBrush(gradient))
            painter.setPen(dark if is_light else light)
            inner = rect.adjusted(3, 1, -3, -1)
            if rect.left() == self._geometry()[0]:
                painter.drawText(inner, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop,
                                 chess.RANK_NAMES[chess.square_rank(square)])
            if chess.square_rank(square) == (7 if self.flipped else 0):
                painter.drawText(inner, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom,
                                 chess.FILE_NAMES[chess.square_file(square)])

    def _paint_targets(self, painter, cell) -> None:
        piece = self.board.piece_at(self.selected)
        for square in self.targets(self.selected):
            center = self.square_rect(square).center()
            capture = self.board.piece_at(square) is not None or (
                square == self.board.ep_square and piece and piece.piece_type == chess.PAWN)
            if capture:
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.setPen(QPen(QColor(205, 55, 45, 215), max(3, cell * 0.08)))
                painter.drawEllipse(center, cell * 0.43, cell * 0.43)
            else:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(20, 30, 25, 105))
                painter.drawEllipse(center, cell * 0.15, cell * 0.15)

    def _draw(self, painter, symbol, top_left, cell) -> None:
        pixmap = piece_pixmap(symbol, self.settings.piece_set, cell, self.devicePixelRatioF())
        painter.drawPixmap(top_left, pixmap)

    def _paint_pieces(self, painter, cell) -> None:
        sliding = self._moving if self._progress < 1 else []
        hidden = {end for _, end, _ in sliding}
        if self._drag_pos is not None:
            hidden.add(self.selected)
        for square, piece in self.board.piece_map().items():
            if square not in hidden:
                self._draw(painter, piece.symbol(), self.square_rect(square).topLeft(), cell)
        for start, end, symbol in sliding:
            a, b = self.square_rect(start).topLeft(), self.square_rect(end).topLeft()
            self._draw(painter, symbol, a + (b - a) * self._progress, cell)

    def _paint_arrow(self, painter, cell) -> None:
        start = self.square_rect(self.arrow.from_square).center()
        end = self.square_rect(self.arrow.to_square).center()
        delta = end - start
        length = max(1.0, (delta.x() ** 2 + delta.y() ** 2) ** 0.5)
        unit = delta / length
        side = QPointF(-unit.y(), unit.x())
        base = end - unit * (cell * 0.35)
        color = QColor(50, 140, 230, 180)
        painter.setPen(QPen(color, cell * 0.13, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawLine(start, base)
        head = QPainterPath(end)
        head.lineTo(base + side * (cell * 0.22))
        head.lineTo(base - side * (cell * 0.22))
        head.closeSubpath()
        painter.fillPath(head, color)

    def _paint_mate(self, painter, band, cell) -> None:
        painter.save()
        painter.setOpacity(self._mate * 0.93)
        painter.fillRect(band, QColor(20, 8, 8, 215))
        font = QFont(self.font())
        font.setPixelSize(max(20, int(cell * 0.82)))
        font.setWeight(QFont.Weight.Black)
        painter.setFont(font)
        painter.setPen(QColor(theme.DANGER))
        painter.drawText(band, Qt.AlignmentFlag.AlignCenter, "CHECKMATE")
        painter.restore()

    def sizeHint(self) -> QSize:
        return QSize(720, 720)
