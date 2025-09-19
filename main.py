import asyncio
import random
import sys
from pathlib import Path
import requests
import time


from PySide6.QtCore import QEventLoop, Signal, QThread, QRunnable, QObject, Slot, QThreadPool, QMutex, QMutexLocker, \
    QTimer
from PySide6.QtGui import QIcon, QPixmap, Qt, QImage
from PySide6.QtWidgets import QWidget, QApplication, QSplashScreen, QStackedWidget, QMainWindow, QFileDialog, \
    QVBoxLayout
from qfluentwidgets import FluentWindow, NavigationItemPosition, setTheme, Theme, setThemeColor
from qfluentwidgets import FluentIcon as FIF

from shira_modules.data_models import YAMLConfigHandler, Settings, TrackData
from shira_modules.downloader import Downloader
from shira_modules.metadata_parser import smart_metadata
from shira_modules.metadata_tagger import metadata_applier
from shira_modules.musicbrainz_api import musicbrainz_enrich_tags
from ui.ui_download_page import Ui_DonwloadUi
from ui.ui_mainwindow import Ui_MainWindow
from ui.ui_options_page import Ui_OptionsUi
from ui_components.infobar_maker import InfoBarMaker
from ui_components.switch_button import CustomSwitchButton
from shira_modules.utils import get_resource_abs_path, convert_quality_name_to_itag
from ui_components.track_item_widget import TrackItemWidget

import qasync


MAX_CONCURRENT_METADATA_FETCH = 8
MIN_METADATA_FETCHER_DELAY = 0.1
MAX_METADATA_FETCHER_DELAY = 0.5
MAX_CONCURRENT_DOWNLOADS = 8

class OptionsPage(QMainWindow):
    proceed_to_download = Signal(Downloader, str)

    def __init__(self, parent):
        super().__init__(parent)
        self.ui = Ui_OptionsUi()
        self.ui.setupUi(self)

        app_config_dir = Path.home() / ".config" / "shira-gui"
        app_config_dir.mkdir(parents=True, exist_ok=True)
        self.settings_file_path = app_config_dir / "shira_gui_settings.yaml"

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

    def create_downloader(self):
        return Downloader(
            final_path=self.download_dir,
            temp_path=self.downloader_temp_path,
            cookies_location=self.cookies_location,
            ffmpeg_location=self.ffmpeg_location,
            itag=convert_quality_name_to_itag(self.ui.audioQualityComboBox.currentText()),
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


class PlaylistFetcherSignals(QObject):
    finished = Signal(list)  # list[TrackData]
    error = Signal(str)

class PlaylistFetcher(QRunnable):
    """QRunnable worker that fetches the initial playlist/video info."""
    def __init__(self, downloader: Downloader, url: str):
        super().__init__()
        self.downloader = downloader
        self.url = url
        self.signals = PlaylistFetcherSignals()

    @Slot()
    def run(self):
        try:
            download_queue = self.downloader.get_download_queue(self.url)
            self.signals.finished.emit(download_queue)
        except Exception as e:
            error_message = f"Failed to fetch playlist info: {e}"
            print(error_message)
            self.signals.error.emit(str(e))


class MetadataFetcherSignals(QObject):
    metadata_ready = Signal(int, TrackData, QImage) # index, track_data, resized_thumbnail_image
    finished = Signal()
    error = Signal(int, str, TrackData) # index, error_message, original_track_data


class MetadataFetcher(QRunnable):
    """QRunnable worker that fetches info metadata of individual tracks"""
    def __init__(self, downloader: Downloader, track_data: TrackData, index: int):
        super().__init__()
        self.downloader = downloader
        self.track_data = track_data
        self.index = index # order in original playlist
        self.signals = MetadataFetcherSignals()

    @staticmethod
    def parse_and_sort_formats(formats: list) -> list:
        """Extracts only audio information from yt-dlp's formats list and sorts by quality."""
        audio_formats = []
        for f in formats:
            # Filter only audio-only streams
            if f.get('acodec') and f.get('acodec') != 'none' and f.get('vcodec') == 'none':
                # Text to display in TrackItemWidget (e.g., "160kbps opus", "128kbps m4a")
                text = f"{f.get('abr', 0)}kbps {f.get('ext')}"
                audio_formats.append({
                    'itag': f['format_id'],
                    'text': text,
                    'abr': f.get('abr', 0) # bitrate
                })
        # Sort in descending order by bitrate (abr) - highest quality first
        return sorted(audio_formats, key=lambda x: x['abr'], reverse=True)

    @Slot()
    def run(self):
        try:
            time.sleep(random.uniform(MIN_METADATA_FETCHER_DELAY, MAX_METADATA_FETCHER_DELAY))
            track = self.track_data
            track_id = track.id

            # 1. Request youtube metadata ---
            try:
                tag_track = self.downloader.get_ydl_extract_info(track.url)
                if not tag_track:
                    raise ValueError("Failed to extract video information.")

                # Parse available audio formats and add them to track information
                available_formats = MetadataFetcher.parse_and_sort_formats(tag_track.get('formats', []))
                track.available_formats = available_formats

                # Verify availability of default format and apply fallback strategy if needed
                # OptionsPage에서 설정된 기본 itag
                preferred_itag = self.downloader.itag # default itag selected at OptionsPage
                is_preferred_available = any(f['itag'] == preferred_itag for f in available_formats)

                if is_preferred_available:
                    track.selected_itag = preferred_itag
                elif available_formats:  # If there is at least one available format
                    # Fall back to the best available option (first in the list)
                    best_available_format = available_formats[0]
                    track.selected_itag = best_available_format['itag']
                    # Add warning message for display in TrackItemWidget
                    preferred_quality_str = convert_quality_name_to_itag(preferred_itag)
                    track.format_fallback_warning = (f"'{preferred_quality_str}' unavailable, falling back to '{best_available_format['text']}'\n"
                                                     f"If this error occurs for all tracks, re-export your cookies.")
                else:  # No available audio formats at all
                    track.selected_itag = None
                    track.format_fallback_warning = "No available audio formats found!"
                tags = smart_metadata(tag_track, self.downloader.temp_path, "JPEG" if self.downloader.cover_format == "jpg" else "PNG", "auto")

            except Exception as e:
                print(f"!!! [{track_id}] ERROR during YouTube metadata fetch: {e}")
                raise  # re-raise error

            # 2. Call MusicBrainz api
            try:
                print(f"[{track_id}] 2. Fetching MusicBrainz metadata...")
                tags = musicbrainz_enrich_tags(
                    tags=tags,
                    exclude_tags=self.downloader.exclude_tags,
                    skip_encode=True
                )
                print(f"[{track_id}] 2. MusicBrainz metadata OK.")
            except Exception as e:
                print(f"!!! [{track_id}] ERROR during MusicBrainz metadata fetch: {e}")
                raise

            # --- 3. Grab cover image ---
            if "cover_bytes" in tags and tags["cover_bytes"]:
                thumbnail_bytes = tags["cover_bytes"] # Image already cropped to square aspect ratio
            else:
                # fallback
                thumbnail_bytes = requests.get(tags["cover_url"]).content

            thumbnail_image = QImage()
            thumbnail_image.loadFromData(thumbnail_bytes)

            scaled_thumbnail_image = thumbnail_image.scaled(
                80, 80, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
            )

            # 4. Update TrackData
            track.update_from_tags_dict(tags)

            # finally, send result
            self.signals.metadata_ready.emit(self.index, track, scaled_thumbnail_image)

        # final error handling
        except Exception as e:
            error_message = f"Metadata fetch process failed for track {self.track_data.id}: {e}"
            print(error_message)
            self.signals.error.emit(self.index, str(e), self.track_data)
        finally:
            self.signals.finished.emit()


class DownloadWorker(QRunnable):
    """QRunnable worker that downloads individual tracks"""
    def __init__(self, downloader: Downloader, track_data : TrackData, itag: str):
        super().__init__()
        self.downloader = downloader
        self.track_data = track_data
        self.itag = itag
        self.signals = WorkerSignals()

    def progress_hook(self, d):
        if d['status'] == 'downloading':
            total_bytes = d.get('total_bytes') or d.get('total_bytes_estimate')
            if total_bytes:
                downloaded_bytes = d.get('downloaded_bytes')
                percentage = int((downloaded_bytes / total_bytes) * 100)
                self.signals.progress.emit(self.track_data.id, percentage)

    @Slot()
    def run(self):
        track = self.track_data
        track_id = track.id
        download_success = False
        final_message = ""

        try:
            tags_dict = track.to_tags_dict()
            is_single = tags_dict.get("tracktotal") == 1
            final_location = self.downloader.get_final_location(tags_dict, ".mp3" if self.downloader.soundcloud else ".m4a", is_single, False)
            temp_location = self.downloader.get_temp_location(track_id)

            if final_location.exists() and not self.downloader.overwrite:
                self.signals.finished.emit(track_id, True, "Skipped: File already exists")
                return

            # download (connect progress hook of yt-dlp)
            self.downloader.default_ydl_opts['progress_hooks'] = [self.progress_hook]

            is_original_format, status_message = self.downloader.download(track_id, temp_location, itag_override=self.itag)
            download_success = True

            self.signals.progress.emit(track_id, 100) # 100% when complete

            # post-processing (move, write metadata)
            fixed_location = self.downloader.get_fixed_location(track_id)
            self.downloader.fixup(temp_location, fixed_location)
            metadata_applier(tags_dict, fixed_location, self.downloader.exclude_tags)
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
        self.thread_pool.setMaxThreadCount(MAX_CONCURRENT_METADATA_FETCH) # max concurrent metadata fetch

        # --- Member variables to manage UI status ---
        self.current_status = "IDLE" # current status (IDLE, FETCHING, READY, DOWNLOADING, COMPLETE)
        self.total_tracks = 0
        self.processed_meta_tracks = 0 #  also counts failed one
        self.tracks_to_download_count = 0 # Number of tracks selected for download
        self.downloaded_tracks_count = 0 # Number of tracks completed download

        # --- Member variables to ensure track order ---
        self.metadata_results = {} # {index: (track_info, thumbnail_bytes)}
        self.next_track_index_to_display = 0
        self.total_tracks = 0

        # --- Member variables for counting task completion ---
        self.active_downloads_count = 0
        self.count_mutex = QMutex() # Mutex for safely modify active_downloads_count

        self.ui.startButton.clicked.connect(self.start_download)
        self.ui.checkBox.clicked.connect(self.toggle_all_selection)

    def _update_summary_ui(self):
        """Updates the summary UI (labels, progress bars, checkboxes) based on current state variables."""
        selected_count = sum(1 for widget in self.song_widgets.values() if widget.is_selected)

        # 1. 체크박스 텍스트 업데이트
        self.ui.checkBox.setText(f"Selected ({selected_count} / {len(self.song_widgets)})")

        # 2. 상태 라벨 및 프로그레스바 업데이트
        if self.current_status == "FETCHING":
            self.ui.statusLabel.setText(f"Fetching MetaData ({self.processed_meta_tracks}/{self.total_tracks})")
            progress = (self.processed_meta_tracks / self.total_tracks) * 100 if self.total_tracks > 0 else 0
            self.ui.progressBar.setValue(int(progress))
        elif self.current_status == "READY":
            self.ui.statusLabel.setText("Ready to Download")
            self.ui.progressBar.setValue(0)
        elif self.current_status == "DOWNLOADING":
            self.ui.statusLabel.setText(f"Downloading ({self.downloaded_tracks_count}/{self.tracks_to_download_count})")
            progress = (self.downloaded_tracks_count / self.tracks_to_download_count) * 100 if self.tracks_to_download_count > 0 else 0
            self.ui.progressBar.setValue(int(progress))
        elif self.current_status == "COMPLETE":
            self.ui.statusLabel.setText(f"Download Complete ({self.downloaded_tracks_count}/{self.tracks_to_download_count})")
            self.ui.progressBar.setValue(100)
        else: # IDLE
            self.ui.statusLabel.setText("Enter a URL in the previous page")
            self.ui.progressBar.setValue(0)

    def toggle_all_selection(self, checked):
        for widget in self.song_widgets.values():
            if widget.is_selectable: # 선택 가능한 위젯만 변경
                widget.set_selected(checked)
        self._update_summary_ui()

    def _process_metadata_queue(self):
        """
        Checks for the next track to display in the UI and adds only 'one' track in sequence.
        Schedules the next operation via QTimer to prevent UI freezing.
        """
        # Starting from self.next_track_index_to_display,
        # continuously add tracks to the UI in sequence as their results arrive
        if self.next_track_index_to_display in self.metadata_results:
            self.processed_meta_tracks += 1
            result = self.metadata_results.pop(self.next_track_index_to_display)  # Remove after processing

            # Add to UI
            if result[0] == "FAILED":
                # For failed cases, unpack saved data (flag, error message, original info)
                _, error_message, failed_track_data = result

                # Create widget using original info (to at least display pre-failure title)
                error_widget = TrackItemWidget(failed_track_data, QPixmap.fromImage(QImage()))

                # Include error details and URL in status message
                status_text = f"Error: {error_message}\nURL: {failed_track_data.url}"
                error_widget.set_status(status_text, "#DC143C")  # Crimson red

                error_widget.set_selectable(False)  # Make non-selectable
                self.scroll_layout.addWidget(error_widget)
            else:
                # For successful cases, follow existing logic
                track_data, thumbnail_image = result
                self.add_track_to_ui(track_data, thumbnail_image)

            # Increment index to next order
            self.next_track_index_to_display += 1
            self._update_summary_ui()

            # Schedule next operation
            if self.next_track_index_to_display in self.metadata_results:
                QTimer.singleShot(0, self._process_metadata_queue)

        # Check if the fetching is completed
        if self.processed_meta_tracks == self.total_tracks:
            self.current_status = "READY"
            self.ui.startButton.setEnabled(True)
            self._update_summary_ui()

    def prepare_for_download(self, downloader: Downloader, url: str):
        """Get information from OptionsPage and collect metadata in parallel"""
        self.downloader = downloader
        self.thread_pool.setMaxThreadCount(MAX_CONCURRENT_METADATA_FETCH)


    # 이전 항목 정리
        for i in reversed(range(self.scroll_layout.count())):
            widget = self.scroll_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)
        self.song_widgets.clear()
        self.metadata_results.clear()
        self.next_track_index_to_display = 0
        self.total_tracks = 0

        # --- initialize status variables ---
        self.total_tracks = 0
        self.processed_meta_tracks = 0
        self.tracks_to_download_count = 0
        self.downloaded_tracks_count = 0

        self.current_status = "FETCHING"
        self.ui.statusLabel.setText("Fetching playlist info...")
        self.ui.progressBar.setValue(0)
        self.ui.startButton.setEnabled(False)

        playlist_worker = PlaylistFetcher(self.downloader, url)
        playlist_worker.signals.finished.connect(self.on_playlist_ready)
        playlist_worker.signals.error.connect(self.on_playlist_error)
        self.thread_pool.start(playlist_worker)

    @Slot(list)
    def on_playlist_ready(self, download_queue: list[TrackData]):
        """Called when the playlist information is successfully fetched."""
        self.total_tracks = len(download_queue)
        self.ui.startButton.setEnabled(False)
        self._update_summary_ui() # Fetching MetaData (0/N)으로 상태 업데이트

        if self.total_tracks == 0:
            self.infobar.error(title="No tracks found.", content="No tracks found for the given URL.")
            self.current_status = "IDLE"
            self._update_summary_ui()
            return

        # Create a metadata fetcher worker for each track and submit it to the thread pool.
        for index, track_data in enumerate(download_queue):
            worker = MetadataFetcher(self.downloader, track_data, index)
            worker.signals.metadata_ready.connect(self.on_metadata_ready)
            worker.signals.error.connect(self.on_metadata_error)
            self.thread_pool.start(worker)

    @Slot(str)
    def on_playlist_error(self, error_message: str):
        """Called if fetching playlist information fails."""
        self.infobar.error(
            title="Failed to get download queue",
            content=f"error: {error_message}"
        )
        self.current_status = "IDLE"
        self._update_summary_ui()

    @Slot(int, TrackData, QImage)
    def on_metadata_ready(self, index: int, track_data: TrackData, thumbnail_image: QImage):
        """(On success) Saves the result and attempts UI queue processing."""
        # 1. Store successful result in temporary storage
        self.metadata_results[index] = (track_data, thumbnail_image)
        # Trigger queue processing only once (internal logic handles subsequent scheduling)
        if self.next_track_index_to_display == index:
            self._process_metadata_queue()

    @Slot(int, str, TrackData)
    def on_metadata_error(self, index: int, message: str, track_data: TrackData):
        """(On failure) Saves error result and attempts UI queue processing."""
        # 1. Store failed result in temporary storage (in UI-recognizable format)
        self.metadata_results[index] = ("FAILED", message, track_data)
        # 2. Call UI queue processing function
        if self.next_track_index_to_display == index:
            self._process_metadata_queue()

    def add_track_to_ui(self, track_data: TrackData, thumbnail_image: QImage):
        """Add tracks that have metadata ready to the UI."""
        pixmap = QPixmap.fromImage(thumbnail_image)
        widget = TrackItemWidget(track_data, pixmap)

        widget.selectionChanged.connect(self._update_summary_ui)
        self.song_widgets[track_data.id] = widget
        self.scroll_layout.addWidget(widget)

    def start_download(self):
        """Start download of selected tracks"""
        with QMutexLocker(self.count_mutex):
            self.active_downloads_count = 0

            # Calculate the number of tasks to download.
            self.tracks_to_download_count = sum(1 for w in self.song_widgets.values() if w.is_selected and w.is_downloadable())

            if self.tracks_to_download_count == 0:
                print("No tracks to download.")
                self.infobar.warning(title="Warning", content="No tracks to download.")
                return

            self.thread_pool.setMaxThreadCount(MAX_CONCURRENT_DOWNLOADS)
            self.ui.startButton.setEnabled(False)
            self.downloaded_tracks_count = 0
            self.current_status = "DOWNLOADING"
            self._update_summary_ui()

            # Submit tasks
            for track_id, widget in self.song_widgets.items():
                if widget.is_selected and widget.is_downloadable():
                    self.active_downloads_count += 1
                    widget.set_status("Queued...", "#1E90FF")
                    selected_itag = widget.get_selected_itag()
                    if not selected_itag:
                        # if not downloadable
                        self.on_track_finished(track_id, False, "Error: No format selected")
                        continue

                    worker = DownloadWorker(self.downloader, widget.track_data, selected_itag)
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
            self.downloaded_tracks_count += 1
            self._update_summary_ui()
            print(f"Track finished. Remaining tasks: {self.active_downloads_count}")
            if self.active_downloads_count <= 0:
                self.thread_pool.setMaxThreadCount(MAX_CONCURRENT_METADATA_FETCH)
                self.current_status = "COMPLETE"
                self._update_summary_ui()
                print("All download tasks have finished.")
                self.ui.startButton.setEnabled(True)
                # Clean up the entire temp folder after all tasks are completed
                if self.downloader:
                    self.downloader.cleanup()

    def cleanup_workers(self):
        """
        Cleans up all tasks currently running or waiting in the thread pool.
        Primarily called when leaving the page.
        """
        # No cleanup needed if not in active state (FETCHING or DOWNLOADING)
        if self.current_status not in ["FETCHING", "DOWNLOADING"]:
            print("No active workers to clean up.")
            return

        print("Cleaning up active workers...")

        # 1. Remove all queued tasks
        self.thread_pool.clear()

        # 2. Wait up to 500ms for running tasks to complete
        #    Page transitions should be fast, so timeout is set short
        #    Tasks are not forcibly terminated, but UI moves on immediately
        if not self.thread_pool.waitForDone(500):
            print("Timeout occurred while waiting for workers. Page transition will proceed.")

        # After tasks are stopped, revert status to IDLE
        self.current_status = "IDLE"
        self._update_summary_ui()  # Update UI to initial state
        print("Worker cleanup complete.")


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
        self.download_page.ui.previousButton.clicked.connect(self.download_page.cleanup_workers)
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

    def closeEvent(self, event):
        """
        Safely cleans Background Thread Pools (Graceful shutdown).
        """
        print("Closing application, cleaning up thread pool...")

        pool = self.download_page.thread_pool

        pool.clear()

        if not pool.waitForDone(1000):
            print("Timeout occurred while waiting for workers to finish. Forcing exit.")

        print("Cleanup complete. Exiting.")
        event.accept()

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