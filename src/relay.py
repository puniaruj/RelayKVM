# Copyright (C) 2026 Aruj Punia
# SPDX-License-Identifier: GPL-3.0-only
"""Relay desktop and tray. All network work runs outside the Qt event loop."""
from pathlib import Path
import sys
import threading
from PySide6.QtWidgets import (QApplication,QHBoxLayout,QVBoxLayout,QMenu,
    QSystemTrayIcon,QLineEdit,QComboBox,QStackedWidget,QWidget,QCheckBox,QMessageBox)
from PySide6.QtGui import QIcon,QDesktopServices
from PySide6.QtCore import Qt,QTimer,Signal,QUrl,QLockFile,QSettings
from quick import Mini, Request, Drop
import link, service, preferences as prefs, updates, sharing
from glass import Surface, Devices, label, button, panel, STYLE, Toggle, status_icon

WIN = prefs.WIN
SMOKE = "--smoke-test" in sys.argv
APP = Path(__file__).with_name("relay.png") if getattr(sys, "frozen", False) else Path(__file__).resolve().parents[1] / "relay.png"


def row(layout,*widgets):
    h = QHBoxLayout()
    h.setSpacing(7)
    for w in widgets:
        if w is None:
            h.addStretch()
        else:
            h.addWidget(w)
    layout.addLayout(h)


class Relay(Surface):
    event_ready = Signal(str,object)

    def __init__(self):
        super().__init__()
        self.setWindowFlag(Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowTitle("Relay")
        self.setWindowIcon(QIcon(str(APP)))
        self.setFixedWidth(504)
        self.session = self.next_update = self.prepared = None
        self.busy = self.quitting = self.persisted = False
        self.server = not WIN
        self.online = False
        self.options = QSettings(str(prefs.HOME/"options.ini"),QSettings.IniFormat)
        self.macbar = None
        self.background_check = False
        self.notified = None
        self.clipboard = self.channel = None
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.sync)
        self.event_ready.connect(self.process)
        main = QVBoxLayout(self)
        main.setContentsMargins(23,18,23,14)
        main.setSpacing(12)
        self.tabs = []
        self.pages = QStackedWidget()
        for i,title in enumerate(("Connection","Settings")):
            b = button(title,lambda checked=False,n=i:self.tab(n),"nav")
            b.setCheckable(True)
            self.tabs.append(b)
        logo = label("")
        logo.setPixmap(QIcon(str(APP)).pixmap(32,32))
        row(main,logo,label("Relay","brand"),None,*self.tabs,
            button("−",self.showMinimized,"chrome"),button("×",self.close,"chrome"))
        main.addWidget(self.pages)
        connect,settings = QWidget(),QWidget()
        self.pages.addWidget(connect)
        self.pages.addWidget(settings)
        self.tab(0)
        layout = QVBoxLayout(connect)
        layout.setContentsMargins(0,0,0,0)
        layout.setSpacing(14)
        top = panel(layout)
        self.devices = Devices()
        top.addWidget(self.devices)
        self.status = label("Ready to connect" if WIN else "Receiver off","state")
        self.status.setAlignment(Qt.AlignCenter)
        self.status.setWordWrap(True)
        self.status.setMinimumHeight(36)
        top.addWidget(self.status)
        self.send_mode = button("Sender",lambda:self.role(False),"role")
        self.recv_mode = button("Receiver",lambda:self.role(True),"role")
        for item in (self.send_mode,self.recv_mode):
            item.setCheckable(True)
        row(top,self.send_mode,self.recv_mode)
        form = panel(layout)
        self.address_label = label("","caption")
        self.refresh = button("Refresh",lambda:self.role(True),"link")
        row(form,self.address_label,None,self.refresh)
        self.address = QComboBox()
        self.address.setEditable(True)
        self.address.setInsertPolicy(QComboBox.NoInsert)
        self.address.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.address.lineEdit().setPlaceholderText("Wi-Fi or Tailscale IPv4")
        form.addWidget(self.address)
        self.code = QLineEdit()
        self.code.setPlaceholderText("Enter the same code on both computers")
        self.code.setEchoMode(QLineEdit.Password)
        self.code.setMaxLength(2147483647)
        self.eye = button("Show",self.reveal,"link")
        self.gen = button("Generate",self.generate,"link")
        self.copy = button("Copy",self.copy_code,"link")
        row(form,label("Pairing code","caption"),None,self.gen,self.eye,self.copy)
        form.addWidget(self.code)
        self.action = button("Connect" if WIN else "Start receiver",self.toggle,"primary")
        form.addSpacing(3)
        form.addWidget(self.action)
        self.drop = Drop(self)
        self.drop.setVisible(False)
        form.addWidget(self.drop)
        self.transfer = label("")
        self.transfer.setVisible(False)
        form.addWidget(self.transfer)
        self.hint = label("")
        self.hint.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.hint)
        layout.addStretch()
        layout = QVBoxLayout(settings)
        layout.setContentsMargins(0,0,0,0)
        layout.setSpacing(14)
        options = panel(layout)
        options.addWidget(label("Pairing & startup","heading"))
        self.remember = Toggle("Remember pairing on this computer")
        self.remember.setChecked(True)
        self.auto = Toggle("Reconnect automatically")
        self.auto.setChecked(True)
        self.login = Toggle("Open Relay at login")
        self.share = Toggle("Share text and images both ways")
        self.copied = Toggle("Offer files copied in Finder or Explorer")
        self.copied.setChecked(self.options.value("copied",False,type=bool))
        self.copied.clicked.connect(lambda on:self.options.setValue("copied",on))
        for w in (self.remember,self.auto,self.login,self.share,self.copied):
            options.addWidget(w)
        warning = label("Enable clipboard sharing on both devices before offering copied files. Copied passwords may also sync.")
        warning.setWordWrap(True)
        options.addWidget(warning)
        self.forget = button("Forget pairing",self.forget_pair)
        options.addWidget(self.forget)
        if not WIN:
            options.addWidget(button("Open Accessibility settings",lambda:QDesktopServices.openUrl(
                QUrl("x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility"))))
        version = panel(layout)
        row(version,label("Software updates","heading"),None,label("v"+updates.VERSION))
        self.automatic = Toggle("Check for updates automatically")
        self.automatic.setChecked(self.options.value("automatic",True,type=bool))
        version.addWidget(self.automatic)
        self.notice = label("Check GitHub for a newer version of Relay.")
        self.notice.setWordWrap(True)
        version.addWidget(self.notice)
        self.check = button("Check for updates",self.update_click,"primary")
        version.addWidget(self.check)
        layout.addStretch()
        self.footer = label("Windows controller" if WIN else "Mac receiver")
        row(main,self.footer,None,button("Quit Relay",self.quit_app,"link"))
        self.tray = QSystemTrayIcon(status_icon(False),self)
        self.menu = QMenu()
        self.tray_status = self.menu.addAction("Relay")
        self.tray_status.setEnabled(False)
        self.menu.addAction("Open Relay",lambda:self.present())
        self.menu.addAction("Settings",lambda:self.present(1))
        self.legal = button("Licences and notices",self.open_notices,"link")
        version.addWidget(self.legal)
        self.copy_action = self.menu.addAction("Copy pairing code",self.copy_code)
        self.switch = self.menu.addAction(self.action.text(),self.toggle)
        self.menu.addSeparator()
        self.menu.addAction("Quit Relay",self.quit_app)
        self.mini = Mini(self)
        self.request = Request(self)
        self.menu.addAction("Send files…",self.drop.browse)
        self.menu.addAction("Quick panel",self.mini.toggle_panel)
        if WIN:
            self.tray.setContextMenu(self.menu)
        self.role(self.server)
        self.tray.activated.connect(lambda r:self.mini.toggle_panel() if r==QSystemTrayIcon.Trigger else None)
        self.tray.messageClicked.connect(self.open_notice)
        if not WIN:
            from macbar import MacBar
            self.macbar = MacBar(self)
        self.update_timer = QTimer(self)
        self.update_timer.setInterval(12*60*60*1000)
        self.update_timer.timeout.connect(self.check_background)
        self.automatic.clicked.connect(self.choose_updates)
        if not SMOKE:
            if not self.macbar:
                self.tray.show()
            self.restore()
            if self.automatic.isChecked():
                self.update_timer.start()
                QTimer.singleShot(7000,self.check_background)
        self.login.clicked.connect(self.change_login)
        self.remember.clicked.connect(self.change_memory)
        self.auto.clicked.connect(self.change_auto)
        self.share.clicked.connect(self.change_sharing)
        self.share.toggled.connect(self.copied.setEnabled)
        self.copied.setEnabled(self.share.isChecked())
        self.adjustSize()

    def open_notices(self):
        from PySide6.QtWidgets import QDialog,QPlainTextEdit
        doc = APP.with_name("THIRD-PARTY.txt")
        dialog = QDialog(self)
        dialog.setWindowTitle("Licences and notices")
        dialog.resize(660,510)
        layout = QVBoxLayout(dialog)
        view = QPlainTextEdit()
        view.setReadOnly(True)
        view.setStyleSheet("background:#142039;color:#eef5ff")
        view.setPlainText(doc.read_text(encoding="utf8") if doc.exists() else "Run python build.py to collect notices.")
        layout.addWidget(view)
        dialog.exec()
        dialog.deleteLater()

    def open_notice(self):
        if self.request.token:
            self.request.reveal()
        else:
            self.present(1 if self.next_update else 0)

    def choose_updates(self,on):
        self.options.setValue("automatic",on)
        if on:
            self.update_timer.start()
            self.check_background()
        else:
            self.update_timer.stop()

    def check_background(self):
        if self.automatic.isChecked() and not self.busy and not self.next_update and not self.quitting:
            self.background_check = True
            self.update_click()

    def send_files(self,files):
        if self.online and self.channel:
            self.channel.files.offer(files)
            self.show_transfer("Preparing transfer…")

    def show_transfer(self,message):
        self.transfer.setText(self.transfer.fontMetrics().elidedText(message,Qt.ElideMiddle,386))
        self.transfer.setToolTip(message)
        self.transfer.setVisible(bool(message))
        self.adjustSize()

    def role(self,server):
        if self.session:
            return
        self.server = server
        self.send_mode.setChecked(not server)
        self.recv_mode.setChecked(server)
        self.devices.server = server
        self.devices.update()
        self.address.clear()
        if server:
            self.address.addItems(service.addresses())
            if not self.code.text():
                self.generate()
        else:
            if self.persisted:
                stored = prefs.load()
                if not stored.get("receiver",not WIN):
                    self.address.setCurrentText(stored["address"])
            elif self.code.echoMode()==QLineEdit.Normal:
                self.code.clear()
        self.address_label.setText("This computer’s address" if server else "Receiver address")
        self.refresh.setVisible(server)
        self.gen.setVisible(server)
        self.copy.setVisible(server)
        self.copy_action.setVisible(server)
        self.footer.setText(service.LOCAL+"  /  "+("Receiver" if server else "Sender"))
        self.hint.setText("Use F8 on the sender to switch control" if server else
                          "F8   Switch computers      ·      Ctrl + Esc   Return to "+service.LOCAL)
        self.status.setText("Receive from "+service.REMOTE if server else "Control "+service.REMOTE)
        self.controls(False)

    def change_sharing(self,on):
        if self.persisted:
            try:
                data = prefs.load()
                prefs.save(data["address"],data["reconnect"],data.get("receiver",not WIN),on)
            except Exception:
                self.share.setChecked(not on)
                QMessageBox.warning(self,"Relay","Could not save clipboard preferences.")

    def sync(self):
        if self.online and self.clipboard and self.channel:
            self.clipboard.read(self.channel,self.code.text(),self.copied.isChecked())

    def connection(self,active):
        if self.online==active:
            return
        self.online = active
        if self.macbar:
            self.macbar.state(active)
        self.drop.setVisible(active)
        if not active:
            self.request.dismiss()
            self.show_transfer("")
        self.adjustSize()
        self.tray.setIcon(status_icon(active))
        self.footer.setText(service.LOCAL+"  /  "+("Receiver" if self.server else "Sender")+
                            ("  ·  Connected" if active else ""))
        if self.clipboard and active:
            self.clipboard.skip()
            self.timer.start(130)
        else:
            self.timer.stop()

    def tab(self,n):
        self.pages.setCurrentIndex(n)
        for i,b in enumerate(self.tabs):
            b.setChecked(i==n)

    def present(self,n=0):
        self.tab(int(n))
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def closeEvent(self,event):
        event.ignore()
        if self.macbar or self.tray.isSystemTrayAvailable():
            self.hide()
        else:
            self.showMinimized()

    def restore(self):
        try:
            self.login.setChecked(prefs.startup())
            data = prefs.load()
            if data:
                self.role(data.get("receiver",not WIN))
                self.share.setChecked(data.get("sharing",False))
                self.address.setCurrentText(data["address"])
                self.auto.setChecked(data["reconnect"])
                key = prefs.vault().get_password(prefs.SERVICE,prefs.ACCOUNT)
                if key:
                    self.code.setText(key)
                    self.code.setEchoMode(QLineEdit.Password)
                    self.eye.setText("Show")
                    self.persisted = True
                    if self.auto.isChecked():
                        QTimer.singleShot(0,self.toggle)
                    return
            if self.server:
                self.generate()
        except Exception:
            self.status.setText("Could not restore pairing. Check access to your credential store.")

    def change_login(self,on):
        try:
            prefs.startup(on)
        except Exception as exc:
            self.login.setChecked(not on)
            QMessageBox.warning(self,"Login setting",str(exc))

    def change_auto(self,on):
        if self.persisted:
            try:
                data = prefs.load()
                prefs.save(data["address"],on,data.get("receiver",not WIN),self.share.isChecked())
            except Exception:
                self.auto.setChecked(not on)
                QMessageBox.warning(self,"Relay","Could not save your preference.")

    def change_memory(self,on):
        if not on and self.persisted:
            if not self.forget_pair():
                self.remember.setChecked(True)
                return
        self.auto.setEnabled(on)
        self.auto.setChecked(on)

    def forget_pair(self):
        if QMessageBox.question(self,"Forget pairing?","Remove the saved address and code on this computer?") != QMessageBox.Yes:
            return False
        try:
            prefs.forget()
        except Exception:
            QMessageBox.warning(self,"Relay","Could not remove the saved pairing.")
            return False
        self.persisted = False
        self.code.clear()
        if not self.server:
            self.address.setCurrentText("")
        else:
            self.generate()
        self.status.setText("Pairing forgotten")
        return True

    def generate(self):
        self.code.setText(link.code())
        self.code.setEchoMode(QLineEdit.Normal)
        self.eye.setText("Hide")

    def reveal(self):
        show = self.code.echoMode()==QLineEdit.Password
        self.code.setEchoMode(QLineEdit.Normal if show else QLineEdit.Password)
        self.eye.setText("Hide" if show else "Show")

    def copy_code(self):
        value = self.code.text()
        if value:
            clip = QApplication.clipboard()
            clip.setText(value)
            self.copy.setText("Copied")
            QTimer.singleShot(1800,lambda:self.copy.setText("Copy"))
            QTimer.singleShot(60000,lambda:clip.clear() if clip.text()==value else None)

    def controls(self,running):
        for w in (self.code,self.address,self.gen,self.auto,self.remember,self.forget,
                  self.share,self.refresh,self.send_mode,self.recv_mode):
            w.setEnabled(not running)
        self.auto.setEnabled(not running and self.remember.isChecked())
        self.action.setEnabled(True)
        text = (("Stop receiver" if self.server else "Disconnect") if running else
                ("Start receiver" if self.server else "Connect"))
        self.action.setText(text)
        self.switch.setText(text)
        self.switch.setEnabled(True)

    def toggle(self):
        if self.session:
            self.session.set()
            self.action.setEnabled(False)
            self.switch.setEnabled(False)
            return
        try:
            ip = link.private(self.address.currentText().strip())
            password = link.validate(self.code.text())
        except ValueError as exc:
            self.present()
            self.status.setText(str(exc))
            return
        self.saved_this_time = False
        self.clipboard = sharing.Clipboard() if self.share.isChecked() else None
        channel = self.channel = sharing.Channel(self.share.isChecked(),
            lambda kind,data:self.event_ready.emit("clip",(channel,kind,data)),
            lambda kind,data:self.event_ready.emit("file",(channel,kind,data)))
        self.session = stop = threading.Event()
        self.controls(True)
        self.status.setText("Starting receiver…" if self.server else "Connecting…")
        retry = self.auto.isChecked()
        def worker():
            try:
                service.run(ip,password,stop,lambda msg:self.event_ready.emit("state",msg),self.server,retry,channel)
            except Exception as exc:
                self.event_ready.emit("state",str(exc))
            finally:
                self.event_ready.emit("end",stop.is_set())
        threading.Thread(target=worker,daemon=True).start()

    def process(self,kind,value):
        if kind=="file":
            channel,typ,data = value
            if channel is not self.channel or not self.online or self.session.is_set():
                return
            if typ=="request":
                self.mini.hide()
                self.request.ask(*data)
                if WIN:
                    self.tray.showMessage("Incoming file from "+service.REMOTE,"Accept or decline in Relay")
            elif typ=="dismiss" and data==self.request.token:
                self.request.dismiss()
            elif typ=="progress":
                self.show_transfer(data)
            elif typ=="saved":
                path,copied = data
                if copied and self.clipboard:
                    self.clipboard.write("file",path)
                self.show_transfer("Saved in Downloads / Relay · "+path.name)
                if WIN:
                    self.tray.showMessage("File received","Saved in Downloads / Relay")
                elif not self.isVisible() and not self.mini.isVisible():
                    self.mini.toggle_panel()
            return
        if kind=="clip":
            channel,typ,data = value
            if channel is self.channel and self.online and self.clipboard and not self.session.is_set():
                self.clipboard.write(typ,data)
            return
        if kind=="state":
            self.status.setText(value)
            self.tray_status.setText(value)
            self.tray.setToolTip(value)
            active = value.startswith(("Mac active","Windows active","Paired with"))
            if value.startswith("Release modifiers"):
                return
            self.connection(active)
            self.devices.active = ("Mac" if value.startswith("Mac") else "Windows") if active else ""
            self.devices.update()
            if active or value.startswith("Waiting for "):
                if self.remember.isChecked() and not self.saved_this_time:
                    self.saved_this_time = True
                    try:
                        prefs.remember(self.address.currentText().strip(),self.code.text(),self.auto.isChecked(),
                                       self.server,self.share.isChecked())
                        self.persisted = True
                    except Exception:
                        self.footer.setText("Couldn’t save to credential store")
                if active:
                    self.code.setEchoMode(QLineEdit.Password)
                    self.eye.setText("Show")
        elif kind=="end":
            self.connection(False)
            self.clipboard = self.channel = None
            self.session = None
            self.controls(False)
            self.devices.active = ""
            self.devices.update()
            self.tray_status.setText("Disconnected")
            self.tray.setToolTip("Relay")
            if value:
                self.status.setText("Disconnected")
            if self.quitting:
                self.quit_app()
        elif kind=="progress":
            self.notice.setText(value)
        elif kind=="prepared":
            self.prepared = value
            self.busy = False
            self.quit_app()
        else:
            self.busy = False
            automatic,self.background_check = self.background_check,False
            self.check.setEnabled(True)
            self.next_update = value if kind=="found" else None
            self.check.setText("Open installer" if self.next_update else "Check for updates")
            if kind=="error":
                self.notice.setText(value)
            elif value:
                self.notice.setText(f"Relay {value[0]} is available. Installing will end this session.")
                self.tabs[1].setText("Settings •")
                if automatic and self.notified!=value[0]:
                    self.notified = value[0]
                    if WIN:
                        self.tray.showMessage("Relay "+value[0]+" available","Install from Settings.")
                    elif self.macbar:
                        self.macbar.item.button().setTitle_(" •")
            else:
                self.notice.setText("Relay is up to date.")

    def update_click(self):
        self.busy = True
        self.check.setEnabled(False)
        self.notice.setText("Checking GitHub…" if not self.next_update else "Starting download…")
        def task():
            try:
                if self.next_update:
                    staged = updates.prepare(self.next_update,lambda m:self.event_ready.emit("progress",m))
                    self.event_ready.emit("prepared",staged)
                else:
                    self.event_ready.emit("found",updates.latest())
            except Exception as exc:
                self.event_ready.emit("error","Update stopped. "+str(exc)[:125])
        threading.Thread(target=task,daemon=True).start()

    def quit_app(self):
        if self.busy and not self.background_check:
            self.present(1)
            self.notice.setText("Wait for the update check or download to finish.")
            return
        self.quitting = True
        if self.session:
            self.session.set()
            return
        if self.prepared:
            try:
                updates.install(self.prepared)
            except Exception as exc:
                self.quitting = False
                self.prepared = None
                self.process("error",str(exc))
                return
        self.tray.hide()
        if self.macbar:
            self.macbar.close()
        QApplication.quit()


if __name__=="__main__":
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    if not SMOKE:
        prefs.HOME.mkdir(parents=True,exist_ok=True)
        lock = QLockFile(str(prefs.HOME/"relay.lock"))
        lock.setStaleLockTime(0)
        if not lock.tryLock(50):
            QMessageBox.information(None,"Relay","Relay is already open. Use its tray or menu bar icon.")
            sys.exit()
    ui = Relay()
    if SMOKE:
        if getattr(sys,"frozen",False):
            assert APP.with_name("THIRD-PARTY.txt").is_file()
            if WIN:
                assert updates.INSTALLED == (Path(sys.executable).name=="Relay.exe" and
                                             (Path(sys.executable).parent/"_internal").is_dir())
        prefs.vault()
        link.context(True,link.code())
        ui.grab()
        ui.mini.refresh()
        ui.mini.grab()
        QTimer.singleShot(100,app.quit)
    elif "--background" not in sys.argv or not ui.persisted or not ui.tray.isSystemTrayAvailable():
        ui.show()
    sys.exit(app.exec())
