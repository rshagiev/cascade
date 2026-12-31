# Cascade · attribution and scope

The [MIT license](LICENSE) covers the original Cascade application code, tests, build scripts and documentation. Third-party components, data and brand marks retain their respective terms. No affiliation with the router manufacturers, VPN providers or listed services is implied.

- [Blood](https://github.com/anomalyco/blood) and its packages are resolved by the toolchain using [package.lock](package.lock). The optional update helper uses the Go standard library. See [third-party notices](packaging/THIRD-PARTY-NOTICES.txt) for Blood, its dependencies, Unicode, Go, wgpu-native and LLVM-MinGW. The snapshot contains no standalone font distribution.
- The [service directory](assets/route-catalog.json) is derived from [RockBlack-VPN/ip-address](https://github.com/RockBlack-VPN/ip-address/tree/6443fabdd70f43f167bd5885add6824e9c85945c). Preserve the [upstream license](assets/rockblack-license.txt). The additional Telegram IPv4 prefixes are sourced from its [published list](https://core.telegram.org/resources/cidr.txt).
- The globe uses [Natural Earth](https://www.naturalearthdata.com/about/terms-of-use/) public-domain land data. Cascade artwork is supplied as application resources, including the project icon and rendered frames. Service names, logos and other third-party marks belong to their owners. The code license does not grant trademark rights.
- The optional Windows installer uses [NSIS](https://nsis.sourceforge.io/Download). Its [distribution](https://sourceforge.net/projects/nsis/files/NSIS%203/3.13/) includes the license terms for NSIS and its compression modules. No installer binaries are vendored here.

The raw frame banks and indexed resources under `assets/` are inputs to the native packer. It checks reconstructed frames during the build. No design recordings, private profiles or live configuration exports are required.
