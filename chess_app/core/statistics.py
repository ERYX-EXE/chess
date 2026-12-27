import chess

from chess_app.core.analysis import Score, white_chance  # noqa: F401  (re-export)

VALUES = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9}


def material_balance(board: chess.Board) -> int:
    """Positive means White has more material."""
    return sum(value * (len(board.pieces(kind, chess.WHITE)) - len(board.pieces(kind, chess.BLACK)))
               for kind, value in VALUES.items())


def captured(board: chess.Board) -> dict[bool, list[int]]:
    """Piece types taken BY each colour."""
    taken: dict[bool, list[int]] = {chess.WHITE: [], chess.BLACK: []}
    replay = board.root()
    for move in board.move_stack:
        if replay.is_capture(move):
            kind = chess.PAWN if replay.is_en_passant(move) else replay.piece_type_at(move.to_square)
            taken[replay.turn].append(kind)
        replay.push(move)
    return taken
