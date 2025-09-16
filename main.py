import asyncio
import sys
from pathlib import Path

import qasync
from PySide6.QtCore import QEventLoop, Signal, QThread
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import QWidget, QApplication, QSplashScreen, QStackedWidget, QMainWindow, QFileDialog
from qfluentwidgets import FluentWindow, NavigationItemPosition, setTheme, Theme, setThemeColor
from qfluentwidgets import FluentIcon as FIF

from shira_modules.downloader import Downloader
from ui.ui_download_page import Ui_DonwloadUi
from ui.ui_mainwindow import Ui_MainWindow
from ui.ui_options_page import Ui_OptionsUi
from ui_components.infobar_maker import InfoBarMaker
from ui_components.switch_button import CustomSwitchButton
from shira_modules.utils import get_resource_abs_path


class OptionsPage(QMainWindow):
    downloader_created_signal = Signal()

    def __init__(self, parent):
        super().__init__(parent)
        self.ui = Ui_OptionsUi()
        self.ui.setupUi(self)
        self._connect_buttons()

        self.infobar = InfoBarMaker(parent)

        self.download_dir = None
        self.downloader_temp_path = None
        self.cookies_location = None
        self.ffmpeg_location = None
        self.downloader = None

    def _connect_buttons(self):
        self.ui.nextButton.clicked.connect(self.next_clicked)

        self.ui.audioQualityCheckBox.stateChanged.connect(lambda state: self.ui.audioQualityComboBox.setEnabled(state))
        self.ui.audioQualityCheckBox.stateChanged.connect(lambda state: self.ui.selectCookieButton.setEnabled(state))
        self.ui.coverSizeCheckBox.stateChanged.connect(lambda state: self.ui.coverSizeLineEdit.setEnabled(state))
        self.ui.coverFormatCheckBox.stateChanged.connect(lambda state: self.ui.coverFormatComboBox.setEnabled(state))
        self.ui.folderStructureCheckBox.stateChanged.connect(lambda state: self.ui.folderStructureLineEdit.setEnabled(state))
        self.ui.fileNameCheckBox.stateChanged.connect(lambda state: self.ui.fileNameLineEdit.setEnabled(state))
        self.ui.localeCheckBox.stateChanged.connect(lambda state: self.ui.localeLineEdit.setEnabled(state))
        self.ui.maxConcurrentCheckBox.stateChanged.connect(lambda state: self.ui.maxConcurrentSlider.setEnabled(state))

    def next_clicked(self):
        if self.ffmpeg_location is None:
            self.infobar.warning(
                title="FFmpeg location is not set",
                content="You should set FFmpeg location before proceeding.",
                )
            return
        if self.ui.audioQualityComboBox.currentText() == "256kbps AAC" and self.cookies_location is None:
            self.infobar.warning(
                title="Cookies location is not set",
                content="You should set the Cookies location before downloading @ 256kbps AAC",
            )
            return
        self.create_downloader()
        self.downloader_created_signal.emit()

    def set_download_dir(self):
        dir_path = QFileDialog.getExistingDirectory()
        if not dir_path:
            return

        self.download_dir = Path(dir_path)
        self.downloader_temp_path = self.download_dir / 'temp'
        self.ui.downloadDirLabel.setText(f"Download to: {self.download_dir}")

    def set_cookies_location(self):
        file_name, _ = QFileDialog.getOpenFileName(
            self,
            "Select cookies file",
            "",
            "Netscape Cookies Files (*.txt)"
        )
        if file_name:
            self.cookies_location = Path(file_name)

    def set_ffmpeg_location(self):
        file_name, _ = QFileDialog.getOpenFileName(
            self,
            "Select ffmpeg binary file",
            "",
            ""
        )
        if file_name:
            self.ffmpeg_location = Path(file_name)

    @staticmethod
    def convert_itag(quality):
        if quality == '256kbps AAC':
            return '141'
        elif quality == '128kbps AAC':
            return '140'
        elif quality == '128kbps Opus':
            return '251'
        return None

    def create_downloader(self):
        self.downloader = Downloader(
            final_path=self.download_dir,
            temp_path=self.downloader_temp_path,
            cookies_location=self.cookies_location,
            ffmpeg_location=self.ffmpeg_location,
            itag=OptionsPage.convert_itag(self.ui.audioQualityComboBox.currentText()),
            cover_size=self.ui.coverSizeLineEdit.text(),
            cover_format=self.ui.coverFormatComboBox.currentText(),
            cover_quality=94,
            cover_img=None,
            cover_crop="auto",
            template_folder=self.ui.folderStructureLineEdit.text(),
            template_file=self.ui.fileNameLineEdit.text(),
            exclude_tags=None,
            truncate=60,
            log_level="INFO",
            save_cover=False,
            overwrite=True,
            print_exceptions=True,
            url_txt=False,
            single_folder=self.ui.wrapSinglesCheckBox.isChecked(),
            use_playlist_name=False,
        )


class DownloadPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.ui = Ui_DonwloadUi()
        self.ui.setupUi(self)

        self.downloader = None
        self.url = None
        self.songs = {}
        self.download_queue: list[dict]  = []

    def set_downloader_and_url(self, downloader: Downloader, url: str):
        self.downloader = downloader
        self.url = url

    def download(self):
        self.download_queue = self.downloader.get_download_queue(self.url) # [{id: ..., title: ..., ...}, ...]



class MainWindow(FluentWindow):
    def __init__(self):
        super().__init__()
        self.initWindow()

        self.infobar = InfoBarMaker(self)

        self.stacked = QStackedWidget(self)
        self.stacked.setObjectName("DownloaderPage")

        self.options_page = OptionsPage(self)
        self.download_page = DownloadPage(self)

        self.stacked.addWidget(self.options_page)
        self.stacked.addWidget(self.download_page)

        self.options_page.ui.nextButton.clicked.connect(lambda: self.stacked.setCurrentWidget(self.download_page))
        self.download_page.ui.previousButton.clicked.connect(lambda: self.stacked.setCurrentWidget(self.options_page))

        self.options_page.downloader_created_signal.connect(lambda: self.download_page.set_downloader_and_url(self.download_page.downloader, self.options_page.ui.urlLineEdit.text()))

        self.initNavigation()

    def initNavigation(self):
        self.navigationInterface.setAcrylicEnabled(True)
        self.navigationInterface.setExpandWidth(280)
        self.addSubInterface(self.stacked, icon=FIF.DOWNLOAD, text="Downloader")
        # self.addSubInterface(self.metadata_writer, icon=FIF.PENCIL_INK, text="Metadata Writer")

        darkmode_toggle = CustomSwitchButton()
        darkmode_toggle.checkedChanged.connect(lambda checked: self.toggle_dark_mode(checked))
        darkmode_toggle.setOffIcon(QIcon(get_resource_abs_path("./ui/icons/sun.min.svg")))
        darkmode_toggle.setOnIcon(QIcon(get_resource_abs_path("./ui/icons/moon.stars.fill.svg")))
        darkmode_toggle.setCompacted(True)
        self.navigationInterface.addWidget(
            routeKey='ThemeToggle',
            widget=darkmode_toggle,
            onClick=None,
            position=NavigationItemPosition.BOTTOM
        )

    def initWindow(self):
        self.resize(1600, 1000)
        self.move(300, 200)
        self.setWindowTitle("shira-gui")
        self.setWindowIcon(QIcon(get_resource_abs_path("./ui/icons/shira_logo.svg")))

    def toggle_dark_mode(self, checked: bool):
        if checked:
            setTheme(Theme.DARK)
        else:
            setTheme(Theme.LIGHT)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    QApplication.setApplicationName("shira-gui")

    pixmap = QPixmap(get_resource_abs_path("ui/icons/splash.png"))
    splash = QSplashScreen(pixmap)
    splash.show()
    app.processEvents()

    setTheme(Theme.AUTO)
    setThemeColor('#537f8a') # todo: change theme color

    loop = qasync.QEventLoop(app)
    asyncio.set_event_loop(loop)

    widget = MainWindow()
    widget.show()

    splash.finish(widget)

    with loop:
        loop.run_forever()