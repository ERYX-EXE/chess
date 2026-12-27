"""Move quality rules. Pure functions: everything about the board arrives in MoveFacts."""
from dataclasses import dataclass
from enum import Enum

from chess_app.core.analysis import PositionAnalysis, Score


class Quality(Enum):
    #           label          colour     icon file      short meaning
    BRILLIANT = ("BRILLIANT", "#1fc7c1", "brilliant", "Неочевидна жертва, що зберігає добру позицію.")
    GREAT = ("GREAT", "#4c8df6", "great", "Єдиний по-справжньому сильний хід у позиції.")
    BEST = ("BEST", "#4fb260", "best", "Найкращий хід за оцінкою рушія.")
    EXCELLENT = ("EXCELLENT", "#85c153", "excellent", "Майже не поступається найкращому ходу.")
    GOOD = ("GOOD", "#8fae86", "good", "Хороший хід із невеликою втратою.")
    BOOK = ("BOOK", "#a9855f", "book", "Відомий теоретичний дебютний хід.")
    INACCURACY = ("INACCURACY", "#e8c547", "inaccuracy", "Неточність: був помітно кращий хід.")
    MISTAKE = ("MISTAKE", "#e8913b", "mistake", "Помилка, що погіршує позицію.")
    BLUNDER = ("BLUNDER", "#e0483e", "blunder", "Груба помилка.")
    MISSED_WIN = ("MISSED WIN", "#d9629a", "missed_win", "Втрачено можливість виграти.")
    FORCED = ("FORCED", "#8b929d", "forced", "Єдиний легальний хід.")

    def __init__(self, label, color, icon, meaning):
        self.label, self.color, self.icon, self.meaning = label, color, icon, meaning


@dataclass
class Thresholds:
    """Starting values in centipawns; configurable in settings.json, not a universal standard."""
    excellent: int = 20
    good: int = 50
    inaccuracy: int = 100
    mistake: int = 200        # anything above is a blunder
    winning: int = 300        # MISSED WIN: a win was available...
    still_winning: int = 100  # ...and the played move leaves at most this
    decided: int = 700        # the game is already decided beyond this
    great_gap: int = 150      # second-best move is at least this much worse
    brilliant_loss: int = 15
    min_depth: int = 10
    brilliant_depth: int = 14
    sacrifice: int = 2        # pawns of material offered


@dataclass(frozen=True)
class MoveFacts:
    played: str
    white: bool
    legal_moves: int
    book: bool = False
    sacrifice: int = 0
    recapture: bool = False
    delivers_mate: bool = False


@dataclass(frozen=True)
class Verdict:
    quality: Quality | None = None
    before: Score | None = None
    after: Score | None = None
    loss: int | None = None
    best_uci: str = ""
    best_san: str = ""
    best_line: tuple[str, ...] = ()
    depth: int = 0
    note: str = ""


def classify(facts: MoveFacts, before: PositionAnalysis | None,
             after: PositionAnalysis | None, t: Thresholds) -> Verdict:
    fallback = (Quality.FORCED if facts.legal_moves == 1 else
                Quality.BOOK if facts.book else None)
    known = dict(before=before.score if before else None, after=after.score if after else None)
    if before is None or after is None or not before.lines:
        return Verdict(fallback, note="Аналіз ще не виконано", **known)
    best = before.lines[0]
    depth = before.depth if after.terminal else min(before.depth, after.depth)
    known.update(best_uci=best.uci[0], best_san=best.san[0] if best.san else best.uci[0],
                 best_line=best.san, depth=depth)
    if depth < t.min_depth:
        return Verdict(fallback, note=f"Замала глибина аналізу ({depth})", **known)

    white = facts.white
    same_search = next((ln for ln in before.lines if ln.uci[0] == facts.played), None)
    played = same_search.score if same_search and not after.terminal else after.score
    is_top = facts.played == best.uci[0]
    best_value = before.score.value(white)
    played_value = best_value if is_top else played.value(white)
    loss = None
    if before.score.mate is None and played.mate is None:
        loss = max(0, best_value - played_value)

    def done(quality, override=None):
        return Verdict(quality, loss=loss if override is None else override, **known)

    if facts.legal_moves == 1:
        return done(Quality.FORCED)
    if facts.delivers_mate:
        return done(Quality.BEST, 0)
    if facts.book and (loss is None or loss <= t.inaccuracy):
        return done(Quality.BOOK)

    had_mate = before.score.mate is not None and before.score.white_wins == white
    faced_mate = before.score.mate is not None and before.score.white_wins != white
    keeps_mate = played.mate is not None and played.white_wins == white
    gets_mated = played.mate is not None and played.white_wins != white
    if gets_mated:
        if faced_mate:
            return done(Quality.BEST if is_top else Quality.GOOD)
        return done(Quality.BLUNDER)
    if had_mate:
        if keeps_mate:
            if is_top:
                return done(Quality.BEST, 0)
            return done(Quality.EXCELLENT if played.mate <= before.score.mate else Quality.GOOD)
        if not is_top:
            return done(Quality.MISSED_WIN if played.value(white) < t.winning else Quality.INACCURACY)
    if keeps_mate or faced_mate:
        return done(Quality.BEST if is_top else Quality.EXCELLENT)

    if (not is_top and best_value >= t.winning and -t.winning < played_value <= t.still_winning):
        return done(Quality.MISSED_WIN)

    drop = 0 if is_top else max(0, best_value - played_value)
    second = next((ln.score.value(white) for ln in before.lines if ln.uci[0] != best.uci[0]), None)
    if (drop <= t.brilliant_loss and facts.sacrifice >= t.sacrifice and depth >= t.brilliant_depth
            and before.shallow_best and before.shallow_best != facts.played
            and not facts.recapture and played_value >= -t.good
            and (second is None or second < t.decided)):
        return done(Quality.BRILLIANT)
    if (is_top and second is not None and not facts.recapture and best_value - second >= t.great_gap
            and -t.decided < best_value and second < t.decided):
        return done(Quality.GREAT)
    if is_top or (same_search and drop == 0):  # engine's move, or a tie with it
        return done(Quality.BEST)

    for limit, quality in ((t.excellent, Quality.EXCELLENT), (t.good, Quality.GOOD),
                           (t.inaccuracy, Quality.INACCURACY), (t.mistake, Quality.MISTAKE)):
        if drop <= limit:
            break
    else:
        quality = Quality.BLUNDER
    if best_value >= t.decided and played_value >= t.decided and drop > t.good:
        quality = Quality.GOOD
    elif best_value <= -t.decided and quality in (Quality.MISTAKE, Quality.BLUNDER):
        quality = Quality.INACCURACY
    return done(quality)
