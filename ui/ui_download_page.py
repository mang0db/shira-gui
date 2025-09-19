# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'download_page.ui'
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
from PySide6.QtWidgets import (QApplication, QCheckBox, QGridLayout, QHBoxLayout,
    QLabel, QProgressBar, QPushButton, QScrollArea,
    QSizePolicy, QSpacerItem, QTextEdit, QVBoxLayout,
    QWidget)

class Ui_DonwloadUi(object):
    def setupUi(self, DonwloadUi):
        if not DonwloadUi.objectName():
            DonwloadUi.setObjectName(u"DonwloadUi")
        DonwloadUi.resize(1282, 809)
        self.verticalLayout = QVBoxLayout(DonwloadUi)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.horizontalLayout_2 = QHBoxLayout()
        self.horizontalLayout_2.setObjectName(u"horizontalLayout_2")
        self.checkBox = QCheckBox(DonwloadUi)
        self.checkBox.setObjectName(u"checkBox")

        self.horizontalLayout_2.addWidget(self.checkBox)

        self.selectNotDownloadButton = QPushButton(DonwloadUi)
        self.selectNotDownloadButton.setObjectName(u"selectNotDownloadButton")

        self.horizontalLayout_2.addWidget(self.selectNotDownloadButton)

        self.selectFailedButton = QPushButton(DonwloadUi)
        self.selectFailedButton.setObjectName(u"selectFailedButton")

        self.horizontalLayout_2.addWidget(self.selectFailedButton)

        self.horizontalSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_2.addItem(self.horizontalSpacer)


        self.verticalLayout.addLayout(self.horizontalLayout_2)

        self.gridLayout = QGridLayout()
        self.gridLayout.setObjectName(u"gridLayout")
        self.horizontalLayout_3 = QHBoxLayout()
        self.horizontalLayout_3.setObjectName(u"horizontalLayout_3")
        self.previousButton = QPushButton(DonwloadUi)
        self.previousButton.setObjectName(u"previousButton")

        self.horizontalLayout_3.addWidget(self.previousButton)

        self.horizontalSpacer_2 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_3.addItem(self.horizontalSpacer_2)

        self.startButton = QPushButton(DonwloadUi)
        self.startButton.setObjectName(u"startButton")

        self.horizontalLayout_3.addWidget(self.startButton)


        self.gridLayout.addLayout(self.horizontalLayout_3, 2, 0, 1, 1)

        self.songsScrollArea = QScrollArea(DonwloadUi)
        self.songsScrollArea.setObjectName(u"songsScrollArea")
        self.songsScrollArea.setWidgetResizable(True)
        self.songsScrollAreaWidgetContents = QWidget()
        self.songsScrollAreaWidgetContents.setObjectName(u"songsScrollAreaWidgetContents")
        self.songsScrollAreaWidgetContents.setGeometry(QRect(0, 0, 626, 669))
        self.songsScrollAreaVerticalLayout = QVBoxLayout(self.songsScrollAreaWidgetContents)
        self.songsScrollAreaVerticalLayout.setObjectName(u"songsScrollAreaVerticalLayout")
        self.songsScrollArea.setWidget(self.songsScrollAreaWidgetContents)

        self.gridLayout.addWidget(self.songsScrollArea, 0, 0, 1, 1)

        self.logTextEdit = QTextEdit(DonwloadUi)
        self.logTextEdit.setObjectName(u"logTextEdit")

        self.gridLayout.addWidget(self.logTextEdit, 0, 1, 1, 1)

        self.verticalLayout_2 = QVBoxLayout()
        self.verticalLayout_2.setObjectName(u"verticalLayout_2")
        self.progressBar = QProgressBar(DonwloadUi)
        self.progressBar.setObjectName(u"progressBar")
        self.progressBar.setValue(0)

        self.verticalLayout_2.addWidget(self.progressBar)

        self.statusLabel = QLabel(DonwloadUi)
        self.statusLabel.setObjectName(u"statusLabel")
        self.statusLabel.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.verticalLayout_2.addWidget(self.statusLabel)


        self.gridLayout.addLayout(self.verticalLayout_2, 1, 0, 1, 1)


        self.verticalLayout.addLayout(self.gridLayout)


        self.retranslateUi(DonwloadUi)

        QMetaObject.connectSlotsByName(DonwloadUi)
    # setupUi

    def retranslateUi(self, DonwloadUi):
        DonwloadUi.setWindowTitle(QCoreApplication.translate("DonwloadUi", u"Form", None))
        self.checkBox.setText(QCoreApplication.translate("DonwloadUi", u"0/0", None))
        self.selectNotDownloadButton.setText(QCoreApplication.translate("DonwloadUi", u"Select Not Downloaded Only", None))
        self.selectFailedButton.setText(QCoreApplication.translate("DonwloadUi", u"Select Failed Only", None))
        self.previousButton.setText(QCoreApplication.translate("DonwloadUi", u"Previous", None))
        self.startButton.setText(QCoreApplication.translate("DonwloadUi", u"Download", None))
        self.statusLabel.setText(QCoreApplication.translate("DonwloadUi", u"Ready to Fetch MetaData", None))
    # retranslateUi

