package main

import (
	"bytes"
	"os"
	"path/filepath"
	"testing"
)

func asTestBuild(t *testing.T, kind string) {
	old := testBuild
	testBuild = kind
	t.Cleanup(func() { testBuild = old })
}

func TestWSEPatchListsFit(t *testing.T) {
	seen := map[string]bool{}
	for _, b := range wseBuilds {
		lists := [][]patch{b.clientList, b.battleList}
		sums := []string{b.client, b.server, b.battle, b.clientSum, b.battleSum}
		for _, s := range b.serverSets {
			lists, sums = append(lists, s.list), append(sums, s.sum)
		}
		for _, sum := range sums {
			if len(sum) != 64 || seen[sum] {
				t.Fatalf("%s: sum %q", b.name, sum)
			}
			seen[sum] = true
		}
		for _, list := range lists {
			if len(list) == 0 {
				t.Fatalf("%s: an empty list", b.name)
			}
			for i, p := range list {
				if len(p.old) != len(p.new) || len(p.new) == 0 || p.off <= 0 {
					t.Fatalf("%s: %+v", b.name, p)
				}
				for _, q := range list[:i] { // no two changes on the same bytes
					if p.off < q.off+len(q.old)/2 && q.off < p.off+len(p.old)/2 {
						t.Fatalf("%s: %#x and %#x", b.name, p.off, q.off)
					}
				}
			}
		}
	}
}

// WSE2_1158 and WSE2_1159 point at the Warband folders of the two releases.
func TestWSEBuildsPatchTheRealFiles(t *testing.T) {
	asTestBuild(t, "1")
	ran := false
	root := t.TempDir() // the same folder for both: a player who updates WSE2 has the old copies there
	for _, c := range []struct {
		env string
		b   *wseBuild
	}{{"WSE2_1158", &wse1158}, {"WSE2_1159", &wse1159}, {"WSE2_1158", &wse1158}} {
		dir := os.Getenv(c.env)
		if dir == "" {
			continue
		}
		ran = true
		for _, name := range []string{origExe, serverExe, battleExe} {
			data, err := os.ReadFile(filepath.Join(dir, name))
			if err != nil {
				t.Fatal(err)
			}
			os.WriteFile(filepath.Join(root, name), data, 0o755)
		}
		if wseOf(root) != c.b || installedWSE(root) != c.b {
			t.Fatalf("%s not recognised", c.b.name)
		}
		for i := 0; i < 2; i++ {
			if e := ensurePatchedClient(root); e != "" {
				t.Fatal(c.b.name, e)
			}
			if name, e := campaignServerExe(root); e != "" || name != patchedServerExe {
				t.Fatal(c.b.name, name, e)
			}
			if name, e := battleServerExe(root); e != "" || name != patchedBattleExe {
				t.Fatal(c.b.name, name, e)
			}
		}
		for _, f := range [][2]string{{clientExe, c.b.clientSum}, {patchedServerExe, c.b.serverSets[0].sum}, {patchedBattleExe, c.b.battleSum}} {
			if got := fileSHA256(filepath.Join(root, f[0])); got != f[1] {
				t.Fatalf("%s %s: %s", c.b.name, f[0], got)
			}
		}
		for _, name := range []string{origExe, serverExe, battleExe} {
			a, _ := os.ReadFile(filepath.Join(root, name))
			b, _ := os.ReadFile(filepath.Join(dir, name))
			if !bytes.Equal(a, b) {
				t.Fatalf("%s was changed", name)
			}
		}
	}
	if !ran {
		t.Skip("no WSE2 folders")
	}
}

func TestTheReleaseStaysWith1158(t *testing.T) {
	dir := os.Getenv("WSE2_1159")
	if dir == "" {
		t.Skip("no WSE2 folder")
	}
	asTestBuild(t, "")
	if installedWSE(dir) != nil || wseOf(dir) != &wse1158 {
		t.Fatal("the release took 1.1.5.9")
	}
	root := t.TempDir()
	data, _ := os.ReadFile(filepath.Join(dir, origExe))
	os.WriteFile(filepath.Join(root, origExe), data, 0o755)
	if e := ensurePatchedClient(root); e != "err_wse2_version" {
		t.Fatal(e)
	}
}

func TestOtherWSE(t *testing.T) {
	for _, c := range []struct {
		host, mine, theirs, own string
		other                   bool
	}{
		{"abc", "abc", "1.1.5.8", "1.1.5.8", false},
		{"abc-wse2-1.1.5.9", "abc", "1.1.5.9", "1.1.5.8", true},
		{"abc", "abc-wse2-1.1.5.9", "1.1.5.8", "1.1.5.9", true},
		{"abd-wse2-1.1.5.9", "abc", "1.1.5.9", "1.1.5.8", false},
		{"", "abc", "1.1.5.8", "1.1.5.8", false},
	} {
		if a, b, o := otherWSE(c.host, c.mine); a != c.theirs || b != c.own || o != c.other {
			t.Fatalf("%+v: %s %s %v", c, a, b, o)
		}
	}
}
