"""A small built-in opening book (SAN main lines). Extend LINES to widen the theory."""
LINES = [
    ("Іспанська партія",
     "e4 e5 Nf3 Nc6 Bb5 a6 Ba4 Nf6 O-O Be7 Re1 b5 Bb3 d6 c3 O-O"),
    ("Італійська партія",
     "e4 e5 Nf3 Nc6 Bc4 Bc5 c3 Nf6 d3 d6 O-O O-O"),
    ("Захист двох коней",
     "e4 e5 Nf3 Nc6 Bc4 Nf6 d3 Be7 O-O O-O"),
    ("Шотландська партія",
     "e4 e5 Nf3 Nc6 d4 exd4 Nxd4 Nf6 Nc3 Bb4"),
    ("Російська партія",
     "e4 e5 Nf3 Nf6 Nxe5 d6 Nf3 Nxe4 d4 d5"),
    ("Дебют чотирьох коней",
     "e4 e5 Nf3 Nc6 Nc3 Nf6 Bb5 Bb4"),
    ("Віденська партія",
     "e4 e5 Nc3 Nf6 f4 d5"),
    ("Королівський гамбіт",
     "e4 e5 f4 exf4 Nf3 g5"),
    ("Сицилійський захист, варіант Найдорфа",
     "e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 a6"),
    ("Сицилійський захист, класичний",
     "e4 c5 Nf3 Nc6 d4 cxd4 Nxd4 Nf6 Nc3 d6"),
    ("Сицилійський захист, варіант Тайманова",
     "e4 c5 Nf3 e6 d4 cxd4 Nxd4 Nc6 Nc3 Qc7"),
    ("Сицилійський захист, варіант Дракона",
     "e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 g6"),
    ("Сицилійський захист, варіант Алапіна",
     "e4 c5 c3 d5 exd5 Qxd5 d4 Nf6"),
    ("Французький захист",
     "e4 e6 d4 d5 Nc3 Nf6 Bg5 Be7"),
    ("Французький захист, просування",
     "e4 e6 d4 d5 e5 c5 c3 Nc6 Nf3"),
    ("Захист Каро-Канн",
     "e4 c6 d4 d5 Nc3 dxe4 Nxe4 Bf5 Ng3 Bg6"),
    ("Захист Каро-Канн, просування",
     "e4 c6 d4 d5 e5 Bf5"),
    ("Скандинавський захист",
     "e4 d5 exd5 Qxd5 Nc3 Qa5 d4 Nf6"),
    ("Захист Пірца",
     "e4 d6 d4 Nf6 Nc3 g6"),
    ("Відхилений ферзевий гамбіт",
     "d4 d5 c4 e6 Nc3 Nf6 Bg5 Be7 e3 O-O"),
    ("Прийнятий ферзевий гамбіт",
     "d4 d5 c4 dxc4 Nf3 Nf6 e3 e6 Bxc4 c5"),
    ("Слов’янський захист",
     "d4 d5 c4 c6 Nf3 Nf6 Nc3 dxc4"),
    ("Лондонська система",
     "d4 d5 Bf4 Nf6 e3 e6 Nf3 c5 c3"),
    ("Староіндійський захист",
     "d4 Nf6 c4 g6 Nc3 Bg7 e4 d6 Nf3 O-O"),
    ("Захист Німцовича",
     "d4 Nf6 c4 e6 Nc3 Bb4 e3 O-O"),
    ("Новоіндійський захист",
     "d4 Nf6 c4 e6 Nf3 b6 g3 Bb7"),
    ("Захист Грюнфельда",
     "d4 Nf6 c4 g6 Nc3 d5 cxd5 Nxd5"),
    ("Англійський початок",
     "c4 e5 Nc3 Nf6 Nf3 Nc6"),
    ("Англійський початок, симетричний",
     "c4 c5 Nf3 Nf6"),
    ("Дебют Реті",
     "Nf3 d5 c4 e6 g3 Nf6"),
]
_BOOK = [(name, tuple(moves.split())) for name, moves in LINES]


def opening(sans: list[str]) -> tuple[str, int]:
    """(opening name, number of leading half-moves that follow the book)."""
    name, depth = "", 0
    for title, line in _BOOK:
        same = 0
        while same < min(len(sans), len(line)) and sans[same] == line[same]:
            same += 1
        if same > depth:
            name, depth = title, same
    return name, depth
