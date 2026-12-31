package engine

import (
	"archive/tar"
	"archive/zip"
	"compress/gzip"
	"crypto/sha256"
	"fmt"
	"io"
	"io/fs"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"strings"
)

func names() (folder, app, helper string) {
	switch runtime.GOOS {
	case "darwin":
		return "Cascade.app", "Contents/MacOS/Cascade", "Contents/MacOS/CascadeUpdate"
	case "windows":
		return "Cascade", "Cascade.exe", "CascadeUpdate.exe"
	}
	return "Cascade", "Cascade", "CascadeUpdate"
}
func fileHash(path string) (string, error) {
	f, err := os.Open(path)
	if err != nil {
		return "", err
	}
	defer f.Close()
	h := sha256.New()
	_, err = io.Copy(h, f)
	return fmt.Sprintf("%x", h.Sum(nil)), err
}

// Always extract into an empty, private, same-volume directory. Never restore
// ownership, links, special files, device names, setuid bits or xattrs.
func extract(archive, dest string, o Offer) error {
	folder, app, helper := names()
	f, err := os.Open(archive)
	if err != nil {
		return err
	}
	defer f.Close()
	h := sha256.New()
	n, err := io.Copy(h, io.LimitReader(f, o.Size+1))
	if err != nil || n != o.Size || fmt.Sprintf("%x", h.Sum(nil)) != o.SHA256 {
		return fmt.Errorf("hash")
	}
	if _, err = f.Seek(0, 0); err != nil {
		return err
	}
	if err = os.Mkdir(dest, 0700); err != nil {
		return err
	}
	root, err := os.OpenRoot(dest)
	if err != nil {
		return err
	}
	defer root.Close()
	left := int64(768 << 20)
	count := 0
	add := func(name string, mode fs.FileMode, size int64, r io.Reader) error {
		name = strings.TrimSuffix(name, "/")
		count++
		if count > 8192 || len(name) > 512 || size < 0 || size > left || !fs.ValidPath(name) || strings.ContainsAny(name, "\\:\x00") || !(name == folder || strings.HasPrefix(name, folder+"/")) || (!mode.IsDir() && !mode.IsRegular()) {
			return fmt.Errorf("invalid member")
		}
		local, err := filepath.Localize(name)
		if err != nil {
			return err
		}
		if mode.IsDir() {
			return root.MkdirAll(local, 0755)
		}
		left -= size
		if err = root.MkdirAll(filepath.Dir(local), 0755); err != nil {
			return err
		}
		perm := fs.FileMode(0644)
		if name == folder+"/"+app || name == folder+"/"+helper {
			perm = 0755
		}
		w, err := root.OpenFile(local, os.O_CREATE|os.O_EXCL|os.O_WRONLY, perm)
		if err != nil {
			return err
		}
		n, err := io.Copy(w, io.LimitReader(r, size+1))
		if err == nil {
			err = w.Sync()
		}
		ce := w.Close()
		if err != nil || n != size {
			return fmt.Errorf("member size")
		}
		return ce
	}
	if strings.HasSuffix(o.Name, ".zip") {
		z, err := zip.NewReader(f, n)
		if err != nil {
			return err
		}
		for _, e := range z.File {
			r, err := e.Open()
			if err != nil {
				return err
			}
			err = add(e.Name, e.Mode(), int64(e.UncompressedSize64), r)
			r.Close()
			if err != nil {
				return err
			}
		}
	} else {
		gz, err := gzip.NewReader(f)
		if err != nil {
			return err
		}
		defer gz.Close()
		tr := tar.NewReader(io.LimitReader(gz, 800<<20))
		for {
			e, err := tr.Next()
			if err == io.EOF {
				break
			}
			if err != nil {
				return err
			}
			if e.Typeflag != tar.TypeReg && e.Typeflag != tar.TypeDir {
				return fmt.Errorf("tar member")
			}
			if err = add(e.Name, e.FileInfo().Mode(), e.Size, tr); err != nil {
				return err
			}
		}
	}
	for _, p := range []string{app, helper} {
		st, err := root.Stat(filepath.Join(folder, p))
		if err != nil || !st.Mode().IsRegular() || st.Size() == 0 {
			return fmt.Errorf("missing executable")
		}
	}
	if runtime.GOOS == "darwin" {
		return exec.Command("/usr/bin/codesign", "--verify", "--strict", "--deep", filepath.Join(dest, folder)).Run()
	}
	return nil
}
