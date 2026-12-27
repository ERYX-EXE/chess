"""Background thread that analyses the positions the UI currently wants."""
import threading

from PySide6.QtCore import QThread, Signal

from chess_app.engine.stockfish import Stockfish


class AnalysisWorker(QThread):
    result = Signal(object, int)    # PositionAnalysis, generation
    progress = Signal(object, int)
    status = Signal(str)            # engine error text, "" when healthy
    remaining = Signal(int)

    def __init__(self, path: str = "", parent=None):
        super().__init__(parent)
        self.engine = Stockfish(path)
        self.generation = 0         # bumped when options change; older results are ignored
        self._options = None        # (depth, seconds, multipv)
        self._jobs: list = []
        self._current = ""
        self._cancel = False
        self._quit = False
        self._new_path: str | None = None
        self._wake = threading.Condition()

    def request(self, boards: list, options: tuple) -> None:
        """Replace all pending work. boards[0] has priority over a running search."""
        with self._wake:
            changed = options != self._options
            if changed:
                self._options = options
                self.generation += 1
            # private copies: the UI thread temporarily mutates its boards (SAN, repetition)
            jobs = [board.copy() for board in boards]
            keep = (bool(jobs) and not changed and not self._cancel
                    and jobs[0].fen() == self._current)
            if keep:
                jobs.pop(0)
            stop = bool(self._current) and not keep
            self._cancel = self._cancel or stop
            self._jobs = jobs
            self._wake.notify()
        if stop:
            self.engine.interrupt()

    def stop_analysis(self) -> None:
        self.request([], self._options)

    def set_path(self, path: str) -> None:
        with self._wake:
            self._new_path = path
            self._cancel = True
            self.generation += 1
            self._wake.notify()
        self.engine.interrupt()

    def shutdown(self) -> None:
        with self._wake:
            self._quit = self._cancel = True
            self._wake.notify()
        self.engine.interrupt()
        self.wait(8000)

    def run(self) -> None:
        while True:
            with self._wake:
                while not (self._jobs or self._quit or self._new_path is not None):
                    self._wake.wait()
                if self._quit:
                    break
                if self._new_path is not None:
                    self.engine.close()
                    self.engine, self._new_path = Stockfish(self._new_path), None
                    continue
                board = self._jobs.pop(0)
                self._current, self._cancel = board.fen(), False
                options, generation = self._options, self.generation
                left = len(self._jobs) + 1
            self.remaining.emit(left)
            analysis = self.engine.analyse(
                board, *options, cancelled=lambda: self._cancel,
                progress=lambda a: self.progress.emit(a, generation))
            with self._wake:
                self._current = ""
                if analysis is None and self.engine.error:
                    self._jobs.clear()   # do not spin on a missing or broken engine
                left = len(self._jobs)
            if analysis is not None:
                self.result.emit(analysis, generation)
            self.status.emit(self.engine.error)
            self.remaining.emit(left)
        self.engine.close()
