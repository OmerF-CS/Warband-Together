package main

import (
	"encoding/binary"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"sort"
	"strings"
	"sync/atomic"
	"testing"
	"time"
)

// A microphone that always says its own number, and a codec that repeats it for 40 ms.
type testVoice struct {
	says     int16
	open     bool
	starts   int
	silent   bool
	noDevice bool
}

func (v *testVoice) VoiceStart() bool { v.open, v.starts = !v.noDevice, v.starts+1; return !v.noDevice }
func (v *testVoice) VoiceStop()       { v.open = false }
func (v *testVoice) VoiceRead() []byte {
	if !v.open || v.silent {
		return nil
	}
	return binary.BigEndian.AppendUint16(nil, uint16(v.says))
}
func (v *testVoice) VoiceDecode(data []byte) []int16 {
	if len(data) < 2 {
		return nil
	}
	pcm := make([]int16, voiceRate*40/1000)
	for i := range pcm {
		pcm[i] = int16(binary.BigEndian.Uint16(data))
	}
	return pcm
}

type testOut struct {
	left, right []int16
	room        int
	closed      bool
}

func (o *testOut) Ready() bool { return o.room > 0 }
func (o *testOut) Write(frame []int16) bool {
	o.room--
	for i := 0; i < len(frame); i += 2 {
		o.left, o.right = append(o.left, frame[i]), append(o.right, frame[i+1])
	}
	return true
}
func (o *testOut) Close() { o.closed = true }

func loudest(s []int16) (most int) {
	for _, v := range s {
		most = max(most, int(v), -int(v))
	}
	return
}

type voicePlayer struct {
	e    *voiceEngine
	mic  *testVoice
	out  *testOut
	down bool
}

// A world with real files of a scene server, the hub of the host and an engine for every player.
type voiceWorld struct {
	t      *testing.T
	dir    string
	hub    *voiceHub
	now    time.Time
	number int
	visit  int // a later scene of the same server
	people map[uint64]*voicePlayer
	where  map[uint64]string
	gone   map[uint64]bool
	bytes  int
	queue  []func()
	files  bool
}

func newVoiceWorld(t *testing.T, players int) *voiceWorld {
	w := &voiceWorld{t: t, dir: t.TempDir(), now: time.Unix(1000, 0), people: map[uint64]*voicePlayer{}, where: map[uint64]string{}, gone: map[uint64]bool{}, files: true}
	w.hub = newVoiceHub(w.dir, func(peer, attempt uint64) bool { return attempt == peer+100 && !w.gone[peer] },
		func(peer uint64) string { return fmt.Sprintf("P%d", peer) }, func(uint64) int { return 0 },
		func(peer uint64, message []byte) {
			w.bytes += len(message)
			kind, attempt, body, _ := parseVoice(message)
			if peer != 0 && attempt != peer+100 {
				t.Fatal("wrong session")
			}
			w.people[peer].e.receive(kind, body, w.now)
		})
	for i := 0; i < players; i++ {
		peer := uint64(i)
		p := &voicePlayer{mic: &testVoice{says: int16(1000 * (i + 1))}, out: &testOut{}}
		p.e = newVoiceEngine(p.mic, func() voiceOut { return p.out }, func(string, int) bool { return p.down })
		p.e.configure(true, voiceKeyFirst, 100, false)
		attempt := peer + 100
		if i == 0 {
			attempt = 0
		}
		p.e.join(uint32(500+i), func(kind byte, body []byte) {
			message := voiceMessage(kind, attempt, append([]byte{}, body...))
			w.queue = append(w.queue, func() { w.hub.receive(peer, message, w.now) })
		})
		w.people[peer] = p
	}
	return w
}

func (w *voiceWorld) run(d time.Duration) {
	for end := w.now.Add(d); w.now.Before(end); w.now = w.now.Add(10 * time.Millisecond) {
		ms := w.now.UnixMilli()
		if w.files && ms%250 == 0 {
			w.number++
			slots := map[string][]string{}
			for peer, at := range w.where {
				slot, body, _ := strings.Cut(at, ":")
				slots[slot] = append(slots[slot], fmt.Sprintf("%d %s", 500+peer, body))
			}
			for slot, lines := range slots {
				os.WriteFile(filepath.Join(w.dir, "coop_voice_"+slot+".txt"), []byte(fmt.Sprintf("V1 %d %d%s\n%s\nEND\n", w.number, w.visit+1, slot, strings.Join(lines, "\n"))), 0o644)
			}
		}
		for _, p := range w.people {
			if ms%20 == 0 {
				p.out.room = min(p.out.room+1, 5)
			}
			p.e.step(w.now, 1)
		}
		queue := w.queue
		w.queue = nil
		for _, deliver := range queue {
			deliver()
		}
		w.hub.tick(w.now)
	}
}

func (w *voiceWorld) press(peer uint64) {
	w.people[peer].down = true
	w.run(50 * time.Millisecond)
	w.people[peer].down = false
	w.run(50 * time.Millisecond)
}

func (w *voiceWorld) listen(peer uint64, d time.Duration) (left, right int) {
	o := w.people[peer].out
	o.left, o.right = nil, nil
	w.run(d)
	return loudest(o.left), loudest(o.right)
}

func TestVoiceReachesWhoStandsNearAndNobodyElse(t *testing.T) {
	w := newVoiceWorld(t, 4)
	w.where = map[uint64]string{0: "2:0 0 0 0 1", 1: "2:300 0 0 0 1", 2: "2:9000 0 0 0 1", 3: "4:0 0 0 0 1"}
	w.run(2 * time.Second)
	if v := w.people[1].e.view(w.now); !v.Scene || v.Mic || v.Hearers != 1 || len(v.People) != 2 {
		t.Fatalf("%+v", v)
	}
	if l, r := w.listen(0, time.Second); l+r != 0 || w.people[1].mic.starts != 0 {
		t.Fatal("a microphone was open before the key")
	}
	w.press(1)
	w.run(500 * time.Millisecond) // the tone of the key is over
	// He stands three metres to the right of the host.
	l, r := w.listen(0, time.Second)
	if r < 1900 || r > 2100 || l >= r {
		t.Fatalf("near: %d %d", l, r)
	}
	for _, far := range []uint64{2, 3} { // ninety metres away, in another scene
		if l, r := w.listen(far, time.Second); l+r != 0 {
			t.Fatalf("%d hears %d %d", far, l, r)
		}
	}
	if l, _ := w.listen(1, time.Second); l != 0 {
		t.Fatal("he hears himself")
	}
	w.where[1] = "2:0 2500 0 0 1" // away and straight ahead: quieter, from both sides
	w.run(time.Second)
	l, r = w.listen(0, time.Second)
	if l != r || l < 100 || l > 1000 {
		t.Fatalf("25 m: %d %d", l, r)
	}
	for _, p := range w.people[0].e.view(w.now).People {
		if p.Talking != (p.Name == "P1") {
			t.Fatalf("%+v", p)
		}
		if p.Talking {
			w.people[0].e.mute(p.ID, true)
		}
	}
	if l, r := w.listen(0, time.Second); l+r != 0 {
		t.Fatal("muted and heard")
	}
	w.press(1)
	if w.people[1].mic.open || w.people[1].e.view(w.now).Mic {
		t.Fatal("the second press closes it")
	}
}

func TestVoiceFacesTheWayThePlayerLooks(t *testing.T) {
	me := voiceBody{alive: true}
	at := func(x, y float64) voiceBody { return voiceBody{x: x, y: y, alive: true} }
	for _, c := range []struct {
		turn, x, y float64
		side       int8
	}{{0, 10, 0, 127}, {0, -10, 0, -127}, {0, 0, 10, 0}, {90, 0, 10, 127}, {180, 10, 0, -127}, {0, 0.1, 0, 0}} {
		me.turn = c.turn
		if _, side := voiceHearing(me, at(c.x, c.y)); side != c.side {
			t.Errorf("%+v: %d", c, side)
		}
	}
	last := 256
	for d := 0.0; d < 60; d += 3 {
		v, _ := voiceHearing(me, at(0, d))
		if int(v) > last || (d <= 4 && v != 255) || (d >= 45 && v != 0) {
			t.Errorf("%f m: %d", d, v)
		}
		last = int(v)
	}
	dead := voiceBody{}
	if v, _ := voiceHearing(me, dead); v != 0 {
		t.Error("the living hear the fallen")
	}
	if v, _ := voiceHearing(dead, dead); v != 255 {
		t.Error("the fallen do not hear each other")
	}
}

func TestVoiceMicrophoneClosesWithTheScene(t *testing.T) {
	w := newVoiceWorld(t, 2)
	w.run(time.Second)
	w.press(1) // on the map: only a low tone
	if w.people[1].mic.starts != 0 || w.people[1].e.view(w.now).Mic {
		t.Fatal("open on the map")
	}
	w.where = map[uint64]string{0: "0:0 0 0 0 1", 1: "0:100 0 0 0 1"}
	w.run(time.Second)
	w.press(1)
	w.run(time.Second)
	if !w.people[1].mic.open {
		t.Fatal("closed in the scene")
	}
	w.files = false // the scene server has closed, its last file still lies there
	w.run(3 * time.Second)
	if w.people[1].mic.open {
		t.Fatal("still open behind the scene")
	}
	w.run(5 * time.Second)
	w.files = true
	w.run(2 * time.Second)
	if v := w.people[1].e.view(w.now); v.Mic || w.people[1].mic.open || !v.Scene {
		t.Fatalf("open again by itself in the next scene: %+v", v)
	}
}

func TestVoiceMicrophoneNeverFollowsIntoTheNextScene(t *testing.T) {
	for _, away := range []time.Duration{0, 300 * time.Millisecond, 2500 * time.Millisecond, 4 * time.Second} {
		w := newVoiceWorld(t, 2)
		w.where = map[uint64]string{0: "0:0 0 0 0 1", 1: "0:100 0 0 0 1"}
		w.run(time.Second)
		w.press(1)
		if !w.people[1].mic.open {
			t.Fatal("closed in the scene")
		}
		w.where = map[uint64]string{}
		w.files = away == 0
		w.run(away)
		w.files = true
		w.where = map[uint64]string{0: "3:0 0 0 0 1", 1: "3:100 0 0 0 1"}
		w.run(3 * time.Second)
		if v := w.people[1].e.view(w.now); v.Mic || w.people[1].mic.open || !v.Scene {
			t.Fatalf("%v away: %+v", away, v)
		}
	}
}

// The scene server starts another scene, and nobody saw an exit in between.
func TestVoiceMicrophoneClosesInANewSceneOfTheSameServer(t *testing.T) {
	w := newVoiceWorld(t, 2)
	w.where = map[uint64]string{0: "0:0 0 0 0 1", 1: "0:100 0 0 0 1"}
	w.run(time.Second)
	w.press(1)
	w.run(time.Second)
	w.visit++
	w.run(time.Second)
	if l, r := w.listen(0, time.Second); w.people[1].mic.open || l+r != 0 {
		t.Fatalf("open: %v, heard %d %d", w.people[1].mic.open, l, r)
	}
	w.press(1)
	if l, r := w.listen(0, 2*time.Second); l+r == 0 {
		t.Fatal("the key does not open it again")
	}
	w.people[1].e.step(w.now, 0) // his game has ended
	if w.people[1].mic.open {
		t.Fatal("open without a game")
	}
}

func TestVoiceTestIsHeardByNobodyElse(t *testing.T) {
	for _, first := range []bool{true, false} { // the microphone was open or not
		w := newVoiceWorld(t, 2)
		w.where = map[uint64]string{0: "0:0 0 0 0 1", 1: "0:100 0 0 0 1"}
		w.run(time.Second)
		if first {
			w.press(1)
			w.run(time.Second)
		}
		w.people[1].e.startTest(w.now)
		w.run(500 * time.Millisecond) // what was on its way
		w.press(1)                    // the key does nothing now
		if l, r := w.listen(0, 6*time.Second); l+r != 0 {
			t.Fatalf("the other one hears the test: %d %d", l, r)
		}
		w.press(1)
		if l, r := w.listen(0, time.Second); l+r == 0 {
			t.Fatal("nobody hears him behind the test")
		}
	}
}

func TestVoiceCrowdFloodAndStrangers(t *testing.T) {
	w := newVoiceWorld(t, 9)
	for i := uint64(0); i < 9; i++ {
		w.where[i] = fmt.Sprintf("1:%d 0 0 0 1", i*300)
	}
	w.run(time.Second)
	for i := uint64(1); i < 9; i++ {
		w.press(i)
	}
	w.run(2 * time.Second)
	talking := []string{}
	for _, p := range w.people[0].e.view(w.now).People {
		if p.Talking {
			talking = append(talking, p.Name)
		}
	}
	sort.Strings(talking)
	if strings.Join(talking, " ") != "P1 P2 P3 P4" {
		t.Fatal(talking)
	}
	// One guest sends as much as he can.
	w.bytes = 0
	for i := 0; i < 1000; i++ {
		body := append([]byte{0, 0, 0, 11, byte(i >> 8), byte(i)}, make([]byte, 1500)...)
		w.hub.receive(1, voiceMessage(voiceTalk, 101, body), w.now)
	}
	if w.bytes > 9*2*voicePerSecond {
		t.Fatalf("%d bytes came through", w.bytes)
	}
	// A wrong session, and somebody the tunnel does not know any more.
	w.bytes = 0
	w.run(5 * time.Second)
	w.bytes = 0
	w.hub.receive(1, voiceMessage(voiceTalk, 999, []byte{0, 0, 0, 11, 1, 1, 1, 1}), w.now)
	w.gone[1] = true
	w.hub.receive(1, voiceMessage(voiceTalk, 101, []byte{0, 0, 0, 11, 1, 1, 1, 1}), w.now)
	if w.bytes != 0 {
		t.Fatal("a stranger was heard")
	}
	w.run(time.Second)
	if _, have := w.hub.peers[1]; have {
		t.Fatal("he is still there")
	}
	for _, junk := range [][]byte{nil, {1}, voiceMessage('V', 102, nil), voiceMessage('H', 102, []byte{1}), voiceMessage('?', 102, []byte{1, 2, 3})} {
		w.hub.receive(2, junk, w.now)
	}
	for _, junk := range [][]byte{nil, {1, 1}, {1, 1, 9, 5}, {1, 1, 1, 5, 200, 'a'}} {
		w.people[2].e.receive(voiceState, junk, w.now)
		w.people[2].e.receive(voicePlay, junk, w.now)
	}
}

func TestVoiceFileOfTheSceneServer(t *testing.T) {
	number, bodies, ok := parseVoiceFile([]byte("V1 7 12\r\n8421377 -120 5000 33 270 1\r\n5 0 0 0 0 0\r\nEND\r\n"))
	if b := bodies[8421377]; !ok || number != 7 || len(bodies) != 2 || b.scene != 12 || b.x != -1.2 || b.y != 50 || b.turn != 270 || !b.alive || bodies[5].alive {
		t.Fatal(number, bodies, ok)
	}
	for _, half := range []string{"", "V1", "V1 7 1\n5 0 0 0 0 0\n", "V1 7 1\n5 0 0\nEND\n", "V2 7 1\nEND\n", "V1 x 1\nEND\n", "V1 7\nEND\n", "V1 7 0\nEND\n"} {
		if _, _, ok := parseVoiceFile([]byte(half)); ok {
			t.Errorf("%q", half)
		}
	}
	dir := t.TempDir()
	old := filepath.Join(dir, "coop_voice_3.txt")
	os.WriteFile(old, []byte("V1 1\nEND\n"), 0o644)
	h := newVoiceHub(dir, nil, nil, nil, nil)
	if _, err := os.Stat(old); err == nil {
		t.Fatal("the file of an older world")
	}
	if _, err := os.Stat(filepath.Join(dir, voiceOnFile)); err != nil {
		t.Fatal("the scene servers do not hear of it")
	}
	h.close()
	if _, err := os.Stat(filepath.Join(dir, voiceOnFile)); err == nil {
		t.Fatal("still on")
	}
}

func TestVoiceTestOfOnePC(t *testing.T) {
	mic, out := &testVoice{says: 7000}, &testOut{}
	e := newVoiceEngine(mic, func() voiceOut { return out }, func(string, int) bool { return false })
	now := time.Unix(50, 0)
	run := func(d time.Duration) {
		for end := now.Add(d); now.Before(end); now = now.Add(10 * time.Millisecond) {
			out.room = 1
			e.step(now, 0)
		}
	}
	e.startTest(now) // without a world and with the voice turned off
	run(time.Second)
	if !mic.open || e.view(now).Test != "rec" {
		t.Fatal("not recording")
	}
	run(2500 * time.Millisecond)
	if mic.open || e.view(now).Test != "play" {
		t.Fatal("not playing")
	}
	run(4 * time.Second)
	if v := e.view(now); v.Test != "" || v.Result != "ok" || loudest(out.left) != 7000 {
		t.Fatalf("%+v %d", v, loudest(out.left))
	}
	run(6 * time.Second)
	if !out.closed || e.busy() {
		t.Fatal("the loudspeaker stays open")
	}
	mic.silent = true
	e.startTest(now)
	run(5 * time.Second)
	if v := e.view(now); v.Result != "silent" {
		t.Fatalf("%+v", v)
	}
	mic.noDevice = true
	e.startTest(now)
	run(time.Second)
	if v := e.view(now); !v.NoMic || v.Test != "" {
		t.Fatalf("%+v", v)
	}
}

func TestVoiceNumberInTheSettingsOfTheGame(t *testing.T) {
	root := t.TempDir()
	path := filepath.Join(root, "Modules", modName, "client", "rgl_config.ini")
	os.MkdirAll(filepath.Dir(path), 0o755)
	os.WriteFile(path, []byte("[General]\r\na=1\r\n[Coop]\r\nnative_orders=1\r\n"), 0o644)
	for _, n := range []int{44, 45} {
		if err := setClientHostKey(root, 7); err != nil {
			t.Fatal(err)
		}
		if err := setClientNumber(root, "voice_key", n); err != nil {
			t.Fatal(err)
		}
	}
	got, _ := os.ReadFile(path)
	want := "[General]\r\na=1\r\n[Coop]\r\nvoice_key=45\r\nhost_key=7\r\nnative_orders=1\r\n"
	if string(got) != want {
		t.Fatalf("%q", got)
	}
}

type voiceSim struct {
	simulatedSteam
	*testVoice
}

func (s voiceSim) NameOf(user uint64) string { return fmt.Sprint("P", user) }

// The loops of two real launchers with a real tunnel between them: the guest talks, the host hears him, and the other way.
func TestVoiceThroughTheTunnelOfTwoLaunchers(t *testing.T) {
	t.Setenv("APPDATA", t.TempDir())
	link := newSimulatedLink()
	game := exec.Command("sleep", "60")
	if err := game.Start(); err != nil {
		t.Skip(err)
	}
	defer game.Process.Kill()
	root := t.TempDir()
	dir := filepath.Join(root, "WSE", modName)
	os.MkdirAll(dir, 0o755)
	type side struct {
		app  *App
		mic  *testVoice
		down atomic.Bool
		out  *testOut
	}
	sides := [2]*side{{mic: &testVoice{says: 3000}, out: &testOut{room: 1 << 30}}, {mic: &testVoice{says: 5000}, out: &testOut{room: 1 << 30}}}
	for i, s := range sides {
		steam := voiceSim{simulatedSteam{id: uint64(i + 1), link: link}, s.mic}
		s.app = &App{root: root, steam: steam, stopPoll: make(chan struct{}), voiceNumber: uint32(501 + i), gameCmd: &procHandle{cmd: game, done: make(chan struct{})}}
		s.app.settings.Voice = true
		s.app.voice = newVoiceEngine(steam, func() voiceOut { return s.out }, func(_ string, pid int) bool { return pid == game.Process.Pid && s.down.Load() })
		s.app.voice.configure(true, voiceKeyFirst, 100, false)
	}
	quiet := func(string) {}
	ht := NewHostTunnel(sides[0].app.steam, 0, "", nil, quiet)
	ht.Start()
	defer ht.Stop()
	ct := NewClientTunnel(sides[1].app.steam, 1, 0, "", nil, quiet)
	if _, err := ct.ConnectAndStart(5 * time.Second); err != nil {
		t.Fatal(err)
	}
	defer ct.Stop()
	sides[0].app.hostTun, sides[1].app.clientTun = ht, ct
	for _, s := range sides {
		ended := make(chan struct{})
		go func() { s.app.voiceLoop(); close(ended) }()
		defer func() { close(s.app.stopPoll); <-ended }()
	}
	stop := make(chan struct{})
	defer close(stop)
	go func() {
		for n := 1; ; n++ {
			select {
			case <-stop:
				return
			case <-time.After(250 * time.Millisecond):
				if _, err := os.Stat(filepath.Join(dir, voiceOnFile)); err == nil {
					os.WriteFile(filepath.Join(dir, "coop_voice_4.txt"), []byte(fmt.Sprintf("V1 %d 9\n501 0 0 0 0 1\n502 100 0 0 0 1\nEND\n", n)), 0o644)
				}
			}
		}
	}()
	until := func(what string, ok func() bool) {
		t.Helper()
		for end := time.Now().Add(8 * time.Second); time.Now().Before(end); time.Sleep(20 * time.Millisecond) {
			if ok() {
				return
			}
		}
		t.Fatal(what)
	}
	view := func(i int) voiceView { return sides[i].app.voice.view(time.Now()) }
	until("nobody is in the scene", func() bool { return view(0).Scene && view(1).Scene && view(0).Hearers == 1 && view(1).Hearers == 1 })
	for i := range sides {
		sides[i].down.Store(true)
		until("the key does nothing", func() bool { return view(i).Mic })
		sides[i].down.Store(false)
		until(fmt.Sprint("he is not heard ", i), func() bool { p := view(1 - i).People; return len(p) == 1 && p[0].Talking })
	}
	sides[0].app.SetVoice(false, "vk36:Home", 80, true) // the host turns it off: for everybody
	until("the guest still thinks there is voice", func() bool { return !view(1).Scene })
	if _, err := os.Stat(filepath.Join(dir, voiceOnFile)); err == nil {
		t.Fatal("the scene servers go on writing")
	}
	if s := loadSettings(root); s.Voice || s.VoiceKey != "vk36:Home" || !s.VoiceHold || s.VoiceVolume != 80 {
		t.Fatalf("%+v", s)
	}
}

func TestVoiceHoldToTalkAndEveryKey(t *testing.T) {
	w := newVoiceWorld(t, 2)
	w.people[1].e.configure(true, "vk84:T", 100, true)
	w.where = map[uint64]string{0: "0:0 0 0 0 1", 1: "0:100 0 0 0 1"}
	w.run(time.Second)
	if w.people[1].mic.starts != 0 {
		t.Fatal("open without the key")
	}
	w.people[1].down = true
	if l, r := w.listen(0, time.Second); l+r == 0 || !w.people[1].mic.open {
		t.Fatal("not heard while he holds it")
	}
	w.people[1].down = false
	w.run(time.Second)
	if l, r := w.listen(0, time.Second); l+r != 0 || w.people[1].mic.open {
		t.Fatal("still open")
	}
	w.people[1].down = true // held through the door into the next scene and through a test
	w.run(time.Second)
	w.people[1].e.startTest(w.now)
	w.run(500 * time.Millisecond)
	if l, r := w.listen(0, 2*time.Second); l+r != 0 {
		t.Fatal("the test is heard")
	}
	for key, want := range map[string]int{"vk122:F11": 122, "vk5:Mouse 4": 5, "vk186:\u015f": 186, "vk1:x": 0, "vk2:x": 0, "vk13:Enter": 0, "vk27:Esc": 0,
		"vk91:Win": 0, "vk999:x": 0, "vk-5:x": 0, "f11": 0, "": 0, "vk65": 0, "vk65:\n": 0, "vk65:12345678901234567": 0} {
		if got := voiceKeyCode(key); got != want {
			t.Errorf("%q: %d", key, got)
		}
	}
	e := w.people[0].e
	e.configure(true, "nonsense", 100, false)
	if e.view(w.now).Key != voiceKeyFirst {
		t.Fatal("a wrong key is taken")
	}
}
