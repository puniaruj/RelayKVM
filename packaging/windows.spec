# Copyright (C) 2026 Aruj Punia
# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
root = Path(SPECPATH).parent
# Relay uses raster QWidget painting, not Qt Quick or OpenGL.
a = Analysis([str(root/"src/relay.py")],datas=[(str(root/"relay.png"),"."),(str(root/"THIRD-PARTY.txt"),".")],excludes=["tkinter"])
a.binaries = [b for b in a.binaries if not b[0].lower().endswith("opengl32sw.dll")]
pyz = PYZ(a.pure)
desktop = EXE(pyz,a.scripts,[],exclude_binaries=True,name="Relay",
              console=False,icon=str(root/"relay.ico"),upx=False)
installed = COLLECT(desktop,a.binaries,a.datas,name="Relay",upx=False)
