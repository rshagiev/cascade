<p align="right"><a href="https://github.com/rshagiev/cascade-router-releases/tree/source-v0.1.0">Source code</a> · <a href="BUILDING.md">Build</a> · <a href="README.md">Русский</a></p>
<p align="center">
  <img src="media/impulse.png" width="148" height="148" alt="Cascade icon">
</p>
<h1 align="center">Cascade</h1>
<p align="center"><strong>A VPN for your home. One connection for all your devices.</strong></p>
<p align="center">
  A native <a href="https://blood-lang.org/">Blood</a> app for WireGuard and AmneziaWG on Keenetic and Netcraze routers.<br>
  Choose which services use the VPN and which connect directly.
</p>
<p align="center">
  <strong>Download · 0.1.0 BETA</strong><br>
  <a href="https://github.com/rshagiev/cascade-router-releases/releases/latest/download/Cascade-Windows-x64.exe"><strong>Windows</strong></a>
  &nbsp; · &nbsp;
  <a href="https://github.com/rshagiev/cascade-router-releases/releases/latest/download/Cascade-macOS-arm64.dmg"><strong>macOS · Apple Silicon</strong></a>
  &nbsp; · &nbsp;
  <strong>Linux</strong> <a href="https://github.com/rshagiev/cascade-router-releases/releases/latest/download/Cascade-Linux-x64.run">x64</a> / <a href="https://github.com/rshagiev/cascade-router-releases/releases/latest/download/Cascade-Linux-arm64.run">ARM64</a>
</p>
<p align="center"><a href="https://github.com/rshagiev/cascade-router-releases/releases/latest/download/Cascade-Demo-Windows-x64.exe">Try without a router · Windows Demo</a></p>

![Telegram, ChatGPT and Discord selected for VPN routing](media/services.png)

<p align="center"><sub>Service selection · Cascade demo</sub></p>

## Download

The app and demo use **Russian**. [Cascade source code](https://github.com/rshagiev/cascade-router-releases/tree/source-v0.1.0) is available under the [MIT license](LICENSE). Third-party components, data and artwork retain [their own terms](NOTICE.md). Notices are also included in the packaged `assets` folder.

- **[Windows x64](https://github.com/rshagiev/cascade-router-releases/releases/latest/download/Cascade-Windows-x64.exe)** — run the EXE. Cascade installs for your account and opens. Use the Start menu next time.
- **[macOS · Apple Silicon](https://github.com/rshagiev/cascade-router-releases/releases/latest/download/Cascade-macOS-arm64.dmg)** — open the DMG, drag Cascade to Applications and open it there.
- **Linux · [x64](https://github.com/rshagiev/cascade-router-releases/releases/latest/download/Cascade-Linux-x64.run) / [ARM64](https://github.com/rshagiev/cascade-router-releases/releases/latest/download/Cascade-Linux-arm64.run)** — in your download folder, run `sh Cascade-Linux-x64.run` or `sh Cascade-Linux-arm64.run` without sudo. Cascade will appear in the applications menu.
- **[Windows Demo](https://github.com/rshagiev/cascade-router-releases/releases/latest/download/Cascade-Demo-Windows-x64.exe)** — open the EXE without installing it.

## First connection

Back up your router settings. Use a trusted home network because local IP login uses HTTP. In whole-network mode, a VPN outage cuts off internet access for that network.

1. Connect to your home network, click **Найти роутер** (Find router) and sign in as an administrator.
2. Choose a VPN profile and select services or the whole network.
3. Click **Настроить VPN** (Set up VPN) and wait for the connection check. Cascade skips WireGuard installation if already present and warns before a restart.

## FAQ

**Can I route only Telegram through the VPN?**  
Choose selected services and tick Telegram. Cascade checks existing rules and shows available coverage before applying changes. Services that share an IP address also share its route.

**Does Cascade include VPN access?**  
Bring a compatible `.conf` file from your provider or your own server. If your router already has a working VPN, you can add services without a new profile.

**Can I turn off my computer afterwards?**  
Yes. The router maintains the VPN connection.

**Can I try it without a Keenetic or Netcraze router?**  
Windows Demo simulates setup offline and leaves your network untouched.

## Beta limitations

We tested the offline interface on Mac and used a simulator for router operations. This release has not been tested on a physical router. On Ubuntu 24.04.3 x64, the installer ran and Cascade rendered its first frame offscreen via Vulkan. Interactive Linux GUI, Linux ARM64 and Windows runtime remain untested. macOS uses an ad hoc signature without notarization. Windows builds lack Authenticode signatures. Keep system protection enabled if the app is blocked.

Cascade offers updates in the app and checks the signed manifest and package checksum before installation. The demo has no updater.

[Release notes and checksums](https://github.com/rshagiev/cascade-router-releases/releases/latest) · [Report an issue](https://github.com/rshagiev/cascade-router-releases/issues)

Issues are public. Include your Cascade version, OS and the step that failed. Omit credentials, keys, addresses, configuration files and backups.

<details>
<summary>Manual downloads and verification</summary>

[Windows ZIP](https://github.com/rshagiev/cascade-router-releases/releases/latest/download/Cascade-Windows-x64.zip) · [Mac ZIP](https://github.com/rshagiev/cascade-router-releases/releases/latest/download/Cascade-macOS-arm64.zip) · [Linux x64](https://github.com/rshagiev/cascade-router-releases/releases/latest/download/Cascade-Linux-x64.tar.gz) · [Linux ARM64](https://github.com/rshagiev/cascade-router-releases/releases/latest/download/Cascade-Linux-arm64.tar.gz) · [Demo ZIP](https://github.com/rshagiev/cascade-router-releases/releases/latest/download/Cascade-Demo-Windows-x64.zip)

Extract the complete archive and keep the original folder layout.

[Installer checksums](https://github.com/rshagiev/cascade-router-releases/releases/latest/download/INSTALLER-SHA256SUMS) · [Ed25519 signature](https://github.com/rshagiev/cascade-router-releases/releases/latest/download/INSTALLER-SHA256SUMS.sig) · [Archive checksums](https://github.com/rshagiev/cascade-router-releases/releases/latest/download/SHA256SUMS) · [Update manifest](https://github.com/rshagiev/cascade-router-releases/releases/latest/download/Cascade-stable.json)

Windows installers use [NSIS 3.13](https://nsis.sourceforge.io/Download). [NSIS and LZMA source](https://sourceforge.net/projects/nsis/files/NSIS%203/3.13/).

</details>
