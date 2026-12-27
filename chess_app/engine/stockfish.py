"""Blocking UCI wrapper used from the analysis thread. Never raises into the caller."""
import os
import shutil
import subprocess
import sys
import threading

import chess
import chess.engine

from chess_app.core.analysis import Line, PositionAnalysis, Score
from config import ENGINE_DIR

SHALLOW_DEPTH = 6


def find_engine(configured: str = "") -> str | None:
    """Explicit setting, then STOCKFISH_PATH, then engine_bin/, then PATH."""
    for candidate in (configured, os.environ.get("STOCKFISH_PATH", "")):
        if candidate:
            return candidate if os.path.isfile(candidate) else None
    local = sorted(p for p in ENGINE_DIR.glob("**/stockfish*")
                   if p.is_file() and p.suffix.lower() in ("", ".exe"))
    return str(local[0]) if local else shutil.which("stockfish")


def _score(pov: chess.engine.PovScore) -> Score:
    white = pov.white()
    if white.is_mate():
        return Score.mating(white.mate(), white_wins=white.mate() > 0)
    return Score(cp=white.score())


def _line(board: chess.Board, info: dict) -> Line:
    probe, san = board.copy(stack=False), []
    pv = info["pv"][:10]
    for move in pv:
        san.append(probe.san_and_push(move))
    return Line(_score(info["score"]), tuple(m.uci() for m in pv), tuple(san))


class Stockfish:
    def __init__(self, path: str = ""):
        self.path = path
        self.error = ""
        self._engine = None
        self._search = None
        self._lock = threading.Lock()

    def _start(self):
        if self._engine is None:
            path = find_engine(self.path)
            if not path:
                raise FileNotFoundError("Stockfish не знайдено")
            flags = {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32" else {}
            self._engine = chess.engine.SimpleEngine.popen_uci(path, **flags)
        return self._engine

    def analyse(self, board, depth, seconds, multipv, cancelled, progress=None):
        """Return a PositionAnalysis, or None when cancelled or the engine failed."""
        self.error = ""
        try:
            engine = self._start()
            limit = chess.engine.Limit(depth=depth, time=seconds)
            shallow, reported = "", 0
            with engine.analysis(board, limit, multipv=multipv) as search:
                with self._lock:
                    self._search = search
                for info in search:
                    if cancelled():
                        break
                    level = info.get("depth", 0)
                    if info.get("multipv", 1) == 1 and info.get("pv") and "score" in info:
                        if 0 < level <= SHALLOW_DEPTH:
                            shallow = info["pv"][0].uci()
                        if progress and level > reported:
                            reported = level
                            line = _line(board, info)
                            progress(PositionAnalysis(board.fen(), level, line.score, (line,)))
                infos = [dict(i) for i in search.multipv]
            if cancelled():
                return None
            lines = tuple(_line(board, i) for i in infos if i.get("pv") and "score" in i)
            if not lines:
                self.error = "Рушій не повернув варіантів"
                return None
            self.error = ""
            return PositionAnalysis(board.fen(), infos[0].get("depth", 0), lines[0].score,
                                    lines, shallow)
        except FileNotFoundError as exc:
            self.error = str(exc) or "Stockfish не знайдено"
        except Exception as exc:  # broken binary, crash, timeout
            self.error = f"Помилка рушія: {type(exc).__name__}"
            self.close()
        finally:
            with self._lock:
                self._search = None
        return None

    def interrupt(self) -> None:
        with self._lock:
            if self._search is not None:
                try:
                    self._search.stop()
                except Exception:
                    pass

    def close(self) -> None:
        if self._engine is not None:
            try:
                self._engine.quit()
            except Exception:
                self._engine.close()
            self._engine = None
