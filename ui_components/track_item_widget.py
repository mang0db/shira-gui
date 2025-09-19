import math
from pathlib import Path
from typing import Optional
from PySide6.QtWidgets import (
    QApplication, QFrame, QWidget, QLabel, QVBoxLayout, QSizePolicy, QGraphicsOpacityEffect,
    QGraphicsDropShadowEffect, QSpacerItem, QGraphicsPixmapItem, QGraphicsScene, QGraphicsView, QMenu, QProgressBar,
    QTextEdit, QComboBox)
from PySide6.QtGui import QPainter, QPen, QColor, QAction, QIcon, QActionGroup, QTextOption, QBrush, QCursor, QPixmap
from PySide6.QtGui import QMouseEvent, QFont
from PySide6.QtCore import Qt, Signal, QTimer, QRectF, QSize

from shira_modules.data_models import TrackData


def ptToPx(pt_size: float) -> int:
    screen_dpi = QApplication.primaryScreen().logicalDotsPerInch()
    illustrator_ppi = 100  # Adobe Illustrator's PPI
    return int(pt_size * (screen_dpi / illustrator_ppi))


class CustomProgressBar(QProgressBar):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setRange(0, 100)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_animation)
        self.base_speed = 3  # base speed
        self.step = 0
        self.direction = 1
        self.infinite_mode = True
        self.timer.start(16)  #update every 1/60 sec.
        self.infinite_chunk_color = QColor(255, 112, 51)
        self.infinite_background_color = QColor(255, 187, 153)
        self.chunk_width_ratio = 0.3

    def gaussian(self, x, mean, sigma):
        return math.exp(-0.5 * ((x - mean) / sigma) ** 2)

    def update_animation(self):
        if self.infinite_mode:
            bar_width = self.width()
            chunk_width = bar_width * self.chunk_width_ratio
            max_position = bar_width - chunk_width

            # apply gaussian
            mean = max_position / 2
            sigma = max_position / 3  # high sigma val. = gradual spd change.
            speed_multiplier = self.gaussian(self.step, mean, sigma)

            # calc. speed
            speed = self.base_speed * speed_multiplier

            # update pos
            self.step += self.direction * speed

            # check boundary
            if self.step >= max_position:
                self.step = max_position
                self.direction = -1
            elif self.step <= 0:
                self.step = 0
                self.direction = 1

            self.update()

    def paintEvent(self, event):
        if self.infinite_mode:
            painter = QPainter(self)
            painter.setRenderHint(QPainter.Antialiasing)

            # background
            painter.setBrush(QBrush(self.infinite_background_color))
            painter.setPen(Qt.NoPen)
            painter.drawRect(self.rect())

            # chunck
            bar_width = self.width()
            bar_height = self.height()
            chunk_width = bar_width * self.chunk_width_ratio

            rect = QRectF(self.step, 0, chunk_width, bar_height)
            painter.setBrush(QBrush(self.infinite_chunk_color))
            painter.drawRect(rect)
        else:
            super().paintEvent(event)

    def stopInfinite(self):
        self.infinite_mode = False
        self.setRange(0, 100)
        self.timer.stop()
        self.update()

    def startInfinite(self):
        self.infinite_mode = True
        self.setRange(0, 0)
        self.step = 0  # 시작 위치 init
        self.direction = 1  # 이동 방향 init
        self.timer.start(16)
        self.update()

    def set_progress_value(self, value):
        if not self.infinite_mode:
            self.setValue(value)

# focus out 감지하는 커스텀 TextEdit
class CustomTextEdit(QTextEdit):
    editingFinished = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)

    def setEditMode(self, enable):
        self.editMode = enable
        self.updateEditMode()

    def updateEditMode(self):
        if self.editMode:
            self.setReadOnly(False)
            self.setTextInteractionFlags(Qt.TextInteractionFlag.TextEditorInteraction)
            self.setTextInteractionFlags(self.textInteractionFlags() | Qt.TextInteractionFlag.TextEditorInteraction)
            self.viewport().setCursor(QCursor(Qt.CursorShape.IBeamCursor))
            self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
            self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        else:
            self.setReadOnly(True)
            self.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
            self.viewport().setCursor(QCursor(Qt.CursorShape.ArrowCursor))
            self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        if self.editMode:
            self.editingFinished.emit()


class ThumbnailView(QGraphicsView):
    def __init__(self, pixmap):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setFixedHeight(pixmap.height() + 30)
        self.setStyleSheet("background: transparent; border: none;")
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scene = QGraphicsScene(self)
        self.setScene(self.scene)
        self.set_pixmap(pixmap)

    def set_pixmap(self, pixmap):
        self.scene.clear()
        pixmap_item = QGraphicsPixmapItem(pixmap)
        self.scene.addItem(pixmap_item)
        shadow_effect = QGraphicsDropShadowEffect()
        shadow_effect.setBlurRadius(19)
        shadow_effect.setOffset(0, 8)
        shadow_effect.setColor(QColor(0, 0, 0, 60))
        pixmap_item.setGraphicsEffect(shadow_effect)
        self.scene.setSceneRect(pixmap.rect())
        self.setAlignment(Qt.AlignmentFlag.AlignTop)


class ThumbnailContainer(QWidget):
    FONT_SIZE_LARGE = 40
    FONT_SIZE_MEDIUM = 17
    FONT_SIZE_SMALL = 15
    COLOR_WHITE = "#ffffff"
    COLOR_ORANGE = "#FF7033"
    COLOR_BLACK = "#262626"
    COLOR_LIGHT_ORANGE = "#FFBB99"

    def __init__(self, thumbnail, i2pdf_mode: Optional[bool] = False):
        super().__init__()
        self.setFixedSize(thumbnail.width() + 8, thumbnail.height() + 8)
        self.setStyleSheet("background: transparent;")

        self.thumbnail_view = ThumbnailView(thumbnail)
        self.thumbnail_view.setParent(self)

        self.setAttribute(Qt.WA_TranslucentBackground)
        self.i2pdf_mode = i2pdf_mode
        if self.i2pdf_mode:
            self._initialize_labels()
            self._initialize_progress_bar()
        debug_placeholder = False
        if debug_placeholder:
            self.eta_label.setText("90 sec")
            self.speed_label.setText("4 files/s")
            self.page_count.setText("4/63")
            self.percent_count.setText("63%")

    def _initialize_labels(self):
        self.percent_count = self._create_label(self.FONT_SIZE_LARGE, self.COLOR_WHITE, 10, 120, demibold=True)
        self.page_count = self._create_label(self.FONT_SIZE_MEDIUM, self.COLOR_ORANGE, 6, 110, demibold=True)
        self.speed_label = self._create_label(self.FONT_SIZE_SMALL, self.COLOR_BLACK, 6, 100)
        self.eta_label = self._create_label(self.FONT_SIZE_SMALL, self.COLOR_BLACK, 6, 100)

    def _create_label(self, font_size: int, color: str, blur_radius: int, min_width: int, demibold: bool = False):
        label_font = QFont("Noto Sans KR")
        label_font.setWeight(QFont.Weight.DemiBold if demibold else QFont.Weight.Medium)
        label_font.setPixelSize(ptToPx(font_size))
        label = QLabel(self)
        label.setAlignment(Qt.AlignCenter)
        label.setStyleSheet(f"background: transparent; color: {color};")
        shadow_effect = QGraphicsDropShadowEffect(label)
        shadow_effect.setBlurRadius(blur_radius)
        shadow_effect.setOffset(4, 4)
        shadow_effect.setColor(QColor(0, 0, 0, 180))
        label.setGraphicsEffect(shadow_effect)
        label.setFont(label_font)
        label.setMinimumWidth(min_width)
        label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        label.update()
        label.repaint()
        label.raise_()
        return label

    def _initialize_progress_bar(self):
        self.progress_bar = CustomProgressBar(self)
        self.progress_bar.setAlignment(Qt.AlignCenter)
        self.progress_bar.setStyleSheet(f"""
            QProgressBar {{
                background-color: {self.COLOR_LIGHT_ORANGE};
                
            }}
            QProgressBar::chunk {{
                background-color: {self.COLOR_ORANGE};
            }}
        """)
        self.progress_bar.setFixedSize(100, 6)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.hide()

    def resizeEvent(self, event):
        self.thumbnail_view.setGeometry(self.rect())
        if self.i2pdf_mode:
            self._position_widgets()

    def _position_widgets(self):
        self._position_widget(self.percent_count, -30, self.percent_count.height())
        self._position_widget(self.progress_bar, 15, self.progress_bar.height())
        self._position_widget(self.page_count, 30, self.page_count.height())
        self._position_widget(self.speed_label, 53, self.speed_label.height())
        self._position_widget(self.eta_label, 75, self.eta_label.height())

    def _position_widget(self, widget, vertical_offset, widget_height):
        x = (self.width() - widget.width()) // 2
        y = (self.height() - widget_height) // 2 + vertical_offset
        widget.move(x, y)


class TrackItemWidget(QWidget):
    """
    Widget that displays individual tracks in the download queue.
    Includes thumbnail, title, artist, download progress, and status.
    """
    # {track_id, success(bool), message(str)}
    download_finished = Signal(str, bool, str)
    # {track_id, progress(int)}
    download_progress = Signal(str, int)

    selectionChanged = Signal()

    def __init__(self, track_data: TrackData, thumbnail_pixmap: QPixmap, parent=None):
        super().__init__(parent)
        self.track_id = track_data.id
        self.track_data = track_data
        self.is_selected = True  # 기본적으로 선택된 상태로 시작
        self.is_selectable = True

        self.setFixedSize(550, 150)
        self.setCursor(Qt.PointingHandCursor)
        self._setup_ui(thumbnail_pixmap)
        self._populate_formats()

        if self.track_data.format_fallback_warning:
            self.format_warning_label.setText(self.track_data.format_fallback_warning)
            self.format_warning_label.show()

        self.update_style()

    def _setup_ui(self, thumbnail_pixmap: QPixmap):
        self.outer_frame = QFrame(self)
        self.outer_frame.setObjectName("outerFrame")

        self.thumbnail_label = QLabel()
        self.thumbnail_label.setPixmap(thumbnail_pixmap)
        self.thumbnail_label.setFixedSize(80, 80)
        self.thumbnail_label.setStyleSheet("border-radius: 6px;")
        self.thumbnail_label.setScaledContents(True)

        self.title_label = QLabel(self.track_data.title or "Unknown Title")
        self.title_label.setFont(QFont("Arial", 11, QFont.Weight.Bold))
        self.title_label.setWordWrap(True)

        # 앨범과 아티스트 정보
        artist = self.track_data.artist or "Unknown Artist"
        # Handle list of artists for display
        if isinstance(artist, list):
            artist = " & ".join(artist)
        album = self.track_data.album or "Unknown Album"
        self.artist_album_label = QLabel(f"{artist} • {album}")
        self.artist_album_label.setFont(QFont("Arial", 9))
        self.artist_album_label.setStyleSheet("color: #888;")

        # 오디오 포맷 선택 콤보박스
        self.format_combobox = QComboBox()
        self.format_combobox.setFont(QFont("Arial", 8))
        self.format_combobox.setMinimumHeight(24)

        # 포맷 변경 경고 라벨
        self.format_warning_label = QLabel()
        self.format_warning_label.setFont(QFont("Arial", 8, QFont.Weight.Bold))
        self.format_warning_label.setStyleSheet("color: #E67E22;") # 주황색
        self.format_warning_label.hide() # 기본적으로 숨김

        self.status_label = QLabel("Waiting...")
        self.status_label.setFont(QFont("Arial", 8))
        self.status_label.setStyleSheet("color: #555;")

        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedHeight(6)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.hide()

        from PySide6.QtWidgets import QHBoxLayout, QSpacerItem

        main_layout = QHBoxLayout(self.outer_frame)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(12)

        main_layout.addWidget(self.thumbnail_label)

        info_layout = QVBoxLayout()
        info_layout.setSpacing(2)
        info_layout.addWidget(self.title_label)
        info_layout.addWidget(self.artist_album_label)
        info_layout.addWidget(self.format_combobox)
        info_layout.addWidget(self.format_warning_label)
        info_layout.addSpacerItem(QSpacerItem(1, 1, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding))
        info_layout.addWidget(self.status_label)
        info_layout.addWidget(self.progress_bar)

        main_layout.addLayout(info_layout)

        # 최종 레이아웃 적용
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0,0,0,0)
        outer_layout.addWidget(self.outer_frame)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.toggle_selection()

    def _populate_formats(self):
        """Fills the format combobox with available formats from track_info and applies default selection."""
        available_formats = self.track_data.available_formats
        if not available_formats:
            self.format_combobox.addItem("No formats available")
            self.format_combobox.setEnabled(False)
            return

        for fmt in available_formats:
            self.format_combobox.addItem(fmt['text'], userData=fmt['itag'])

        # Find and set the default selected itag as determined at MetadataFetcher
        selected_itag = self.track_data.selected_itag
        if selected_itag:
            index = self.format_combobox.findData(selected_itag)
            if index != -1:
                self.format_combobox.setCurrentIndex(index)

    def get_selected_itag(self):
        """Returns the itag of the currently selected item in the combo box."""
        return self.format_combobox.currentData() # userData 반환

    def set_selectable(self, selectable: bool):
        self.is_selectable = selectable
        if not selectable:
            self.is_selected = False
            self.update_style()
        self.setCursor(Qt.PointingHandCursor if selectable else Qt.ArrowCursor)

    def set_selected(self, is_selected: bool):
        self.is_selected = is_selected
        self.update_style()
        self.selectionChanged.emit()

    def toggle_selection(self):
        if not self.is_selectable: return

        self.is_selected = not self.is_selected
        self.update_style()
        self.selectionChanged.emit()

    def update_style(self):
        if self.is_selected:
            self.outer_frame.setStyleSheet("""
                QFrame#outerFrame {
                    background-color: #E8F0FE;
                    border: 1px solid #78A9FF;
                    border-radius: 8px;
                }
            """)
        else:
            self.outer_frame.setStyleSheet("""
                QFrame#outerFrame {
                    background-color: transparent;
                    border: 1px solid #E0E0E0;
                    border-radius: 8px;
                }
                QFrame#outerFrame:hover {
                    background-color: #F5F5F5;
                }
            """)

    def set_progress(self, value: int):
        if self.progress_bar.isHidden():
            self.progress_bar.show()
        self.progress_bar.setValue(value)

    def set_status(self, status: str, color: str = "#555"):
        self.status_label.setText(status)
        self.status_label.setStyleSheet(f"color: {color};")
        if status.lower() == "downloading...":
            self.progress_bar.show()
        elif status.lower() in ["completed", "error", "skipped"]:
            self.progress_bar.setValue(100 if status.lower() == "completed" else 0)

    def is_downloadable(self):
        """Checks if this track is available for download."""
        current_status = self.status_label.text().lower()

        non_downloadable_states = [
            "completed",
            "skipped",
            "error",
            "downloading..."
        ]

        for state in non_downloadable_states:
            if state in current_status:
                return False
        return True

class RowSeparationLineWidget(QWidget):
    def __init__(self, flow_layout, parent=None, margin_left=20, margin_right=20):
        super().__init__(parent)
        self.flow_layout = flow_layout
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.flow_layout.notifier.layoutChanged.connect(self.update)
        self.margin_left = margin_left
        self.margin_right = margin_right

    def paintEvent(self, event):
        painter = QPainter(self)
        pen = QPen(QColor("#9B9B9B"), 1, Qt.SolidLine)
        painter.setPen(pen)
        for y in self.flow_layout.getRowPositions()[1:]:  # 첫 번째 행 위의 선은 그리지 않음
            painter.drawLine(
                self.margin_left,
                y - self.flow_layout._v_spacing // 2,
                self.width() - self.margin_right,
                y - self.flow_layout._v_spacing // 2
            )
