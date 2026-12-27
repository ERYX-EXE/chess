import unittest

from chess_app.core.analysis import (AnalysisStore, PositionAnalysis, Score, white_chance)
from chess_app.core.openings import opening


class ScoreTests(unittest.TestCase):
    def test_point_of_view(self):
        self.assertEqual(Score(cp=85).value(True), 85)
        self.assertEqual(Score(cp=85).value(False), -85)
        self.assertEqual(Score(cp=85).headline(), "WHITE +0.85")
        self.assertEqual(Score(cp=-140).headline(), "BLACK -1.40")

    def test_mates(self):
        fast, slow = Score.mating(1, True), Score.mating(5, True)
        self.assertGreater(fast.value(True), slow.value(True))
        self.assertLess(fast.value(False), -10_000)
        self.assertEqual(Score.mating(-3, False).headline(), "MATE IN 3 (BLACK)")
        self.assertEqual(Score.mating(0, False).text(), "0-1")

    def test_chances(self):
        self.assertEqual(white_chance(Score(cp=0)), 50)
        self.assertGreater(white_chance(Score(cp=200)), 70)
        self.assertEqual(white_chance(Score.mating(2, False)), 0)

    def test_store_keeps_deeper_result(self):
        store = AnalysisStore()
        store.put(PositionAnalysis("a", 18, Score(cp=10)))
        store.put(PositionAnalysis("a", 8, Score(cp=99)))
        self.assertEqual(store.get("a").score.cp, 10)
        self.assertIsNone(store.get("b"))


class OpeningTests(unittest.TestCase):
    def test_book_prefix(self):
        self.assertEqual(opening(["e4", "e5", "Nf3", "Nc6", "Bb5"]), ("Іспанська партія", 5))
        self.assertEqual(opening(["d4", "d5", "h4"])[1], 2)
        self.assertEqual(opening(["h4"]), ("", 0))


if __name__ == "__main__":
    unittest.main()
