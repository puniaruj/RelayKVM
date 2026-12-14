# Relay licensing and distribution

Copyright © 2026 Aruj Punia. Relay’s original code is free software under the [GNU General Public License, version 3 only](../LICENSE) (`GPL-3.0-only`). It comes without warranty. Third-party components retain their own terms. This statement applies to this tree. Check the licence in any older tag separately.

## Using or changing Relay

- You may install, run, study and modify Relay privately. You do not need to publish private changes.
- If you distribute unchanged source, keep copyright, licence and warranty notices and supply the full GPL text.
- If you distribute a modified covered program, mark the changes and dates prominently, keep existing notices, and license the covered work as a whole under GPLv3. Preserve appropriate legal notices in interactive interfaces. Recipients can redistribute the covered work. Charging a fee is permitted.
- When contributing, submit only code and assets you can license on those terms. Record upstream provenance, copyright and licences for imported files. A licence for code does not transfer the original publisher’s signing credentials or establish trademark rights.

## Before distributing an installer through GitHub

1. **Review rights.** Check every contribution, icon and dependency. Keep [LICENSE](../LICENSE) at the root and `SPDX-License-Identifier: GPL-3.0-only` in original source files. Do not put this header on upstream code. Preserve existing attributions. Record material changes with dates in the release notes and changed files.
2. **Record the build.** Use a clean checkout and [build instructions](build.md) for each OS and architecture. Save the commit, Python and OpenSSL versions, a `python -m pip freeze --all` inventory, tool versions, and any patches. Check the actual PyInstaller output, including libraries and plugins. A package list alone cannot identify every bundled component.
3. **Check third-party terms.** Inspect the generated `THIRD-PARTY.txt` and the installed Settings → Licences and notices. Confirm the full GPL, [LGPL](../licenses/LGPL-3.0.txt), Python, Qt/PySide6, Shiboken, OpenSSL, certifi, keyring, macOS and other applicable notices are present. Review PyInstaller’s bootloader exception. Separately review fonts, plugins, bundled data files and any GPL-incompatible terms. Resolve missing permissions before publication.
4. **Provide the source.** For GitHub downloads use GPLv3 §6(d). Publish complete machine-readable Corresponding Source at no extra charge with equally easy access. Link directly from each release to the matching source tag, including modifications, scripts, interface definitions, build and installation instructions. Include source for covered non-system dependencies as required. GitHub’s auto-generated archives contain only tracked files. They do not fetch dependency source.
5. **Preserve library freedoms.** Provide access to the exact corresponding Qt, PySide6 and Shiboken sources, including patches and build scripts. Archive copies you control and link them beside the downloads. If using equivalent third-party hosting under §6(d), verify exact versions, availability and access continuously. A project homepage or `pip install` alone is insufficient. Permit debugging modifications and replacement of LGPL libraries. Test a modified build. Supply installation information when required by GPL §6 or LGPL §4 for a User Product.
6. **Verify and retain.** Test the release in a clean environment, check the notices and rebuild from the published source. Retain a copy of each dependency source and the build record for each release. Keep source access working for as long as required. Address broken links promptly. Never publish private keys or credentials.

## Upstream references

- [GPLv3, especially sections 4–6](https://www.gnu.org/licenses/gpl-3.0.html)
- [LGPLv3, section 4](https://www.gnu.org/licenses/lgpl-3.0.html) and [Qt obligations](https://www.qt.io/development/open-source-lgpl-obligations)
- [Qt 6.9.3 source](https://download.qt.io/archive/qt/6.9/6.9.3/single/) and [Qt for Python source archive](https://download.qt.io/official_releases/QtForPython/)
- [PyInstaller licence and exception](https://pyinstaller.org/en/stable/license.html)

Code signing and Apple notarisation authenticate a build separately from copyright licensing. No licence purchase or GitHub registration is needed to apply the GPL to work you own. Seek a qualified review if ownership, compatibility or distribution obligations are unclear.
