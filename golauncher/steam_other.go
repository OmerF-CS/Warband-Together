//go:build !windows

package main

// Windows disi: arayuzu gelistirmek/denemek icin sahte Steam (gercek ag yok).

func newSteam() Steam { return &fakeSteam{} }
