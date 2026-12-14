<h1 align="center">Relay KVM</h1>

<p align="center">
  <strong>One keyboard. One mouse. A Mac and a PC.</strong><br>
  Press <kbd>F8</kbd> to switch control. Copy a screenshot on one computer and paste it on the other.
</p>

<p align="center">
  <a href="https://github.com/puniaruj/RelayKVM/releases/download/v0.7.0/Relay-Windows-Setup.exe"><strong>↓ Windows x64 Setup</strong></a>
  &nbsp; · &nbsp;
  <a href="https://github.com/puniaruj/RelayKVM/releases/download/v0.7.0/Relay-Mac-Apple-Silicon.pkg"><strong>↓ Mac · Apple silicon</strong></a>
  &nbsp; · &nbsp;
  <a href="https://github.com/puniaruj/RelayKVM/releases/download/v0.7.0/Relay-Mac-Intel.pkg"><strong>↓ Mac · Intel</strong></a>
</p>

<p align="center">
  <img src=".github/media/relay-desktop.png" width="820" alt="Relay on Windows with the connection window, quick panel sending a photo, and an incoming PDF request with Accept and Decline buttons">
</p>

Relay is a software KVM for a desk with two computers. Either computer can supply the keyboard and mouse. Each keeps its own screen and audio. Pair over a trusted local network or use [Tailscale](https://tailscale.com/docs/how-to/connect-to-devices) across networks. Relay needs no account or dedicated hardware.

| What you want to do | How it works |
| --- | --- |
| Type on the other computer | Press **F8**. Press it again to come back. |
| Copy text or a screenshot | Enable clipboard sharing on both computers. Copy and paste as usual, even if you haven't switched control. |
| Send a document | Drop it on the Mac menu bar icon or into either quick panel. The recipient can accept or decline each file. |
| Pick up tomorrow | Remember the pairing, enable automatic reconnect and choose **Open Relay at login** on both computers. Control starts on the sender. |

## Connect in a minute

1. Install the same build on both computers. On Mac, allow Relay in **Privacy & Security → Accessibility** and allow Input Monitoring if prompted.
2. Choose **Receiver** on the computer you want to control. Generate a strong code and start the receiver.
3. Choose **Sender** on the other computer. Enter the receiver’s address and code, then select **Connect**. Green means connected. Press **F8** to switch or **Ctrl + Esc** to return.

**Upgrading from 0.6 or earlier?** Mac and portable Windows users need one manual installation. [Migration steps](docs/guide.md#upgrading-from-06-or-earlier)

**Preview builds** are unsigned. Mac apps have ad hoc signatures and no Apple notarisation. Your OS may block installation. Use trusted devices and networks. Clipboard sync can expose passwords.

[Setup and troubleshooting](docs/guide.md) · [Shortcuts](docs/guide.md#shortcuts) · [Build from source](docs/build.md) · [Report a bug](https://github.com/puniaruj/RelayKVM/issues/new) · [Release notes and checksums](https://github.com/puniaruj/RelayKVM/releases)

## Licence

Relay’s original code is licensed under [GNU GPL version 3 only](LICENSE). See [licensing and distribution](docs/licensing.md) for source availability, third-party terms and redistribution steps.
