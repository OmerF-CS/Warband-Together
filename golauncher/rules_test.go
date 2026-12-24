package main

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

func TestWorldRulesReachTheServers(t *testing.T) {
	config, err := os.ReadFile("../module_files/server/server_config.ini")
	if err != nil {
		t.Fatal(err)
	}
	rules := &Rules{BattleSize: 400, CombatSpeed: 3, PlayerDamage: 50, FriendlyFire: 50, LordHelp: 0, Loot: 300, Soldier: 5}
	out, err := rulesConfig(config, rules)
	if err != nil {
		t.Fatal(err)
	}
	if out, err = campaignSessionConfig(out, 2, false, ""); err != nil {
		t.Fatal(err)
	}
	coop := string(out)[strings.Index(string(out), "[Coop]"):]
	for _, want := range []string{"battle_size=400", "player_damage=50", "friendly_fire=50", "lord_help=0", "loot=300", "soldier=5", "save_slot=2", "native_menus=1"} {
		if strings.Count(coop, "\n"+want) != 1 {
			t.Fatalf("%s is not there exactly once:\n%s", want, coop)
		}
	}
	if same, _ := rulesConfig(config, nil); string(same) != string(config) {
		t.Fatal("a world without rules changed server_config.ini")
	}
	battle, err := os.ReadFile("../module_files/server/battle_0.txt")
	if err != nil {
		t.Fatal(err)
	}
	text := battleRules(string(battle), rules)
	for _, want := range []string{"set_combat_speed 3", "set_friendly_fire 1", "set_melee_friendly_fire 1", "set_friendly_fire_damage_friend_ratio 100", "set_friendly_fire_damage_self_ratio 0"} {
		if strings.Count(text, want) != 1 {
			t.Fatalf("%s is not there exactly once:\n%s", want, text)
		}
	}
	// The next world on the same files gets its own rules back.
	if back := battleRules(text, nil); back != string(battle) {
		t.Fatalf("the defaults were not restored:\n%s", back)
	}
	if !strings.HasSuffix(strings.TrimSpace(battleRules("set_port 1\r\nstart\r\n", rules)), "start") {
		t.Fatal("a missing command must be added before start")
	}
}

func TestWorldRulesAreCleanedAndKept(t *testing.T) {
	root := t.TempDir()
	t.Setenv("APPDATA", filepath.Join(root, "appdata"))
	a := &App{root: root, settings: Settings{Worlds: []World{{Name: "old", Slot: 0}}}}
	// Slot 0 belongs to the old world. Unlisted saves can occupy slots 1..6.
	// Keep discovery inside the fixture even if Windows redirects Documents.
	for _, name := range []string{"sg01.sav", "sg02.sav", "sg03.sav", "sg04.sav", "sg05.sav", "sg06.sav"} {
		if err := os.WriteFile(filepath.Join(root, name), []byte("occupied"), 0o600); err != nil {
			t.Fatal(err)
		}
	}
	localSaves := func(dir string, slot int) ([]string, error) {
		return findWorldSaves([]string{dir}, slot)
	}
	w, ok := a.newWorld("w", false, Rules{BattleSize: 9999, CombatSpeed: -1, PlayerDamage: 33, FriendlyFire: 7, LordHelp: 5, Loot: 7, Soldier: 0}, localSaves)
	if !ok || w.Slot != 7 {
		t.Fatalf("expected first free slot 7, got %+v (ok=%v)", w, ok)
	}
	if w.Rules == nil || *w.Rules != defaultRules() {
		t.Fatalf("%+v", w.Rules)
	}
	want := Rules{BattleSize: 500, CombatSpeed: 4, PlayerDamage: 25, FriendlyFire: 100, LordHelp: 2, Loot: 200, Soldier: 2}
	if !a.SetRules(w.Slot, want) || a.SetRules(8, want) {
		t.Fatal("rules went to the wrong world")
	}
	read := loadSettings(root)
	if len(read.Worlds) != 2 || read.Worlds[0].Rules != nil || read.Worlds[1].Slot != w.Slot || read.Worlds[1].Rules == nil || *read.Worlds[1].Rules != want {
		t.Fatalf("%+v", read.Worlds)
	}
}

func TestCoveredWindowDoesNotCloseTheWorld(t *testing.T) {
	set := func(ago time.Duration, left bool) {
		pingMu.Lock()
		lastPing, uiLeft = time.Now().Add(-ago), left
		pingMu.Unlock()
	}
	defer touchPing()
	for _, c := range []struct {
		ago           time.Duration
		session, left bool
		gone          bool
	}{{time.Second, false, false, false}, {10 * time.Second, false, false, true}, {70 * time.Second, true, false, false},
		{200 * time.Second, true, false, true}, {10 * time.Second, true, true, true}} {
		if set(c.ago, c.left); uiGone(c.session) != c.gone {
			t.Fatalf("%+v", c)
		}
	}
}
