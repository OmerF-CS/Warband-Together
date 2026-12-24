//go:build !windows

package main

import (
	"fmt"
	"os/exec"
)

// Linux: yalnizca arayuz testi icin (exe yerine kabuk betigi calistirilir)
func startServerProcess(exe string, args []string, dir string) (*exec.Cmd, error) {
	cmd := exec.Command("sh", append([]string{exe}, args...)...)
	cmd.Dir = dir
	return cmd, cmd.Start()
}
func startGameProcess(exe string, args []string, dir string) (*exec.Cmd, error) {
	return startServerProcess(exe, args, dir)
}
func processRunning(exeName string) bool          { return false }
func openAppWindow(url, profile string) *exec.Cmd { fmt.Println("UI:", url); return nil }
func messageBox(title, text string)               { fmt.Println(title+":", text) }
func documentsDirs() []string                     { return commonDocumentsDirs() }
func steamRoots() []string                        { return nil }

func ensureDesktopShortcut(targetExe string) bool { return false }

func keepAwake()               {}
func systemLanguageID() uint16 { return 0 }
func freeMemoryMB() int        { return -1 }
func raisePriority()           {}
