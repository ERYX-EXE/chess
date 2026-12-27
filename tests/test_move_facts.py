import chess

from chess_app.core.move_facts import move_facts, sacrifice_value, terminal_analysis


def test_sacrifice_detection():
    # Bxh7+ offers a bishop for a pawn; a quiet developing move offers nothing.
    board = chess.Board("rnbq1rk1/pppp1ppp/4pn2/8/3P4/3BPN2/PPP2PPP/RNBQK2R w KQ - 0 1")
    assert sacrifice_value(board, chess.Move.from_uci("d3h7")) == 2
    assert sacrifice_value(board, chess.Move.from_uci("e1g1")) == 0


def test_defended_exchange_is_not_a_sacrifice():
    board = chess.Board("4k3/8/2p5/3n4/8/2N5/8/4K3 w - - 0 1")
    assert sacrifice_value(board, chess.Move.from_uci("c3d5")) == 0


def test_forced_and_mate_facts():
    board = chess.Board()
    for san in ("f3", "e5", "g4"):
        board.push_san(san)
    facts = move_facts(board, chess.Move.from_uci("d8h4"), False)
    assert facts.delivers_mate and not facts.white
    board.push_uci("d8h4")
    assert terminal_analysis(board).score.text() == "0-1"
    assert terminal_analysis(chess.Board()) is None
