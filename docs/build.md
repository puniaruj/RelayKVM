# Build Relay from source

Use Python 3.13 with TLS PSK support on the target platform. Install [Inno Setup 6](https://jrsoftware.org/isdl.php) on Windows, or the Xcode command line tools on macOS. Start at the repository root. Choose the tag matching your installer if rebuilding a release.

### Windows PowerShell

```powershell
py -3.13 -m venv .venv
$python = ".\.venv\Scripts\python.exe"
$env:PYTHONPATH = "src"
& $python -m pip install -r requirements.txt
& $python -m unittest discover -s tests -v
& $python src/relay.py --smoke-test
& $python build.py
$version = & $python -c "import updates; print(updates.VERSION)"
& "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" "/DRelayVersion=$version" packaging/windows.iss
```

Run `Relay-Windows-Setup.exe` or launch `dist/Relay/Relay.exe` with its adjacent files.

### macOS Terminal

```sh
python3.13 -m venv .venv
source .venv/bin/activate
export PYTHONPATH=src
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python src/relay.py --smoke-test
python build.py
```

This produces `dist/Relay.app` and `Relay-macOS.pkg` for the architecture of the Python interpreter. The default build uses ad hoc app signing. A local rebuild needs no publisher keys. To replace Qt, install compatible replacement wheels for PySide6 Essentials and Shiboken in your environment after installing requirements and before building. Rebuild and test on the same architecture.

## Repository map

| Directory | Contents |
| --- | --- |
| [src](../src) | Desktop UI, input, networking, transfers and updates |
| [tests](../tests) | Unit and integration tests |
| [packaging](../packaging) | Installer definitions, PyInstaller spec and notice generator |
| [licenses](../licenses) | Additional third-party licence terms |
| [.github/workflows](../.github/workflows) | Three-platform build and release checks |

## Versioning

Change `VERSION` once in [updates.py](../src/updates.py). Use three numbers. Before 1.0, increment the middle number for a feature release or an incompatible change, and the last for compatible fixes. Publish one tag matching the app, such as `v0.7.0`. Never retag an existing build. The workflow checks the tag, runs tests and publishes only the three native installers with hashes in the notes. Update the README links after publication. Review the [distribution checklist](licensing.md) before uploading binaries.
