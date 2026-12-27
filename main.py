import sys


def fail(message: str) -> None:
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, message, "PythonChess", 0x10)
    else:
        print(message)


if __name__ == "__main__":
    try:
        from chess_app.app import run
    except ImportError as exc:
        fail(f"Не вдалося завантажити залежності: {exc}\n"
             "Запустіть run.bat або: python -m pip install -r requirements.txt")
        sys.exit(1)
    sys.exit(run(sys.argv))
