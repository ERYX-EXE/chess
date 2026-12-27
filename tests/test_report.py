import unittest

from chess_app.core.analysis import Score
from chess_app.core.move_classifier import Quality, Verdict
from chess_app.core.report import PlyRecord, biggest_error, chance_drop, side_summary


def record(index, quality, before, after, loss):
    verdict = Verdict(quality, Score(cp=before), Score(cp=after), loss)
    return PlyRecord(index, (index + 1) // 2, index % 2 == 1, f"m{index}", verdict)


GAME = [record(1, Quality.BEST, 20, 20, 0), record(2, Quality.MISTAKE, 20, 180, 160),
        record(3, Quality.BLUNDER, 180, -300, 480), record(4, Quality.GREAT, -300, -300, 0),
        record(5, None, 0, 0, None)]


class ReportTests(unittest.TestCase):
    def test_side_summary(self):
        white, black = side_summary(GAME, True), side_summary(GAME, False)
        self.assertEqual((white.moves, white.analysed, white.average_loss), (3, 2, 240))
        self.assertEqual(white.counts[Quality.BLUNDER], 1)
        self.assertEqual(black.average_loss, 80)
        self.assertEqual(black.best.index, 4)

    def test_biggest_error(self):
        self.assertEqual(biggest_error(GAME).index, 3)
        self.assertIsNone(biggest_error([]))
        self.assertEqual(chance_drop(GAME[0]), 0)


if __name__ == "__main__":
    unittest.main()
