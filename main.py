import asyncio
import sys
from pathlib import Path
import requests


from PySide6.QtCore import QEventLoop, Signal, QThread, QRunnable, QObject, Slot, QThreadPool, QMutex, QMutexLocker
from PySide6.QtGui import QIcon, QPixmap, Qt
from PySide6.QtWidgets import QWidget, QApplication, QSplashScreen, QStackedWidget, QMainWindow, QFileDialog, \
    QVBoxLayout
from qfluentwidgets import FluentWindow, NavigationItemPosition, setTheme, Theme, setThemeColor
from qfluentwidgets import FluentIcon as FIF

from shira_modules.data_models import YAMLConfigHandler, Settings
from shira_modules.downloader import Downloader
from shira_modules.metadata_parser import smart_metadata
from shira_modules.metadata_tagger import metadata_applier
from shira_modules.musicbrainz_api import musicbrainz_enrich_tags
from ui.ui_download_page import Ui_DonwloadUi
from ui.ui_mainwindow import Ui_MainWindow
from ui.ui_options_page import Ui_OptionsUi
from ui_components.infobar_maker import InfoBarMaker
from ui_components.switch_button import CustomSwitchButton
from shira_modules.utils import get_resource_abs_path
from ui_components.track_item_widget import TrackItemWidget

import qasync

class OptionsPage(QMainWindow):
    proceed_to_download = Signal(Downloader, str)

    def __init__(self, parent):
        super().__init__(parent)
        self.ui = Ui_OptionsUi()
        self.ui.setupUi(self)

        self.settings_file_path = Path("./shira_gui_settings.yaml")
        self.infobar = InfoBarMaker(parent)

        self.download_dir = None
        self.downloader_temp_path = None
        self.cookies_location = None
        self.ffmpeg_location = None

        self._connect_buttons()
        self.load_options()

    def _connect_buttons(self):
        self.ui.setFFmpegButton.clicked.connect(self.set_ffmpeg_location)
        self.ui.selectCookieButton.clicked.connect(self.set_cookies_location)
        self.ui.saveOptionsButton.clicked.connect(self.save_options)
        self.ui.selectDownloadPathButton.clicked.connect(self.set_download_dir)
        self.ui.nextButton.clicked.connect(self.next_clicked)

        self.ui.audioQualityCheckBox.stateChanged.connect(lambda state: self.ui.audioQualityComboBox.setEnabled(state))
        self.ui.audioQualityCheckBox.stateChanged.connect(lambda state: self.ui.selectCookieButton.setEnabled(state))
        self.ui.coverSizeCheckBox.stateChanged.connect(lambda state: self.ui.coverSizeLineEdit.setEnabled(state))
        self.ui.coverFormatCheckBox.stateChanged.connect(lambda state: self.ui.coverFormatComboBox.setEnabled(state))
        self.ui.folderStructureCheckBox.stateChanged.connect(lambda state: self.ui.folderStructureLineEdit.setEnabled(state))
        self.ui.fileNameCheckBox.stateChanged.connect(lambda state: self.ui.fileNameLineEdit.setEnabled(state))
        self.ui.localeCheckBox.stateChanged.connect(lambda state: self.ui.localeLineEdit.setEnabled(state))
        self.ui.maxConcurrentCheckBox.stateChanged.connect(lambda state: self.ui.maxConcurrentSlider.setEnabled(state))

    def save_options(self):
        try:
            settings = Settings(
                ffmpeg_location=self.ffmpeg_location,
                audio_quality=self.ui.audioQualityComboBox.currentText() if self.ui.audioQualityCheckBox.isChecked() else None,
                cookie_location=self.cookies_location,
                cover_size=int(self.ui.coverSizeLineEdit.text()) if self.ui.coverSizeCheckBox.isChecked() else None,
                cover_format=self.ui.coverFormatComboBox.currentText() if self.ui.coverFormatCheckBox.isChecked() else None,
                folder_template=self.ui.folderStructureLineEdit.text() if self.ui.folderStructureCheckBox.isChecked() else None,
                file_template=self.ui.fileNameLineEdit.text() if self.ui.fileNameCheckBox.isChecked() else None,
                wrap_singles=self.ui.wrapSinglesCheckBox.isChecked(),
                use_locale=self.ui.localeLineEdit.text() if self.ui.localeCheckBox.isChecked() else None,
                max_concurrent_downloads=self.ui.maxConcurrentSlider.value() if self.ui.maxConcurrentCheckBox.isChecked() else None,
            )
            setattr(settings, 'download_dir', self.download_dir)

            YAMLConfigHandler.save_settings(self.settings_file_path, settings)
            self.infobar.success(
                title="Success",
                content="Settings saved successfully"
            )
        except Exception as e:
            self.infobar.error(
                title="Error while saving settings",
                content=f"error: {e}"
            )

    def load_options(self):
        try:
            settings = YAMLConfigHandler.load_settings(self.settings_file_path, Settings)

            if settings.ffmpeg_location:
                self.ffmpeg_location = settings.ffmpeg_location
                self.ui.ffmpegLocationLabel.setText(str(self.ffmpeg_location))

            self.download_dir = getattr(settings, 'download_dir', None)
            if self.download_dir:
                self.downloader_temp_path = self.download_dir / 'temp'
                self.ui.downloadDirLabel.setText(f"Download to: {self.download_dir}")

            if settings.cookie_location:
                self.cookies_location = settings.cookie_location
                self.ui.cookieLocationLabel.setText(str(self.cookies_location))

            if settings.audio_quality:
                self.ui.audioQualityCheckBox.setChecked(True)
                self.ui.audioQualityComboBox.setCurrentText(settings.audio_quality)
            else:
                self.ui.audioQualityCheckBox.setChecked(False)

            if settings.cover_size:
                self.ui.coverSizeCheckBox.setChecked(True)
                self.ui.coverSizeLineEdit.setText(str(settings.cover_size))
            else:
                self.ui.coverSizeCheckBox.setChecked(False)

            if settings.cover_format:
                self.ui.coverFormatCheckBox.setChecked(True)
                self.ui.coverFormatComboBox.setCurrentText(settings.cover_format)
            else:
                self.ui.coverFormatCheckBox.setChecked(False)

            if settings.folder_template:
                self.ui.folderStructureCheckBox.setChecked(True)
                self.ui.folderStructureLineEdit.setText(settings.folder_template)
            else:
                self.ui.folderStructureCheckBox.setChecked(False)

            if settings.file_template:
                self.ui.fileNameCheckBox.setChecked(True)
                self.ui.fileNameLineEdit.setText(settings.file_template)
            else:
                self.ui.fileNameCheckBox.setChecked(False)

            self.ui.wrapSinglesCheckBox.setChecked(bool(settings.wrap_singles))

            if settings.use_locale:
                self.ui.localeCheckBox.setChecked(True)
                self.ui.localeLineEdit.setText(settings.use_locale)
            else:
                self.ui.localeCheckBox.setChecked(False)

            if settings.max_concurrent_downloads:
                self.ui.maxConcurrentCheckBox.setChecked(True)
                self.ui.maxConcurrentSlider.setValue(settings.max_concurrent_downloads)
            else:
                self.ui.maxConcurrentCheckBox.setChecked(False)

        except Exception as e:
            self.infobar.error(
                title="Error while loading config",
                content=f"error: {e}"
            )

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
        url = self.ui.urlLineEdit.text()
        if not url:
            self.infobar.warning(title="URL is empty", content="Please enter a valid URL.")
            return

        downloader = self.create_downloader()
        self.proceed_to_download.emit(downloader, url)
        self.create_downloader()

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
            self.ui.cookieLocationLabel.setText(str(self.cookies_location))

    def set_ffmpeg_location(self):
        file_name, _ = QFileDialog.getOpenFileName(
            self,
            "Select ffmpeg binary file",
            "",
            ""
        )
        if file_name:
            self.ffmpeg_location = Path(file_name)
            self.ui.ffmpegLocationLabel.setText(str(self.ffmpeg_location))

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
        return Downloader(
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


class WorkerSignals(QObject):
    finished = Signal(str, bool, str)  # track_id, success, message
    progress = Signal(str, int)       # track_id, percentage
    error = Signal(str, str)          # track_id, error message


class MetadataFetcherSignals(QObject):
    metadata_ready = Signal(int, dict, bytes) # index, track_info, thumbnail_bytes
    finished = Signal()
    error = Signal(str) # 에러 처리를 위한 시그널


class MetadataFetcher(QRunnable):
    """QRunnable worker that fetches info metadata of individual tracks"""
    def __init__(self, downloader: Downloader, track_info: dict, index: int):
        super().__init__()
        self.downloader = downloader
        self.track_info = track_info
        self.index = index # order in original playlist
        self.signals = MetadataFetcherSignals()

    @Slot()
    def run(self):
        try:
            track = self.track_info
            # 1. get tag info
            ytmusic_watch_playlist = self.downloader.get_ytmusic_watch_playlist(track["id"])
            tags = {}
            if ytmusic_watch_playlist:
                tags = self.downloader.get_tags(ytmusic_watch_playlist, track)
            else:
                tag_track = self.downloader.get_ydl_extract_info(track["url"])
                tags = smart_metadata(tag_track, self.downloader.temp_path, "JPEG" if self.downloader.cover_format == "jpg" else "PNG", "auto")

            tags = musicbrainz_enrich_tags(
                tags=tags,
                exclude_tags=self.downloader.exclude_tags,
                skip_encode=True
            )
            track.update(tags)

            # 2. get cover image
            thumbnail_bytes = requests.get(tags["cover_url"]).content

            # 3. send result
            self.signals.metadata_ready.emit(self.index, track, thumbnail_bytes)

        except Exception as e:
            error_message = f"Metadata fetch error for track {self.track_info.get('id', 'N/A')}: {e}"
            print(error_message)
            self.signals.error.emit(error_message)
        finally:
            self.signals.finished.emit()


class DownloadWorker(QRunnable):
    """QRunnable worker that downloads individual tracks"""
    def __init__(self, downloader: Downloader, track_info: dict):
        super().__init__()
        self.downloader = downloader
        self.track_info = track_info
        self.signals = WorkerSignals()

    def progress_hook(self, d):
        if d['status'] == 'downloading':
            total_bytes = d.get('total_bytes') or d.get('total_bytes_estimate')
            if total_bytes:
                downloaded_bytes = d.get('downloaded_bytes')
                percentage = int((downloaded_bytes / total_bytes) * 100)
                self.signals.progress.emit(self.track_info['id'], percentage)

    @Slot()
    def run(self):
        track = self.track_info
        track_id = track['id']
        download_success = False
        final_message = ""

        try:
            final_location = self.downloader.get_final_location(track, ".mp3" if self.downloader.soundcloud else ".m4a", track.get("tracktotal") == 1, False)
            temp_location = self.downloader.get_temp_location(track_id)

            if final_location.exists() and not self.downloader.overwrite:
                self.signals.finished.emit(track_id, True, "Skipped: File already exists")
                return

            # download (connect progress hook of yt-dlp)
            self.downloader.default_ydl_opts['progress_hooks'] = [self.progress_hook]

            is_original_format, status_message = self.downloader.download(track_id, temp_location)
            download_success = True

            self.signals.progress.emit(track_id, 100) # 100% when complete

            # post-processing (move, write metadata)
            fixed_location = self.downloader.get_fixed_location(track_id)
            self.downloader.fixup(temp_location, fixed_location)
            metadata_applier(track, fixed_location, self.downloader.exclude_tags)
            self.downloader.move_to_final_location(fixed_location, final_location)

            final_message = status_message if not is_original_format else "Completed"
            self.signals.finished.emit(track_id, True, final_message)

        except Exception as e:
            print(f"Error processing {track_id}: {e}")
            self.signals.error.emit(track_id, str(e))
            self.signals.finished.emit(track_id, False, f"Error: {e}")

        finally:
            if download_success:
                self.downloader.cleanup_temp_files_for_id(track_id)


class DownloadPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.ui = Ui_DonwloadUi()
        self.ui.setupUi(self)

        self.infobar = InfoBarMaker(parent)

        self.downloader = None
        self.song_widgets: dict[str, TrackItemWidget] = {}

        self.scroll_widget = QWidget()
        self.scroll_layout = QVBoxLayout(self.scroll_widget)
        self.scroll_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.ui.songsScrollArea.setWidget(self.scroll_widget)

        self.thread_pool = QThreadPool()
        self.thread_pool.setMaxThreadCount(max(10, self.thread_pool.maxThreadCount())) # max concurrent metadata fetch

        # --- Member variables to ensure track order ---
        self.metadata_results = {} # {index: (track_info, thumbnail_bytes)}
        self.next_track_index_to_display = 0
        self.total_tracks = 0

        # --- Member var for counting task completion ---
        self.active_downloads_count = 0
        self.count_mutex = QMutex() # Mutex for safely modify active_downloads_count

        self.ui.startButton.clicked.connect(self.start_download)

    def prepare_for_download(self, downloader: Downloader, url: str):
        """Get information from OptionsPage and collect metadata in parallel"""
        self.downloader = downloader

        # 이전 항목 정리
        for i in reversed(range(self.scroll_layout.count())):
            widget = self.scroll_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)
        self.song_widgets.clear()
        self.metadata_results.clear()
        self.next_track_index_to_display = 0
        self.total_tracks = 0

        # TODO: Add loading indicator

        # 1. quickly get the full track list (synchronous task).
        try:
            download_queue = self.downloader.get_download_queue(url)
            self.total_tracks = len(download_queue)
            if self.total_tracks == 0:
                self.infobar.error(
                    title=f"No tracks found.",
                    content=f"No tracks found for {url}",
                )
                return
        except Exception as e:
            print(f"Failed to get download queue: {e}")
            self.infobar.error(
                title="Failed to get download queue",
                content=f"error: {e}"
            )
            return

        # 2. Create a metadata fetcher worker for each track and submit it to the thread pool.
        for index, track_info in enumerate(download_queue):
            worker = MetadataFetcher(self.downloader, track_info, index)
            worker.signals.metadata_ready.connect(self.on_metadata_ready)
            # worker.signals.finished.connect(self.check_all_metadata_fetched) # todo
            self.thread_pool.start(worker)

    @Slot(int, dict, bytes)
    def on_metadata_ready(self, index: int, track_info: dict, thumbnail_bytes: bytes):
        """Save the result when the worker is completed and update the UI in the correct order."""
        # 1. Save results to temporary storage
        self.metadata_results[index] = (track_info, thumbnail_bytes)

        # 2. Starting from the next track index to be displayed (next_track_index_to_display),
        #    continuously add tracks to the UI in sequence as their results arrive
        while self.next_track_index_to_display in self.metadata_results:
            # get the results
            ti, tb = self.metadata_results[self.next_track_index_to_display]

            # Add to UI
            self.add_track_to_ui(ti, tb)

            # Increment index to next order
            self.next_track_index_to_display += 1

        # Check if all metadata collection is complete
        if len(self.metadata_results) == self.total_tracks:
            print("All metadata fetched.")
            # TODO: hide loading indicator here

    def add_track_to_ui(self, track_info: dict, thumbnail_bytes: bytes):
        """Add tracks that have metadata ready to the UI."""
        pixmap = QPixmap()
        pixmap.loadFromData(thumbnail_bytes)
        widget = TrackItemWidget(track_info, pixmap)

        self.song_widgets[track_info["id"]] = widget
        self.scroll_layout.addWidget(widget)

    def start_download(self):
        """Start download of selected tracks"""
        with QMutexLocker(self.count_mutex):
            self.active_downloads_count = 0

            # Calculate the number of tasks to download.
            for widget in self.song_widgets.values():
                # exclude already completed / skipped
                status = widget.status_label.text().lower()
                if widget.is_selected and status not in ["completed", "skipped: file already exists"] and "fallback" not in status:
                    self.active_downloads_count += 1

            if self.active_downloads_count == 0:
                print("No tracks to download.")
                return

            self.ui.startButton.setEnabled(False)

            # Submit tasks
            for track_id, widget in self.song_widgets.items():
                status = widget.status_label.text().lower()
                if widget.is_selected and status not in ["completed", "skipped: file already exists"] and "fallback" not in status:
                    widget.set_status("Queued...", "#1E90FF")
                    worker = DownloadWorker(self.downloader, widget.track_info)
                    worker.signals.progress.connect(self.update_track_progress)
                    worker.signals.finished.connect(self.on_track_finished)
                    worker.signals.error.connect(lambda tid, msg: print(f"Error on {tid}: {msg}"))
                    self.thread_pool.start(worker)

    @Slot(str, int)
    def update_track_progress(self, track_id: str, percentage: int):
        if track_id in self.song_widgets:
            self.song_widgets[track_id].set_status("Downloading...", "#FF7F50")
            self.song_widgets[track_id].set_progress(percentage)

    @Slot(str, bool, str)
    def on_track_finished(self, track_id: str, success: bool, message: str):
        if track_id in self.song_widgets:
            if success:
                self.song_widgets[track_id].set_status(message, "#228B22") # green
            else:
                self.song_widgets[track_id].set_status(message, "#DC143C") # red

        with QMutexLocker(self.count_mutex):
            self.active_downloads_count -= 1
            print(f"Track finished. Remaining tasks: {self.active_downloads_count}")
            if self.active_downloads_count <= 0:
                print("All download tasks have finished.")
                self.ui.startButton.setEnabled(True)
                # Clean up the entire temp folder after all tasks are completed
                if self.downloader:
                    self.downloader.cleanup()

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

        self.options_page.proceed_to_download.connect(self.on_proceed_to_download)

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

    def on_proceed_to_download(self, downloader: Downloader, url: str):
        """Called when Next Button is clicked in the OptionsPage"""
        self.download_page.prepare_for_download(downloader, url)
        self.stacked.setCurrentWidget(self.download_page)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    QApplication.setApplicationName("shira-gui")

    pixmap = QPixmap(get_resource_abs_path("ui/icons/splash.png"))
    splash = QSplashScreen(pixmap)
    splash.show()
    app.processEvents()

    setTheme(Theme.AUTO)
    setThemeColor('#607c7d')

    loop = qasync.QEventLoop(app)
    asyncio.set_event_loop(loop)

    widget = MainWindow()
    widget.show()

    splash.finish(widget)

    with loop:
        loop.run_forever()