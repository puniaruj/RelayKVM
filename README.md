# Relay KVM

Use the keyboard and mouse attached to a Windows PC on a nearby Mac. Press **F8** to switch both devices. Each computer keeps its own display.

[Windows x64](https://github.com/puniaruj/RelayKVM/releases/download/v0.2.0/Relay-Windows.exe) · [Mac Apple silicon](https://github.com/puniaruj/RelayKVM/releases/download/v0.2.0/Relay-Mac-Apple-Silicon.zip) · [Mac Intel](https://github.com/puniaruj/RelayKVM/releases/download/v0.2.0/Relay-Mac-Intel.zip) · [Release notes](https://github.com/puniaruj/RelayKVM/releases)

## Pair the computers

1. Quit any older copies of Relay. On Mac, extract the appropriate ZIP, move Relay.app to Applications and open it. Look for **⇄ Relay** in the menu bar. The app has no Dock window.
2. Grant Relay access under System Settings → Privacy & Security → Accessibility. Quit and reopen Relay if needed. Allow local network access if prompted. The receiver can control your signed-in session, so only pair a trusted PC.
3. In the menu choose your Mac's private Wi-Fi address or Tailscale IPv4 address, then select **Start pairing**. Reopen the menu to read the pairing code.
4. On Windows open Relay-Windows.exe. Enter the Mac address and code, then click Connect. Close the window to keep Relay in the notification area. Right-click its icon to reopen, disconnect or quit.
5. Release keys and mouse buttons and press F8. Try typing in a blank document before using other apps. Press F8 again to return to Windows. Ctrl+Esc also returns to Windows.

The downloads are preview builds. Windows is unsigned and the Mac app uses an ad hoc signature without Apple notarization. The operating system may warn or block launch. Verify the SHA-256 checksum from the release and review the source before trusting a build. You can also build locally. No administrator privileges or command window are needed during ordinary use.

## Mac shortcuts from Windows

| PC keys | Mac action with default shortcuts |
| --- | --- |
| Win + Space, left Alt + Space or left Ctrl + Space | Spotlight |
| Win + Tab, left Alt + Tab or left Ctrl + Tab | Switch apps. Hold the modifier and tap Tab to cycle. Add Shift for reverse. |
| Left Ctrl + C / V / Z | Copy, paste or undo on the Mac |
| Win + Q | Quit the active Mac app |
| Right Ctrl | Mac Control |
| Alt | Option, except for left Alt + Space and Tab |

Left Alt stays mapped to Command after a switcher or Spotlight gesture until released. Right Alt remains Option. F8 is reserved while connected. ANSI US key positions, ordinary desktop apps and unlocked sessions are the target. Live two-computer testing is still needed for these shortcuts and hardware-specific behavior. Video, audio, clipboard sync and pre-login control are outside the scope of this version.

## Connectivity and privacy

Pair on a trusted LAN or use [Tailscale](https://tailscale.com/docs/how-to/connect-to-devices) for remote networks. Select the matching Mac address. If pairing times out check guest network isolation, firewall access for Relay on TCP 49238, and the selected interface. Keep router port forwarding off.

Relay uses TLS 1.2 with ECDHE-PSK and ChaCha20-Poly1305. Treat each random pairing code as a secret. Stop and restart pairing to replace it. Windows saves the last connected address locally. Keyboard and mouse hooks run only while paired. Input, including passwords typed while controlling the Mac, travels to the receiver. Relay does not save input or codes to disk. Stop the receiver when finished. A disconnect should restore local control within several seconds.

## Build

Use Python 3.13 with OpenSSL PSK support, in a virtual environment on the target OS. Install dependencies with `python -m pip install -r requirements.txt`, run `python -m unittest -v`, then `python build.py`. Windows produces dist/Relay.exe. Mac produces dist/Relay.app and Relay-macOS.zip. The Actions workflow builds and smoke-tests releases on Windows x64, Apple silicon and Intel macOS. A version tag publishes a prerelease with checksums.
