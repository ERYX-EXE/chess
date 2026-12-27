"""Game session: state, undo/redo and clocks. All rules come from python-chess."""
import chess


class ChessClock:
    def __init__(self, minutes: int = 0, increment: int = 0):
        self.enabled = minutes > 0
        self.increment = increment
        self.left = {chess.WHITE: minutes * 60.0, chess.BLACK: minutes * 60.0}

    def text(self, color: bool) -> str:
        if not self.enabled:
            return "--:--"
        minutes, seconds = divmod(int(self.left[color] + 0.999), 60)
        return f"{minutes:02}:{seconds:02}"


class Game:
    def __init__(self, board: chess.Board | None = None, clock: ChessClock | None = None):
        self.board = board if board is not None else chess.Board()
        self.clock = clock or ChessClock()
        self.forced: tuple[str, str] | None = None  # (status, result): time or agreed draw
        self.running = False
        self._clock_log: list[dict] = []
        self._redo: list[tuple[chess.Move, dict]] = []

    @property
    def status(self) -> str:
        board = self.board
        if board.is_checkmate():
            return "CHECKMATE"
        if board.is_stalemate():
            return "STALEMATE"
        if self.forced:
            return self.forced[0]
        if board.is_insufficient_material() or board.is_repetition(3) or board.halfmove_clock >= 100:
            return "DRAW"
        return "CHECK" if board.is_check() else "PLAYING"

    @property
    def over(self) -> bool:
        return self.status not in ("PLAYING", "CHECK")

    def result(self) -> str:
        status = self.status
        if status == "CHECKMATE":
            return "0-1" if self.board.turn else "1-0"
        if self.forced:
            return self.forced[1]
        return "1/2-1/2" if status in ("STALEMATE", "DRAW") else "*"

    def targets(self, square: int) -> set[int]:
        return {m.to_square for m in self.board.legal_moves if m.from_square == square}

    def needs_promotion(self, start: int, end: int) -> bool:
        return any(m.promotion for m in self.board.legal_moves
                   if m.from_square == start and m.to_square == end)

    def move(self, start: int, end: int, promotion: int | None = None) -> bool:
        move = chess.Move(start, end, promotion)
        if self.over or move not in self.board.legal_moves:
            return False
        mover = self.board.turn
        self._clock_log.append(dict(self.clock.left))
        self.board.push(move)
        self.clock.left[mover] += self.clock.increment
        self._redo.clear()
        self.running = True
        return True

    def undo(self) -> bool:
        if not self.board.move_stack:
            return False
        self.forced = None
        self._redo.append((self.board.pop(), dict(self.clock.left)))
        if self._clock_log:
            self.clock.left = self._clock_log.pop()
        return True

    def redo(self) -> bool:
        if not self._redo or self.forced:
            return False
        move, left = self._redo.pop()
        self._clock_log.append(dict(self.clock.left))
        self.board.push(move)
        self.clock.left = left
        return True

    def agree_draw(self) -> None:
        if not self.over:
            self.forced = ("DRAW", "1/2-1/2")

    def tick(self, seconds: float) -> bool:
        """Run the side-to-move clock. Returns True when the flag falls."""
        if not (self.clock.enabled and self.running) or self.over:
            return False
        turn = self.board.turn
        self.clock.left[turn] -= seconds
        if self.clock.left[turn] > 0:
            return False
        self.clock.left[turn] = 0.0
        if self.board.has_insufficient_material(not turn):
            result = "1/2-1/2"
        else:
            result = "0-1" if turn else "1-0"
        self.forced = ("TIME OUT", result)
        return True
