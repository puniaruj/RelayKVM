# Copyright (C) 2026 Aruj Punia
# SPDX-License-Identifier: GPL-3.0-only
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock
import transfers as tr
from link import FRAME


class FileTests(TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.file = self.root/"Picture 📷.jpg"
        self.file.write_bytes(bytes(range(256))*4000)
        self.dest = self.root/"saved"
        self.left = tr.Transfers(Mock())
        self.right = tr.Transfers(Mock())
        for peer in (self.left,self.right):
            self.addCleanup(peer.reset)

    def step(self,a,b):
        packet = a.drain()
        if not packet:
            return False
        op,size,code = FRAME.unpack_from(packet)
        self.assertEqual(op,b"F")
        self.assertEqual(size,len(packet)-FRAME.size)
        self.assertLessEqual(size,16384)
        b.receive(code,packet[FRAME.size:])
        return True

    def offer(self):
        self.left.offer([self.file],True)
        self.step(self.left,self.right)
        self.assertIsNone(self.left.outgoing.file)
        self.assertFalse(self.dest.exists())
        self.assertFalse(self.left.drain())
        return self.right.incoming.token

    def test_decline(self):
        self.right.decide(self.offer())
        self.step(self.right,self.left)
        self.assertFalse(self.dest.exists())
        self.assertIsNone(self.left.outgoing)

    def test_round_trip(self):
        token = self.offer()
        self.dest.mkdir()
        (self.dest/self.file.name).write_bytes(b"existing")
        self.right.decide(token,self.dest)
        for _ in range(500):
            self.step(self.right,self.left)
            self.step(self.left,self.right)
            if not self.left.outgoing:
                break
        self.assertIsNone(self.left.outgoing)
        self.assertEqual((self.dest/self.file.name).read_bytes(),b"existing")
        self.assertEqual(self.right.notify.call_args.args[0],"saved",self.right.notify.call_args)
        self.assertEqual((self.dest/"Picture 📷 (1).jpg").read_bytes(),self.file.read_bytes())
        self.assertEqual(len(list(self.dest.iterdir())),2)

    def test_disconnect(self):
        token = self.offer()
        self.right.decide(token,self.dest)
        self.step(self.right,self.left)
        self.step(self.left,self.right)
        self.right.reset()
        self.assertFalse(list(self.dest.iterdir()))

    def test_no_consent_no_writes(self):
        token = self.offer()
        self.right.receive(tr.DATA,token+b"early")
        self.assertIsNone(self.right.incoming)
        self.assertFalse(self.dest.exists())

    def test_corrupt(self):
        self.file.write_bytes(b"test")
        token = self.offer()
        self.right.decide(token,self.dest)
        self.step(self.right,self.left)
        self.step(self.left,self.right)
        self.right.receive(tr.END,token+b"wrong")
        self.assertFalse(list(self.dest.iterdir()))

    def test_bad_names(self):
        for name in ("../x",r"y\x","/etc/file","NUL.txt","foo:bar",".hidden","bad\u202eexe.doc"):
            self.right.receive(tr.OFFER,b"x"*16+json.dumps([name,10,False]).encode())
            self.assertIsNone(self.right.incoming)
