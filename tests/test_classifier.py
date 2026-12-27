import unittest

from chess_app.core.analysis import Line, PositionAnalysis, Score
from chess_app.core.move_classifier import MoveFacts, Quality, Thresholds, classify


def cp(value):
    return Score(cp=value)


def position(scores, depth=18, shallow=""):
    """Lines are given as (move, score); the first one is the engine's choice."""
    lines = tuple(Line(score, (move,), (move,)) for move, score in scores)
    return PositionAnalysis("fen", depth, lines[0].score, lines, shallow)


def judge(before, after_score, played="b", white=True, t=None, depth=18, **facts):
    facts = MoveFacts(played, white, facts.pop("legal", 30), **facts)
    after = PositionAnalysis("after", depth, after_score)
    return classify(facts, before, after, t or Thresholds())


class ThresholdTests(unittest.TestCase):
    def test_loss_bands_for_both_colours(self):
        expected = {0: Quality.EXCELLENT, 20: Quality.EXCELLENT, 50: Quality.GOOD,
                    51: Quality.INACCURACY, 100: Quality.INACCURACY, 150: Quality.MISTAKE,
                    200: Quality.MISTAKE, 201: Quality.BLUNDER}
        for white, sign in ((True, 1), (False, -1)):
            before = position([("a", cp(30 * sign))])
            for loss, quality in expected.items():
                verdict = judge(before, cp((30 - loss) * sign), white=white)
                self.assertEqual((verdict.quality, verdict.loss), (quality, loss), (white, loss))

    def test_thresholds_are_configurable(self):
        verdict = judge(position([("a", cp(0))]), cp(-60), t=Thresholds(good=80))
        self.assertIs(verdict.quality, Quality.GOOD)

    def test_engine_move_is_best_despite_search_noise(self):
        verdict = judge(position([("a", cp(40))]), cp(-10), played="a")
        self.assertEqual((verdict.quality, verdict.loss), (Quality.BEST, 0))

    def test_best_is_only_the_engine_choice_or_a_tie(self):
        tie = position([("a", cp(30)), ("b", cp(30))])
        self.assertIs(judge(tie, cp(25)).quality, Quality.BEST)
        self.assertIs(judge(position([("a", cp(30))]), cp(45)).quality, Quality.EXCELLENT)

    def test_decided_game_is_not_a_blunder(self):
        self.assertIs(judge(position([("a", cp(1400))]), cp(900)).quality, Quality.GOOD)


class SpecialLabelTests(unittest.TestCase):
    def test_forced_book_and_missing_analysis(self):
        self.assertIs(judge(position([("a", cp(0))]), cp(0), legal=1).quality, Quality.FORCED)
        self.assertIs(judge(position([("a", cp(20))]), cp(10), book=True).quality, Quality.BOOK)
        facts = MoveFacts("b", True, 20)
        self.assertIsNone(classify(facts, None, None, Thresholds()).quality)
        self.assertIsNone(classify(facts, position([("a", cp(0))]), None, Thresholds()).quality)

    def test_shallow_analysis_is_not_judged(self):
        verdict = judge(position([("a", cp(0))], depth=5), cp(-500), depth=5)
        self.assertIsNone(verdict.quality)

    def test_great_needs_a_clearly_worse_second_choice(self):
        only = position([("a", cp(50)), ("b", cp(-200))])
        close = position([("a", cp(50)), ("b", cp(30))])
        self.assertIs(judge(only, cp(50), played="a").quality, Quality.GREAT)
        self.assertIs(judge(close, cp(50), played="a").quality, Quality.BEST)
        self.assertIs(judge(only, cp(50), played="a", recapture=True).quality, Quality.BEST)

    def test_brilliant_requires_every_condition(self):
        before = position([("a", cp(150)), ("b", cp(120))], shallow="b")
        good = dict(played="a", sacrifice=3)
        self.assertIs(judge(before, cp(150), **good).quality, Quality.BRILLIANT)
        for change in (dict(sacrifice=0), dict(recapture=True), dict(depth=12)):
            self.assertIsNot(judge(before, cp(150), **{**good, **change}).quality,
                             Quality.BRILLIANT, change)
        obvious = position([("a", cp(150)), ("b", cp(120))], shallow="a")
        self.assertIs(judge(obvious, cp(150), **good).quality, Quality.BEST)

    def test_missed_win(self):
        before = position([("a", cp(550)), ("b", cp(20))])
        self.assertIs(judge(before, cp(20)).quality, Quality.MISSED_WIN)

    def test_mates(self):
        mate = position([("a", Score.mating(2, True)), ("c", cp(50))])
        self.assertIs(judge(mate, cp(40)).quality, Quality.MISSED_WIN)
        self.assertIs(judge(mate, Score.mating(4, True)).quality, Quality.GOOD)
        self.assertIsNone(judge(mate, cp(40)).loss)
        allows = judge(position([("a", cp(0))]), Score.mating(1, False))
        self.assertIs(allows.quality, Quality.BLUNDER)
        lost = position([("a", Score.mating(5, False))])
        self.assertIs(judge(lost, Score.mating(1, False)).quality, Quality.GOOD)
        black = position([("a", Score.mating(2, False))])
        self.assertIs(judge(black, Score.mating(1, False), played="a", white=False).quality,
                      Quality.BEST)
        self.assertIs(judge(position([("a", cp(0))]), Score.mating(0, True),
                            delivers_mate=True).quality, Quality.BEST)


if __name__ == "__main__":
    unittest.main()
