# Copyright (C) 2026 Aruj Punia
# SPDX-License-Identifier: GPL-3.0-only
"""Clipboard packets share the authenticated stream with input and heartbeat frames."""
import ctypes as C
import sys
import threading
from link import FRAME
from transfers import Transfers

LIMIT = 16 * 1024 * 1024
CHUNK = 16384
PIXELS = 24000000


class Channel:
    def __init__(self,enabled,deliver,notify=lambda *args:None):
        self.enabled = enabled
        self.wake = lambda:None
        self.deliver = deliver
        self.lock = threading.Lock()
        self.files = Transfers(notify)
        self.reset()

    def reset(self):
        self.files.reset()
        with self.lock:
            self.peer = False
            self.announce = True
            self.pending = None
            self.buffer = bytearray()
            self.total = 0

    def offer(self,kind,data):
        if self.enabled and self.peer and 0 < len(data) <= LIMIT:
            with self.lock:
                self.pending = (kind,data,0)
            self.wake()

    def drain(self):
        with self.lock:
            if self.announce:
                self.announce = False
                return FRAME.pack(b"E",int(self.enabled),0)
            if not self.pending or not self.peer:
                return b""
            kind,data,pos = self.pending
            part = data[pos:pos+CHUNK]
            end = pos+len(part)
            self.pending = (kind,data,end) if end < len(data) else None
            total = len(data) if kind=="text" else -len(data)
            return FRAME.pack(b"C",len(part),0 if pos else total)+part

    def receive(self,header,data):
        if not (self.enabled and self.peer):
            raise ConnectionError("Clipboard was not negotiated")
        if header:
            self.total = header
            self.buffer.clear()
        if not 0 < len(self.buffer)+len(data) <= abs(self.total) <= LIMIT:
            raise ConnectionError("Invalid clipboard size")
        self.buffer.extend(data)
        if len(self.buffer)==abs(self.total):
            self.deliver("text" if self.total>0 else "png",bytes(self.buffer))
            self.total = 0
            self.buffer.clear()


def sequence_reader():
    # macOS may not emit Qt clipboard notifications while Relay is hidden.
    if sys.platform=="win32":
        return C.windll.user32.GetClipboardSequenceNumber
    C.CDLL("/System/Library/Frameworks/AppKit.framework/AppKit")
    objc = C.CDLL("/usr/lib/libobjc.A.dylib")
    ptr = C.c_void_p
    for name in ("objc_getClass","sel_registerName"):
        fn = getattr(objc,name)
        fn.restype = ptr
        fn.argtypes = [C.c_char_p]
    send = C.CFUNCTYPE(ptr,ptr,ptr)(("objc_msgSend",objc))
    count = C.CFUNCTYPE(C.c_long,ptr,ptr)(("objc_msgSend",objc))
    board = send(objc.objc_getClass(b"NSPasteboard"),objc.sel_registerName(b"generalPasteboard"))
    selector = objc.sel_registerName(b"changeCount")
    return lambda:count(board,selector)


class Clipboard:
    def __init__(self):
        from PySide6.QtWidgets import QApplication
        self.clip = QApplication.clipboard()
        self.sequence = sequence_reader()
        self.skip()

    def skip(self):
        self.last = self.sequence()

    def read(self,channel,secret,allow_files=False):
        from PySide6.QtCore import QBuffer,QIODevice
        current = self.sequence()
        if current==self.last:
            return
        if not channel.peer:
            self.skip()
            return
        mime = self.clip.mimeData()
        if not mime:
            return
        if not mime.formats():
            return
        self.last = current
        formats = " ".join(mime.formats()).lower()
        if any(tag in formats for tag in ("concealedtype","transienttype","excludeclipboard",
                                          "canincludeinclipboardhistory","x-relay-remote")):
            return
        if mime.hasUrls():
            paths = [url.toLocalFile() for url in mime.urls() if url.isLocalFile()]
            if paths:
                if allow_files:
                    channel.files.offer(paths,True)
                else:
                    channel.files.notify("progress","To offer copied files, enable them in Settings")
                return
        from PySide6.QtGui import QImage
        image = self.clip.image() if mime.hasImage() else QImage()
        if image.isNull():
            for fmt in ("image/png","image/jpeg","image/webp","image/bmp","image/tiff","public.png","public.jpeg"):
                if mime.hasFormat(fmt):
                    image = QImage.fromData(bytes(mime.data(fmt)))
                    if not image.isNull():
                        break
        if not image.isNull():
            if image.width()*image.height()>PIXELS:
                channel.files.notify("progress","Large image · use Send files instead")
                return
            buf = QBuffer()
            buf.open(QIODevice.WriteOnly)
            if image.save(buf,"PNG") and buf.size()<=LIMIT:
                channel.offer("png",bytes(buf.data()))
            else:
                channel.files.notify("progress","Large image · use Send files instead")
        elif mime.hasText() and not mime.hasUrls():
            value = mime.text()
            if value != secret:
                channel.offer("text",value.encode("utf8"))

    def write(self,kind,data):
        from PySide6.QtCore import QMimeData
        from PySide6.QtGui import QImage
        import struct
        mime = QMimeData()
        if kind=="file":
            from PySide6.QtCore import QUrl
            mime.setUrls([QUrl.fromLocalFile(str(data))])
        elif kind=="png":
            if len(data)<24 or data[:8]!=b"\x89PNG\r\n\x1a\n" or data[12:16]!=b"IHDR":
                return
            w,h = struct.unpack_from("!II",data,16)
            if not 0 < w*h <= PIXELS:
                return
            img = QImage.fromData(data,"PNG")
            if img.isNull():
                return
            mime.setImageData(img)
            mime.setData("image/png",data)
        else:
            try:
                mime.setText(data.decode("utf8"))
            except UnicodeError:
                return
        mime.setData("application/x-relay-remote",b"1")
        self.clip.setMimeData(mime)
        self.skip()
