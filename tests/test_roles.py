# Copyright (C) 2026 Aruj Punia
# SPDX-License-Identifier: GPL-3.0-only
import ctypes
import socket
import threading
import unittest
from unittest.mock import Mock
import link, reverse, sharing


class RoleTests(unittest.TestCase):
    def test_gui_clipboard_and_indicator(self):
        from PySide6.QtWidgets import QApplication
        from PySide6.QtGui import QImage,QColor
        from PySide6.QtCore import QMimeData
        from glass import status_icon
        app = QApplication.instance() or QApplication([])
        on,off = [status_icon(flag).pixmap(64,64).toImage().pixelColor(32,32)
                  for flag in (True,False)]
        self.assertGreater(on.green()-on.red(),100)
        self.assertLess(off.green()-off.red(),20)
        bridge = sharing.Clipboard.__new__(sharing.Clipboard)
        bridge.sequence = lambda:1
        bridge.last = 0
        bridge.clip = Mock()
        mime = QMimeData()
        img = QImage(64,42,QImage.Format_ARGB32)
        img.fill(QColor("#47d8da"))
        mime.setImageData(img)
        bridge.clip.mimeData.return_value = mime
        bridge.clip.image.return_value = img
        bridge.read(MockChannel := Mock(peer=True),"not-on-clipboard")
        kind,data = MockChannel.offer.call_args.args
        self.assertEqual(kind,"png")
        self.assertTrue(data.startswith(b"\x89PNG"))
        bridge.write(kind,data)
        actual = bridge.clip.setMimeData.call_args.args[0]
        self.assertEqual(actual.imageData().pixelColor(5,5),img.pixelColor(5,5))
        self.assertTrue(actual.hasFormat("application/x-relay-remote"))
        bridge.write("text","こんにちは".encode())
        self.assertEqual(bridge.clip.setMimeData.call_args.args[0].text(),"こんにちは")

    def test_switch_and_shortcuts(self):
        src = reverse.MacSender(threading.Event(),Mock())
        self.assertFalse(src.key(0,True,0))
        src.key(100,True,0)
        src.key(100,False,0)
        for k,down in [(55,True),(8,True),(8,False),(55,False)]:
            src.key(k,down,0)
        self.assertEqual(list(src.queue),[(b"S",1,0),(b"K",29,1),(b"K",46,1),
                                         (b"K",46,0),(b"K",29,0)])
        src.key(59,True,1<<18)
        src.key(53,True,1<<18)
        self.assertFalse(src.remote)
        self.assertEqual(src.queue[-1],(b"S",0,0))

    def test_windows_input(self):
        self.assertEqual(ctypes.sizeof(reverse.Input),40 if ctypes.sizeof(ctypes.c_void_p)==8 else 28)
        target = reverse.Windows()
        target.send = Mock()
        target.handle(b"K",29,1)
        target.send.assert_not_called()
        target.handle(b"S",1,0)
        target.handle(b"K",29,1)
        target.handle(b"B",0,1)
        target.reset()
        self.assertEqual(target.send.call_count,4)
        self.assertFalse(target.keys or target.buttons or target.active)

    def test_reject_disabled_and_oversize(self):
        ch = sharing.Channel(False,Mock())
        ch.peer = True
        ch.offer("text",b"secret")
        self.assertFalse(ch.pending)
        with self.assertRaises(ConnectionError):
            ch.receive(1,b"x")
        ch.enabled = True
        with self.assertRaises(ConnectionError):
            ch.receive(sharing.LIMIT+1,b"x")

    def test_tls_simultaneous_clipboards(self):
        key = "☁"
        stop = threading.Event()
        done = [threading.Event(),threading.Event()]
        errors = []
        messages = [("text","Hello 世界".encode()),("png",bytes(range(256))*1200)]
        with socket.socket() as listener:
            listener.bind(("127.0.0.1",0))
            listener.listen()
            listener.settimeout(5)
            def endpoint(index):
                try:
                    def deliver(kind,data):
                        self.assertEqual((kind,data),messages[1-index])
                        done[index].set()
                    channel = sharing.Channel(True,deliver)
                    sent = False
                    def send():
                        nonlocal sent
                        if channel.peer and not sent:
                            channel.offer(*messages[index])
                            sent = True
                        return b""
                    raw = listener.accept()[0] if index else socket.create_connection(listener.getsockname(),5)
                    with raw,link.secure(raw,link.context(bool(index),key),bool(index)) as s:
                        link.pump(s,stop,lambda *e:None,send,channel)
                except Exception as exc:
                    if not stop.is_set():
                        errors.append(exc)
            workers = [threading.Thread(target=endpoint,args=(i,)) for i in range(2)]
            for t in workers:
                t.start()
            try:
                for flag in done:
                    self.assertTrue(flag.wait(6),errors)
            finally:
                stop.set()
                for t in workers:
                    t.join(6)
            self.assertFalse(errors)
