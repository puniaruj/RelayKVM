# Copyright (C) 2026 Aruj Punia
# SPDX-License-Identifier: GPL-3.0-only
from PySide6.QtCore import Qt, QTimer, QPoint, QUrl
from PySide6.QtWidgets import (QApplication,QWidget,QVBoxLayout,QHBoxLayout,
                                QFileDialog,QPushButton)
from PySide6.QtGui import QCursor,QDesktopServices
from glass import Surface, Devices, label, button, panel, status_icon
import service


def row(layout,*items):
    h = QHBoxLayout()
    h.setSpacing(8)
    for item in items:
        if item is None:
            h.addStretch()
        else:
            h.addWidget(item)
    layout.addLayout(h)


def paths(event):
    return [u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()]


class Drop(QPushButton):
    def __init__(self,owner):
        super().__init__("Drop files here  ·  Browse")
        self.owner = owner
        self.setAcceptDrops(True)
        self.setCursor(Qt.PointingHandCursor)
        self.clicked.connect(self.browse)
        self.highlight(False)

    def highlight(self,active):
        bg = "rgba(70,218,194,66)" if active else "rgba(50,154,174,24)"
        self.setStyleSheet("QPushButton {padding:15px;color:#99f2e0;border:1px dashed #589ba8;"
                           "border-radius:14px;background:"+bg+";} QPushButton:hover {background:rgba(84,207,200,44)}")

    def browse(self):
        if self.owner.online:
            files,_ = QFileDialog.getOpenFileNames(self.owner,"Send files")
            if files:
                self.owner.send_files(files)
        else:
            self.owner.present()

    def dragEnterEvent(self,event):
        if self.owner.online and paths(event):
            self.highlight(True)
            event.setDropAction(Qt.CopyAction)
            event.accept()

    def dragLeaveEvent(self,event):
        self.highlight(False)

    def dropEvent(self,event):
        self.highlight(False)
        if self.owner.online and paths(event):
            event.setDropAction(Qt.CopyAction)
            event.accept()
            self.owner.send_files(paths(event))


class Floating(Surface):
    def __init__(self,owner):
        super().__init__()
        self.owner = owner
        self.setWindowFlags(Qt.Tool|Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedWidth(354)
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(18,16,18,17)
        self.box.setSpacing(10)
        self.setWindowTitle("Relay")

    def reveal(self,anchor=None):
        self.adjustSize()
        screen = QApplication.screenAt(anchor or QCursor.pos()) or QApplication.primaryScreen()
        rect = screen.availableGeometry()
        x = anchor.x()-self.width()//2 if anchor else rect.right()-self.width()-16
        x = max(rect.left()+6,min(x,rect.right()-self.width()-6))
        y = rect.top()+8
        if anchor and anchor.y()>rect.center().y():
            y = rect.bottom()-self.height()-8
        self.move(x,y)
        self.show()
        self.raise_()
        self.activateWindow()


class Mini(Floating):
    def __init__(self,owner):
        super().__init__(owner)
        self.logo = label("")
        row(self.box,self.logo,label("Relay","heading"),None,button("Open Relay",self.full,"link"),
            button("×",self.hide,"chrome"))
        details = panel(self.box)
        self.devices = Devices()
        details.addWidget(self.devices)
        self.status = label("","state")
        self.status.setAlignment(Qt.AlignCenter)
        self.status.setWordWrap(True)
        details.addWidget(self.status)
        self.drop = Drop(owner)
        self.box.addWidget(self.drop)
        self.note = label("")
        self.note.setAlignment(Qt.AlignCenter)
        self.box.addWidget(self.note)
        self.connect_btn = button("",self.toggle_session,"role")
        self.settings = button("Settings",self.open_settings)
        row(self.box,self.connect_btn,self.settings)
        self.refresh_timer = QTimer(self)
        self.refresh_timer.timeout.connect(self.refresh)
    def showEvent(self,event):
        super().showEvent(event)
        self.refresh_timer.start(250)

    def hideEvent(self,event):
        self.refresh_timer.stop()
        super().hideEvent(event)

    def refresh(self):
        app = self.owner
        self.logo.setPixmap(status_icon(app.online).pixmap(24,24))
        self.devices.server = app.server
        self.devices.active = app.devices.active
        self.devices.update()
        self.status.setText(app.status.text())
        self.connect_btn.setText(app.action.text())
        self.connect_btn.setEnabled(app.action.isEnabled())
        self.settings.setText("Update available" if app.next_update else "Settings")
        self.drop.setEnabled(app.online)
        self.drop.setText("Drop files here  ·  Browse" if app.online else "Connect to send files")
        note = app.transfer.toolTip() or ("Send to "+service.REMOTE if app.online else
                          "Receiver" if app.server else "Sender")
        self.note.setText(self.note.fontMetrics().elidedText(note,Qt.ElideMiddle,306))
        self.note.setToolTip(note)

    def toggle_session(self):
        if not self.owner.session and not self.owner.address.currentText():
            self.full()
        else:
            self.owner.toggle()
            self.refresh()

    def full(self):
        self.hide()
        self.owner.present()

    def open_settings(self):
        self.hide()
        self.owner.present(1)

    def toggle_panel(self):
        if self.isVisible():
            self.hide()
        else:
            self.refresh()
            self.reveal(QCursor.pos())

    def changeEvent(self,event):
        from PySide6.QtCore import QEvent
        if event.type()==QEvent.ActivationChange and self.isVisible() and not self.isActiveWindow():
            self.hide()
        super().changeEvent(event)


class Request(Floating):
    def __init__(self,owner):
        super().__init__(owner)
        self.token = None
        row(self.box,label("Incoming file","heading"),None,label("From "+service.REMOTE))
        details = panel(self.box)
        self.filename = label("","caption")
        self.filename.setWordWrap(True)
        details.addWidget(self.filename)
        self.size = label("")
        details.addWidget(self.size)
        self.note = label("")
        self.note.setWordWrap(True)
        self.box.addWidget(self.note)
        row(self.box,button("Decline",lambda:self.reply(False)),
            button("Accept",lambda:self.reply(True),"primary"))

    def ask(self,token,name,size,copied):
        self.token = token
        self.filename.setText(name)
        self.size.setText(f"{size:,} bytes")
        text = "Save to Downloads / Relay."
        if copied and self.owner.clipboard:
            text += " The file will also be ready to paste."
        self.note.setText(text)
        self.reveal()

    def reply(self,yes):
        from PySide6.QtCore import QStandardPaths
        from pathlib import Path
        folder = QStandardPaths.writableLocation(QStandardPaths.DownloadLocation)
        if self.token and self.owner.online and self.owner.channel:
            self.owner.channel.files.decide(self.token,Path(folder)/"Relay" if yes and folder else None)
        self.dismiss()

    def dismiss(self):
        self.token = None
        self.hide()

    def closeEvent(self,event):
        self.reply(False)
        event.accept()

    def keyPressEvent(self,event):
        if event.key()==Qt.Key_Escape:
            self.reply(False)
        else:
            super().keyPressEvent(event)
