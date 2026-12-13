"""Opt-in release updates. Trust only the configured GitHub repository over HTTPS."""
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import ssl
import subprocess
import sys
import tempfile
from urllib.request import urlopen
import certifi

VERSION = "0.6.0"
REPO = "puniaruj/RelayKVM"
WIN = sys.platform == "win32"
INSTALLED = WIN and getattr(sys,"frozen",False) and Path(sys._MEIPASS).resolve()==(Path(sys.executable).parent/"_internal").resolve()
ASSET = ("Relay-Windows-Setup.exe" if INSTALLED else "Relay-Windows.exe") if WIN else (
    "Relay-Mac-Apple-Silicon.zip" if platform.machine()=="arm64" else "Relay-Mac-Intel.zip")


def open_url(url):
    return urlopen(url,timeout=35,context=ssl.create_default_context(cafile=certifi.where()))


def choose(releases):
    current = tuple(map(int,VERSION.split(".")))
    best = None
    for release in releases:
        tag = release["tag_name"]
        if release["draft"] or not re.fullmatch(r"v\d+\.\d+\.\d+",tag):
            continue
        ver = tuple(map(int,tag[1:].split(".")))
        if ver <= current:
            continue
        url = f"https://github.com/{REPO}/releases/download/{tag}/{ASSET}"
        for asset in release["assets"]:
            digest = asset.get("digest") or ""
            if (asset["name"]==ASSET and asset["browser_download_url"]==url
                    and re.fullmatch("sha256:[0-9a-f]{64}",digest)
                    and 0 < asset["size"] < 512*1024*1024):
                current = ver
                best = (tag,url,digest[7:],asset["size"])
    return best


def latest():
    with open_url(f"https://api.github.com/repos/{REPO}/releases") as response:
        return choose(json.load(response))


def download(info,path,report):
    tag,url,digest,size = info
    h = hashlib.sha256()
    count = 0
    with open_url(url) as response, path.open("xb") as out:
        while chunk := response.read(512*1024):
            count += len(chunk)
            if count > size:
                raise ValueError("Incorrect download size")
            h.update(chunk)
            out.write(chunk)
            report(f"Downloading {tag}   {count*100//size}%")
    if count != size or digest != h.hexdigest():
        raise ValueError("Update verification failed. Your app is unchanged.")


def prepare(info,report):
    if not getattr(sys,"frozen",False):
        raise RuntimeError("Updates require a packaged copy of Relay.")
    target = Path(sys.executable) if WIN else Path(sys.executable).parents[2]
    if not WIN and (target.suffix != ".app" or "AppTranslocation" in str(target)):
        raise RuntimeError("Move Relay to Applications and reopen it.")
    stage = tempfile.TemporaryDirectory(prefix=".relay-",dir=None if INSTALLED else target.parent)
    folder = Path(stage.name)
    file = folder/ASSET
    download(info,file,report)
    report("Verifying the new app…")
    if INSTALLED:
        with file.open("rb") as installer:
            if installer.read(2)!=b"MZ":
                raise ValueError("Invalid Windows installer")
        return stage,file,target
    if WIN:
        exe = file
    else:
        subprocess.run(["/usr/bin/ditto","-x","-k",str(file),str(folder)],check=True)
        file = folder/"Relay.app"
        subprocess.run(["/usr/bin/codesign","--verify","--deep","--strict",str(file)],check=True)
        exe = file/"Contents/MacOS/Relay"
    env = dict(os.environ,PYINSTALLER_RESET_ENVIRONMENT="1")
    subprocess.run([str(exe),"--smoke-test"],check=True,timeout=90,env=env)
    return stage,file,target


def install(prepared):
    stage,file,target = prepared
    env = dict(os.environ,PYINSTALLER_RESET_ENVIRONMENT="1")
    if INSTALLED:
        # Let Setup manage replacement, uninstall records and shortcuts.
        env.update(RELAY_SETUP=str(file),RELAY_STAGE=stage.name)
        command = """
$ErrorActionPreference = 'Stop'
Start-Sleep -Seconds 2
Start-Process -FilePath $env:RELAY_SETUP -ArgumentList '/NORESTART' -Wait
Remove-Item -LiteralPath $env:RELAY_SETUP
[System.IO.Directory]::Delete($env:RELAY_STAGE)
"""
        subprocess.Popen([str(Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"),
                          "-NoProfile","-NonInteractive","-WindowStyle","Hidden","-Command",command],
                         env=env,creationflags=subprocess.CREATE_NO_WINDOW,cwd=tempfile.gettempdir())
        stage._finalizer.detach()
        return
    # Paths are arguments or environment values, never interpolated into commands.
    if WIN:
        env.update(RELAY_NEXT=str(file),RELAY_TARGET=str(target),RELAY_STAGE=stage.name)
        script = r"""
$ErrorActionPreference='Stop'
$backup = Join-Path $env:RELAY_STAGE 'previous.exe'
for ($i=0; $i -lt 100; $i++) {
  try {
    [System.IO.File]::Replace($env:RELAY_NEXT,$env:RELAY_TARGET,$backup)
    break
  } catch { Start-Sleep -Milliseconds 200 }
}
try { Start-Process -FilePath $env:RELAY_TARGET }
catch {
  if (Test-Path -LiteralPath $backup) {
    [System.IO.File]::Replace($backup,$env:RELAY_TARGET,$null)
    Start-Process -FilePath $env:RELAY_TARGET
  }
}
if (Test-Path -LiteralPath $backup) { Remove-Item -LiteralPath $backup }
if (Test-Path -LiteralPath $env:RELAY_NEXT) { Remove-Item -LiteralPath $env:RELAY_NEXT }
[System.IO.Directory]::Delete($env:RELAY_STAGE)
"""
        cmd = [str(Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"),
               "-NoProfile","-NonInteractive","-WindowStyle","Hidden","-Command",script]
        subprocess.Popen(cmd,env=env,creationflags=subprocess.CREATE_NO_WINDOW)
    else:
        script = """
while kill -0 "$1" 2>/dev/null; do sleep 0.2; done
if mv "$2" "$4/previous.app"; then
  if mv "$3" "$2" && /usr/bin/open "$2"; then
    /bin/mv "$4/previous.app" "$HOME/.Trash/Relay-previous-$1.app" || true
    /bin/unlink "$4/Relay-Mac-Apple-Silicon.zip" 2>/dev/null || /bin/unlink "$4/Relay-Mac-Intel.zip" 2>/dev/null || true
    /bin/rmdir "$4" 2>/dev/null || true
  else
    if test -e "$2"; then mv "$2" "$3"; fi
    mv "$4/previous.app" "$2"
    /usr/bin/open "$2"
  fi
else
  /usr/bin/open "$2"
fi
"""
        subprocess.Popen(["/bin/sh","-c",script,"relay",str(os.getpid()),str(target),
                          str(file),stage.name],env=env,start_new_session=True)
    stage._finalizer.detach()
