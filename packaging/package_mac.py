# Copyright (C) 2026 Aruj Punia
# SPDX-License-Identifier: GPL-3.0-only
"""Create a native, non-relocatable installer for /Applications/Relay.app."""
import os
import plistlib
from pathlib import Path
from subprocess import check_call
from tempfile import TemporaryDirectory
import sys
VERSION = sys.argv[1]

with TemporaryDirectory() as tmp:
    root = Path(tmp)/"payload"
    root.mkdir()
    meta = Path(tmp)/"components.plist"
    check_call(["ditto","dist/Relay.app",root/"Relay.app"])
    check_call(["pkgbuild","--analyze","--root",root,meta])
    entries = plistlib.loads(meta.read_bytes())
    assert any(e["RootRelativeBundlePath"]=="Relay.app" for e in entries)
    for e in entries:
        e["BundleIsRelocatable"] = False
        e["BundleOverwriteAction"] = "upgrade"
    meta.write_bytes(plistlib.dumps(entries))
    component = Path(tmp)/"Relay-component.pkg"
    check_call(["pkgbuild","--root",root,"--component-plist",meta,
                "--identifier","io.github.puniaruj.relaykvm.pkg","--version",VERSION,
                "--install-location","/Applications",component])
    cmd = ["productbuild","--package",component]
    identity = os.environ.get("RELAY_MAC_INSTALLER_IDENTITY")
    if identity:
        cmd += ["--sign",identity,"--timestamp"]
    check_call(cmd+["Relay-macOS.pkg"])
