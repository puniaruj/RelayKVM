# Copyright (C) 2026 Aruj Punia
# SPDX-License-Identifier: GPL-3.0-only
import socket, ssl, threading, unittest, sys
from unittest.mock import patch
import link, receiver

class Tests(unittest.TestCase):
    def pair(self,wrong=False):
        password = link.code()
        ready = threading.Event()
        events = []
        errors = []
        with socket.socket() as listener:
            listener.bind(("127.0.0.1",0))
            listener.listen()
            listener.settimeout(5)
            def server():
                try:
                    with listener.accept()[0] as raw:
                        with link.secure(raw,link.context(True,password),True) as s:
                            def got(*e):
                                events.append(e)
                                if len(events)==3:
                                    ready.set()
                            link.pump(s,ready,got)
                except OSError as e:
                    errors.append(e)
            t = threading.Thread(target=server)
            t.start()
            try:
                with socket.create_connection(listener.getsockname()) as raw:
                    with link.secure(raw,link.context(False,link.code() if wrong else password),False) as s:
                        data = b"".join(link.FRAME.pack(*e) for e in
                                       [(b"S",1,0),(b"M",-4,10),(b"S",0,0)])
                        s.sendall(data[:4])
                        s.sendall(data[4:])
                        self.assertTrue(ready.wait(3))
            finally:
                t.join(6)
        self.assertFalse(errors)
        self.assertEqual(events,[(b"S",1,0),(b"M",-4,10),(b"S",0,0)])

    def test_network(self):
        self.pair()

    def test_bad_code(self):
        with self.assertRaises(OSError):
            self.pair(True)

    def test_address(self):
        self.assertEqual(link.private("100.99.1.2"),"100.99.1.2")
        with self.assertRaises(ValueError):
            link.private("8.8.8.8")

    def test_release(self):
        mac = receiver.Mac.__new__(receiver.Mac)
        mac.keys,mac.buttons = set(),set()
        mac.keyboard = lambda _,k,d:(k,d)
        mac.set_type = lambda e,t: None
        out = []
        mac.send = out.append
        mac.handle(b"S",1,0)
        mac.handle(b"K",29,1)
        mac.handle(b"K",46,1)
        mac.reset()
        self.assertEqual(out,[(55,True),(8,True),(8,False),(55,False)])

    @unittest.skipUnless(sys.platform=="win32","Windows only")
    def test_switch(self):
        import controller as c
        obj = c.Control(threading.Event(),lambda msg:None)
        with patch.object(c.U,"GetAsyncKeyState",return_value=0):
            f = c.Keyboard(119,66)
            self.assertFalse(obj.key(256,c.Keyboard(65,30)))
            self.assertTrue(obj.key(256,f))
            obj.key(257,f)
            self.assertTrue(obj.remote)
            obj.key(256,c.Keyboard(162,29))
            obj.key(256,c.Keyboard(27,1))
            self.assertFalse(obj.remote)
            self.assertTrue(obj.key(257,c.Keyboard(162,29)))
            self.assertEqual(list(obj.queue),[(b"S",1,0),(b"K",29,1),(b"S",0,0)])

    @unittest.skipUnless(sys.platform=="win32","Windows only")
    def test_shortcuts(self):
        import controller as c
        for mod,scan,ext in [(91,91,1),(164,56,0),(162,29,0)]:
            for vk,sc in [(32,57),(9,15)]:
                obj = c.Control(threading.Event(),lambda msg:None)
                obj.remote = True
                modifier = c.Keyboard(mod,scan,ext)
                key = c.Keyboard(vk,sc)
                for event in (modifier,key,key,modifier):
                    obj.key(257 if event.vk in obj.held else 256,event)
                packets = [(receiver.KEYS[a],b) for op,a,b in obj.queue]
                target = 49 if vk==32 else 48
                self.assertEqual(packets[-4:],[(55,1),(target,1),(target,0),(55,0)])
                self.assertFalse(obj.forwarded)

if __name__=="__main__":
    unittest.main()
