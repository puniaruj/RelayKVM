# Copyright (C) 2026 Aruj Punia
# SPDX-License-Identifier: GPL-3.0-only
"""Store credentials in the signed-in user's vault, never in the preferences file."""
import json
import os
from pathlib import Path
import plistlib
import subprocess
import sys

WIN = sys.platform == "win32"
SERVICE = "io.github.puniaruj.relaykvm"
ACCOUNT = "relay-pair"
HOME = (Path(os.environ["LOCALAPPDATA"]) if WIN else Path.home()/"Library/Application Support")/"RelayKVM"
SETTINGS = HOME/"settings.json"
AGENT = Path.home()/"Library/LaunchAgents"/(SERVICE+".plist")


def vault():
    if WIN:
        from keyring.backends.Windows import WinVaultKeyring
        return WinVaultKeyring()
    from keyring.backends.macOS import Keyring
    return Keyring()


def load():
    if not SETTINGS.exists():
        return {}
    return json.loads(SETTINGS.read_text(encoding="utf8"))


def save(address, reconnect,receiver=None,sharing=False):
    HOME.mkdir(mode=0o700,parents=True,exist_ok=True)
    tmp = SETTINGS.with_suffix(".new")
    data = {"address":address,"reconnect":bool(reconnect)}
    if receiver is not None:
        data.update(receiver=receiver,sharing=sharing)
    tmp.write_text(json.dumps(data),encoding="utf8")
    tmp.replace(SETTINGS)


def remember(address, password, reconnect,receiver=None,sharing=False):
    store = vault()
    if store.get_password(SERVICE,ACCOUNT) != password:
        store.set_password(SERVICE,ACCOUNT,password)
    save(address,reconnect,receiver,sharing)


def forget():
    store = vault()
    if store.get_password(SERVICE,ACCOUNT) is not None:
        store.delete_password(SERVICE,ACCOUNT)
    SETTINGS.unlink(missing_ok=True)


def startup(enable=None):
    """Register only the installed current user's app and only on explicit opt-in."""
    if enable and not getattr(sys,"frozen",False):
        raise RuntimeError("Use the installed Relay app to enable login launch.")
    if WIN:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r"Software\Microsoft\Windows\CurrentVersion\Run",
                            0,winreg.KEY_QUERY_VALUE | (winreg.KEY_SET_VALUE if enable is not None else 0)) as k:
            if enable:
                command = subprocess.list2cmdline([sys.executable,"--background"])
                winreg.SetValueEx(k,"RelayKVM",0,winreg.REG_SZ,command)
            elif enable is False:
                try:
                    winreg.DeleteValue(k,"RelayKVM")
                except FileNotFoundError:
                    pass
            try:
                return bool(winreg.QueryValueEx(k,"RelayKVM")[0])
            except FileNotFoundError:
                return False
    if enable:
        app = Path(sys.executable).parents[2]
        if app.suffix != ".app" or "AppTranslocation" in str(app) or str(app).startswith("/Volumes/"):
            raise RuntimeError("Move Relay to Applications first.")
        AGENT.parent.mkdir(parents=True,exist_ok=True)
        AGENT.write_bytes(plistlib.dumps(dict(Label=SERVICE,RunAtLoad=True,
            ProgramArguments=["/usr/bin/open","-g",str(app),"--args","--background"])))
    elif enable is False:
        AGENT.unlink(missing_ok=True)
    return AGENT.exists()
