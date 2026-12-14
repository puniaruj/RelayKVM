# Copyright (C) 2026 Aruj Punia
# SPDX-License-Identifier: GPL-3.0-only
import ctypes as C

# PC set 1 scan codes to Apple virtual key codes, ANSI layout.
KEYS = {}
def row(start, values):
    KEYS.update(enumerate(values,start))
row(1,[53,18,19,20,21,23,22,26,28,25,29,27,24,51,48])
row(16,[12,13,14,15,17,16,32,34,31,35,33,30,36,55])
row(30,[0,1,2,3,5,4,38,40,37,41,39,50,56,42])
row(44,[6,7,8,9,11,45,46,43,47,44,60,67,58,49,57])
row(59,[122,120,99,118,96,97,98,100,101,109,71])
row(71,[89,91,92,78,86,87,88,69,83,84,85,82,65])
KEYS.update({87:103,88:111,0x11c:76,0x11d:54,0x135:75,0x138:61,
             0x147:115,0x148:126,0x149:116,0x14b:123,0x14d:124,
             0x14f:119,0x150:125,0x151:121,0x153:117,0x15b:59,0x15c:62})
MOD = {55:1<<20,54:1<<20,56:1<<17,60:1<<17,58:1<<19,61:1<<19,
       59:1<<18,62:1<<18}

class Point(C.Structure):
    _fields_ = [('x',C.c_double),('y',C.c_double)]

class Mac:
    def __init__(self):
        cg = C.CDLL('/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics')
        cf = C.CDLL('/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation')
        ax = C.CDLL('/System/Library/Frameworks/ApplicationServices.framework/ApplicationServices')
        P,I = C.c_void_p,C.c_int32
        def bind(lib,name,result,*args):
            f = getattr(lib,name)
            f.argtypes,f.restype = args,result
            return f
        if not bind(ax,'AXIsProcessTrusted',C.c_bool)():
            raise PermissionError("Allow Relay in Privacy & Security → Accessibility.")
        self.create = bind(cg,'CGEventCreate',P,P)
        self.location = bind(cg,'CGEventGetLocation',Point,P)
        self.keyboard = bind(cg,'CGEventCreateKeyboardEvent',P,P,C.c_uint16,C.c_bool)
        self.mouse = bind(cg,'CGEventCreateMouseEvent',P,P,I,Point,I)
        self.scroll = bind(cg,'CGEventCreateScrollWheelEvent',P,P,I,C.c_uint32)
        self.flags = bind(cg,'CGEventSetFlags',None,P,C.c_uint64)
        self.set_type = bind(cg,'CGEventSetType',None,P,I)
        self.field = bind(cg,'CGEventSetIntegerValueField',None,P,I,C.c_int64)
        self.post = bind(cg,'CGEventPost',None,I,P)
        self.release = bind(cf,'CFRelease',None,P)
        self.keys,self.buttons = set(),set()
        self.active = False
        self.debt = [0,0]
        self.last = (0,0,0,-1,0)

    def send(self,e):
        if not e:
            raise RuntimeError("macOS could not create an input event.")
        try:
            mask = 0
            for k in self.keys:
                mask |= MOD.get(k,0)
            self.flags(e,mask)
            self.post(0,e)
        finally:
            self.release(e)

    def point(self):
        e = self.create(None)
        if not e:
            raise RuntimeError("Cannot read pointer position.")
        p = self.location(e)
        self.release(e)
        return p

    def reset(self):
        for k in sorted(self.keys,key=lambda k:k in MOD):
            self.key(k,False)
        for button in list(self.buttons):
            self.click(button,False)
        self.debt = [0,0]
        self.active = False

    def key(self,k,down):
        if not down and k not in self.keys:
            return
        repeat = down and k in self.keys
        (self.keys.add if down else self.keys.discard)(k)
        event = self.keyboard(None,k,bool(down))
        if k in MOD and event:
            self.set_type(event,12)  # kCGEventFlagsChanged for physical modifiers
        if repeat and event:
            self.field(event,8,1)
        self.send(event)

    def click(self,a,down):
        import time
        p = self.point()
        (self.buttons.add if down else self.buttons.discard)(a)
        e = self.mouse(None,([1,3,25] if down else [2,4,26])[a],p,a)
        t,x,y,button,count = self.last
        if down:
            now = time.monotonic()
            count = count+1 if button==a and now-t<.45 and abs(x-p.x)+abs(y-p.y)<6 else 1
            self.last = now,p.x,p.y,a,count
        if e:
            self.field(e,1,count)
        self.send(e)

    def handle(self,op,a,b):
        if op==b"S":
            self.reset()
            self.active = bool(a)
        elif self.active:
            if op==b"K" and a in KEYS:
                self.key(KEYS[a],b)
            elif op==b"B" and a in range(3):
                self.click(a,b)
            elif op==b"M":
                p = self.point()
                p.x += a
                p.y += b
                button = min(self.buttons,default=0)
                e = self.mouse(None,[6,7,27][button] if self.buttons else 5,p,button)
                if e:
                    self.field(e,4,a)
                    self.field(e,5,b)
                self.send(e)
            elif op==b"W" and a in (0,1):
                self.debt[a] += b
                lines = int(self.debt[a]/120)
                self.debt[a] -= lines*120
                if lines:
                    self.send(self.scroll(None,1,2,C.c_int(0 if a else lines),
                                          C.c_int(-lines if a else 0)))
