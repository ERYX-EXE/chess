"""Engine results. No Qt or python-chess imports. All scores are from White's point of view."""
from dataclasses import dataclass

MATE_VALUE = 100_000


@dataclass(frozen=True)
class Score:
    cp: int | None = None
    mate: int | None = None   # moves to mate; 0 = mate is already on the board
    white_wins: bool = True   # meaningful only when mate is set

    @classmethod
    def mating(cls, moves: int, white_wins: bool) -> "Score":
        return cls(mate=abs(moves), white_wins=white_wins)

    def value(self, white: bool) -> int:
        """Comparable number from the point of view of one side."""
        if self.mate is not None:
            value = MATE_VALUE - self.mate
            return value if self.white_wins == white else -value
        value = self.cp or 0
        return value if white else -value

    def text(self) -> str:
        if self.mate is None:
            return f"{(self.cp or 0) / 100:+.2f}"
        if self.mate == 0:
            return "1-0" if self.white_wins else "0-1"
        return f"{'+' if self.white_wins else '-'}M{self.mate}"

    def headline(self) -> str:
        if self.mate is not None:
            side = "WHITE" if self.white_wins else "BLACK"
            return f"CHECKMATE ({side})" if self.mate == 0 else f"MATE IN {self.mate} ({side})"
        return f"{'WHITE' if (self.cp or 0) >= 0 else 'BLACK'} {self.text()}"


def white_chance(score: Score) -> float:
    """Rough logistic estimate of White's chances in percent. Draws are not modelled."""
    if score.mate is not None:
        return 100.0 if score.white_wins else 0.0
    cp = max(-4000, min(4000, score.cp or 0))
    return 100 / (1 + 10 ** (-cp / 400))


@dataclass(frozen=True)
class Line:
    score: Score
    uci: tuple[str, ...]
    san: tuple[str, ...] = ()


@dataclass(frozen=True)
class PositionAnalysis:
    fen: str
    depth: int
    score: Score
    lines: tuple[Line, ...] = ()
    shallow_best: str = ""   # engine's first choice at low depth (used to judge "non-obvious")
    terminal: bool = False   # decided by the rules, no engine needed


class AnalysisStore:
    """Results keyed by FEN, so a late result can never be attached to another position."""

    def __init__(self):
        self._data: dict[str, PositionAnalysis] = {}

    def put(self, analysis: PositionAnalysis) -> None:
        old = self._data.get(analysis.fen)
        if old is None or analysis.depth >= old.depth:
            self._data[analysis.fen] = analysis

    def get(self, fen: str) -> PositionAnalysis | None:
        return self._data.get(fen)

    def clear(self) -> None:
        self._data.clear()
