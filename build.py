from pathlib import Path
from subprocess import check_call
import sys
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
      "--log-level","WARN","--add-data","relay.png:."]
if sys.platform=="win32":
    image.save("relay.ico")
    check_call(args+["--icon","relay.ico","--onefile","--hidden-import","pystray._win32","relay.py"])
else:
    image.save("relay.icns")
    check_call(args+["--icon","relay.icns","--osx-bundle-identifier","io.github.puniaruj.relaykvm",
                     "--exclude-module","tkinter","menubar.py"])
    app="dist/Relay.app"
    plist=app+"/Contents/Info.plist"
    import plistlib
    p=Path(plist)
    info=plistlib.loads(p.read_bytes())
    info.update(LSUIElement=True,CFBundleShortVersionString="0.2.0",
                NSLocalNetworkUsageDescription="Pair with your Windows controller on the local network.")
    p.write_bytes(plistlib.dumps(info))
    check_call(["codesign","--force","--deep","--sign","-",app])
    check_call(["codesign","--verify","--deep","--strict",app])
    check_call(["ditto","-c","-k","--keepParent",app,"Relay-macOS.zip"])
