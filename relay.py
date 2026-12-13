"""Relay desktop and tray. All network work runs outside the Qt event loop."""
from pathlib import Path
import sys
import threading
from PySide6.QtWidgets import (QApplication,QHBoxLayout,QVBoxLayout,QMenu,
    QSystemTrayIcon,QLineEdit,QComboBox,QStackedWidget,QWidget,QCheckBox,QMessageBox)
from PySide6.QtGui import QIcon,QDesktopServices
from PySide6.QtCore import Qt,QTimer,Signal,QUrl,QLockFile
import link, service, preferences as prefs, updates
from glass import Surface, Devices, label, button, panel, STYLE, Toggle

WIN = prefs.WIN
SMOKE = "--smoke-test" in sys.argv
APP = Path(__file__).with_name("relay.png")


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
        self.setWindowTitle("Relay")
        self.setWindowIcon(QIcon(str(APP)))
        self.setFixedWidth(504)
        self.session = self.next_update = self.prepared = None
        self.busy = self.quitting = self.persisted = False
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
        row(main,logo,label("Relay","brand"),None,*self.tabs)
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
        form = panel(layout)
        form.addWidget(label("Mac address","caption"))
        self.address = QComboBox()
        self.address.setEditable(True)
        self.address.setInsertPolicy(QComboBox.NoInsert)
        self.address.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.address.lineEdit().setPlaceholderText("Wi-Fi or Tailscale IPv4")
        if not WIN:
            self.address.addItems(service.addresses())
        form.addWidget(self.address)
        self.code = QLineEdit()
        self.code.setPlaceholderText("Enter the code from your Mac" if WIN else "12 or more characters")
        self.code.setEchoMode(QLineEdit.Password)
        self.code.setMaxLength(128)
        self.eye = button("Show",self.reveal,"link")
        self.gen = button("Generate",self.generate,"link")
        self.copy = button("Copy",self.copy_code,"link")
        row(form,label("Pairing code","caption"),None,self.gen,self.eye,self.copy)
        self.gen.setVisible(not WIN)
        self.copy.setVisible(not WIN)
        form.addWidget(self.code)
        self.action = button("Connect" if WIN else "Start receiver",self.toggle,"primary")
        form.addSpacing(3)
        form.addWidget(self.action)
        self.hint = label("F8   Switch computers      ·      Ctrl + Esc   Return to Windows")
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
        for w in (self.remember,self.auto,self.login):
            options.addWidget(w)
        self.forget = button("Forget pairing",self.forget_pair)
        options.addWidget(self.forget)
        if not WIN:
            options.addWidget(button("Open Accessibility settings",lambda:QDesktopServices.openUrl(
                QUrl("x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility"))))
        version = panel(layout)
        row(version,label("Software updates","heading"),None,label("v"+updates.VERSION))
        self.notice = label("Check GitHub for a newer version of Relay.")
        self.notice.setWordWrap(True)
        version.addWidget(self.notice)
        self.check = button("Check for updates",self.update_click,"primary")
        version.addWidget(self.check)
        layout.addStretch()
        self.footer = label("Windows controller" if WIN else "Mac receiver")
        row(main,self.footer,None,button("Quit Relay",self.quit_app,"link"))
        self.tray = QSystemTrayIcon(self.windowIcon(),self)
        self.menu = QMenu()
        self.tray_status = self.menu.addAction("Relay")
        self.tray_status.setEnabled(False)
        self.menu.addAction("Open Relay",lambda:self.present())
        self.menu.addAction("Settings",lambda:self.present(1))
        if not WIN:
            self.menu.addAction("Copy pairing code",self.copy_code)
        self.switch = self.menu.addAction(self.action.text(),self.toggle)
        self.menu.addSeparator()
        self.menu.addAction("Quit Relay",self.quit_app)
        self.tray.setContextMenu(self.menu)
        if WIN:
            self.tray.activated.connect(lambda r:self.present() if r==QSystemTrayIcon.Trigger else None)
        if not SMOKE:
            self.tray.show()
            self.restore()
        self.login.clicked.connect(self.change_login)
        self.remember.clicked.connect(self.change_memory)
        self.auto.clicked.connect(self.change_auto)
        self.adjustSize()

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
        if self.tray.isSystemTrayAvailable():
            self.hide()
        else:
            self.showMinimized()

    def restore(self):
        try:
            self.login.setChecked(prefs.startup())
            data = prefs.load()
            if data:
                self.address.setCurrentText(data["address"])
                self.auto.setChecked(data["reconnect"])
                key = prefs.vault().get_password(prefs.SERVICE,prefs.ACCOUNT)
                if key:
                    self.code.setText(key)
                    self.persisted = True
                    if self.auto.isChecked():
                        QTimer.singleShot(0,self.toggle)
                    return
            if not WIN:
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
                prefs.save(prefs.load()["address"],on)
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
        if WIN:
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
        for w in (self.code,self.address,self.gen,self.auto,self.remember,self.forget):
            w.setEnabled(not running)
        self.auto.setEnabled(not running and self.remember.isChecked())
        self.action.setEnabled(True)
        text = (("Disconnect" if WIN else "Stop receiver") if running else
                ("Connect" if WIN else "Start receiver"))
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
        self.session = stop = threading.Event()
        self.controls(True)
        self.status.setText("Connecting…" if WIN else "Starting receiver…")
        retry = self.auto.isChecked()
        def worker():
            try:
                service.run(ip,password,stop,lambda msg:self.event_ready.emit("state",msg),not WIN,retry)
            except Exception as exc:
                self.event_ready.emit("state",str(exc))
            finally:
                self.event_ready.emit("end",stop.is_set())
        threading.Thread(target=worker,daemon=True).start()

    def process(self,kind,value):
        if kind=="state":
            self.status.setText(value)
            self.tray_status.setText(value)
            self.tray.setToolTip(value)
            active = value.startswith(("Mac active","Windows active","Paired with"))
            self.devices.active = ("Mac" if value.startswith("Mac") else "Windows") if active else ""
            self.devices.update()
            if active or value.startswith("Waiting for Windows"):
                if self.remember.isChecked() and not self.saved_this_time:
                    self.saved_this_time = True
                    try:
                        prefs.remember(self.address.currentText().strip(),self.code.text(),self.auto.isChecked())
                        self.persisted = True
                    except Exception:
                        self.footer.setText("Couldn’t save to credential store")
                if active:
                    self.code.setEchoMode(QLineEdit.Password)
                    self.eye.setText("Show")
        elif kind=="end":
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
            self.check.setEnabled(True)
            self.next_update = value if kind=="found" else None
            self.check.setText("Install and restart" if self.next_update else "Check for updates")
            if kind=="error":
                self.notice.setText(value)
            elif value:
                self.notice.setText(f"Relay {value[0]} is available. Installing will end this session.")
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
        if self.busy:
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
        prefs.vault()
        link.context(True,link.code())
        ui.grab()
        QTimer.singleShot(100,app.quit)
    elif "--background" not in sys.argv or not ui.persisted or not ui.tray.isSystemTrayAvailable():
        ui.show()
    sys.exit(app.exec())
