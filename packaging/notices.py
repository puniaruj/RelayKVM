# Copyright (C) 2026 Aruj Punia
# SPDX-License-Identifier: GPL-3.0-only
"""Collect bundled project notices at build time without disclosing local paths."""
import importlib.metadata as md
from pathlib import Path
import sys
from updates import VERSION


def generate():
    text = [
        "Relay KVM | Copyright (C) 2026 Aruj Punia",
        "This program is free software under the GNU General Public License, version 3 only.",
        "You may redistribute and change it under that licence. There is no warranty.",
        "Corresponding source and build instructions for this release",
        "https://github.com/puniaruj/RelayKVM/tree/v" + VERSION,
        Path("LICENSE").read_text(encoding="utf8"),
        "Relay KVM | Third-party notices",
        "The following terms cover their respective components, not Relay's own source.",
        "Relay uses dynamically linked Qt 6, PySide6 and Shiboken under LGPL v3.",
        "You may modify or replace those libraries and reverse engineer for debugging modifications.",
        "Use the matching release source and build instructions at https://github.com/puniaruj/RelayKVM.",
        "To use your own compatible build, install the replacement wheels in the build environment",
        "and rerun python build.py. Keep the app's ABI and architecture consistent.",
        "Qt source https://download.qt.io/archive/qt/6.9/6.9.3/single/",
        "Qt for Python source https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.9.3-src/",
        "Python "+sys.version.split()[0]+" https://www.python.org/downloads/source/",
        "OpenSSL https://openssl-library.org/source/",
    ]
    for path in sorted(Path("licenses").glob("*.txt")):
        text.extend([path.name,path.read_text(encoding="utf8")])
    python_license = Path(sys.base_prefix)/"LICENSE.txt"
    if python_license.exists():
        text.append(python_license.read_text(encoding="utf8",errors="replace"))
    packages = ("pillow","PySide6_Essentials","shiboken6","certifi","keyring","pywin32-ctypes",
                "jaraco.classes","jaraco.context","jaraco.functools","more-itertools",
                "pyobjc-core","pyobjc-framework-Cocoa","PyInstaller")
    for name in packages:
        try:
            d = md.distribution(name)
        except md.PackageNotFoundError:
            continue
        text.append(name+" "+d.version+" https://pypi.org/project/"+name+"/"+d.version+"/")
        for f in d.files or ():
            if (".dist-info/" in str(f) and f.name.upper().startswith(("COPYING","LICENSE","NOTICE"))
                    and "Commercial" not in f.name):
                text.append(Path(d.locate_file(f)).read_text(encoding="utf8",errors="replace"))
    Path("THIRD-PARTY.txt").write_text("\n\n".join(text),encoding="utf8")
