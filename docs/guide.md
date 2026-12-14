# Using Relay

## Quick start

> [!IMPORTANT]
> Install the **same version on both computers**. The installers and Windows app are unsigned. The Mac builds are ad hoc signed and have no Apple notarization. Your operating system may warn or block launch. Review the [release and checksums](https://github.com/puniaruj/RelayKVM/releases) before running a preview build.

1. **Install Relay on both computers.** On Windows, run `Relay-Windows-Setup.exe` and open Relay from Start. On Mac, check **About This Mac**. Choose Apple silicon for an M-series chip or Intel for an Intel processor. Run the matching `.pkg` and open Relay from Applications.
2. **Allow Mac input access.** In **System Settings → Privacy & Security → Accessibility**, allow Relay. For a Mac sender, allow Input Monitoring if prompted. Reopen Relay after changing permissions. Allow local network access if requested.
3. **Set up the receiver.** On the computer you want to control, choose **Receiver**. Select its Wi-Fi or Tailscale IPv4 address, choose **Generate** and click **Start receiver**. Keep the address and code handy.
4. **Connect the sender.** On the computer with the physical keyboard and mouse, choose **Sender**. Enter the receiver's address and exact code, then click **Connect**.
5. **Try the switch.** When the icon turns green, release held keys and buttons, press <kbd>F8</kbd> and type in a blank document on the receiver. Press <kbd>F8</kbd> again to return.

**Green** means connected. **Gray** means disconnected. Click the menu bar or tray icon to see which computer has control, send a file or open the full app. Closing the window leaves Relay running. Choose **Quit Relay** to exit.

### Upgrading from 0.6 or earlier

Quit Relay on both computers. Install the current Mac package manually once. For portable Windows, disable **Open Relay at login**, quit the portable app, run Setup, then re-enable startup from the installed copy. Windows Setup users can update from Settings. Reopen Relay after installation. Uninstall on Windows through **Settings → Apps → Installed apps**.

## Sharing files and clipboard contents

**Send a file without enabling clipboard sync.** Drop a regular file onto the Mac menu bar icon or open the quick panel on either computer and choose **Browse**. The recipient sees the file name and size before any file contents are sent. Requests expire after two minutes. Accepted files go to `Downloads/Relay`. Relay verifies the SHA-256 digest and numbers duplicate names to preserve existing files.

**Copy text and images.** While disconnected, enable **Settings → Share text and images both ways** on both computers and reconnect. Only new copies sync. For example, copy a screenshot on Windows, switch to your Mac and paste into a document.

**Copy files in Finder or Explorer.** A copied photo file is different from copied image pixels. Also enable **Offer files copied in Finder or Explorer** on the copying computer. After acceptance, the recipient can paste the saved file into a folder. The last accepted file remains on the clipboard.

<details>
<summary>Transfer limits and privacy</summary>

- Clipboard transfers support up to 16 MiB of UTF-8 text or encoded PNG data and images up to 24 megapixels. Send larger images as files.
- Send up to 64 files per batch. Zip folders first. Download cloud-only files locally before sending. Hidden files, symbolic links and incompatible names are unsupported.
- Clipboard sync can replace existing contents and expose copied passwords. Clipboard history or cloud sync may retain copies. Disable file offers if you don't want copied file names shared.
- Accept only files you expect. Relay does not open incoming files automatically.

</details>

## Shortcuts

| On the sender | Result |
| --- | --- |
| <kbd>F8</kbd> or <kbd>Fn</kbd> + <kbd>F8</kbd> | Switch keyboard and mouse together |
| <kbd>Ctrl</kbd> + <kbd>Esc</kbd> | Return control to the sender |
| Windows → Mac · Win + Space | Open Spotlight |
| Windows → Mac · Win + Tab or left Alt + Tab | Switch Mac apps. Add Shift to cycle backwards. |
| Windows → Mac · left Ctrl + C / V / Z | Copy, paste or undo |
| Windows → Mac · Win + Q | Quit the active Mac app |
| Mac → Windows · Command + Tab | Switch Windows apps |
| Mac → Windows · Command + C / V / Z | Copy, paste or undo |

<details>
<summary>Modifier keys and keyboard layouts</summary>

On a Windows sender, left Ctrl and Win act as Command, right Ctrl acts as Mac Control and Alt acts as Option. Left Alt + Space also opens Spotlight. Left Alt stays mapped to Command after a Spotlight or app-switching gesture until released.

On a Mac sender, Command maps to Windows Ctrl, Option to Alt and Control to the Windows key. Relay reserves F8 while connected. The target is a US ANSI keyboard in an unlocked desktop session. Other layouts, secure prompts and apps using raw input may behave differently.

</details>

## Troubleshooting

| Symptom | First thing to check |
| --- | --- |
| Both computers are waiting | Choose one sender and one receiver. Start the receiver first. |
| Can't connect | Use the receiver's current private IPv4 address. Check guest Wi-Fi isolation and firewall access on TCP 49238. Keep router port forwarding off. |
| Paired but no input | Recheck Mac permissions and try Fn + F8. Test outside an elevated or secure window. |
| A photo won't paste | Use **Copy Image** for image pixels. For a photo selected in a folder, enable file offers or use the drop zone. |
| Want to reverse the setup | Disconnect both computers, swap roles and enter the new receiver's address. Relay remembers one pairing per computer. |
| Update won't install | Quit both copies and use [GitHub Releases](https://github.com/puniaruj/RelayKVM/releases). Choose the installer for your computer. |

## Trust and updates

Pair only computers you trust. The sender can control a signed-in desktop. Use a generated code or a long, unique passphrase. **A short or predictable code makes it easier for someone else to take control.** To revoke access, stop the receiver, generate a new code and restart it. **Forget pairing** removes saved details locally.

<details>
<summary>Connection, credential storage and update checks</summary>

- Input, clipboard data and files travel over an authenticated TLS 1.2 connection using ECDHE-PSK and ChaCha20-Poly1305. Relay derives the shared key using scrypt. It does not log keystrokes.
- Remembered codes use macOS Keychain or Windows Credential Manager. The address, role and reconnect preference live in your user profile.
- Automatic checks contact GitHub on launch and every 12 hours while running. Disable them in Settings if you prefer. Checks include preview releases. You choose when to install.
- **Open installer** checks the size and SHA-256 digest of the native installer against GitHub metadata. Relay quits so you can complete installation. Reopen the app afterwards. These checks rely on GitHub and HTTPS. The updater does not verify an independent publisher signature. macOS may request permissions again.

</details>
