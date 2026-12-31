//go:build windows

package engine

import (
	"errors"
	"os"
	"syscall"
)

func lock(p string) (*os.File, error) {
	name, e := syscall.UTF16PtrFromString(p)
	if e != nil {
		return nil, e
	}
	h, e := syscall.CreateFile(name, syscall.GENERIC_READ|syscall.GENERIC_WRITE, 0, nil, syscall.OPEN_ALWAYS, syscall.FILE_ATTRIBUTE_NORMAL, 0)
	if e != nil {
		return nil, e
	}
	return os.NewFile(uintptr(h), p), nil
}
func gone(pid int) bool {
	h, e := syscall.OpenProcess(syscall.SYNCHRONIZE, false, uint32(pid))
	if e != nil {
		return errors.Is(e, syscall.Errno(87))
	}
	defer syscall.CloseHandle(h)
	s, e := syscall.WaitForSingleObject(h, 0)
	return e == nil && s == syscall.WAIT_OBJECT_0
}
