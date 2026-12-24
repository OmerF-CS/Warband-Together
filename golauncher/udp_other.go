//go:build !windows

package main

import "errors"

func optionUnknown(error) bool { return false }

func plainUDP(port, peer int) (localUDP, error) { return nil, errors.New("only for Windows") }
