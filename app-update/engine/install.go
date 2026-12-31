package engine

import (
	"bufio"
	"fmt"
	"io"
	"os"
	"os/exec"
	"path/filepath"
	"strconv"
	"strings"
	"time"
)

func Run(args []string) error {
	if len(args) == 0 || Pin == "" || !slug.MatchString(Repo) || Number(Version) < 0 {
		return fmt.Errorf("unconfigured")
	}
	self, err := os.Executable()
	if err != nil {
		return err
	}
	self, err = filepath.EvalSymlinks(self)
	if err != nil {
		return err
	}
	cfg, err := os.UserConfigDir()
	if err != nil {
		return err
	}
	cfg = filepath.Join(cfg, "Cascade", "stable")
	if err = os.MkdirAll(cfg, 0700); err != nil {
		return err
	}
	l, err := lock(filepath.Join(cfg, "update.lock"))
	if err != nil {
		return err
	}
	defer l.Close()
	if args[0] == "apply" && len(args) == 2 {
		pid, err := strconv.Atoi(args[1])
		if err != nil || pid <= 1 {
			return fmt.Errorf("pid")
		}
		return apply(self, cfg, pid)
	}
	folder, _, helper := names()
	root := self
	for range strings.Split(helper, "/") {
		root = filepath.Dir(root)
	}
	if filepath.Base(root) != folder || filepath.Join(root, helper) != self {
		return fmt.Errorf("not installed")
	}
	if args[0] == "check" && len(args) == 1 {
		o, _, err := latest(github, cfg)
		if err != nil {
			return err
		}
		fmt.Print(o.ID)
		return nil
	}
	if args[0] != "stage" || len(args) != 2 {
		return fmt.Errorf("command")
	}
	runner, err := stage(github, root, cfg, args[1])
	if err == nil {
		fmt.Print(runner)
	}
	return err
}
func stage(get fetcher, root, cfg, id string) (string, error) {
	_, _, helper := names()
	o, raw, err := latest(get, cfg)
	if err != nil || o.ID != id {
		return "", fmt.Errorf("offer changed")
	}
	temp, err := os.MkdirTemp(filepath.Dir(root), ".cascade-update-")
	if err != nil {
		return "", err
	}
	ok := false
	defer func() {
		if !ok {
			os.RemoveAll(temp)
		}
	}()
	if err = os.WriteFile(filepath.Join(temp, "manifest"), raw, 0600); err != nil {
		return "", err
	}
	archive := filepath.Join(temp, "package")
	f, err := os.OpenFile(archive, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
	if err != nil {
		return "", err
	}
	err = get("download/v"+o.Version+"/"+o.Name, f, o.Size)
	if err == nil {
		err = f.Sync()
	}
	ce := f.Close()
	if err != nil {
		return "", err
	}
	if ce != nil {
		return "", ce
	}
	if err = extract(archive, filepath.Join(temp, "new"), o); err != nil {
		return "", err
	}
	binary, err := os.ReadFile(filepath.Join(root, helper))
	if err != nil {
		return "", err
	}
	runner := filepath.Join(temp, filepath.Base(helper))
	if err = os.WriteFile(runner, binary, 0700); err != nil {
		return "", err
	}
	ok = true
	return runner, nil
}

// The detached copy lives outside both installations. It never accepts a
// destination, command line or executable path from a release or a caller.
func apply(self, cfg string, pid int) error {
	folder, app, helper := names()
	dir := filepath.Dir(self)
	root := filepath.Join(filepath.Dir(dir), folder)
	if !strings.HasPrefix(filepath.Base(dir), ".cascade-update-") || filepath.Base(self) != filepath.Base(helper) {
		return fmt.Errorf("location")
	}
	// Do not hold a Windows current-directory handle inside the tree being moved.
	if err := os.Chdir(filepath.Dir(root)); err != nil {
		return err
	}
	for i := 0; !gone(pid); i++ {
		if i >= 600 {
			return fmt.Errorf("still open")
		}
		time.Sleep(100 * time.Millisecond)
	}
	st, err := os.Lstat(root)
	if err != nil || !st.IsDir() {
		return fmt.Errorf("not installed")
	}
	a, err := fileHash(self)
	if err != nil {
		return err
	}
	b, err := fileHash(filepath.Join(root, helper))
	if err != nil || a != b {
		return fmt.Errorf("stale updater")
	}
	// From this point the parent has quit and the old app has been identified.
	// Until the swap takes responsibility, every failed preflight reopens it.
	swapping := false
	defer func() {
		if !swapping {
			restart(root, app)
		}
	}()
	raw, err := os.ReadFile(filepath.Join(dir, "manifest"))
	if err != nil {
		return err
	}
	o, err := validate(raw, time.Now())
	if err != nil {
		return err
	}
	if err = remember(cfg, o); err != nil {
		return err
	}
	// Revalidate after the app exits. Never execute files left in staging.
	if err = os.RemoveAll(filepath.Join(dir, "new")); err != nil {
		return err
	}
	if err = extract(filepath.Join(dir, "package"), filepath.Join(dir, "verified"), o); err != nil {
		return err
	}
	swapping = true
	err = swap(root, filepath.Join(dir, "verified", folder), filepath.Join(dir, "previous"), app, o.Version, 45*time.Second)
	os.Remove(filepath.Join(dir, "package"))
	if err == nil {
		// Preserve user-added files even in a portable installation.
		previous := filepath.Join(dir, "previous")
		if cleanInstall(previous) {
			os.RemoveAll(previous)
		}
		os.Remove(filepath.Join(dir, "manifest"))
		os.Remove(filepath.Join(dir, "verified"))
		os.Remove(self)
		os.Remove(dir)
	}
	return err
}
func restart(root, app string) {
	cmd := exec.Command(filepath.Join(root, app))
	cmd.Dir = root
	if cmd.Start() == nil {
		cmd.Process.Release()
	}
}
func swap(root, next, old, app, version string, timeout time.Duration) error {
	if err := os.Rename(root, old); err != nil {
		restart(root, app)
		return err
	}
	if err := os.Rename(next, root); err != nil {
		if back := os.Rename(old, root); back != nil {
			return fmt.Errorf("restore %s: %w", old, back)
		}
		restart(root, app)
		return err
	}
	if err := healthy(root, app, version, timeout); err != nil {
		if back := os.Rename(root, next); back != nil {
			return fmt.Errorf("retained %s: %w", old, back)
		}
		if back := os.Rename(old, root); back != nil {
			return fmt.Errorf("restore %s: %w", old, back)
		}
		restart(root, app)
		return err
	}
	return nil
}
func healthy(root, app, version string, timeout time.Duration) error {
	cmd := exec.Command(filepath.Join(root, app))
	cmd.Dir = root
	cmd.Env = append(os.Environ(), "CASCADE_EXPECT_VERSION="+version)
	r, w, err := os.Pipe()
	if err != nil {
		return err
	}
	defer r.Close()
	cmd.Stdout = w
	err = cmd.Start()
	w.Close()
	if err != nil {
		return err
	}
	ack := make(chan bool, 1)
	go func() {
		s := bufio.NewScanner(io.LimitReader(r, 8192))
		for s.Scan() {
			if s.Text() == "cascade-ready/"+version {
				ack <- true
				return
			}
		}
		ack <- false
	}()
	exited := make(chan struct{})
	go func() { cmd.Wait(); close(exited) }()
	select {
	case ok := <-ack:
		if ok {
			select {
			case <-time.After(1500 * time.Millisecond):
				return nil
			case <-exited:
			}
		}
	case <-time.After(timeout):
	case <-exited:
	}
	cmd.Process.Kill()
	<-exited
	return fmt.Errorf("startup failed")
}

// App settings live outside the install directory. Keep a portable tree if
// anything outside the packaged directories might belong to the owner.
func cleanInstall(root string) bool {
	_, app, helper := names()
	items, e := os.ReadDir(root)
	if e != nil {
		return false
	}
	for _, item := range items {
		n := item.Name()
		if item.IsDir() {
			if (app == "Contents/MacOS/Cascade" && n == "Contents") || (app != "Contents/MacOS/Cascade" && (n == "assets" || n == "lib" || n == "share")) {
				continue
			}
		} else if n == app || n == helper {
			continue
		}
		return false
	}
	return true
}
