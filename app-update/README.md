# Cascade 0.1.1 BETA · self-update

The official Mac, Windows and two Linux packages include CascadeUpdate. The offline demo and the default local build omit it. The public repository is [rshagiev/cascade](https://github.com/rshagiev/cascade). Both 0.1.1 and its predecessor 0.1.0 use the signed channel identity `rshagiev/cascade-router-releases`. GitHub redirects the old URL. Changing only the signed repository field breaks validation even if downloads still work.

[Integration](integrate.py) reads `package.blood`, `package.lock` and the recursive `src/` tree. It stages Blood files by basename, so names must be unique. Keep the staging directory outside `src/` and use a separate Blood database for it.

The normal build needs no signing material. The separate native helper uses Go 1.25 or newer. The client embeds a GitHub release repository, the current version and a **public** Ed25519 verification key. No runtime override is accepted. A fork needs its own channel and key pair.

Run the following from the source root on Apple Silicon after building `build/local` as described in [BUILDING.md](../BUILDING.md). Use a new directory for the integrated source and for each package. The example uses an existing public key supplied by the builder, encoded as standard Base64 of 32 bytes.

```sh
export PATH="$HOME/.blood/bin:$PATH"
(cd app-update && go test -count=1 ./... && go vet ./...)
export CASCADE_UPDATE_REPO='OWNER/RELEASES-REPOSITORY'
export CASCADE_UPDATE_PIN="$(cat "$HOME/cascade-verification.pub")"
version=0.1.1
root="$PWD"
python3 app-update/integrate.py . build/integrated "$version"
(
  cd build/integrated
  blood --db "$root/build/up-db" test --timeout 150
  blood --db "$root/build/up-db" build cascade.main -o "$root/build/Cascade"
)
python3 app-update/assemble.py "$version" darwin arm64 "$root/build/Cascade" \
  "$root/build/local/Cascade.app/Contents/Resources/assets" "$root/build/package"
```

Replace the example repository with one you control. The local build has no need to publish anything. Keep the private key outside source, build and package directories. [The offline signer](cmd/sign/main.go) accepts a Base64-encoded 32-byte Ed25519 seed on standard input and checks that its public key matches the configured pin. Only a release maintainer creating a signed feed needs it. Never put the seed on a command line.

Use a new version for every published manifest. The helper reads `releases/latest/download/Cascade-stable.json`, verifies the signature, version, expiry and target, checks the package digest and waits for startup acknowledgement after swapping the installation. Tests use disposable values. Local keys cannot authenticate releases signed by another publisher.

The [0.1.1 release check](../docs/RELEASE-0.1.1.md) used the original 0.1.0 Mac app and the public redirect. A valid update must be strictly newer. The official app checks the offer again on click, verifies size and SHA-256, then waits for the replacement process to confirm its first frame. If startup fails, the helper attempts to restore the previous installation. The parent directory must be writable. Launch the installed copy outside the DMG.
