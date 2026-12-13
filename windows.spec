# One analysis for both builds. Relay uses raster QWidget painting, not Qt Quick or OpenGL.
a = Analysis(["relay.py"],datas=[("relay.png","."),("THIRD-PARTY.txt",".")],excludes=["tkinter"])
a.binaries = [b for b in a.binaries if not b[0].lower().endswith("opengl32sw.dll")]
pyz = PYZ(a.pure)
# Preserve the portable update asset for v0.5 and earlier.
standalone = EXE(pyz,a.scripts,a.binaries,a.datas,[],name="Relay-Windows",
                 console=False,icon="relay.ico",upx=False)
desktop = EXE(pyz,a.scripts,[],exclude_binaries=True,name="Relay",
              console=False,icon="relay.ico",upx=False)
installed = COLLECT(desktop,a.binaries,a.datas,name="Relay",upx=False)
