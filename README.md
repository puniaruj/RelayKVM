# Relay KVM

Use the keyboard and mouse attached to a Windows PC on a nearby Mac. Press **F8** to switch both devices. Each computer keeps its own display.

[Windows x64](https://github.com/puniaruj/RelayKVM/releases/download/v0.3.0/Relay-Windows.exe) · [Mac Apple silicon](https://github.com/puniaruj/RelayKVM/releases/download/v0.3.0/Relay-Mac-Apple-Silicon.zip) · [Mac Intel](https://github.com/puniaruj/RelayKVM/releases/download/v0.3.0/Relay-Mac-Intel.zip) · [Release notes](https://github.com/puniaruj/RelayKVM/releases)

## Pair the computers

1. Upgrade both computers together. Quit old copies. On Mac, extract the ZIP, move Relay.app into Applications and launch it. On Windows, keep Relay-Windows.exe in a permanent folder you can write to and launch it.
2. Grant Relay access under System Settings → Privacy & Security → Accessibility on the Mac. Allow local network access if prompted. Only pair a PC you trust with control of your signed-in session.
3. On the Mac, choose the network address. Generate a random code or enter a unique personal passphrase of 12–128 characters. Codes are case-sensitive. Click **Start receiver** and use **Copy** to put the code on the Mac clipboard. Relay tries to clear that copy after one minute. Clipboard history and sync may keep copies.
4. Enter the Mac address and exact code on Windows. Select **Connect**. Windows stays in control until F8 switches both devices. Ctrl+Esc returns to Windows. Window close keeps Relay in the Mac menu bar or Windows notification area. Use Quit Relay to exit.
5. To start each time you sign in, turn on **Settings → Open Relay at login** on both computers. Remember pairing and Reconnect automatically default to on. To change them, stop the session first. The Mac saves when listening and Windows saves after connecting. If the network is unavailable, Relay retries with delays of up to 30 seconds. Disconnect stops retries for this run. A changed network address needs to be selected again on both devices.

## Pairing and updates

Codes are saved in macOS Keychain or Windows Credential Manager. The address and reconnect setting are stored separately in the user profile. Use Forget pairing on each computer to clear local saved details. To revoke a paired PC, stop the Mac receiver, generate a different code and restart the receiver. Choose a high-entropy passphrase unique to Relay, never an account password. The generated code is recommended.

Open **Settings → Check for updates**. Relay checks the public GitHub release feed including previews. If a newer compatible build is available, **Install and restart** downloads the asset, compares the size and SHA-256 digest against GitHub metadata, and smoke-tests the app before replacement. This relies on the GitHub repository and HTTPS. It does not verify a separate publisher signature. On Windows the replacement step uses a hidden PowerShell process. Updates require write access to the app folder. If installation is blocked use the Releases page. An updated Mac app may need renewed Accessibility or Keychain approval.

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

Relay uses TLS 1.2 with ECDHE-PSK and ChaCha20-Poly1305. Pairing uses a scrypt-derived shared secret. Keep the code private. Keyboard and mouse hooks run only while paired. Input, including passwords typed while controlling the Mac, travels to the receiver. Relay does not log input events. Stop the receiver when finished. A disconnect should restore local control within several seconds.

## Build

Use Python 3.13 with OpenSSL PSK support, in a virtual environment on the target OS. Install dependencies with `python -m pip install -r requirements.txt`, run `python -m unittest -v`, then `python build.py`. Windows produces dist/Relay.exe. Mac produces dist/Relay.app and Relay-macOS.zip. The Actions workflow builds and smoke-tests releases on Windows x64, Apple silicon and Intel macOS. A version tag publishes a prerelease with checksums.
