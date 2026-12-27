import chess

from chess_app.core.game import ChessClock, Game
from chess_app.services.save_manager import game_from_fen, load_pgn, save_pgn, to_pgn


def play(game, *moves):
    for uci in moves:
        m = chess.Move.from_uci(uci)
        assert game.move(m.from_square, m.to_square, m.promotion), uci
    return game


def test_initial_position():
    assert Game().board.board_fen() == "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR"


def test_check_and_mate():
    assert play(Game(), "e2e4", "f7f6", "d1h5").status == "CHECK"
    mate = play(Game(), "f2f3", "e7e5", "g2g4", "d8h4")
    assert (mate.status, mate.result()) == ("CHECKMATE", "0-1")


def test_stalemate_and_repetition():
    assert Game(chess.Board("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1")).status == "STALEMATE"
    game = play(Game(), *["g1f3", "g8f6", "f3g1", "f6g8"] * 2)
    assert game.status == "DRAW"


def test_pgn_roundtrip(tmp_path):
    game = play(Game(), "e2e4", "e7e5", "g1f3")
    assert "1. e4 e5 2. Nf3" in to_pgn(game)
    assert load_pgn(save_pgn(game, tmp_path)).board.fen() == game.board.fen()


def test_timeout():
    game = play(Game(clock=ChessClock(1, 0)), "e2e4")
    assert game.tick(61)
    assert (game.status, game.result()) == ("TIME OUT", "1-0")


def test_fen_import_and_pgn_comments():
    game = game_from_fen("8/P6k/8/8/8/8/8/4K3 w - - 0 1")
    play(game, "a7a8q")
    assert "[FEN " in to_pgn(game)
    assert "BEST" in to_pgn(game, {1: "BEST"})
