# Copyright (C) 2026 Aruj Punia
# SPDX-License-Identifier: GPL-3.0-only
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

VERSION = "0.7.0"
REPO = "puniaruj/RelayKVM"
WIN = sys.platform == "win32"
INSTALLED = WIN and getattr(sys,"frozen",False) and Path(sys._MEIPASS).resolve()==(Path(sys.executable).parent/"_internal").resolve()
def installer_name(windows, machine):
    if windows:
        return "Relay-Windows-Setup.exe"
    if machine not in ("arm64", "x86_64"):
        raise ValueError("Unsupported Mac architecture")
    return "Relay-Mac-Apple-Silicon.pkg" if machine == "arm64" else "Relay-Mac-Intel.pkg"


ASSET = installer_name(WIN, platform.machine())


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
    stage = tempfile.TemporaryDirectory(prefix=".relay-")
    file = Path(stage.name) / ASSET
    try:
        download(info, file, report)
        report("Checking the installer…")
        with file.open("rb") as stream:
            magic = b"MZ" if WIN else b"xar!"
            if stream.read(len(magic)) != magic:
                raise ValueError("Invalid installer")
    except Exception:
        stage.cleanup()
        raise
    return stage, file


def install(prepared):
    stage, file = prepared
    if WIN:
        env = dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1",
                   RELAY_SETUP=str(file), RELAY_STAGE=stage.name)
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
    else:
        # Keep the package alive until Installer closes. Never elevate the app.
        script = """
while kill -0 "$1" 2>/dev/null; do sleep 0.2; done
/usr/bin/open -W -n -b com.apple.installer "$2"
/bin/unlink "$2"
/bin/rmdir "$3"
"""
        subprocess.Popen(["/bin/sh", "-c", script, "relay", str(os.getpid()),
                          str(file), stage.name], start_new_session=True)
    stage._finalizer.detach()
