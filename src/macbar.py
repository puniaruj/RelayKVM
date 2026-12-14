# Copyright (C) 2026 Aruj Punia
# SPDX-License-Identifier: GPL-3.0-only
"""Cocoa status item accepting file URLs directly from Finder."""
import objc
import AppKit as A
from PySide6.QtCore import QBuffer,QIODevice,QTimer
from glass import status_icon


class RelayDropView(A.NSView):
    def mouseDown_(self,event):
        self.owner.mini.toggle_panel()

    def rightMouseDown_(self,event):
        self.owner.mini.toggle_panel()

    @objc.typedSelector(b"Q@:@")
    def draggingEntered_(self,sender):
        if not self.owner.online:
            return A.NSDragOperationNone
        return A.NSDragOperationCopy

    @objc.typedSelector(objc._C_NSBOOL+b"@:@")
    def prepareForDragOperation_(self,sender):
        return self.owner.online

    @objc.typedSelector(objc._C_NSBOOL+b"@:@")
    def performDragOperation_(self,sender):
        urls = sender.draggingPasteboard().readObjectsForClasses_options_(
            [A.NSURL],{A.NSPasteboardURLReadingFileURLsOnlyKey:True})
        items = [str(url.path()) for url in (urls or []) if url.isFileURL()]
        if not items or not self.owner.online:
            return False
        self.owner.send_files(items)
        if not self.owner.mini.isVisible():
            QTimer.singleShot(0,self.owner.mini.toggle_panel)
        return True


class MacBar:
    def __init__(self,owner):
        self.item = A.NSStatusBar.systemStatusBar().statusItemWithLength_(28.0)
        button = self.item.button()
        self.hit = RelayDropView.alloc().initWithFrame_(button.bounds())
        self.hit.owner = owner
        self.hit.setAutoresizingMask_(A.NSViewWidthSizable|A.NSViewHeightSizable)
        self.hit.registerForDraggedTypes_([A.NSPasteboardTypeFileURL])
        button.addSubview_(self.hit)
        button.setToolTip_("Relay · Click to open or drop files here")
        self.state(False)

    def state(self,active):
        buf = QBuffer()
        buf.open(QIODevice.WriteOnly)
        status_icon(active).pixmap(64,64).save(buf,"PNG")
        raw = bytes(buf.data())
        data = A.NSData.dataWithBytes_length_(raw,len(raw))
        image = A.NSImage.alloc().initWithData_(data)
        image.setSize_((19,19))
        image.setTemplate_(False)
        self.item.button().setImage_(image)

    def close(self):
        A.NSStatusBar.systemStatusBar().removeStatusItem_(self.item)
