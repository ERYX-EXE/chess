import time

import chess
import pytest

pytest.importorskip("PySide6")

from chess_app.engine.stockfish import Stockfish, find_engine  # noqa: E402


def test_missing_engine_is_reported_not_raised(tmp_path):
    engine = Stockfish(str(tmp_path / "missing.exe"))
    assert engine.analyse(chess.Board(), 10, 0.1, 3, cancelled=lambda: False) is None
    assert engine.error


@pytest.mark.skipif(not find_engine(), reason="Stockfish not installed")
def test_real_engine_multipv_and_mate():
    engine = Stockfish()
    try:
        start = engine.analyse(chess.Board(), 12, 3.0, 3, cancelled=lambda: False)
        assert start and len(start.lines) == 3 and start.depth >= 8
        mate = engine.analyse(chess.Board("6k1/5ppp/8/8/8/8/8/R5K1 w - - 0 1"), 12, 3.0, 2,
                              cancelled=lambda: False)
        assert mate.score.mate == 1 and mate.score.white_wins
    finally:
        engine.close()


@pytest.mark.skipif(not find_engine(), reason="Stockfish not installed")
def test_worker_drops_stale_positions():
    from PySide6.QtCore import QCoreApplication, QDeadlineTimer

    from chess_app.engine.analysis_worker import AnalysisWorker

    app = QCoreApplication.instance() or QCoreApplication([])
    worker, results = AnalysisWorker(), []
    worker.result.connect(lambda analysis, generation: results.append(analysis.fen))
    worker.start()
    old, new = chess.Board(), chess.Board()
    new.push_san("e4")
    try:
        worker.request([old], (30, 30.0, 2))
        time.sleep(0.3)
        worker.request([new], (30, 1.0, 2))
        deadline = QDeadlineTimer(15_000)
        while new.fen() not in results and not deadline.hasExpired():
            app.processEvents()
        assert results == [new.fen()]
    finally:
        worker.shutdown()
