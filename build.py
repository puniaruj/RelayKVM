# Copyright (C) 2026 Aruj Punia
# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
from subprocess import check_call
import sys, os
sys.path[:0] = ["src", "packaging"]
from updates import VERSION
from notices import generate

generate()
from PIL import Image, ImageDraw

image = Image.new("RGBA",(512,512))
pen = ImageDraw.Draw(image)
pen.rounded_rectangle((8,8,504,504),112,"#112438")
for y,color,d in [(184,"#59e3c4",1),(328,"#ffffff",-1)]:
    x = 256+126*d
    pen.line((256-126*d,y,x,y),color,44)
    pen.line([(x-78*d,y-76),(x,y),(x-78*d,y+76)],color,44,joint="curve")
image.resize((64,64),Image.Resampling.LANCZOS).save("relay.png")
args=[sys.executable,"-m","PyInstaller","--noconfirm","--windowed","--name","Relay",
      "--log-level","WARN","--add-data","relay.png:.","--add-data","THIRD-PARTY.txt:."]
if sys.platform=="win32":
    image.save("relay.ico")
    check_call([sys.executable,"-m","PyInstaller","--noconfirm","--log-level","WARN","packaging/windows.spec"])
else:
    image.save("relay.icns")
    identity = os.environ.get("RELAY_MAC_APP_IDENTITY")
    if identity:
        args.extend(["--codesign-identity",identity])
    check_call(args+["--icon","relay.icns","--osx-bundle-identifier","io.github.puniaruj.relaykvm",
                     "--exclude-module","tkinter","src/relay.py"])
    app="dist/Relay.app"
    plist=app+"/Contents/Info.plist"
    import plistlib
    p=Path(plist)
    info=plistlib.loads(p.read_bytes())
    info.update(LSUIElement=True,CFBundleShortVersionString=VERSION,CFBundleVersion=VERSION,
                NSLocalNetworkUsageDescription="Connect your keyboard and mouse to the paired computer.")
    p.write_bytes(plistlib.dumps(info))
    if identity:
        check_call(["codesign","--force","--timestamp","--options","runtime","--sign",identity,app])
    else:
        check_call(["codesign","--force","--deep","--sign","-",app])
    check_call(["codesign","--verify","--deep","--strict",app])
    check_call([sys.executable, "packaging/package_mac.py", VERSION])
