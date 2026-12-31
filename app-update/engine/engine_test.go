package engine

import (
	"archive/zip"
	"bytes"
	"crypto/ed25519"
	"crypto/sha256"
	"encoding/base64"
	"encoding/json"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"runtime"
	"strings"
	"testing"
	"time"
)

func must(t *testing.T, e error) {
	t.Helper()
	if e != nil {
		t.Fatal(e)
	}
}
func fixture(t *testing.T, body []byte) (Manifest, func(Manifest) []byte) {
	pub, key, e := ed25519.GenerateKey(nil)
	must(t, e)
	Pin = base64.StdEncoding.EncodeToString(pub)
	Repo = "local/cascade"
	Version = "1.0.1"
	name := Asset(runtime.GOOS, runtime.GOARCH)
	m := Manifest{"Cascade/stable/1", Repo, "1.0.10", time.Now().Unix() + 3600, map[string]File{name: {int64(len(body)), fmt.Sprintf("%x", sha256.Sum256(body))}}}
	return m, func(m Manifest) []byte {
		b, e := json.Marshal(m)
		must(t, e)
		raw, e := json.Marshal(Envelope{b, ed25519.Sign(key, b)})
		must(t, e)
		return raw
	}
}
func TestTrust(t *testing.T) {
	m, seal := fixture(t, []byte("archive"))
	now := time.Now()
	raw := seal(m)
	o, e := validate(raw, now)
	must(t, e)
	if o.Version != "1.0.10" {
		t.Fatal(o)
	}
	raw[25] ^= 1
	if _, e = validate(raw, now); e == nil {
		t.Fatal("modified envelope")
	}
	if _, e = validate(seal(m), now.Add(2*time.Hour)); e == nil {
		t.Fatal("expired")
	}
	for _, v := range []string{"1.0.0", "1.0.1", "1.0.02", "2.0.0-rc.1", "1.2.9999999", "1.1.1/../"} {
		x := m
		x.Version = v
		if _, e = validate(seal(x), now); e == nil {
			t.Fatal(v)
		}
	}
	x := m
	x.Files = map[string]File{"wrong": {}}
	if _, e = validate(seal(x), now); e == nil {
		t.Fatal("wrong platform")
	}
	x = m
	x.Repository = "another/repo"
	if _, e = validate(seal(x), now); e == nil {
		t.Fatal("wrong repository")
	}
	dir := t.TempDir()
	must(t, remember(dir, o))
	x = m
	x.Version = "1.0.9"
	r, e := validate(seal(x), now)
	must(t, e)
	if remember(dir, r) == nil {
		t.Fatal("replay")
	}
	r = o
	r.ID = strings.Repeat("1", 64)
	if remember(dir, r) == nil {
		t.Fatal("equivocation")
	}
	Pin = base64.StdEncoding.EncodeToString(make([]byte, 32))
	if _, e = validate(seal(m), now); e == nil {
		t.Fatal("wrong key")
	}
}
func TestTargets(t *testing.T) {
	for _, c := range [][3]string{{"linux", "amd64", "Cascade-Linux-x64.tar.gz"}, {"linux", "arm64", "Cascade-Linux-arm64.tar.gz"}, {"darwin", "arm64", "Cascade-macOS-arm64.zip"}, {"windows", "amd64", "Cascade-Windows-x64.zip"}, {"windows", "386", ""}} {
		if Asset(c[0], c[1]) != c[2] {
			t.Fatal(c)
		}
	}
}
func TestRejectArchive(t *testing.T) {
	dir := t.TempDir()
	for i, name := range []string{"../outside", "Cascade.app/../outside", "Cascade.app/evil", "C:/temp/file", "/absolute"} {
		var buf bytes.Buffer
		z := zip.NewWriter(&buf)
		h := zip.FileHeader{Name: name}
		if i == 2 {
			h.SetMode(os.ModeSymlink | 0777)
		}
		w, e := z.CreateHeader(&h)
		must(t, e)
		_, e = w.Write([]byte("test"))
		must(t, e)
		must(t, z.Close())
		p := filepath.Join(dir, "asset")
		must(t, os.WriteFile(p, buf.Bytes(), 0600))
		o := Offer{Name: "test.zip", File: File{int64(buf.Len()), fmt.Sprintf("%x", sha256.Sum256(buf.Bytes()))}}
		if extract(p, filepath.Join(dir, fmt.Sprint(i)), o) == nil {
			t.Fatal(name)
		}
	}
	if _, e := os.Stat(filepath.Join(dir, "outside")); !os.IsNotExist(e) {
		t.Fatal("escape")
	}
}
func TestDownload(t *testing.T) {
	dir := t.TempDir()
	root := filepath.Join(dir, "Cascade.app")
	must(t, os.Mkdir(root, 0700))
	m, seal := fixture(t, []byte("archive"))
	raw := seal(m)
	o, e := validate(raw, time.Now())
	must(t, e)
	hits := 0
	get := func(p string, w io.Writer, _ int64) error {
		hits++
		if p == "latest/download/Cascade-stable.json" {
			_, e = w.Write(raw)
		} else if p == "download/v1.0.10/"+o.Name {
			_, e = w.Write([]byte("changed"))
		} else {
			t.Fatal(p)
		}
		return e
	}
	if _, e = stage(get, root, dir, "other"); e == nil || hits != 1 {
		t.Fatal("changed offer")
	}
	if _, e = stage(get, root, dir, o.ID); e == nil || e.Error() != "hash" || hits != 3 {
		t.Fatal("hash", e)
	}
}
func TestLock(t *testing.T) {
	p := filepath.Join(t.TempDir(), "lock")
	a, e := lock(p)
	must(t, e)
	defer a.Close()
	if b, e := lock(p); e == nil {
		b.Close()
		t.Fatal("concurrent update")
	}
}
func TestRestartAndRollback(t *testing.T) {
	if runtime.GOOS == "windows" {
		t.Skip("POSIX fixture")
	}
	for _, tc := range []struct {
		script string
		ok     bool
	}{{"exit 1", false}, {"echo cascade-ready/2.0.0; exit 0", false}, {"exec sleep 2", false}, {"echo cascade-ready/2.0.0; exec sleep 2", true}} {
		dir := t.TempDir()
		root := filepath.Join(dir, "installed")
		next := filepath.Join(dir, "next")
		old := filepath.Join(dir, "previous")
		for _, p := range []string{root, next} {
			must(t, os.Mkdir(p, 0700))
		}
		must(t, os.WriteFile(filepath.Join(dir, "settings"), []byte("untouched"), 0600))
		orig := "#!/bin/sh\nexit 0\n"
		must(t, os.WriteFile(filepath.Join(root, "app"), []byte(orig), 0700))
		must(t, os.WriteFile(filepath.Join(next, "app"), []byte("#!/bin/sh\n"+tc.script+"\n"), 0700))
		e := swap(root, next, old, "app", "2.0.0", 500*time.Millisecond)
		if (e == nil) != tc.ok {
			t.Fatal(tc, e)
		}
		b, e := os.ReadFile(filepath.Join(root, "app"))
		must(t, e)
		if (string(b) == orig) == tc.ok {
			t.Fatal("unexpected version")
		}
		b, e = os.ReadFile(filepath.Join(dir, "settings"))
		must(t, e)
		if string(b) != "untouched" {
			t.Fatal("settings")
		}
	}
}

func TestKeepUnmanaged(t *testing.T) {
	dir := t.TempDir()
	must(t, os.WriteFile(filepath.Join(dir, "user.conf"), []byte("fixture"), 0600))
	if cleanInstall(dir) {
		t.Fatal("portable data")
	}
}
