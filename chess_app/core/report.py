"""Post-game summary built from per-move verdicts (no Qt or python-chess)."""
from collections import Counter
from dataclasses import dataclass

from chess_app.core.analysis import white_chance
from chess_app.core.move_classifier import Quality, Verdict

LOSS_CAP = 1000
RANK = {Quality.BRILLIANT: 3, Quality.GREAT: 2, Quality.BEST: 1}


@dataclass(frozen=True)
class PlyRecord:
    index: int      # 1-based half-move number
    number: int     # full move number
    white: bool
    san: str
    verdict: Verdict
    explanation: str = ""

    @property
    def title(self) -> str:
        return f"{self.number}{'.' if self.white else '…'} {self.san}"


def chance_drop(record: PlyRecord) -> float:
    """How many percentage points of (approximate) winning chance the mover gave away."""
    v = record.verdict
    if v.before is None or v.after is None:
        return 0.0
    change = white_chance(v.after) - white_chance(v.before)
    return max(0.0, -change if record.white else change)


@dataclass(frozen=True)
class SideSummary:
    moves: int
    analysed: int
    average_loss: float | None
    counts: Counter
    best: PlyRecord | None


def side_summary(records: list[PlyRecord], white: bool) -> SideSummary:
    mine = [r for r in records if r.white == white]
    losses = [min(r.verdict.loss, LOSS_CAP) for r in mine if r.verdict.loss is not None]
    top = [r for r in mine if r.verdict.quality in RANK]
    return SideSummary(
        moves=len(mine),
        analysed=sum(r.verdict.quality is not None for r in mine),
        average_loss=sum(losses) / len(losses) if losses else None,
        counts=Counter(r.verdict.quality for r in mine if r.verdict.quality),
        best=max(top, key=lambda r: (RANK[r.verdict.quality], r.index)) if top else None)


def biggest_error(records: list[PlyRecord]) -> PlyRecord | None:
    errors = [r for r in records if chance_drop(r) > 0 and r.verdict.quality in
              (Quality.INACCURACY, Quality.MISTAKE, Quality.BLUNDER, Quality.MISSED_WIN)]
    return max(errors, key=chance_drop) if errors else None
