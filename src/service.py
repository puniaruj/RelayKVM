# Copyright (C) 2026 Aruj Punia
# SPDX-License-Identifier: GPL-3.0-only
import subprocess, re, socket, link, threading, ssl, sys
WIN = sys.platform=="win32"
LOCAL,REMOTE = ("Windows","Mac") if WIN else ("Mac","Windows")

class Wake:
    def __init__(self):
        self.reader,self.writer = socket.socketpair()
        self.writer.setblocking(False)

    def signal(self):
        try:
            self.writer.send(b"x")
        except OSError:
            pass  # The queue is already signalled or the session ended.

    def close(self):
        self.reader.close()
        self.writer.close()

def connect(ip,password,stop,report):
    if WIN:
        from controller import Control
    else:
        from reverse import MacSender as Control
    ctx = link.context(False,password)
    with socket.create_connection((link.private(ip),link.PORT),4) as raw:
        with link.secure(raw,ctx,False) as s:
            if stop.is_set():
                return
            control = Control(stop,report)
            control.wake = stop.wake.signal
            worker = threading.Thread(target=control.run,daemon=True)
            worker.start()
            try:
                if not control.ready.wait(5):
                    raise RuntimeError("Input capture did not start. Check permissions.")
                if control.error:
                    raise control.error
                report(LOCAL+" active   /   F8 to switch")
                link.pump(s,stop,lambda *args:None,control.drain,stop.channel,stop.wake.reader)
            finally:
                stop.set()
                worker.join(1)

def run(ip,password,cancel,report,server,retry,clipboard=None):
    delay = 2
    while not cancel.is_set():
        class Session(threading.Event):
            channel = clipboard
            def is_set(self):
                return cancel.is_set() or super().is_set()
        def progress(message):
            nonlocal delay
            delay = 2
            report(message)
        session = Session()
        session.wake = Wake()
        if clipboard:
            clipboard.wake = session.wake.signal
            clipboard.files.wake = session.wake.signal
        try:
            (receive if server else connect)(ip,password,session,progress)
            reason = "Disconnected"
        except ssl.SSLError:
            reason = "Check your code and both app versions"
        except (PermissionError,RuntimeError,ValueError) as exc:
            report(str(exc))
            return
        except OSError:
            reason = "Check the local address" if server else REMOTE+" unavailable"
        finally:
            session.wake.close()
            if clipboard:
                clipboard.reset()
        if cancel.is_set():
            return
        if not retry:
            report(reason)
            return
        report(f"{reason} · Retrying in {delay}s")
        cancel.wait(delay)
        delay = min(delay*2,30)
def addresses():
    result = []
    from PySide6.QtNetwork import QNetworkInterface
    for addr in QNetworkInterface.allAddresses():
        ip = addr.toString()
        try:
            if not ip.startswith("127.") and link.private(ip):
                result.append(ip)
        except ValueError:
            pass
    return list(dict.fromkeys(result))

def receive(ip,password,stop,report):
    if WIN:
        from reverse import Windows as Receiver
    else:
        from receiver import Mac as Receiver
    mac = Receiver()
    ctx = link.context(True,password)
    with socket.socket() as listener:
        if WIN:
            listener.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        else:
            listener.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        listener.bind((link.private(ip),link.PORT))
        listener.listen(2)
        listener.settimeout(.3)
        report("Waiting for "+REMOTE+" to pair…")
        failures = 0
        while not stop.is_set():
            try:
                raw,peer = listener.accept()
            except socket.timeout:
                continue
            with raw:
                try:
                    link.private(peer[0])
                    s = link.secure(raw,ctx,True)
                except (OSError,ValueError):
                    report("Pairing failed. Check the code and retry.")
                    failures = min(failures+1,5)
                    for _ in range(2**failures):
                        if stop.is_set():
                            return
                        stop.wait(.25)
                    continue
                with s:
                    listener.close()
                    report(REMOTE+" active   /   "+peer[0])
                    def handle(op,a,b):
                        mac.handle(op,a,b)
                        if op==b"S":
                            report((LOCAL if a else REMOTE)+" active   /   "+peer[0])
                    try:
                        link.pump(s,stop,handle,channel=stop.channel,wake=stop.wake.reader)
                    finally:
                        mac.reset()
                return

