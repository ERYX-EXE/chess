import sys
import traceback

from PySide6.QtWidgets import QApplication, QMessageBox

from chess_app.ui.main_window import MainWindow
from config import ROOT, STYLE_FILE


def _excepthook(kind, value, trace) -> None:
    text = "".join(traceback.format_exception(kind, value, trace))
    try:
        with open(ROOT / "crash.log", "a", encoding="utf-8") as log:
            log.write(text)
    except OSError:
        pass
    if sys.stderr:  # None under pythonw
        sys.stderr.write(text)
    if QApplication.instance():
        QMessageBox.critical(None, "PythonChess: помилка",
                             f"{kind.__name__}: {value}\n\nДеталі у файлі crash.log")


def run(argv: list[str]) -> int:
    app = QApplication(argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE_FILE.read_text(encoding="utf-8"))
    sys.excepthook = _excepthook
    window = MainWindow()
    window.show()
    return app.exec()
