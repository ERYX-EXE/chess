"""GUI tests. They run headless: QT_QPA_PLATFORM=offscreen (set below)."""
import os

import chess
import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from chess_app.core.analysis import Line, PositionAnalysis, Score  # noqa: E402
from chess_app.services.settings_manager import Settings  # noqa: E402
from chess_app.ui.main_window import MainWindow  # noqa: E402

app = QApplication.instance() or QApplication([])


@pytest.fixture
def window(tmp_path):
    settings = Settings(sounds=False, animations=False, auto_analyse=False,
                        engine_path=str(tmp_path / "no-engine"))
    window = MainWindow(settings, tmp_path / "settings.json", tmp_path / "games")
    window.confirm = lambda question: True
    window.resize(1360, 860)
    window.show()
    app.processEvents()
    yield window
    window.close()


def point(window, square):
    return window.board_view.square_rect(square).center().toPoint()


def click(window, *squares):
    for square in squares:
        QTest.mouseClick(window.board_view, Qt.MouseButton.LeftButton, pos=point(window, square))


def play(window, *ucis):
    for uci in ucis:
        move = chess.Move.from_uci(uci)
        window.play(move.from_square, move.to_square, move.promotion)


def test_board_renders(window):
    image = window.board_view.grab().toImage()
    assert not image.isNull()
    center = window.board_view.square_rect(chess.E4).center().toPoint() * image.devicePixelRatio()
    assert image.pixelColor(center).name() in ("#d9cdb4", "#7b6650")


def test_click_moves_and_rejects_illegal(window):
    click(window, chess.E2, chess.E5)
    assert not window.game.board.move_stack
    click(window, chess.E2, chess.E4)
    assert window.game.board.peek() == chess.Move.from_uci("e2e4")
    assert len(window.records) == 1


def test_drag_and_drop(window):
    board = window.board_view
    QTest.mousePress(board, Qt.MouseButton.LeftButton, pos=point(window, chess.G1))
    QTest.mouseMove(board, point(window, chess.F3))
    QTest.mouseRelease(board, Qt.MouseButton.LeftButton, pos=point(window, chess.F3))
    assert window.game.board.peek() == chess.Move.from_uci("g1f3")


def test_promotion_uses_chosen_piece(window):
    from chess_app.services.save_manager import game_from_fen
    window._start(game_from_fen("8/P6k/8/8/8/8/8/4K3 w - - 0 1"))
    window.board_view.ask_promotion = lambda square: chess.KNIGHT
    click(window, chess.A7, chess.A8)
    assert window.game.board.piece_type_at(chess.A8) == chess.KNIGHT


def test_navigation_undo_redo_flip_resize(window):
    play(window, "e2e4", "e7e5", "g1f3")
    window.go_to(1)
    assert window.view == 1 and not window.board_view.interactive
    window.go_to(3)
    assert window.view is None
    window.undo()
    assert len(window.game.board.move_stack) == 2
    window.redo()
    assert len(window.game.board.move_stack) == 3
    window.flip()
    for size in ((980, 660), (1920, 1040)):
        window.resize(*size)
        app.processEvents()
        assert window.board_view.square_rect(chess.A1).width() >= 45


def test_checkmate_report_and_autosave(window):
    play(window, "f2f3", "e7e5", "g2g4", "d8h4")
    assert window.game.status == "CHECKMATE"
    window.show_report()
    assert "0-1" in window.report.headline.text()
    assert len(list(window.games_dir.glob("game_*.pgn"))) == 1
    assert window.records[-1].verdict.after.text() == "0-1"
    window.board_view.grab()
    window.report.grab()


def test_analysis_result_labels_the_move(window):
    window.settings.auto_analyse = False
    play(window, "a2a3")
    before, after = window._positions[0], window._positions[1]
    lines = (Line(Score(cp=30), ("e2e4",), ("e4",)), Line(Score(cp=20), ("d2d4",), ("d4",)))
    window._on_result(PositionAnalysis(before.fen(), 18, lines[0].score, lines),
                      window.worker.generation)
    window._on_result(PositionAnalysis(after.fen(), 18, Score(cp=-50)), window.worker.generation)
    assert window.records[0].verdict.loss == 80
    assert window.records[0].verdict.quality.label == "INACCURACY"
    assert "e4" in window.details.toPlainText()


def test_works_without_engine(window):
    window.settings.auto_analyse = True
    window.analyse_game()
    for _ in range(100):
        QTest.qWait(20)
        if window.engine_error:
            break
    assert "Stockfish" in window.engine_error
    play(window, "e2e4")
    assert len(window.game.board.move_stack) == 1
