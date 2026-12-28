package main

// v65: the voice of the shared 3D scenes (battle, tavern, castle, village, town, arena). It never runs on the map.
//
// It goes from launcher to launcher over the Steam connection that is there anyway, on a channel of its own, and never
// through the game. The scene server only writes down who stands where (coop_voice_<slot>.txt, main.lua). The launcher of
// the host reads that, decides who hears whom and how loud, and passes the voice on to nobody else. A guest never learns
// another guest's address, and nothing is recorded anywhere.
//
// Off until a player turns it on in the settings. The microphone opens with a key and only inside a scene, and it closes by
// itself when the scene is over.

import (
	"bytes"
	"encoding/binary"
	"math"
	"os"
	"path/filepath"
	"sort"
	"strconv"
	"strings"
	"sync"
	"time"
)

const (
	chVoice        = 900 // far behind the scene ports of the tunnel
	voiceRate      = 24000
	voiceFrame     = voiceRate / 50 // 20 ms
	voiceFull      = 4.0            // metres: as loud as it gets
	voiceEnd       = 45.0           // metres: nothing any more
	voiceFresh     = 1500 * time.Millisecond
	voiceTalkers   = 4    // so many at once in one pair of ears
	voiceMaxPacket = 2000 // bytes of compressed voice, normally 100 to 400
	voicePerSecond = 8000 // bytes one player may send, normally about 3000
	voiceHeader    = 9    // kind, attempt
	voiceOnFile    = "coop_voice_on.txt"
	voiceBacklog   = 64 << 10 // so much waits for a guest already: the game comes first
)

// What travels on the channel. Guest to host: voiceHello, voiceTalk. Host to guest: voiceState, voicePlay.
const (
	voiceHello byte = 'H' // key 4
	voiceTalk  byte = 'V' // scene 4, number 2, voice
	voiceState byte = 'L' // scene 4 (0 = in no scene), listeners, people, then for each: id, length, name
	voicePlay  byte = 'S' // id, number 2, volume, side, voice
)

func voiceMessage(kind byte, attempt uint64, body []byte) []byte {
	out := make([]byte, voiceHeader, voiceHeader+len(body))
	out[0] = kind
	binary.BigEndian.PutUint64(out[1:], attempt)
	return append(out, body...)
}

func parseVoice(data []byte) (kind byte, attempt uint64, body []byte, ok bool) {
	if len(data) < voiceHeader {
		return 0, 0, nil, false
	}
	return data[0], binary.BigEndian.Uint64(data[1:voiceHeader]), data[voiceHeader:], true
}

// ---------------------------------------------------------------- where everybody stands

type voiceBody struct {
	slot    int
	scene   uint32  // this scene and no later one of the same server
	x, y, z float64 // metres
	turn    float64 // degrees against the clock, 0 looks along y
	alive   bool
	seen    time.Time
}

// parseVoiceFile reads "V1 <number> <scene>", one line for each player and "END". Half a file counts as none.
func parseVoiceFile(data []byte) (number uint64, bodies map[uint32]voiceBody, ok bool) {
	lines := strings.Split(strings.ReplaceAll(string(data), "\r", ""), "\n")
	if len(lines) < 2 || !strings.HasPrefix(lines[0], "V1 ") {
		return 0, nil, false
	}
	head := strings.Fields(lines[0])
	if len(head) != 3 {
		return 0, nil, false
	}
	number, err := strconv.ParseUint(head[1], 10, 64)
	if err != nil {
		return 0, nil, false
	}
	scene, err := strconv.ParseUint(head[2], 10, 32)
	if err != nil || scene == 0 {
		return 0, nil, false
	}
	bodies = map[uint32]voiceBody{}
	for _, line := range lines[1:] {
		if line == "END" {
			return number, bodies, true
		}
		if line == "" {
			continue
		}
		f := strings.Fields(line)
		if len(f) != 6 {
			return 0, nil, false
		}
		var v [6]int64
		for i := range f {
			if v[i], err = strconv.ParseInt(f[i], 10, 64); err != nil {
				return 0, nil, false
			}
		}
		if v[0] <= 0 || v[0] > math.MaxUint32 {
			continue
		}
		bodies[uint32(v[0])] = voiceBody{scene: uint32(scene), x: float64(v[1]) / 100, y: float64(v[2]) / 100, z: float64(v[3]) / 100, turn: float64(v[4]), alive: v[5] == 1}
	}
	return 0, nil, false
}

// voiceHearing: how loud (0 to 255) and from which side (-127 left, 127 right) this listener hears that speaker.
func voiceHearing(listener, speaker voiceBody) (volume uint8, side int8) {
	if listener.slot != speaker.slot || listener.scene != speaker.scene {
		return 0, 0
	}
	if !speaker.alive { // the fallen talk among themselves
		if !listener.alive {
			return 255, 0
		}
		return 0, 0
	}
	if !listener.alive { // who fell only looks on
		return 128, 0
	}
	dx, dy, dz := speaker.x-listener.x, speaker.y-listener.y, speaker.z-listener.z
	distance := math.Sqrt(dx*dx + dy*dy + dz*dz)
	if distance >= voiceEnd {
		return 0, 0
	}
	loud := 1.0
	if distance > voiceFull {
		left := (voiceEnd - distance) / (voiceEnd - voiceFull)
		loud = left * left
	}
	if flat := math.Hypot(dx, dy); flat > 0.5 {
		turn := listener.turn * math.Pi / 180
		right := (dx*math.Cos(turn) + dy*math.Sin(turn)) / flat
		side = int8(math.Round(right * 127 * min(1, flat/voiceFull)))
	}
	return uint8(max(1, math.Round(loud*255))), side
}

// ---------------------------------------------------------------- host: who hears whom

type voicePeer struct {
	key     uint32
	id      uint8
	name    string
	attempt uint64
	hello   time.Time
	told    time.Time
	// token bucket against somebody who floods the host
	tokens float64
	filled time.Time
	ears   map[uint8]voiceEar
	full   bool // the game has a backlog for him, voice waits
}

type voiceEar struct {
	last   time.Time
	volume uint8
}

type voiceFileState struct {
	number uint64
	known  bool
}

// voiceHub lives in the launcher of the host. Peer 0 is the host himself.
type voiceHub struct {
	mu     sync.Mutex
	dir    string
	files  map[int]*voiceFileState
	bodies map[uint32]voiceBody
	peers  map[uint64]*voicePeer
	nextID uint8
	looked time.Time

	allowed func(peer, attempt uint64) bool
	name    func(peer uint64) string
	backlog func(peer uint64) int
	send    func(peer uint64, message []byte)
}

func newVoiceHub(dir string, allowed func(peer, attempt uint64) bool, name func(uint64) string, backlog func(uint64) int, send func(uint64, []byte)) *voiceHub {
	h := &voiceHub{dir: dir, files: map[int]*voiceFileState{}, bodies: map[uint32]voiceBody{}, peers: map[uint64]*voicePeer{},
		allowed: allowed, name: name, backlog: backlog, send: send}
	for slot := 0; slot < battleSlots; slot++ {
		os.Remove(h.file(slot)) // of an older world
	}
	os.WriteFile(filepath.Join(dir, voiceOnFile), []byte("1"), 0o644) // from here the scene servers write
	return h
}

func (h *voiceHub) file(slot int) string {
	return filepath.Join(h.dir, "coop_voice_"+strconv.Itoa(slot)+".txt")
}

func (h *voiceHub) close() { os.Remove(filepath.Join(h.dir, voiceOnFile)) }

func (h *voiceHub) look(now time.Time) {
	for slot := 0; slot < battleSlots; slot++ {
		data, err := os.ReadFile(h.file(slot))
		if err != nil || len(data) > 8192 {
			continue
		}
		number, bodies, ok := parseVoiceFile(data)
		if !ok {
			continue // the scene server is just writing it
		}
		state := h.files[slot]
		if state == nil {
			state = &voiceFileState{}
			h.files[slot] = state
		}
		if state.known && state.number == number {
			continue // nothing new: what is known grows old
		}
		state.number, state.known = number, true
		for key, body := range h.bodies {
			if body.slot == slot {
				delete(h.bodies, key)
			}
		}
		for key, body := range bodies {
			body.slot, body.seen = slot, now
			h.bodies[key] = body
		}
	}
}

func (h *voiceHub) body(p *voicePeer, now time.Time) (voiceBody, bool) {
	b, ok := h.bodies[p.key]
	return b, ok && p.key != 0 && now.Sub(b.seen) < voiceFresh
}

// receive takes a message of a guest, or of the host himself (peer 0).
func (h *voiceHub) receive(peer uint64, data []byte, now time.Time) {
	kind, attempt, body, ok := parseVoice(data)
	if !ok || (peer != 0 && !h.allowed(peer, attempt)) {
		return
	}
	h.mu.Lock()
	defer h.mu.Unlock()
	p := h.peers[peer]
	switch kind {
	case voiceHello:
		if len(body) != 4 {
			return
		}
		if p == nil {
			if len(h.peers) >= 64 {
				return
			}
			h.nextID++
			p = &voicePeer{id: h.nextID, name: cleanName(h.name(peer), 24), tokens: voicePerSecond, filled: now, ears: map[uint8]voiceEar{}}
			h.peers[peer] = p
		}
		p.key, p.attempt, p.hello = binary.BigEndian.Uint32(body), attempt, now
	case voiceTalk:
		if p == nil || len(body) < 7 || len(body) > 6+voiceMaxPacket {
			return
		}
		p.tokens = min(voicePerSecond, p.tokens+now.Sub(p.filled).Seconds()*voicePerSecond)
		p.filled = now
		if p.tokens < float64(len(body)) {
			return
		}
		p.tokens -= float64(len(body))
		from, ok := h.body(p, now)
		if !ok || binary.BigEndian.Uint32(body) != from.scene { // he said it somewhere else
			return
		}
		body = body[4:]
		for other, l := range h.peers {
			if other == peer || l.full {
				continue
			}
			at, ok := h.body(l, now)
			if !ok {
				continue
			}
			volume, side := voiceHearing(at, from)
			if volume == 0 || !l.takes(p.id, volume, now) {
				continue
			}
			out := append([]byte{p.id, body[0], body[1], volume, byte(side)}, body[2:]...)
			h.send(other, voiceMessage(voicePlay, l.attempt, out))
		}
	}
}

// takes keeps a crowd understandable, and the upload of the host small: the loudest voices win.
func (p *voicePeer) takes(id uint8, volume uint8, now time.Time) bool {
	quietest, least := uint8(0), uint8(255)
	for other, ear := range p.ears {
		if now.Sub(ear.last) > 400*time.Millisecond {
			delete(p.ears, other)
		} else if other != id && ear.volume <= least {
			quietest, least = other, ear.volume
		}
	}
	if _, have := p.ears[id]; !have && len(p.ears) >= voiceTalkers {
		if volume <= least {
			return false
		}
		delete(p.ears, quietest)
	}
	p.ears[id] = voiceEar{now, volume}
	return true
}

// tick looks where everybody stands and tells each player who is around him.
func (h *voiceHub) tick(now time.Time) {
	h.mu.Lock()
	defer h.mu.Unlock()
	if now.Sub(h.looked) < 100*time.Millisecond {
		return
	}
	h.looked = now
	h.look(now)
	for peer, p := range h.peers {
		if now.Sub(p.hello) > 10*time.Second || (peer != 0 && !h.allowed(peer, p.attempt)) {
			delete(h.peers, peer)
			continue
		}
		if now.Sub(p.told) < 500*time.Millisecond {
			continue
		}
		p.told = now
		if peer != 0 {
			p.full = h.backlog(peer) > voiceBacklog
		}
		h.send(peer, voiceMessage(voiceState, p.attempt, h.around(peer, p, now)))
	}
}

func (h *voiceHub) around(peer uint64, p *voicePeer, now time.Time) []byte {
	at, in := h.body(p, now)
	if !in {
		return make([]byte, 6)
	}
	listeners, people := 0, []*voicePeer{}
	for other, l := range h.peers {
		if other == peer {
			continue
		}
		if there, ok := h.body(l, now); ok && there.slot == at.slot && there.scene == at.scene {
			people = append(people, l)
			if volume, _ := voiceHearing(there, at); volume > 0 {
				listeners++
			}
		}
	}
	sort.Slice(people, func(i, j int) bool { return people[i].id < people[j].id })
	out := append(binary.BigEndian.AppendUint32(nil, at.scene), byte(min(listeners, 255)), byte(len(people)))
	for _, l := range people {
		name := l.name
		for len(name) > 60 { // bytes, whole letters
			r := []rune(name)
			name = string(r[:len(r)-1])
		}
		out = append(append(out, l.id, byte(len(name))), name...)
	}
	return out
}

// ---------------------------------------------------------------- everybody: microphone and loudspeaker

// voiceSteam is what the voice needs from Steam: its microphone and its codec.
type voiceSteam interface {
	VoiceStart() bool
	VoiceStop()
	VoiceRead() []byte
	VoiceDecode(data []byte) []int16 // mono, voiceRate
}

// voiceOut is a loudspeaker for stereo frames of voiceFrame samples.
type voiceOut interface {
	Ready() bool
	Write(frame []int16) bool
	Close()
}

type voicePerson struct {
	ID      uint8  `json:"id"`
	Name    string `json:"name"`
	Talking bool   `json:"talking"`
	Muted   bool   `json:"muted"`
}

type voiceSpeaker struct {
	queue       []int16
	playing     bool
	last        time.Time
	number      uint16
	numbered    bool
	left, right float64 // where the volume is now
	toL, toR    float64 // where it goes
}

type voiceEngine struct {
	mu      sync.Mutex
	steam   voiceSteam
	open    func() voiceOut
	pressed func(key string, game int) bool // only while this game is in front

	on     bool
	key    string
	hold   bool // open only while the key is down
	volume int
	number uint32 // key of the own game
	send   func(kind byte, body []byte)

	mic, recording bool
	down           bool
	held           time.Time // hold: the key was down
	scene          time.Time
	place          uint32 // which scene it was
	read, hello    time.Time
	hearers        int
	talk           uint16
	people         []voicePerson
	muted          map[uint8]bool
	speakers       map[uint8]*voiceSpeaker
	tone           []int16

	out                voiceOut
	outTried, outUsed  time.Time
	noSound, noMic     bool
	test               string // "", "rec", "play"
	testEnd            time.Time
	testVoice          []int16
	testHeard, testRan bool
}

func newVoiceEngine(steam voiceSteam, open func() voiceOut, pressed func(string, int) bool) *voiceEngine {
	return &voiceEngine{steam: steam, open: open, pressed: pressed, volume: 100, key: voiceKeyFirst,
		muted: map[uint8]bool{}, speakers: map[uint8]*voiceSpeaker{}}
}

// The key is "vk<number>:<name>": the number Windows gives it and what the player reads. F11 is used by nobody else.
const voiceKeyFirst = "vk122:F11"

// voiceKeyCode: the number of a key, 0 = not possible. Left and right mouse button, Enter, Esc and the Windows keys stay free.
func voiceKeyCode(key string) int {
	number, name, _ := strings.Cut(strings.TrimPrefix(key, "vk"), ":")
	code, err := strconv.Atoi(number)
	if err != nil || !strings.HasPrefix(key, "vk") || name == "" || cleanName(name, 16) != name || code < 4 || code > 254 {
		return 0
	}
	switch code {
	case 13, 27, 91, 92:
		return 0
	}
	return code
}

func (e *voiceEngine) configure(on bool, key string, volume int, hold bool) {
	e.mu.Lock()
	defer e.mu.Unlock()
	e.on, e.volume = on, min(max(volume, 0), 200)
	if voiceKeyCode(key) != 0 {
		if key != e.key {
			e.down = true // he has just pressed it to choose it
		}
		e.key = key
	}
	if !on || hold != e.hold {
		e.mic = false
	}
	e.hold = hold
}

// join connects the engine with a world, send = nil leaves it.
func (e *voiceEngine) join(number uint32, send func(kind byte, body []byte)) {
	e.mu.Lock()
	defer e.mu.Unlock()
	e.number, e.send = number, send
	e.mic, e.scene, e.place, e.hearers, e.people = false, time.Time{}, 0, 0, nil // a new game starts silent as well
	clear(e.muted)
	clear(e.speakers)
}

func (e *voiceEngine) inScene(now time.Time) bool {
	return !e.scene.IsZero() && now.Sub(e.scene) < 2*time.Second
}

func (e *voiceEngine) mute(id uint8, on bool) {
	e.mu.Lock()
	defer e.mu.Unlock()
	if on {
		e.muted[id] = true
		delete(e.speakers, id)
	} else {
		delete(e.muted, id)
	}
}

// startTest records three seconds and plays them: microphone, codec and loudspeaker of one PC without anybody else.
func (e *voiceEngine) startTest(now time.Time) {
	e.mu.Lock()
	defer e.mu.Unlock()
	if e.test == "" {
		e.mic, e.held = false, time.Time{} // he speaks to himself now
		e.test, e.testEnd, e.testVoice, e.testHeard, e.testRan = "rec", now.Add(3*time.Second), nil, false, false
		e.noMic = false
	}
}

// receive takes voiceState and voicePlay of the host.
func (e *voiceEngine) receive(kind byte, body []byte, now time.Time) {
	e.mu.Lock()
	defer e.mu.Unlock()
	if !e.on {
		return
	}
	switch kind {
	case voiceState:
		if len(body) < 6 {
			return
		}
		place := binary.BigEndian.Uint32(body)
		people, rest := []voicePerson{}, body[6:]
		for i := 0; i < int(body[5]); i++ {
			if len(rest) < 2 || len(rest) < 2+int(rest[1]) {
				return
			}
			people = append(people, voicePerson{ID: rest[0], Name: cleanName(string(bytes.ToValidUTF8(rest[2:2+int(rest[1])], nil)), 24)})
			rest = rest[2+int(rest[1]):]
		}
		e.people, e.hearers = people, int(body[4])
		if place != e.place || !e.inScene(now) {
			e.mic, e.held = false, time.Time{} // another scene: nobody finds his microphone open there
			clear(e.speakers)
		}
		e.place, e.scene = place, now
		if place == 0 {
			e.scene = time.Time{}
		}
	case voicePlay:
		if len(body) < 6 || e.muted[body[0]] {
			return
		}
		id, number := body[0], binary.BigEndian.Uint16(body[1:3])
		s := e.speakers[id]
		if s == nil {
			if len(e.speakers) >= 32 {
				return
			}
			s = &voiceSpeaker{}
			e.speakers[id] = s
		}
		if s.numbered && now.Sub(s.last) < 5*time.Second && int16(number-s.number) <= 0 {
			return // late or twice
		}
		s.number, s.numbered = number, true
		pcm := e.steam.VoiceDecode(body[5:])
		volume := float64(body[3]) / 255 * float64(e.volume) / 100
		side := float64(int8(body[4])) / 127
		s.toL, s.toR = volume*(1-0.7*max(0, side)), volume*(1-0.7*max(0, -side))
		s.put(pcm, now)
	}
}

func (s *voiceSpeaker) put(pcm []int16, now time.Time) {
	if len(pcm) == 0 {
		return
	}
	s.last = now
	s.queue = append(s.queue, pcm...)
	if most := voiceRate * 6 / 10; len(s.queue) > most { // never let him fall behind for good
		s.queue = append(s.queue[:0], s.queue[len(s.queue)-voiceRate*15/100:]...)
	}
}

// take moves one frame out of the queue. A little is kept back first, so that an uneven connection does not crackle.
func (s *voiceSpeaker) take(now time.Time, mix []float64) {
	if !s.playing {
		if len(s.queue) == 0 || (len(s.queue) < voiceRate*8/100 && now.Sub(s.last) < 120*time.Millisecond) {
			return
		}
		s.playing = true
		s.left, s.right = s.toL, s.toR
	}
	n := min(voiceFrame, len(s.queue))
	for i := 0; i < n; i++ {
		way := float64(i) / voiceFrame
		v := float64(s.queue[i])
		mix[2*i] += v * (s.left + (s.toL-s.left)*way)
		mix[2*i+1] += v * (s.right + (s.toR-s.right)*way)
	}
	s.left, s.right = s.toL, s.toR
	s.queue = s.queue[:copy(s.queue, s.queue[n:])]
	if len(s.queue) == 0 {
		s.playing = false
	}
}

func voiceTone(from, to float64) []int16 {
	n := voiceRate * 14 / 100
	out, phase := make([]int16, n), 0.0
	for i := range out {
		pitch := from
		if i > n/2 {
			pitch = to
		}
		phase += 2 * math.Pi * pitch / voiceRate
		out[i] = int16(math.Sin(phase) * 4500 * math.Sin(math.Pi*float64(i)/float64(n)))
	}
	return out
}

func (e *voiceEngine) sounding() bool {
	if len(e.tone) > 0 {
		return true
	}
	for _, s := range e.speakers {
		if len(s.queue) > 0 {
			return true
		}
	}
	return false
}

func (e *voiceEngine) frame(now time.Time) []int16 {
	mix := make([]float64, 2*voiceFrame)
	for _, s := range e.speakers {
		s.take(now, mix)
	}
	n := min(voiceFrame, len(e.tone))
	for i := 0; i < n; i++ {
		mix[2*i] += float64(e.tone[i])
		mix[2*i+1] += float64(e.tone[i])
	}
	e.tone = e.tone[n:]
	out := make([]int16, len(mix))
	for i, v := range mix {
		out[i] = int16(min(max(v, -32000), 32000))
	}
	return out
}

func (e *voiceEngine) play(now time.Time) {
	if e.out == nil {
		if !e.sounding() || now.Sub(e.outTried) < 3*time.Second && !e.outTried.IsZero() {
			return
		}
		e.outTried = now
		if e.out = e.open(); e.out == nil {
			e.noSound = true
			e.tone = nil
			return
		}
		e.noSound, e.outTried, e.outUsed = false, time.Time{}, now
	}
	if e.sounding() {
		e.outUsed = now
	} else if now.Sub(e.outUsed) > 5*time.Second {
		e.out.Close()
		e.out = nil
		return
	}
	for i := 0; i < 8 && e.out.Ready(); i++ {
		if !e.out.Write(e.frame(now)) { // the device is gone, another one may be there
			e.out.Close()
			e.out, e.outTried = nil, now
			return
		}
	}
}

// step runs about a hundred times per second. game is the process of the own game, 0 = it is closed.
func (e *voiceEngine) step(now time.Time, game int) {
	e.mu.Lock()
	defer e.mu.Unlock()
	in := e.on && game != 0 && e.send != nil && e.inScene(now)
	down := e.on && e.send != nil && game != 0 && e.pressed(e.key, game)
	if down && !e.down && e.test == "" {
		switch {
		case !in:
			e.tone = voiceTone(220, 220) // there is no voice here
		case e.hold: // no tone, he hears that he presses
		case e.mic:
			e.mic, e.tone = false, voiceTone(660, 440)
		default:
			e.mic, e.tone = true, voiceTone(440, 660)
		}
	}
	e.down = down
	if e.hold {
		if down && in && e.test == "" {
			e.held = now
		}
		e.mic = !e.held.IsZero() && now.Sub(e.held) < 250*time.Millisecond // the last syllable
	}
	if !in {
		e.mic, e.held = false, time.Time{} // the scene is over
	}
	if e.on && e.send != nil && now.Sub(e.hello) >= time.Second {
		e.hello = now
		e.send(voiceHello, binary.BigEndian.AppendUint32(nil, e.number))
	}
	if e.test == "rec" && now.After(e.testEnd) {
		e.test, e.testEnd, e.testRan = "play", now.Add(time.Duration(len(e.testVoice))*time.Second/voiceRate+300*time.Millisecond), true
		e.tone, e.testVoice = append(append([]int16{}, voiceTone(440, 660)...), e.testVoice...), nil
	} else if e.test == "play" && now.After(e.testEnd) {
		e.test = ""
	}
	want := (e.mic && in) || e.test == "rec"
	if want != e.recording {
		if want {
			if want = e.steam.VoiceStart(); !want {
				e.noMic, e.mic = true, false
				if e.test == "rec" {
					e.test = ""
				}
			}
		} else {
			e.steam.VoiceStop()
		}
		if want {
			e.steam.VoiceRead() // what Steam still holds from the last time belongs to nobody
		}
		e.recording = want
		e.read = now
	}
	if e.recording && now.Sub(e.read) >= 40*time.Millisecond {
		e.read = now
		if data := e.steam.VoiceRead(); len(data) > 0 {
			if e.test == "rec" {
				pcm := e.steam.VoiceDecode(data)
				e.testHeard = e.testHeard || len(pcm) > 0
				e.testVoice = append(e.testVoice, pcm...)
			}
			if e.test == "" && e.mic && in && e.hearers > 0 && len(data) <= voiceMaxPacket {
				e.talk++
				e.send(voiceTalk, append(binary.BigEndian.AppendUint16(binary.BigEndian.AppendUint32(nil, e.place), e.talk), data...))
			}
		}
	}
	for id, s := range e.speakers {
		if len(s.queue) == 0 && now.Sub(s.last) > 30*time.Second {
			delete(e.speakers, id)
		}
	}
	e.play(now)
}

func (e *voiceEngine) stop() {
	e.mu.Lock()
	defer e.mu.Unlock()
	if e.recording {
		e.steam.VoiceStop()
	}
	if e.out != nil {
		e.out.Close()
	}
	e.recording, e.mic, e.out = false, false, nil
}

func (e *voiceEngine) busy() bool {
	e.mu.Lock()
	defer e.mu.Unlock()
	return e.on || e.test != "" || e.recording || e.out != nil || len(e.tone) > 0
}

type voiceView struct {
	On      bool          `json:"on"`
	Key     string        `json:"key"`
	Hold    bool          `json:"hold"`
	Volume  int           `json:"volume"`
	Mic     bool          `json:"mic"`
	Scene   bool          `json:"scene"`
	Hearers int           `json:"hearers"`
	People  []voicePerson `json:"people"`
	Test    string        `json:"test"`
	Result  string        `json:"result"` // of the last test: "", "ok", "silent"
	NoMic   bool          `json:"no_mic"`
	NoSound bool          `json:"no_sound"`
}

func (e *voiceEngine) view(now time.Time) voiceView {
	e.mu.Lock()
	defer e.mu.Unlock()
	v := voiceView{On: e.on, Key: e.key, Hold: e.hold, Volume: e.volume, Mic: e.mic, Scene: e.inScene(now), Hearers: e.hearers,
		Test: e.test, NoMic: e.noMic, NoSound: e.noSound, People: []voicePerson{}}
	if e.testRan {
		v.Result = "silent"
		if e.testHeard {
			v.Result = "ok"
		}
	}
	if v.Scene {
		for _, p := range e.people {
			s := e.speakers[p.ID]
			p.Talking = s != nil && now.Sub(s.last) < 400*time.Millisecond
			p.Muted = e.muted[p.ID]
			v.People = append(v.People, p)
		}
	}
	return v
}

// ---------------------------------------------------------------- the launcher

// voiceLoop belongs to the whole launcher. Without voice it only empties the channel.
func (a *App) voiceLoop() {
	e := a.voice
	defer e.stop()
	var hub *voiceHub
	var hubTun *HostTunnel
	var joined any
	defer func() {
		if hub != nil {
			hub.close()
		}
	}()
	for {
		wait := 10 * time.Millisecond
		if !e.busy() {
			wait = 250 * time.Millisecond
		}
		select {
		case <-a.stopPoll:
			return
		case <-time.After(wait):
		}
		now := time.Now()
		a.mu.Lock()
		on, ht, ct, number, game := a.settings.Voice, a.hostTun, a.clientTun, a.voiceNumber, a.gameCmd
		a.mu.Unlock()
		process := 0
		if game != nil && game.cmd != nil && game.cmd.Process != nil && game.alive() {
			process = game.cmd.Process.Pid
		}

		if hub != nil && (!on || ht != hubTun) {
			hub.close()
			hub, hubTun, joined = nil, nil, nil
			e.join(0, nil)
		}
		if hub == nil && on && ht != nil {
			hubTun = ht
			hub = newVoiceHub(filepath.Dir(a.scenePoolPath()), ht.VoiceAllowed, a.steam.NameOf,
				func(peer uint64) int {
					info, _ := a.steam.SessionInfo(peer)
					return info.PendingUnreliable + info.PendingReliable
				},
				func(peer uint64, message []byte) {
					if peer != 0 {
						a.steam.Send(peer, message, chVoice, false)
					} else if kind, _, body, ok := parseVoice(message); ok {
						e.receive(kind, body, time.Now()) // not the time at which the hub was made
					}
				})
			joined = nil
			a.log("[SES] Sahnelerde sesli konusma acik")
		}
		// The own way into the world: the host talks to his hub directly.
		var mine any
		if on && hub != nil {
			mine = [2]any{hub, number}
		} else if on && ct != nil {
			mine = [2]any{ct, number}
		}
		if mine != joined {
			joined = mine
			switch {
			case mine == nil:
				e.join(0, nil)
			case hub != nil:
				e.join(number, func(kind byte, body []byte) { a.voiceOwn = append(a.voiceOwn, voiceMessage(kind, 0, body)) })
			default:
				tunnel := ct
				e.join(number, func(kind byte, body []byte) {
					a.steam.Send(tunnel.host, voiceMessage(kind, tunnel.attempt, body), chVoice, false)
				})
			}
		}
		if ht != nil || ct != nil {
			for _, m := range a.steam.Receive(chVoice, 64) {
				if hub != nil {
					hub.receive(m.Peer, m.Data, now)
				} else if ct != nil && on && m.Peer == ct.host {
					if kind, attempt, body, ok := parseVoice(m.Data); ok && attempt == ct.attempt {
						e.receive(kind, body, now)
					}
				}
			}
		}
		e.step(now, process)
		own := a.voiceOwn
		a.voiceOwn = nil
		if hub != nil {
			for _, message := range own {
				hub.receive(0, message, now)
			}
			hub.tick(now)
		}
	}
}

// voicePressed: the key counts only while the game is in front, nobody opens his microphone from the desktop.
func voicePressed(key string, game int) bool { return voiceKeyDown(key) && voiceInFront(game) }

func (a *App) SetVoice(on bool, key string, volume int, hold bool) {
	a.voice.configure(on, key, volume, hold)
	v := a.voice.view(time.Now())
	a.mu.Lock()
	a.settings.Voice, a.settings.VoiceKey, a.settings.VoiceVolume, a.settings.VoiceHold = v.On, v.Key, v.Volume, v.Hold
	saveSettings(a.settings)
	a.mu.Unlock()
}
