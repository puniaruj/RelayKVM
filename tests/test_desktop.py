# Copyright (C) 2026 Aruj Punia
# SPDX-License-Identifier: GPL-3.0-only
import hashlib
import io
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch,Mock
import threading
import link,preferences,service,updates


class DesktopTests(TestCase):
    def test_installer_routes(self):
        self.assertEqual(updates.installer_name(True, "AMD64"), "Relay-Windows-Setup.exe")
        self.assertEqual(updates.installer_name(False, "arm64"), "Relay-Mac-Apple-Silicon.pkg")
        self.assertEqual(updates.installer_name(False, "x86_64"), "Relay-Mac-Intel.pkg")
        with self.assertRaises(ValueError):
            updates.installer_name(False, "unknown")

    def test_installer_header(self):
        def fake_download(info, path, report):
            path.write_bytes(info)
        with patch.object(updates.sys, "frozen", True, create=True), patch.object(
                updates, "download", fake_download), patch.object(updates, "WIN", False):
            with self.assertRaises(ValueError):
                updates.prepare(b"PK", Mock())
            stage, file = updates.prepare(b"xar!", Mock())
            self.addCleanup(stage.cleanup)
            self.assertEqual(file.read_bytes(), b"xar!")

    def test_input_wake(self):
        import select
        from reverse import MacSender
        wake = service.Wake()
        self.addCleanup(wake.close)
        sender = MacSender(threading.Event(),Mock())
        sender.wake = wake.signal
        self.assertFalse(select.select([wake.reader],[],[],0)[0])
        sender.push(b"M",3,7)
        sender.push(b"M",1,2)
        self.assertTrue(select.select([wake.reader],[],[],1)[0])
        self.assertTrue(wake.reader.recv(100))
        self.assertEqual(sender.drain(),link.FRAME.pack(b"M",4,9))

    def test_personal(self):
        self.assertEqual(link.validate("Test custom code!"),"Test custom code!")
        for code in ("x","pass","1111111111111111"," Space at start","海 ↔ 🌈","a"*256):
            self.assertEqual(link.validate(code),code)
        for bad in ("",):
            with self.assertRaises(ValueError):
                link.validate(bad)
        self.assertNotEqual(link.code(),link.code())

    def test_preferences(self):
        with TemporaryDirectory() as d, patch.object(preferences,"HOME",Path(d)), \
              patch.object(preferences,"SETTINGS",Path(d)/"settings.json"), \
              patch.object(preferences,"vault") as get:
            code = link.code()
            preferences.remember("10.0.0.8",code,True)
            self.assertEqual(preferences.load(),dict(address="10.0.0.8",reconnect=True))
            get.return_value.set_password.assert_called_once_with(preferences.SERVICE,preferences.ACCOUNT,code)
            self.assertNotIn(code,preferences.SETTINGS.read_text())
            preferences.forget()
            self.assertFalse(preferences.load())
            get.return_value.delete_password.assert_called_once()

    def test_reconnect(self):
        cancel = threading.Event()
        cancel.wait = Mock(return_value=False)
        def attempt(ip,key,stop,report):
            stop.set()
            if connect.call_count==2:
                cancel.set()
        with patch.object(service,"connect",side_effect=attempt) as connect:
            service.run("10.0.0.8",link.code(),cancel,Mock(),False,True)
            self.assertEqual(connect.call_count,2)
            cancel.wait.assert_called_once_with(2)

    def test_selection(self):
        url = f"https://github.com/{updates.REPO}/releases/download/v9.0.0/{updates.ASSET}"
        asset = dict(name=updates.ASSET,browser_download_url=url,digest="sha256:"+"a"*64,size=8)
        release = dict(tag_name="v9.0.0",draft=False,assets=[asset])
        self.assertEqual(updates.choose([release])[0],"v9.0.0")
        self.assertIsNone(updates.choose([dict(release,draft=True)]))
        self.assertIsNone(updates.choose([dict(release,tag_name="v0.1.0")]))
        asset["browser_download_url"] = "https://example.org/"+updates.ASSET
        self.assertIsNone(updates.choose([release]))

    def test_verify_before_install(self):
        with TemporaryDirectory() as d:
            data = b"test"
            target = Path(d)/"package"
            info = ("v0.4.0","test",hashlib.sha256(data).hexdigest(),len(data))
            with patch.object(updates,"open_url",return_value=io.BytesIO(b"oops")):
                with self.assertRaises(ValueError):
                    updates.download(info,target,Mock())
            with patch.object(updates,"open_url",return_value=io.BytesIO(data)):
                updates.download(info,Path(d)/"valid",Mock())
