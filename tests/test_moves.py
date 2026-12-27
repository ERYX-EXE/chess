import chess

from chess_app.core.game import Game
from chess_app.core.move_history import rows

CASTLE = "r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1"


def test_legal_and_illegal():
    game = Game()
    assert not game.move(chess.E2, chess.E5)
    assert game.move(chess.E2, chess.E4)


def test_pinned_piece_cannot_move():
    game = Game(chess.Board("4r1k1/8/8/8/8/8/4B3/4K3 w - - 0 1"))
    assert not game.move(chess.E2, chess.D3)


def test_castling_both_sides():
    game = Game(chess.Board(CASTLE))
    assert game.move(chess.E1, chess.G1)
    assert game.move(chess.E8, chess.C8)
    assert rows(game.board) == [(1, "O-O", "O-O-O")]


def test_en_passant():
    game = Game(chess.Board("4k3/3p4/8/4P3/8/8/8/4K3 b - - 0 1"))
    assert game.move(chess.D7, chess.D5)
    assert game.move(chess.E5, chess.D6)
    assert game.board.piece_at(chess.D5) is None


def test_promotion():
    for kind in (chess.QUEEN, chess.ROOK, chess.BISHOP, chess.KNIGHT):
        game = Game(chess.Board("8/P6k/8/8/8/8/8/4K3 w - - 0 1"))
        assert game.needs_promotion(chess.A7, chess.A8)
        assert not game.move(chess.A7, chess.A8)
        assert game.move(chess.A7, chess.A8, kind)
        assert game.board.piece_type_at(chess.A8) == kind


def test_undo_redo_and_history():
    game = Game()
    game.move(chess.E2, chess.E4)
    after = game.board.fen()
    assert game.undo() and game.board.fen() == chess.STARTING_FEN
    assert game.redo() and game.board.fen() == after
    assert rows(game.board) == [(1, "e4", "")]
