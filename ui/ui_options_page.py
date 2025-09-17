# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'options_page.ui'
##
## Created by: Qt User Interface Compiler version 6.9.1
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QBrush, QColor, QConicalGradient, QCursor,
    QFont, QFontDatabase, QGradient, QIcon,
    QImage, QKeySequence, QLinearGradient, QPainter,
    QPalette, QPixmap, QRadialGradient, QTransform)
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QFrame,
    QGridLayout, QHBoxLayout, QLabel, QLineEdit,
    QMainWindow, QMenuBar, QPushButton, QSizePolicy,
    QSlider, QSpacerItem, QStatusBar, QTextEdit,
    QVBoxLayout, QWidget)

class Ui_OptionsUi(object):
    def setupUi(self, OptionsUi):
        if not OptionsUi.objectName():
            OptionsUi.setObjectName(u"OptionsUi")
        OptionsUi.resize(1221, 828)
        self.centralwidget = QWidget(OptionsUi)
        self.centralwidget.setObjectName(u"centralwidget")
        self.verticalLayout = QVBoxLayout(self.centralwidget)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.horizontalLayout_5 = QHBoxLayout()
        self.horizontalLayout_5.setObjectName(u"horizontalLayout_5")
        self.label_6 = QLabel(self.centralwidget)
        self.label_6.setObjectName(u"label_6")

        self.horizontalLayout_5.addWidget(self.label_6)

        self.urlLineEdit = QLineEdit(self.centralwidget)
        self.urlLineEdit.setObjectName(u"urlLineEdit")

        self.horizontalLayout_5.addWidget(self.urlLineEdit)


        self.verticalLayout.addLayout(self.horizontalLayout_5)

        self.horizontalLayout = QHBoxLayout()
        self.horizontalLayout.setObjectName(u"horizontalLayout")
        self.label = QLabel(self.centralwidget)
        self.label.setObjectName(u"label")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.label.sizePolicy().hasHeightForWidth())
        self.label.setSizePolicy(sizePolicy)
        self.label.setMaximumSize(QSize(16777215, 20))

        self.horizontalLayout.addWidget(self.label)

        self.line = QFrame(self.centralwidget)
        self.line.setObjectName(u"line")
        sizePolicy1 = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        sizePolicy1.setHorizontalStretch(0)
        sizePolicy1.setVerticalStretch(0)
        sizePolicy1.setHeightForWidth(self.line.sizePolicy().hasHeightForWidth())
        self.line.setSizePolicy(sizePolicy1)
        self.line.setFrameShape(QFrame.Shape.HLine)
        self.line.setFrameShadow(QFrame.Shadow.Sunken)

        self.horizontalLayout.addWidget(self.line)


        self.verticalLayout.addLayout(self.horizontalLayout)

        self.gridLayout = QGridLayout()
        self.gridLayout.setObjectName(u"gridLayout")
        self.coverFormatCheckBox = QCheckBox(self.centralwidget)
        self.coverFormatCheckBox.setObjectName(u"coverFormatCheckBox")

        self.gridLayout.addWidget(self.coverFormatCheckBox, 4, 1, 1, 1)

        self.maxConcurrentCheckBox = QCheckBox(self.centralwidget)
        self.maxConcurrentCheckBox.setObjectName(u"maxConcurrentCheckBox")

        self.gridLayout.addWidget(self.maxConcurrentCheckBox, 10, 1, 1, 1)

        self.wrapSinglesCheckBox = QCheckBox(self.centralwidget)
        self.wrapSinglesCheckBox.setObjectName(u"wrapSinglesCheckBox")
        self.wrapSinglesCheckBox.setChecked(True)

        self.gridLayout.addWidget(self.wrapSinglesCheckBox, 8, 1, 1, 1)

        self.folderStructureCheckBox = QCheckBox(self.centralwidget)
        self.folderStructureCheckBox.setObjectName(u"folderStructureCheckBox")

        self.gridLayout.addWidget(self.folderStructureCheckBox, 5, 1, 1, 1)

        self.horizontalSpacer_2 = QSpacerItem(20, 20, QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum)

        self.gridLayout.addItem(self.horizontalSpacer_2, 2, 0, 1, 1)

        self.localeLineEdit = QLineEdit(self.centralwidget)
        self.localeLineEdit.setObjectName(u"localeLineEdit")
        self.localeLineEdit.setEnabled(False)

        self.gridLayout.addWidget(self.localeLineEdit, 9, 2, 1, 1)

        self.audioQualityComboBox = QComboBox(self.centralwidget)
        self.audioQualityComboBox.addItem("")
        self.audioQualityComboBox.addItem("")
        self.audioQualityComboBox.addItem("")
        self.audioQualityComboBox.setObjectName(u"audioQualityComboBox")
        self.audioQualityComboBox.setEnabled(False)

        self.gridLayout.addWidget(self.audioQualityComboBox, 1, 2, 1, 1)

        self.fileNameCheckBox = QCheckBox(self.centralwidget)
        self.fileNameCheckBox.setObjectName(u"fileNameCheckBox")

        self.gridLayout.addWidget(self.fileNameCheckBox, 6, 1, 1, 1)

        self.coverFormatComboBox = QComboBox(self.centralwidget)
        self.coverFormatComboBox.addItem("")
        self.coverFormatComboBox.addItem("")
        self.coverFormatComboBox.setObjectName(u"coverFormatComboBox")
        self.coverFormatComboBox.setEnabled(False)

        self.gridLayout.addWidget(self.coverFormatComboBox, 4, 2, 1, 1)

        self.textEdit = QTextEdit(self.centralwidget)
        self.textEdit.setObjectName(u"textEdit")
        sizePolicy2 = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        sizePolicy2.setHorizontalStretch(0)
        sizePolicy2.setVerticalStretch(0)
        sizePolicy2.setHeightForWidth(self.textEdit.sizePolicy().hasHeightForWidth())
        self.textEdit.setSizePolicy(sizePolicy2)
        self.textEdit.setMaximumSize(QSize(16777215, 80))
        self.textEdit.setReadOnly(True)

        self.gridLayout.addWidget(self.textEdit, 7, 2, 1, 1)

        self.folderStructureLineEdit = QLineEdit(self.centralwidget)
        self.folderStructureLineEdit.setObjectName(u"folderStructureLineEdit")
        self.folderStructureLineEdit.setEnabled(False)

        self.gridLayout.addWidget(self.folderStructureLineEdit, 5, 2, 1, 1)

        self.audioQualityCheckBox = QCheckBox(self.centralwidget)
        self.audioQualityCheckBox.setObjectName(u"audioQualityCheckBox")

        self.gridLayout.addWidget(self.audioQualityCheckBox, 1, 1, 1, 1)

        self.horizontalLayout_4 = QHBoxLayout()
        self.horizontalLayout_4.setObjectName(u"horizontalLayout_4")
        self.coverSizeLineEdit = QLineEdit(self.centralwidget)
        self.coverSizeLineEdit.setObjectName(u"coverSizeLineEdit")
        self.coverSizeLineEdit.setEnabled(False)
        sizePolicy3 = QSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)
        sizePolicy3.setHorizontalStretch(0)
        sizePolicy3.setVerticalStretch(0)
        sizePolicy3.setHeightForWidth(self.coverSizeLineEdit.sizePolicy().hasHeightForWidth())
        self.coverSizeLineEdit.setSizePolicy(sizePolicy3)

        self.horizontalLayout_4.addWidget(self.coverSizeLineEdit)

        self.label_3 = QLabel(self.centralwidget)
        self.label_3.setObjectName(u"label_3")
        sizePolicy4 = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        sizePolicy4.setHorizontalStretch(0)
        sizePolicy4.setVerticalStretch(0)
        sizePolicy4.setHeightForWidth(self.label_3.sizePolicy().hasHeightForWidth())
        self.label_3.setSizePolicy(sizePolicy4)

        self.horizontalLayout_4.addWidget(self.label_3)

        self.horizontalSpacer_4 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_4.addItem(self.horizontalSpacer_4)


        self.gridLayout.addLayout(self.horizontalLayout_4, 3, 2, 1, 1)

        self.fileNameLineEdit = QLineEdit(self.centralwidget)
        self.fileNameLineEdit.setObjectName(u"fileNameLineEdit")
        self.fileNameLineEdit.setEnabled(False)

        self.gridLayout.addWidget(self.fileNameLineEdit, 6, 2, 1, 1)

        self.label_4 = QLabel(self.centralwidget)
        self.label_4.setObjectName(u"label_4")

        self.gridLayout.addWidget(self.label_4, 8, 2, 1, 1)

        self.localeCheckBox = QCheckBox(self.centralwidget)
        self.localeCheckBox.setObjectName(u"localeCheckBox")

        self.gridLayout.addWidget(self.localeCheckBox, 9, 1, 1, 1)

        self.horizontalLayout_2 = QHBoxLayout()
        self.horizontalLayout_2.setSpacing(6)
        self.horizontalLayout_2.setObjectName(u"horizontalLayout_2")
        self.horizontalSpacer = QSpacerItem(20, 1, QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_2.addItem(self.horizontalSpacer)

        self.selectCookieButton = QPushButton(self.centralwidget)
        self.selectCookieButton.setObjectName(u"selectCookieButton")
        self.selectCookieButton.setEnabled(True)
        sizePolicy5 = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        sizePolicy5.setHorizontalStretch(0)
        sizePolicy5.setVerticalStretch(0)
        sizePolicy5.setHeightForWidth(self.selectCookieButton.sizePolicy().hasHeightForWidth())
        self.selectCookieButton.setSizePolicy(sizePolicy5)

        self.horizontalLayout_2.addWidget(self.selectCookieButton)


        self.gridLayout.addLayout(self.horizontalLayout_2, 2, 1, 1, 1)

        self.setFFmpegButton = QPushButton(self.centralwidget)
        self.setFFmpegButton.setObjectName(u"setFFmpegButton")

        self.gridLayout.addWidget(self.setFFmpegButton, 0, 1, 1, 1)

        self.coverSizeCheckBox = QCheckBox(self.centralwidget)
        self.coverSizeCheckBox.setObjectName(u"coverSizeCheckBox")

        self.gridLayout.addWidget(self.coverSizeCheckBox, 3, 1, 1, 1)

        self.maxConcurrentSlider = QSlider(self.centralwidget)
        self.maxConcurrentSlider.setObjectName(u"maxConcurrentSlider")
        self.maxConcurrentSlider.setEnabled(False)
        self.maxConcurrentSlider.setMinimum(1)
        self.maxConcurrentSlider.setMaximum(10)
        self.maxConcurrentSlider.setValue(6)
        self.maxConcurrentSlider.setOrientation(Qt.Orientation.Horizontal)

        self.gridLayout.addWidget(self.maxConcurrentSlider, 10, 2, 1, 1)

        self.ffmpegLocationLabel = QLabel(self.centralwidget)
        self.ffmpegLocationLabel.setObjectName(u"ffmpegLocationLabel")

        self.gridLayout.addWidget(self.ffmpegLocationLabel, 0, 2, 1, 1)

        self.cookieLocationLabel = QLabel(self.centralwidget)
        self.cookieLocationLabel.setObjectName(u"cookieLocationLabel")

        self.gridLayout.addWidget(self.cookieLocationLabel, 2, 2, 1, 1)


        self.verticalLayout.addLayout(self.gridLayout)

        self.saveOptionsButton = QPushButton(self.centralwidget)
        self.saveOptionsButton.setObjectName(u"saveOptionsButton")

        self.verticalLayout.addWidget(self.saveOptionsButton)

        self.verticalSpacer = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout.addItem(self.verticalSpacer)

        self.horizontalLayout_3 = QHBoxLayout()
        self.horizontalLayout_3.setObjectName(u"horizontalLayout_3")
        self.horizontalSpacer_3 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_3.addItem(self.horizontalSpacer_3)

        self.downloadDirLabel = QLabel(self.centralwidget)
        self.downloadDirLabel.setObjectName(u"downloadDirLabel")

        self.horizontalLayout_3.addWidget(self.downloadDirLabel)

        self.selectDownloadPathButton = QPushButton(self.centralwidget)
        self.selectDownloadPathButton.setObjectName(u"selectDownloadPathButton")

        self.horizontalLayout_3.addWidget(self.selectDownloadPathButton)

        self.nextButton = QPushButton(self.centralwidget)
        self.nextButton.setObjectName(u"nextButton")

        self.horizontalLayout_3.addWidget(self.nextButton)


        self.verticalLayout.addLayout(self.horizontalLayout_3)

        OptionsUi.setCentralWidget(self.centralwidget)
        self.menubar = QMenuBar(OptionsUi)
        self.menubar.setObjectName(u"menubar")
        self.menubar.setGeometry(QRect(0, 0, 1221, 22))
        OptionsUi.setMenuBar(self.menubar)
        self.statusbar = QStatusBar(OptionsUi)
        self.statusbar.setObjectName(u"statusbar")
        OptionsUi.setStatusBar(self.statusbar)

        self.retranslateUi(OptionsUi)

        QMetaObject.connectSlotsByName(OptionsUi)
    # setupUi

    def retranslateUi(self, OptionsUi):
        OptionsUi.setWindowTitle(QCoreApplication.translate("OptionsUi", u"MainWindow", None))
        self.label_6.setText(QCoreApplication.translate("OptionsUi", u"URL:", None))
        self.urlLineEdit.setPlaceholderText(QCoreApplication.translate("OptionsUi", u"Enter URL", None))
        self.label.setText(QCoreApplication.translate("OptionsUi", u"Options", None))
        self.coverFormatCheckBox.setText(QCoreApplication.translate("OptionsUi", u"Cover Image Format", None))
        self.maxConcurrentCheckBox.setText(QCoreApplication.translate("OptionsUi", u"Maximum Concurrent Downloads", None))
        self.wrapSinglesCheckBox.setText(QCoreApplication.translate("OptionsUi", u"Wrap Singles", None))
        self.folderStructureCheckBox.setText(QCoreApplication.translate("OptionsUi", u"Folder Structure Template", None))
        self.localeLineEdit.setPlaceholderText(QCoreApplication.translate("OptionsUi", u"kr", None))
        self.audioQualityComboBox.setItemText(0, QCoreApplication.translate("OptionsUi", u"256kbps AAC", None))
        self.audioQualityComboBox.setItemText(1, QCoreApplication.translate("OptionsUi", u"128kbps AAC", None))
        self.audioQualityComboBox.setItemText(2, QCoreApplication.translate("OptionsUi", u"128kbps OPUS (Not Recommended)", None))

        self.fileNameCheckBox.setText(QCoreApplication.translate("OptionsUi", u"File Name Template", None))
        self.coverFormatComboBox.setItemText(0, QCoreApplication.translate("OptionsUi", u"jpg", None))
        self.coverFormatComboBox.setItemText(1, QCoreApplication.translate("OptionsUi", u"png", None))

        self.textEdit.setHtml(QCoreApplication.translate("OptionsUi", u"<!DOCTYPE HTML PUBLIC \"-//W3C//DTD HTML 4.0//EN\" \"http://www.w3.org/TR/REC-html40/strict.dtd\">\n"
"<html><head><meta name=\"qrichtext\" content=\"1\" /><meta charset=\"utf-8\" /><style type=\"text/css\">\n"
"p, li { white-space: pre-wrap; }\n"
"hr { height: 1px; border-width: 0; }\n"
"li.unchecked::marker { content: \"\\2610\"; }\n"
"li.checked::marker { content: \"\\2612\"; }\n"
"</style></head><body style=\" font-family:'\ub9d1\uc740 \uace0\ub515'; font-size:9pt; font-weight:400; font-style:normal;\">\n"
"<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:'.AppleSystemUIFont'; font-size:13pt;\">Following keywords can be used to Template:</span></p>\n"
"<p style=\" margin-top:12px; margin-bottom:12px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:'.AppleSystemUIFont'; font-size:13pt;\">title, album, artist, albumartist, track, tracktotal, year, date, cover"
                        ", comments, lyrics, media_type, rating, track, tracktotal, mb _releasetrackid, mb_releasegroupid, mb_artistid, mb_albumartistid</span></p></body></html>", None))
        self.folderStructureLineEdit.setText(QCoreApplication.translate("OptionsUi", u"{albumartist}/{album}", None))
        self.audioQualityCheckBox.setText(QCoreApplication.translate("OptionsUi", u"Audio Quality", None))
        self.coverSizeLineEdit.setText(QCoreApplication.translate("OptionsUi", u"1200", None))
        self.label_3.setText(QCoreApplication.translate("OptionsUi", u"px", None))
        self.fileNameLineEdit.setText(QCoreApplication.translate("OptionsUi", u"{track:02d}. {title}", None))
        self.label_4.setText(QCoreApplication.translate("OptionsUi", u"Wrap singles in their own folder instead of placing them directly into artist's folder.	", None))
        self.localeCheckBox.setText(QCoreApplication.translate("OptionsUi", u"Use this Locale to Metadat if posiible", None))
        self.selectCookieButton.setText(QCoreApplication.translate("OptionsUi", u"Select Cookie Location", None))
        self.setFFmpegButton.setText(QCoreApplication.translate("OptionsUi", u"Set FFmpeg location", None))
        self.coverSizeCheckBox.setText(QCoreApplication.translate("OptionsUi", u"Cover Image Size", None))
        self.ffmpegLocationLabel.setText(QCoreApplication.translate("OptionsUi", u"Not set", None))
        self.cookieLocationLabel.setText(QCoreApplication.translate("OptionsUi", u"Not set", None))
        self.saveOptionsButton.setText(QCoreApplication.translate("OptionsUi", u"Save Current Options", None))
        self.downloadDirLabel.setText(QCoreApplication.translate("OptionsUi", u"Download to: Not set", None))
        self.selectDownloadPathButton.setText(QCoreApplication.translate("OptionsUi", u"Select Download Path", None))
        self.nextButton.setText(QCoreApplication.translate("OptionsUi", u"Next", None))
    # retranslateUi

