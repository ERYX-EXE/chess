import json
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

from chess_app.core.move_classifier import Thresholds

BOARD_THEMES = ("walnut", "slate", "forest")
PIECE_SETS = ("classic", "modern")
LIMITS = {"minutes": (0, 180), "increment": (0, 60), "depth": (6, 40),
          "analysis_seconds": (0.2, 60.0), "multipv": (2, 5)}


@dataclass
class Settings:
    theme: str = "walnut"
    piece_set: str = "classic"
    show_moves: bool = True
    auto_flip: bool = False
    animations: bool = True
    sounds: bool = True
    show_best: bool = False
    auto_analyse: bool = True
    minutes: int = 10
    increment: int = 5
    depth: int = 18
    analysis_seconds: float = 2.0
    multipv: int = 3
    engine_path: str = ""
    thresholds: dict = field(default_factory=lambda: asdict(Thresholds()))


def load_settings(path: Path) -> Settings:
    settings = Settings()
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return settings
    if not isinstance(data, dict):
        return settings
    for item in fields(Settings):
        if item.name not in data:
            continue
        current, raw = getattr(settings, item.name), data[item.name]
        try:
            if item.name == "thresholds":
                value = {**current, **{k: int(v) for k, v in raw.items() if k in current}}
            elif isinstance(current, bool):
                value = raw if isinstance(raw, bool) else current
            else:
                value = type(current)(raw)
        except (TypeError, ValueError, AttributeError):
            continue
        if item.name in LIMITS:
            low, high = LIMITS[item.name]
            value = min(high, max(low, value))
        setattr(settings, item.name, value)
    if settings.theme not in BOARD_THEMES:
        settings.theme = BOARD_THEMES[0]
    if settings.piece_set not in PIECE_SETS:
        settings.piece_set = PIECE_SETS[0]
    return settings


def save_settings(settings: Settings, path: Path) -> None:
    path.write_text(json.dumps(asdict(settings), indent=2), encoding="utf-8")
