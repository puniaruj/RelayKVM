# Copyright (C) 2026 Aruj Punia
# SPDX-License-Identifier: GPL-3.0-only
"""Mac event tap for Sender mode and Windows SendInput for Receiver mode."""
import ctypes as C
import collections
import threading
from receiver import KEYS, MOD
from link import FRAME

SCAN = {v:k for k,v in KEYS.items()}
# Command maps to Ctrl for Windows editing, physical Control to Windows.
SCAN.update({54:0x11d,55:29,59:0x15b,62:0x15c})
MASKS = {55:8,54:16,56:2,60:4,58:32,61:64,59:1,62:8192}


class MacSender:
    def __init__(self,stop,report):
        self.stop,self.report = stop,report
        self.lock = threading.Lock()
        self.ready = threading.Event()
        self.error = None
        self.remote = False
        self.queue = collections.deque()
        self.held = set()
        self.blocked = set()
        self.switcher = False

    def push(self,op,a,b):
        with self.lock:
            if len(self.queue)>=1024:
                self.stop.set()
                return
            if op==b"M" and self.queue and self.queue[-1][0]==op:
                _,x,y = self.queue.pop()
                a,b = x+a,y+b
            self.queue.append((op,a,b))
            if len(self.queue)==1 and hasattr(self,"wake"):
                self.wake()

    def drain(self):
        with self.lock:
            batch,self.queue = self.queue,collections.deque()
        return b"".join(FRAME.pack(*e) for e in batch)

    def key(self,k,down,flags):
        if k in self.blocked:
            if not down:
                self.blocked.discard(k)
            return True
        if down and (k==100 or (k==53 and self.remote and flags & (1<<18))):
            self.blocked.add(k)
            if not self.remote and flags & 0x1e0000:
                self.report("Release modifiers, then press F8.")
                return True
            self.blocked.update(self.held)
            self.held.clear()
            self.switcher = False
            self.remote = not self.remote
            self.push(b"S",int(self.remote),0)
            self.report("Windows active   /   F8 to return" if self.remote else "Mac active   /   F8 to switch")
            return True
        if not self.remote:
            return False
        if k in SCAN:
            if down and k==48 and not self.switcher and self.held.intersection((54,55)):
                for cmd in self.held.intersection((54,55)):
                    self.push(b"K",SCAN[cmd],0)
                self.push(b"K",56,1)
                self.switcher = True
            (self.held.add if down else self.held.discard)(k)
            if k in (54,55) and self.switcher:
                if not self.held.intersection((54,55)):
                    self.push(b"K",56,0)
                    self.switcher = False
            else:
                self.push(b"K",SCAN[k],int(down))
        return True

    def run(self):
        ptr = C.c_void_p
        cg = C.CDLL("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics")
        cf = C.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
        def fn(lib,name,result,*args):
            f = getattr(lib,name)
            f.restype,f.argtypes = result,args
            return f
        tap = source = None
        release = fn(cf,"CFRelease",None,ptr)
        try:
            field = fn(cg,"CGEventGetIntegerValueField",C.c_int64,ptr,C.c_uint32)
            flags = fn(cg,"CGEventGetFlags",C.c_uint64,ptr)
            callback = C.CFUNCTYPE(ptr,ptr,C.c_uint32,ptr,ptr)
            @callback
            def handle(proxy,kind,event,ref):
                if kind in (0xfffffffe,0xffffffff):
                    self.stop.set()
                    return event
                if self.stop.is_set():
                    return event
                try:
                    if kind in (10,11,12):
                        k,f = field(event,9),flags(event)
                        down = kind==10
                        if kind==12:
                            if k==57:
                                if self.remote:
                                    self.push(b"K",58,1)
                                    self.push(b"K",58,0)
                                    return None
                                return event
                            if k not in MOD:
                                return event
                            down = bool(f & MOD[k]) and (bool(f & MASKS[k]) or k not in self.held and k not in self.blocked)
                        return None if self.key(k,down,f) else event
                    if not self.remote:
                        return event
                    if kind in (5,6,7,27):
                        self.push(b"M",field(event,4),field(event,5))
                    elif kind in (1,2,3,4,25,26):
                        button = field(event,3)
                        if button in (0,1,2):
                            self.push(b"B",button,int(kind in (1,3,25)))
                    elif kind==22:
                        for axis in (0,1):
                            delta = field(event,11+axis)
                            if delta:
                                self.push(b"W",axis,delta*(-120 if axis else 120))
                    return None
                except Exception:
                    self.stop.set()
                    return event
            mask = sum(1<<k for k in (1,2,3,4,5,6,7,10,11,12,22,25,26,27))
            tap = fn(cg,"CGEventTapCreate",ptr,C.c_uint32,C.c_uint32,C.c_uint32,
                     C.c_uint64,callback,ptr)(1,0,0,mask,handle,None)
            if not tap:
                raise PermissionError("Allow Relay in Accessibility and Input Monitoring, then reopen.")
            source = fn(cf,"CFMachPortCreateRunLoopSource",ptr,ptr,ptr,C.c_long)(None,tap,0)
            if not source:
                raise RuntimeError("Could not start Mac input capture.")
            loop = fn(cf,"CFRunLoopGetCurrent",ptr)()
            mode = ptr.in_dll(cf,"kCFRunLoopDefaultMode")
            fn(cf,"CFRunLoopAddSource",None,ptr,ptr,ptr)(loop,source,mode)
            fn(cg,"CGEventTapEnable",None,ptr,C.c_bool)(tap,True)
            run = fn(cf,"CFRunLoopRunInMode",C.c_int32,ptr,C.c_double,C.c_bool)
            self.ready.set()
            while not self.stop.is_set():
                run(mode,.05,False)
        except Exception as exc:
            self.error = exc
        finally:
            self.stop.set()
            self.ready.set()
            if tap:
                fn(cf,"CFMachPortInvalidate",None,ptr)(tap)
                release(tap)
            if source:
                release(source)


class Mouse(C.Structure):
    _fields_ = [("dx",C.c_int32),("dy",C.c_int32),("data",C.c_uint32),
                ("flags",C.c_uint32),("time",C.c_uint32),("extra",C.c_size_t)]

class Key(C.Structure):
    _fields_ = [("vk",C.c_uint16),("scan",C.c_uint16),("flags",C.c_uint32),
                ("time",C.c_uint32),("extra",C.c_size_t)]

class Payload(C.Union):
    _fields_ = [("mouse",Mouse),("key",Key)]

class Input(C.Structure):
    _fields_ = [("kind",C.c_uint32),("payload",Payload)]


class Windows:
    def __init__(self):
        self.active = False
        self.keys,self.buttons = set(),set()

    def send(self,event):
        if not C.windll.user32.SendInput(1,C.byref(event),C.sizeof(Input)):
            raise PermissionError("Windows refused input. Leave elevated or secure windows.")

    def reset(self):
        try:
            for group,op in ((self.keys,b"K"),(self.buttons,b"B")):
                for code in list(group):
                    try:
                        self.handle(op,code,0)
                    except PermissionError:
                        continue
        finally:
            self.keys.clear()
            self.buttons.clear()
            self.active = False

    def handle(self,op,a,b):
        if op==b"S":
            self.reset()
            self.active = bool(a)
        elif self.active:
            if op==b"K" and a in KEYS:
                flags = 8 | (1 if a&256 else 0) | (0 if b else 2)
                self.send(Input(1,Payload(key=Key(0,a&255,flags))))
                (self.keys.add if b else self.keys.discard)(a)
            elif op==b"B" and a in (0,1,2):
                self.send(Input(0,Payload(mouse=Mouse(0,0,0,(2 if b else 4)<<(2*a)))))
                (self.buttons.add if b else self.buttons.discard)(a)
            elif op==b"M":
                self.send(Input(0,Payload(mouse=Mouse(a,b,0,1))))
            elif op==b"W" and a in (0,1):
                self.send(Input(0,Payload(mouse=Mouse(0,0,b,0x1000 if a else 0x800))))
