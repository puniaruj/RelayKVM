# Copyright (C) 2026 Aruj Punia
# SPDX-License-Identifier: GPL-3.0-only
import ctypes as C
from ctypes import wintypes as W
import threading, collections
from link import FRAME

U = C.WinDLL("user32",use_last_error=True)
P = C.c_void_p
I = C.c_ssize_t
Callback = C.WINFUNCTYPE(I,C.c_int,W.WPARAM,W.LPARAM)
U.SetWindowsHookExW.argtypes = [C.c_int,Callback,P,W.DWORD]
U.SetWindowsHookExW.restype = P
U.CallNextHookEx.argtypes = [P,C.c_int,W.WPARAM,W.LPARAM]
U.CallNextHookEx.restype = I
U.UnhookWindowsHookEx.argtypes = [P]
U.GetAsyncKeyState.restype = C.c_short

class Keyboard(C.Structure):
    _fields_ = [(n,W.DWORD) for n in ("vk","scan","flags","time")] + [("extra",P)]

class Mouse(C.Structure):
    _fields_ = [("pt",W.POINT),("data",W.DWORD),("flags",W.DWORD),
                ("time",W.DWORD),("extra",P)]

class Control:
    def __init__(self, stop, report):
        self.stop, self.report = stop, report
        self.remote = False
        self.queue = collections.deque()
        self.consumed = set()
        self.held = set()
        self.alt_command = False
        self.forwarded = {}
        self.lock = threading.Lock()
        self.ready = threading.Event()
        self.error = None

    def push(self, op, a=0, b=0):
        with self.lock:
            if len(self.queue) >= 1024:
                self.stop.set()
                return
            if op == b"M" and self.queue and self.queue[-1][0] == op:
                _,x,y = self.queue.pop()
                a,b = a+x,b+y
            self.queue.append((op,a,b))
            if len(self.queue)==1 and hasattr(self,"wake"):
                self.wake()

    def drain(self):
        with self.lock:
            batch,self.queue = self.queue,collections.deque()
        return b"".join(FRAME.pack(*event) for event in batch)

    def key(self,msg,k):
        down = msg in (256,260)
        vk = k.vk
        if vk in self.consumed:
            if not down:
                self.consumed.discard(vk)
            return True
        if down and (vk == 119 or (self.remote and vk == 27 and
                     (162 in self.held or 163 in self.held))):
            self.consumed.add(vk)
            if not self.remote:
                if any(U.GetAsyncKeyState(i)&0x8000 for i in (1,2,4,16,17,18,91,92)):
                    self.report("Release modifiers and buttons, then press F8.")
                    return True
                p = W.POINT()
                U.GetCursorPos(C.byref(p))
                self.origin = p.x,p.y
            else:
                self.consumed.update(self.held)
                self.held.clear()
                self.alt_command = False
                self.forwarded.clear()
            self.remote = not self.remote
            self.push(b"S",int(self.remote))
            self.report("Mac active   /   F8 to return" if self.remote else "Windows active   /   F8 to switch")
            return True
        if self.remote:
            (self.held.add if down else self.held.discard)(vk)
            self.forward(vk,k.scan | ((k.flags & 1)<<8),down)
            return True
        return False

    def forward(self,vk,scan,down):
        # Emit the old receiver's Command scan code for each Command alias.
        # A held Alt becomes Command until release for the whole switcher gesture.
        def change(key,code):
            before = self.forwarded.pop(key,None)
            if before is not None and before != code and before not in self.forwarded.values():
                self.push(b"K",before,0)
            if code is not None:
                if code not in self.forwarded.values() and (before != code or code not in
                        (29,0x15b,56,0x138,42,54)):
                    self.push(b"K",code,1)
                self.forwarded[key] = code
        if down and vk in (9,32) and 164 in self.held and not self.alt_command:
            self.alt_command = True
            change(164,29)
        if vk == 164 and not down:
            self.alt_command = False
        mapped = {91:29,92:29,162:29,163:0x15b,164:29 if self.alt_command else 56}
        change(vk,mapped.get(vk,scan) if down else None)

    def mouse(self,msg,m):
        if not self.remote:
            return False
        if msg == 512:
            dx,dy = m.pt.x-self.origin[0],m.pt.y-self.origin[1]
            if dx or dy:
                self.push(b"M",dx,dy)
        elif msg in (522,526):
            self.push(b"W",int(msg==526),C.c_short(m.data>>16).value)
        elif msg in (513,514,516,517,519,520):
            self.push(b"B",(msg-513)//3,int(msg in (513,516,519)))
        return True

    def run(self):
        hooks = []
        def make(kind,fn):
            @Callback
            def hook(n,msg,addr):
                try:
                    if n==0 and not self.stop.is_set() and fn(msg,kind.from_address(addr)):
                        return 1
                except Exception:
                    self.stop.set()
                return U.CallNextHookEx(None,n,msg,addr)
            return hook
        callbacks = [make(Keyboard,self.key),make(Mouse,self.mouse)]
        try:
            for i,cb in enumerate(callbacks):
                h = U.SetWindowsHookExW(13+i,cb,None,0)
                if not h:
                    raise C.WinError(C.get_last_error())
                hooks.append(h)
            self.ready.set()
            msg = W.MSG()
            while not self.stop.is_set():
                U.MsgWaitForMultipleObjects(0,None,False,50,0x04ff)
                while U.PeekMessageW(C.byref(msg),None,0,0,1):
                    U.TranslateMessage(C.byref(msg))
                    U.DispatchMessageW(C.byref(msg))
        except Exception as e:
            self.error = e
        finally:
            self.stop.set()
            self.ready.set()
            for h in hooks:
                U.UnhookWindowsHookEx(h)
