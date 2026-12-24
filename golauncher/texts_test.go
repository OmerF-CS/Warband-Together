package main

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

func TestTextListsForGuestsInAnotherLanguage(t *testing.T) {
	root := t.TempDir()
	put := func(path, text string) string {
		full := filepath.Join(root, filepath.FromSlash(path))
		os.MkdirAll(filepath.Dir(full), 0o755)
		os.WriteFile(full, []byte(text), 0o644)
		return full
	}
	mod := "Modules/" + modName + "/"
	for _, name := range englishFiles {
		put(mod+name, "header\r\n")
	}
	put(mod+"strings.txt", "stringsfile version 1\r\n2\r\nstr_a {s1}_of_{s2}\r\nstr_b Hello_there.\r\n")
	put(mod+"troops.txt", "troopsfile version 2\r\n1\r\ntrp_knight_1_1 Count_Klargus Klargus 0 1\r\n")
	put(mod+"parties.txt", "partiesfile version 1\r\n1 1\r\n 1 14 14 p_town_1 Sargoth 1 2\r\n")
	put(mod+"factions.txt", "factionsfile version 1\r\n2\r\nfac_a Commoners 0 1\r\n 0.9\r\n0 fac_b Kingdom_of_X 0 1\r\n")
	put(mod+"menus.txt", "menusfile version 1\r\n 1 2\r\nmenu_a 0 You_rest. none 1 5 1 7 2\r\n mno_a 1 4 1 2 Go_on. 0 .  mno_b 0 Leave. 1 6 0 . \r\n")
	put("languages/tr/game_strings.csv", "\ufeffstr_a|eski\r\nstr_b|Selam.\r\ndlga_x|yok\r\nui_x|yok\r\n")
	put(mod+"languages/tr/strings.csv", "str_a|{s2}, {s1}\r\n")
	read := func(lang string) string {
		data, _ := os.ReadFile(filepath.Join(root, "WSE", modName, "coop_text_"+lang+".txt"))
		_, rest, _ := strings.Cut(string(data), "\n")
		return rest
	}
	logs := 0
	run := func() { writeTextLists(root, func(string) { logs++ }) }
	run()
	want := "str_a|{s1} of {s2}\nstr_b|Hello there.\nmenu_a|You rest.\nmno_a|Go on.\nmno_b|Leave.\n" +
		"trp_knight_1_1|Count Klargus\ntrp_knight_1_1_pl|Klargus\np_town_1|Sargoth\nfac_a|Commoners\nfac_b|Kingdom of X\n"
	if got := read("en"); got != want {
		t.Fatalf("%q", got)
	}
	if got := read("tr"); got != "str_a|{s2}, {s1}\nstr_b|Selam.\n" {
		t.Fatalf("%q", got)
	}
	run()
	if logs != 1 {
		t.Fatalf("written again without a change (%d)", logs)
	}
	path := put(mod+"languages/tr/strings.csv", "str_a|{s2} {s1}\r\n")
	os.Chtimes(path, time.Now(), time.Now().Add(time.Minute))
	run()
	if got := read("tr"); logs != 2 || !strings.HasPrefix(got, "str_a|{s2} {s1}\n") {
		t.Fatalf("%d %q", logs, got)
	}
}

func TestLauncherLanguageFollowsWindowsAndSettings(t *testing.T) {
	for id, want := range map[uint16]string{0x041f: "tr", 0x0409: "en", 0x0804: "cns", 0x0c0a: "es", 0x0419: "ru", 0x0416: "pt", 0: "en", 0x0411: "en"} {
		if got := launcherLanguage(id); got != want {
			t.Fatalf("%x: %s", id, got)
		}
	}
	t.Setenv("APPDATA", t.TempDir())
	a := &App{settings: Settings{Lang: "de"}}
	path := filepath.Join(filepath.Dir(settingsDir()), "Mount&Blade Warband WSE2", "language.txt")
	os.MkdirAll(filepath.Dir(path), 0o755)
	os.WriteFile(path, []byte("tr"), 0o644) // picked in the game, or by another launcher
	a.useLauncherLanguage()
	if got, _ := os.ReadFile(path); string(got) != "de" {
		t.Fatalf("%q", got)
	}
}

// Builds the lists from a real installation: COOP_TEXT_ROOT=<game folder>.
func TestRealTextLists(t *testing.T) {
	root := os.Getenv("COOP_TEXT_ROOT")
	if root == "" {
		t.Skip("COOP_TEXT_ROOT is unset")
	}
	writeTextLists(root, func(line string) { t.Log(line) })
}
