package engine

import (
	"bytes"
	"crypto/ed25519"
	"crypto/sha256"
	"encoding/base64"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"os"
	"path/filepath"
	"regexp"
	"runtime"
	"strings"
	"time"
)

// Set only at link time. No environment or command-line trust overrides.
var Repo, Pin, Version string

const maxPackage = 384 << 20

var slug = regexp.MustCompile("^[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9][A-Za-z0-9_.-]*$")
var semver = regexp.MustCompile("^(0|[1-9][0-9]{0,5})[.](0|[1-9][0-9]{0,5})[.](0|[1-9][0-9]{0,5})$")
var digest = regexp.MustCompile("^[0-9a-f]{64}$")

func Number(v string) int64 {
	if !semver.MatchString(v) {
		return -1
	}
	var a, b, c int64
	fmt.Sscanf(v, "%d.%d.%d", &a, &b, &c)
	return (a*1000000+b)*1000000 + c
}
func Asset(platform, arch string) string {
	cpu := map[string]string{"amd64": "x64", "arm64": "arm64"}[arch]
	if cpu == "" {
		return ""
	}
	switch platform {
	case "darwin":
		return "Cascade-macOS-" + arch + ".zip"
	case "linux":
		return "Cascade-Linux-" + cpu + ".tar.gz"
	case "windows":
		return "Cascade-Windows-" + cpu + ".zip"
	}
	return ""
}

type File struct {
	Size   int64
	SHA256 string
}
type Manifest struct {
	Product, Repository, Version string
	Expires                      int64
	Files                        map[string]File
}
type Envelope struct{ Payload, Signature []byte }
type Offer struct {
	Manifest
	ID, Name string
	File
}

func validate(raw []byte, now time.Time) (Offer, error) {
	var o Offer
	var e Envelope
	key, err := base64.StdEncoding.DecodeString(Pin)
	if err != nil || len(key) != 32 || !slug.MatchString(Repo) || Number(Version) < 0 || len(raw) > 65536 || json.Unmarshal(raw, &e) != nil || !ed25519.Verify(key, e.Payload, e.Signature) {
		return o, fmt.Errorf("signature")
	}
	var m Manifest
	if json.Unmarshal(e.Payload, &m) != nil || m.Repository != Repo || m.Product != "Cascade/stable/1" || m.Expires <= now.Unix() || Number(m.Version) <= Number(Version) {
		return o, fmt.Errorf("channel, expiry or version")
	}
	name := Asset(runtime.GOOS, runtime.GOARCH)
	f, ok := m.Files[name]
	if !ok || name == "" || f.Size <= 0 || f.Size > maxPackage || !digest.MatchString(f.SHA256) {
		return o, fmt.Errorf("target")
	}
	return Offer{m, fmt.Sprintf("%x", sha256.Sum256(e.Payload)), name, f}, nil
}

type fetcher func(string, io.Writer, int64) error

func github(asset string, w io.Writer, limit int64) error {
	if !slug.MatchString(Repo) {
		return fmt.Errorf("unconfigured")
	}
	client := http.Client{Timeout: 180 * time.Second, CheckRedirect: func(r *http.Request, prev []*http.Request) error {
		h := r.URL.Hostname()
		if len(prev) > 6 || r.URL.Scheme != "https" || r.URL.User != nil || r.URL.Port() != "" || (h != "github.com" && h != "release-assets.githubusercontent.com" && h != "objects.githubusercontent.com") {
			return fmt.Errorf("redirect")
		}
		return nil
	}}
	if limit == 65536 {
		client.Timeout = 8 * time.Second
	}
	resp, err := client.Get("https://github.com/" + Repo + "/releases/" + asset)
	if err != nil {
		return err
	}
	defer resp.Body.Close()
	if resp.StatusCode != 200 || resp.ContentLength > limit {
		return fmt.Errorf("size or status")
	}
	n, err := io.Copy(w, io.LimitReader(resp.Body, limit+1))
	if err != nil || n > limit {
		return fmt.Errorf("transfer")
	}
	return nil
}

// Once a newer signed release is seen, reject older manifests and equivocation.
func remember(dir string, o Offer) error {
	file := filepath.Join(dir, "latest")
	b, err := os.ReadFile(file)
	if err == nil {
		v, id, ok := strings.Cut(string(b), " ")
		if !ok || !digest.MatchString(id) || Number(v) < 0 || Number(v) > Number(o.Version) || (v == o.Version && id != o.ID) {
			return fmt.Errorf("replay")
		}
		if v == o.Version {
			return nil
		}
	} else if !os.IsNotExist(err) {
		return err
	}
	tmp, err := os.CreateTemp(dir, ".latest-")
	if err != nil {
		return err
	}
	defer os.Remove(tmp.Name())
	_, err = tmp.WriteString(o.Version + " " + o.ID)
	if err == nil {
		err = tmp.Sync()
	}
	ce := tmp.Close()
	if err != nil {
		return err
	}
	if ce != nil {
		return ce
	}
	return os.Rename(tmp.Name(), file)
}
func latest(get fetcher, dir string) (Offer, []byte, error) {
	var b bytes.Buffer
	if err := get("latest/download/Cascade-stable.json", &b, 65536); err != nil {
		return Offer{}, nil, err
	}
	o, err := validate(b.Bytes(), time.Now())
	if err == nil {
		err = remember(dir, o)
	}
	return o, b.Bytes(), err
}
