from dataclasses import dataclass

import chess


@dataclass
class Ply:
    index: int            # 1-based
    number: int           # full move number
    white: bool
    san: str
    move: chess.Move
    before: chess.Board   # position before the move, with its history


def plies(board: chess.Board) -> list[Ply]:
    replay = board.root()
    result = []
    for index, move in enumerate(board.move_stack, 1):
        before = replay.copy()
        number, white = replay.fullmove_number, replay.turn
        result.append(Ply(index, number, white, replay.san_and_push(move), move, before))
    return result


def rows(board: chess.Board) -> list[tuple[int, str, str]]:
    """(move number, white SAN, black SAN) for the whole game."""
    result: list[list] = []
    for ply in plies(board):
        if ply.white:
            result.append([ply.number, ply.san, ""])
        elif result and result[-1][0] == ply.number:
            result[-1][2] = ply.san
        else:
            result.append([ply.number, "…", ply.san])
    return [tuple(row) for row in result]
