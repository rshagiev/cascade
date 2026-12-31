// Offline tooling. The private key never goes into a bundle or process argument.
package main

import (
	"cascade.local/update/engine"
	"crypto/ed25519"
	"crypto/sha256"
	"encoding/base64"
	"encoding/json"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"time"
)

func must(err error) {
	if err != nil {
		panic(err)
	}
}
func main() {
	if len(os.Args) < 5 {
		panic("sign owner/repo version output.json asset... < seed.base64")
	}
	m := engine.Manifest{Product: "Cascade/stable/1", Repository: os.Args[1], Version: os.Args[2], Expires: time.Now().Add(180 * 24 * time.Hour).Unix(), Files: map[string]engine.File{}}
	if engine.Number(m.Version) < 0 {
		panic("version")
	}
	seed, err := io.ReadAll(io.LimitReader(base64.NewDecoder(base64.StdEncoding, os.Stdin), 33))
	must(err)
	if len(seed) != 32 {
		panic("Ed25519 seed length")
	}
	key := ed25519.NewKeyFromSeed(seed)
	if base64.StdEncoding.EncodeToString(key.Public().(ed25519.PublicKey)) != os.Getenv("CASCADE_UPDATE_PIN") {
		panic("unexpected signing key")
	}
	for _, p := range os.Args[4:] {
		name := filepath.Base(p)
		if _, ok := m.Files[name]; ok {
			panic("duplicate asset")
		}
		valid := false
		for _, platform := range []string{"darwin", "linux", "windows"} {
			for _, cpu := range []string{"arm64", "amd64"} {
				if engine.Asset(platform, cpu) == name {
					valid = true
				}
			}
		}
		if !valid {
			panic("unknown asset")
		}
		f, err := os.Open(p)
		must(err)
		h := sha256.New()
		n, err := io.Copy(h, f)
		must(err)
		must(f.Close())
		if n == 0 || n > 384<<20 {
			panic("asset size")
		}
		m.Files[name] = engine.File{Size: n, SHA256: fmt.Sprintf("%x", h.Sum(nil))}
	}
	b, err := json.Marshal(m)
	must(err)
	e := engine.Envelope{Payload: b, Signature: ed25519.Sign(key, b)}
	out, err := os.OpenFile(os.Args[3], os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0644)
	must(err)
	must(json.NewEncoder(out).Encode(e))
	must(out.Close())
}
