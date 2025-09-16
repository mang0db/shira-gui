from PySide6.QtGui import Qt
from qfluentwidgets import InfoBar, InfoBarPosition


class InfoBarMaker:
    def __init__(self, parent):
        self.parent = parent

    def _show_message(self, level, title, content, orient=Qt.Horizontal, isClosable=True, position=InfoBarPosition.TOP, duration=3000, parent=None):
        if parent is None:
            parent = self.parent
        method = getattr(InfoBar, level)
        method(
            title=title,
            content=content,
            orient=orient,
            isClosable=isClosable,
            position=position,
            duration=duration,
            parent=parent
        )

    def success(self, title, content, **kwargs):
        self._show_message("success", title, content, **kwargs)

    def warning(self, title, content, **kwargs):
        self._show_message("warning", title, content, **kwargs)

    def error(self, title, content, **kwargs):
        self._show_message("error", title, content, **kwargs)