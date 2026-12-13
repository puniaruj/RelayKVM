# Relay KVM

Choose either the Windows PC or the Mac as the keyboard and mouse sender. Press **F8** to switch both devices. Each computer keeps its own display.

[Windows x64](https://github.com/puniaruj/RelayKVM/releases/download/v0.4.0/Relay-Windows.exe) · [Mac Apple silicon](https://github.com/puniaruj/RelayKVM/releases/download/v0.4.0/Relay-Mac-Apple-Silicon.zip) · [Mac Intel](https://github.com/puniaruj/RelayKVM/releases/download/v0.4.0/Relay-Mac-Intel.zip) · [Release notes](https://github.com/puniaruj/RelayKVM/releases)

## Pair the computers

1. Upgrade both computers together. In version 0.3, choose Settings → Check for updates → Install and restart. For manual installation quit old copies, put Relay.app in Applications and keep the Windows executable in a permanent writable folder.
2. On the Mac, allow Relay in System Settings → Privacy & Security → Accessibility. For Mac sender mode allow Input Monitoring if requested. Reopen Relay after changing permissions. Allow local network access if prompted.
3. Select **Receiver** on the computer to be controlled. Select a private network address. Use Generate for a strong code or type any nonempty single-line code. Letters, spaces, punctuation and Unicode work. Short or predictable codes put your computer at risk. Start the receiver.
4. Pick **Sender** on the computer with the physical keyboard and mouse. Enter the receiver's address and exact code, then Connect. The tray or menu bar logo turns green when paired and gray when disconnected. Click the Mac icon or right-click the Windows icon to manage the connection.
5. Press F8 on the sender to switch both devices. Use Fn+F8 if your keyboard defaults to media controls. Control+Esc on the sender also returns control. Release held buttons and modifiers before switching. Disconnect on both computers before swapping roles.
6. Enable **Open Relay at login** in Settings on both computers if desired. Relay remembers one pairing and role per machine. Reconnection begins with local input on the sender. A changed IP address requires selecting the new address again.

## Shared clipboard

While disconnected, turn on **Settings → Share text and images both ways** on both computers, then connect. Copy new plain text or an image on either computer and paste on the other, regardless of which device has control. This is independent of the F8 switch. The app skips pre-existing clipboard contents, its own pairing code, and recognized private clipboard formats. Other passwords and sensitive data can still sync. Only use it between trusted computers. The OS may keep copies in clipboard history or cloud sync. Disconnect to stop sharing.

Transfers use the same authenticated TLS stream as input. PNG or UTF-8 content up to 16 MiB per copy is supported, with a 24-megapixel image limit. Use Copy Image, not a file selection. Files, formatted documents and clipboard history are outside scope. Wait for large images to transfer before pasting.

## Pairing and updates

Codes are saved in macOS Keychain or Windows Credential Manager. The address and reconnect setting are stored separately in the user profile. Use Forget pairing on each computer to clear local saved details. To revoke a paired sender, stop the receiver, generate a different code and restart the receiver. Choose a high-entropy passphrase unique to Relay, never an account password. The generated code is recommended.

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

Left Alt stays mapped to Command after a switcher or Spotlight gesture until released. Right Alt remains Option. F8 is reserved while connected. ANSI US key positions, ordinary desktop apps and unlocked sessions are the target. Live two-computer testing is still needed for these shortcuts and hardware-specific behavior. On a Mac sender, Command maps to Windows Ctrl, Command+Tab switches apps, Option maps to Alt and Control maps to the Windows key. Video, audio and pre-login control are outside the scope of this version.

## Connectivity and privacy

Pair on a trusted LAN or use [Tailscale](https://tailscale.com/docs/how-to/connect-to-devices) for remote networks. Select the receiver's matching address. If pairing times out check guest network isolation, firewall access for Relay on TCP 49238, and the selected interface. Keep router port forwarding off.

Relay uses TLS 1.2 with ECDHE-PSK and ChaCha20-Poly1305. Pairing uses a scrypt-derived shared secret. Keep the code private. Keyboard and mouse hooks run only while paired. Input, including passwords typed while controlling the Mac, travels to the receiver. Relay does not log input events. Stop the receiver when finished. A disconnect should restore local control within several seconds.

## Build

Use Python 3.13 with OpenSSL PSK support, in a virtual environment on the target OS. Install dependencies with `python -m pip install -r requirements.txt`, run `python -m unittest -v`, then `python build.py`. Windows produces dist/Relay.exe. Mac produces dist/Relay.app and Relay-macOS.zip. The Actions workflow builds and smoke-tests releases on Windows x64, Apple silicon and Intel macOS. A version tag publishes a prerelease with checksums.
