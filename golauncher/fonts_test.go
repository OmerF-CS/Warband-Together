package main

import (
	"os"
	"strings"
	"testing"
)

// COOP_FONT_ROOT=<game folder>: the real pictures.
func TestRealFonts(t *testing.T) {
	root := os.Getenv("COOP_FONT_ROOT")
	if root == "" {
		t.Skip("COOP_FONT_ROOT is unset")
	}
	for _, lang := range []string{"tr", "cns", gameLanguage("pt")} {
		list, picture := fontFiles(root, lang)
		os.Remove(list)
		lines := 0
		writeFont(root, lang, func(s string) { lines++; t.Log(s) })
		writeFont(root, lang, func(s string) { lines++; t.Log(s) })
		if lines != 1 {
			t.Fatalf("%s: %d lines", lang, lines)
		}
		f, err := readFont(list, picture)
		if err != nil {
			t.Fatal(err)
		}
		for _, r := range "Aağşиж中国你好" {
			if !f.has[int(r)] {
				t.Errorf("%s: %c is missing", lang, r)
			}
		}
		seen := map[int]bool{}
		for _, l := range f.letters {
			if seen[l.code] {
				t.Fatalf("%s: %d twice", lang, l.code)
			}
			seen[l.code] = true
		}
	}
}

func TestNoFontWithoutTheRightPictures(t *testing.T) {
	root := t.TempDir()
	said := ""
	writeFont(root, "tr", func(s string) { said = s })
	if list, _ := fontFiles(root, "tr"); !strings.Contains(said, "birlestirilmedi") {
		t.Fatal(said, list)
	}
}
