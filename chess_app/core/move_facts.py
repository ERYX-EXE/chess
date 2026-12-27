"""Board-dependent facts about a move, and explanations built only from verifiable data."""
import chess

from chess_app.core.analysis import PositionAnalysis, Score
from chess_app.core.move_classifier import MoveFacts, Quality, Verdict

VALUES = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5,
          chess.QUEEN: 9, chess.KING: 0}
NAMES = {chess.PAWN: "пішака", chess.KNIGHT: "коня", chess.BISHOP: "слона",
         chess.ROOK: "туру", chess.QUEEN: "ферзя", chess.KING: "короля"}


def _captured_value(board: chess.Board, move: chess.Move) -> int:
    if board.is_en_passant(move):
        return 1
    kind = board.piece_type_at(move.to_square)
    return VALUES[kind] if kind and board.is_capture(move) else 0


def exchange_gain(board: chess.Board, square: int) -> int:
    """Material the side to move can win by an exchange sequence on one square."""
    captures = [m for m in board.legal_moves if m.to_square == square and board.is_capture(m)]
    if not captures:
        return 0
    move = min(captures, key=lambda m: VALUES[board.piece_type_at(m.from_square)] or 100)
    victim = VALUES[board.piece_type_at(square)]
    board.push(move)
    gain = victim - exchange_gain(board, square)
    board.pop()
    return max(0, gain)


def _hanging(board: chess.Board, color: bool) -> dict[int, int]:
    """Pieces (not pawns/king) of `color` that the side to move can win."""
    return {sq: exchange_gain(board, sq)
            for kind in (chess.KNIGHT, chess.BISHOP, chess.ROOK, chess.QUEEN)
            for sq in board.pieces(kind, color)}


def sacrifice_value(board: chess.Board, move: chess.Move) -> int:
    """Material newly offered by the move, minus what the move itself captured."""
    color = board.turn
    after = board.copy(stack=False)
    after.push(move)
    earlier: dict[int, int] = {}
    if not board.is_check():
        passed = board.copy(stack=False)
        passed.push(chess.Move.null())
        earlier = _hanging(passed, color)
    offered = [gain for sq, gain in _hanging(after, color).items()
               if sq == move.to_square or gain > earlier.get(sq, 0)]
    return max(0, max(offered, default=0) - _captured_value(board, move))


def move_facts(board: chess.Board, move: chess.Move, book: bool) -> MoveFacts:
    after = board.copy(stack=False)
    after.push(move)
    recapture = bool(board.move_stack) and board.is_capture(move) \
        and board.peek().to_square == move.to_square
    return MoveFacts(played=move.uci(), white=board.turn, legal_moves=board.legal_moves.count(),
                     book=book, sacrifice=sacrifice_value(board, move), recapture=recapture,
                     delivers_mate=after.is_checkmate())


def terminal_analysis(board: chess.Board) -> PositionAnalysis | None:
    """Positions decided by the rules do not need the engine."""
    if board.is_checkmate():
        score = Score.mating(0, white_wins=not board.turn)
    elif (board.is_stalemate() or board.is_insufficient_material()
          or board.is_repetition(3) or board.halfmove_clock >= 100):
        score = Score(cp=0)
    else:
        return None
    return PositionAnalysis(board.fen(), 0, score, terminal=True)


def describe(board: chess.Board, move: chess.Move) -> list[str]:
    """Plain facts that are true from the rules alone."""
    piece = board.piece_type_at(move.from_square)
    facts = []
    if board.is_castling(move):
        facts.append("рокірує")
    elif board.is_capture(move):
        victim = chess.PAWN if board.is_en_passant(move) else board.piece_type_at(move.to_square)
        facts.append(f"бере {NAMES[victim]}" + (" на проході" if board.is_en_passant(move) else ""))
    home = 0 if board.turn else 7
    if piece in (chess.KNIGHT, chess.BISHOP) and chess.square_rank(move.from_square) == home:
        facts.append(f"розвиває {NAMES[piece]}")
    if piece == chess.PAWN and move.to_square in (chess.D4, chess.E4, chess.D5, chess.E5):
        facts.append("займає центр пішаком")
    if move.promotion:
        facts.append(f"перетворює пішака на {NAMES[move.promotion]}")
    if board.gives_check(move):
        facts.append("дає шах")
    return facts


def _pv_material(board: chess.Board, line: tuple[str, ...], color: bool) -> int:
    """Material change for `color` along the engine line, stopping at a quiet point."""
    def balance(b):
        return sum(v * (len(b.pieces(k, color)) - len(b.pieces(k, not color)))
                   for k, v in VALUES.items())
    probe = board.copy(stack=False)
    start, quiet = balance(probe), 0
    for uci in line[:8]:
        move = chess.Move.from_uci(uci)
        if move not in probe.legal_moves:
            break
        capture = probe.is_capture(move)
        probe.push(move)
        if not capture:
            quiet = balance(probe) - start
    return quiet


def explain(board: chess.Board, move: chess.Move, facts: MoveFacts, verdict: Verdict,
            after: PositionAnalysis | None) -> str:
    text = []
    plain = describe(board, move)
    if plain:
        text.append("Хід " + ", ".join(plain) + ".")
    quality = verdict.quality
    if quality is None:
        text.append(verdict.note + ".")
        return " ".join(text)
    text.append(quality.meaning)
    if quality is Quality.BRILLIANT:
        text.append(f"Пропонує матеріал (≈{facts.sacrifice}), а малоглибинний пошук "
                    "цей хід не обирав.")
    preferred = quality not in (Quality.FORCED, Quality.BEST, Quality.BRILLIANT, Quality.BOOK)
    if preferred and verdict.best_san and verdict.best_uci != move.uci() and verdict.loss != 0:
        gap = f" (різниця {verdict.loss / 100:.2f} пішака)" if verdict.loss else ""
        text.append(f"Рушій віддає перевагу {verdict.best_san}{gap}.")
    bad = quality in (Quality.INACCURACY, Quality.MISTAKE, Quality.BLUNDER, Quality.MISSED_WIN)
    if bad and after and after.lines:
        reply = after.lines[0]
        if after.score.mate:
            text.append(f"Рушій бачить форсований мат: {after.score.headline()}.")
        if reply.san:
            text.append(f"Найсильніша відповідь суперника: {reply.san[0]}.")
        probe = board.copy(stack=False)
        probe.push(move)
        swing = _pv_material(probe, reply.uci, facts.white)
        if swing <= -2:
            text.append(f"У головному варіанті рушія втрачається матеріал (≈{-swing}).")
    return " ".join(text)
