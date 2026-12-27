import chess

from chess_app.core.analysis import Score
from chess_app.core.statistics import captured, material_balance, white_chance


def test_material_and_captures():
    board = chess.Board()
    for san in ("e4", "d5", "exd5"):
        board.push_san(san)
    assert material_balance(board) == 1
    assert captured(board) == {True: [chess.PAWN], False: []}


def test_chances():
    assert white_chance(Score(cp=0)) == 50
    assert white_chance(Score(cp=200)) > 70
    assert white_chance(Score.mating(3, white_wins=False)) == 0
