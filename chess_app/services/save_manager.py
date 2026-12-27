from datetime import datetime
from pathlib import Path

import chess
import chess.pgn

from chess_app.core.game import ChessClock, Game


def to_pgn(game: Game, comments: dict[int, str] | None = None) -> str:
    """comments: {half-move index (1-based): text} written after the move."""
    pgn = chess.pgn.Game.from_board(game.board)
    pgn.headers["Event"] = "PythonChess"
    pgn.headers["Date"] = datetime.now().strftime("%Y.%m.%d")
    pgn.headers["Result"] = game.result()
    for index, node in enumerate(pgn.mainline(), 1):
        node.comment = (comments or {}).get(index, "")
    return str(pgn)


def new_path(folder: Path, prefix: str, suffix: str) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    return folder / f"{prefix}_{datetime.now():%Y%m%d_%H%M%S_%f}{suffix}"


def save_pgn(game: Game, folder: Path, comments=None, path: Path | None = None) -> Path:
    path = Path(path) if path else new_path(folder, "game", ".pgn")
    path.write_text(to_pgn(game, comments) + "\n", encoding="utf-8")
    return path


def save_fen(game: Game, folder: Path, board: chess.Board | None = None) -> Path:
    path = new_path(folder, "position", ".fen")
    path.write_text((board or game.board).fen() + "\n", encoding="utf-8")
    return path


def load_pgn(path: Path, clock: ChessClock | None = None) -> Game:
    with open(path, encoding="utf-8-sig") as handle:
        pgn = chess.pgn.read_game(handle)
    if pgn is None or pgn.errors:
        raise ValueError("Пошкоджений або порожній PGN")
    game = Game(pgn.end().board(), clock)
    result = pgn.headers.get("Result", "*")
    if result != "*" and not game.over:
        game.forced = ("DRAW" if result == "1/2-1/2" else "FINISHED", result)
    return game


def game_from_fen(fen: str, clock: ChessClock | None = None) -> Game:
    board = chess.Board(fen.strip())
    if not board.is_valid():
        raise ValueError("Неможлива шахова позиція")
    return Game(board, clock)
