from PySide6.QtCore import QUrl

from config import ASSETS

try:
    from PySide6.QtMultimedia import QSoundEffect
except ImportError:  # multimedia backend unavailable: stay silent
    QSoundEffect = None


class Sounds:
    def __init__(self, settings):
        self.settings = settings
        self._effects = {}

    def play(self, name: str) -> None:
        if not self.settings.sounds or QSoundEffect is None:
            return
        effect = self._effects.get(name)
        if effect is None:
            effect = self._effects[name] = QSoundEffect()
            effect.setSource(QUrl.fromLocalFile(str(ASSETS / "sounds" / f"{name}.wav")))
        effect.play()
