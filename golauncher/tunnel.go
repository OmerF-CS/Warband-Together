package main

// Steam tuneli: uzaktaki oyuncunun 7240 (kampanya) ve 7241.. (sahne/savas) UDP trafigini
// SteamNetworkingMessages uzerinden ev sahibine tasir. Python tunnel.py ile ayni tel bicimi:
// her paket = 2 bayt kaynak portu (big-endian) + UDP verisi; kanal 0 = 7240, 1 = kontrol, 2.. = sahne portlari.

import (
	"crypto/rand"
	"crypto/subtle"
	"encoding/binary"
	"errors"
	"fmt"
	"net"
	"strconv"
	"strings"
	"sync"
	"sync/atomic"
	"time"
)

const (
	chData = 0
	chCtrl = 1
)

// Timing of the connection state machine. PING runs every pingEvery in both roles.
const (
	pingEvery    = 5 * time.Second
	weakAfter    = 10 * time.Second // client: warn
	lostAfter    = 30 * time.Second // client: report, keep reconnecting
	peerTimeout  = 60 * time.Second // host: release a silent guest
	perfEvery    = 30 * time.Second
	routeTimeout = 20 * time.Second       // Steam may need this long to find a route
	closeLinger  = 250 * time.Millisecond // lets the last reliable message leave
	maxBadPass   = 5
	badPassBlock = time.Minute
	fragmentSize = 1200 // larger unreliable messages are split by Steam
	maxDatagram  = 65535
)

// sendStats counts what Steam did with game packets. NoDelay drops are otherwise invisible.
type sendStats struct {
	sent, rejected, large, bytes atomic.Uint64
	lastError                    atomic.Int64
	// Busiest second since the last report: shows how much upload a join or a battle needs.
	second, secondBytes, peakBytes atomic.Int64
	flow                           gameFlow
}

func (s *sendStats) count(n int) {
	s.bytes.Add(uint64(n))
	now := time.Now().Unix()
	if old := s.second.Load(); old != now && s.second.CompareAndSwap(old, now) {
		s.secondBytes.Store(0)
	}
	total := s.secondBytes.Add(int64(n))
	for peak := s.peakBytes.Load(); total > peak && !s.peakBytes.CompareAndSwap(peak, total); {
		peak = s.peakBytes.Load()
	}
}

func (s *sendStats) send(steam Steam, peer uint64, data []byte, ch int) {
	if len(data) > fragmentSize {
		s.large.Add(1)
	}
	s.sent.Add(1)
	s.count(len(data))
	if r := steam.Send(peer, data, ch, false); r != steamResultOK {
		s.rejected.Add(1)
		s.lastError.Store(int64(r))
	}
}

// line never contains the peer identity: the incident report exports it.
func (s *sendStats) line(steam Steam, peer uint64) string {
	info, _ := steam.SessionInfo(peer)
	return fmt.Sprintf("[TUNEL-PERF] state=%d ping=%d quality=%d pending=%d sent=%d rejected=%d last_error=%d large=%d kb=%d peak_kbs=%d",
		info.State, info.PingMS, info.Quality, info.PendingUnreliable,
		s.sent.Load(), s.rejected.Load(), s.lastError.Load(), s.large.Load(), s.bytes.Load()>>10, s.peakBytes.Swap(0)>>10)
}

// every calls do until stop closes. The report lines are written this way: a log file on a slow disk must
// not hold back the packet loop of the tunnel.
func every(interval time.Duration, stop <-chan struct{}, do func()) {
	tick := time.NewTicker(interval)
	defer tick.Stop()
	for {
		select {
		case <-stop:
			return
		case <-tick.C:
			do()
		}
	}
}

// AUTH carries the protocol version first, so a mismatch is named instead of timing out.
func authMessage(password, compatibility, room string, attempt uint64) []byte {
	return fmt.Appendf(nil, "AUTH:%s\n%s\n%s\n%016x\n%s", versionTag, compatibility, room, attempt, password)
}

const sessionHeader = 10 // 2-byte UDP port followed by 8-byte attempt

func controlMessage(attempt uint64, message string) []byte {
	return fmt.Appendf(nil, "%016x:%s", attempt, message)
}

func parseControl(data []byte) (uint64, string, bool) {
	if len(data) < 18 || data[16] != ':' {
		return 0, "", false
	}
	attempt, err := strconv.ParseUint(string(data[:16]), 16, 64)
	return attempt, string(data[17:]), err == nil && attempt != 0
}

type chanPort struct{ ch, port int }

func buildChannelMap(primary int, extra []int) []chanPort {
	out := []chanPort{{chData, primary}}
	ch := 2
	for _, p := range extra {
		if p != primary {
			out = append(out, chanPort{ch, p})
			ch++
		}
	}
	return out
}

func portsString(m []chanPort) string {
	parts := []string{}
	for _, cp := range m {
		parts = append(parts, fmt.Sprintf("%d(ch%d)", cp.port, cp.ch))
	}
	return strings.Join(parts, ",")
}

// ---------------------------------------------------------------- HOST

type hostKey struct {
	peer    uint64
	ch      int
	srcPort uint16
}

type hostConn struct {
	conn localUDP
	last time.Time
}

// Log only numeric transport outcomes and monotonic elapsed times. No Steam IDs or AUTH data.
func logRoute(log func(string), event string, code int, elapsed, route, reply, auth int64, attempts, waits, resets int) {
	log(fmt.Sprintf("[COOP-ROUTE] event=%s code=%d elapsed_ms=%d route_ms=%d reply_ms=%d auth_ms=%d attempts=%d waits=%d resets=%d",
		event, code, elapsed, route, reply, auth, attempts, waits, resets))
}

type HostTunnel struct {
	steam               Steam
	chans               []chanPort
	password            string
	compatibility, room string
	log                 func(string)

	// member reports whether a Steam user is in the room; nil accepts everyone (tests).
	member  func(uint64) bool
	timeout time.Duration
	perf    time.Duration // how often the report lines are written
	// Odd = the world is running, even = its server is restarting. Only grows, so guests
	// can tell a repeated or late message from a new state.
	world atomic.Int64

	mu         sync.Mutex
	authorized map[uint64]bool
	known      map[uint64]uint64          // current authenticated attempt; retained through temporary outages
	retired    map[uint64]map[uint64]bool // explicit close or replacement, scoped to this room
	seen       map[uint64]time.Time
	requests   map[uint64]time.Time
	stats      map[uint64]*sendStats
	badPass    map[uint64]*passFailures
	conns      map[hostKey]*hostConn
	running    bool
	stop       chan struct{}
	done       chan struct{}
	readers    sync.WaitGroup
}

type passFailures struct {
	last  string
	count int
	until time.Time
}

func NewHostTunnel(s Steam, port int, password string, extra []int, log func(string)) *HostTunnel {
	t := &HostTunnel{steam: s, chans: buildChannelMap(port, extra), password: password, log: log,
		timeout: peerTimeout, perf: perfEvery, authorized: map[uint64]bool{}, known: map[uint64]uint64{}, retired: map[uint64]map[uint64]bool{}, seen: map[uint64]time.Time{}, requests: map[uint64]time.Time{},
		stats: map[uint64]*sendStats{}, badPass: map[uint64]*passFailures{}, conns: map[hostKey]*hostConn{}}
	t.world.Store(1)
	return t
}

// SetWorld tells every guest that the campaign server went down or is ready again.
// The state is repeated with every PONG, so a guest with a bad moment still learns it.
func (t *HostTunnel) SetWorld(up bool) {
	if v := t.world.Load(); (v%2 == 1) != up {
		t.world.Store(v + 1)
	}
	t.mu.Lock()
	peers := []uint64{}
	for p := range t.authorized {
		peers = append(peers, p)
	}
	t.mu.Unlock()
	for _, p := range peers {
		t.sendWorld(p)
	}
}

func (t *HostTunnel) sendWorld(peer uint64) {
	t.mu.Lock()
	attempt := t.known[peer]
	t.mu.Unlock()
	t.steam.Send(peer, controlMessage(attempt, fmt.Sprintf("WORLD:%d", t.world.Load())), chCtrl, true)
}

func (t *HostTunnel) Start() {
	t.running = true
	t.stop = make(chan struct{})
	t.done = make(chan struct{})
	go t.loop()
	t.readers.Add(1)
	go func() {
		defer t.readers.Done()
		every(t.perf, t.stop, t.logPerf)
	}()
	pw := "YOK"
	if t.password != "" {
		pw = "VAR"
	}
	t.log(fmt.Sprintf("[TUNEL-HOST] Baslatildi (portlar=%s, sifre=%s)", portsString(t.chans), pw))
}

func (t *HostTunnel) Stop() {
	if !t.running {
		return
	}
	t.running = false
	close(t.stop)
	<-t.done
	t.mu.Lock()
	for k, c := range t.conns {
		c.conn.Close()
		delete(t.conns, k)
	}
	peers := []uint64{}
	for p := range t.authorized {
		peers = append(peers, p)
	}
	t.authorized = map[uint64]bool{}
	t.mu.Unlock()
	t.readers.Wait()
	if len(peers) > 0 {
		for _, p := range peers {
			t.steam.Send(p, controlMessage(t.known[p], "HOST_CLOSING"), chCtrl, true)
		}
		t.steam.Pump()
		time.Sleep(closeLinger)
	}
	for _, p := range peers {
		t.steam.CloseSession(p)
	}
	t.log("[TUNEL-HOST] Durduruldu.")
}

func (t *HostTunnel) OnSessionRequest(peer uint64) {
	if peer != 0 {
		t.steam.AcceptSession(peer)
		t.mu.Lock()
		_, known := t.requests[peer]
		if !known {
			if len(t.requests) >= 64 {
				clear(t.requests)
			}
			t.requests[peer] = time.Now()
		}
		t.mu.Unlock()
		if !known {
			logRoute(t.log, "request", 0, 0, -1, -1, -1, 0, 0, 0)
		}
	}
}

func (t *HostTunnel) connFor(k hostKey, target int) localUDP {
	t.mu.Lock()
	defer t.mu.Unlock()
	if c, ok := t.conns[k]; ok {
		c.last = time.Now()
		return c.conn
	}
	conn, err := dialLocal(target)
	if err != nil {
		return nil
	}
	_ = conn.SetReadBuffer(1048576)
	_ = conn.SetWriteBuffer(1048576)
	t.conns[k] = &hostConn{conn: conn, last: time.Now()}
	stats := t.stats[k.peer]
	if stats == nil {
		stats = &sendStats{}
		t.stats[k.peer] = stats
	}
	// Yerel sunucu -> Steam (sabit cerceveleme tamponu, paket basi heap ayirmasi yok)
	attempt := t.known[k.peer]
	t.readers.Add(1)
	go func() {
		defer t.readers.Done()
		framed := make([]byte, sessionHeader+maxDatagram)
		binary.BigEndian.PutUint16(framed[:2], k.srcPort)
		binary.BigEndian.PutUint64(framed[2:sessionHeader], attempt)
		for {
			n, err := conn.Read(framed[sessionHeader:])
			if errors.Is(err, net.ErrClosed) {
				return
			}
			if err != nil {
				// A restarting backend (ICMP refused) must not kill the return path.
				time.Sleep(10 * time.Millisecond)
				continue
			}
			if k.ch == chData {
				stats.flow.noteDown(framed[sessionHeader:sessionHeader+n], time.Now())
			}
			stats.send(t.steam, k.peer, framed[:sessionHeader+n], k.ch)
			t.mu.Lock()
			if c, ok := t.conns[k]; ok {
				c.last = time.Now()
			}
			t.mu.Unlock()
		}
	}()
	return conn
}

// Guests is how many players are connected now.
func (t *HostTunnel) Guests() int {
	t.mu.Lock()
	defer t.mu.Unlock()
	n := 0
	for _, ok := range t.authorized {
		if ok {
			n++
		}
	}
	return n
}

func (t *HostTunnel) loop() {
	defer close(t.done)
	lastClean := time.Now()
	var lastPump time.Time
	for {
		select {
		case <-t.stop:
			return
		default:
		}
		if time.Since(lastPump) >= 5*time.Millisecond {
			lastPump = time.Now()
			t.steam.Pump()
		}
		for _, m := range t.steam.Receive(chCtrl, 32) {
			t.handleCtrl(m.Peer, m.Data)
		}
		got := 0
		for _, cp := range t.chans {
			for _, m := range t.steam.Receive(cp.ch, 128) {
				got++
				t.mu.Lock()
				ok := t.authorized[m.Peer] && len(m.Data) > sessionHeader && binary.BigEndian.Uint64(m.Data[2:sessionHeader]) == t.known[m.Peer]
				if ok {
					t.seen[m.Peer] = time.Now()
					if s := t.stats[m.Peer]; s != nil && cp.ch == chData {
						s.flow.noteUp(time.Now())
					}
				}
				t.mu.Unlock()
				if !ok {
					continue
				}
				k := hostKey{m.Peer, cp.ch, binary.BigEndian.Uint16(m.Data[:2])}
				if c := t.connFor(k, cp.port); c != nil {
					c.Write(m.Data[sessionHeader:])
				}
			}
		}
		if time.Since(lastClean) > min(10*time.Second, t.timeout/2) {
			lastClean = time.Now()
			t.dropSilentPeers()
			t.mu.Lock()
			for k, c := range t.conns {
				// The campaign socket is idle during scene battles. Keep its source
				// port mapping so a returning player retains the same UDP endpoint.
				idleLimit := 5 * time.Minute
				if k.ch == chData {
					idleLimit = 30 * time.Minute
				}
				if time.Since(c.last) > idleLimit {
					c.conn.Close()
					delete(t.conns, k)
				}
			}
			t.mu.Unlock()
		}
		if got == 0 {
			time.Sleep(1 * time.Millisecond)
		}
	}
}

func (t *HostTunnel) logPerf() {
	t.mu.Lock()
	active := map[uint64]*sendStats{}
	for p, s := range t.stats {
		if t.authorized[p] {
			active[p] = s
		}
	}
	t.mu.Unlock()
	for p, s := range active {
		t.log(s.line(t.steam, p))
		if flow := s.flow.line(); flow != "" {
			t.log(flow)
		}
	}
}

// forget releases everything a guest holds except the right to come back.
func (t *HostTunnel) forget(peer uint64) {
	t.mu.Lock()
	defer t.mu.Unlock()
	delete(t.authorized, peer)
	delete(t.seen, peer)
	delete(t.stats, peer)
	delete(t.requests, peer)
	for k, c := range t.conns {
		if k.peer == peer {
			c.conn.Close()
			delete(t.conns, k)
		}
	}
}

// VoiceAllowed: only a guest who is in this room now may use its voice.
func (t *HostTunnel) VoiceAllowed(peer, attempt uint64) bool {
	t.mu.Lock()
	defer t.mu.Unlock()
	return t.authorized[peer] && attempt != 0 && t.known[peer] == attempt
}

// A crashed or disconnected guest never says BYE.
func (t *HostTunnel) dropSilentPeers() {
	t.mu.Lock()
	silent := []uint64{}
	for p := range t.authorized {
		if time.Since(t.seen[p]) > t.timeout {
			silent = append(silent, p)
		}
	}
	t.mu.Unlock()
	for _, p := range silent {
		t.forget(p)
		t.steam.CloseSession(p)
		logRoute(t.log, "silent", 0, t.timeout.Milliseconds(), -1, -1, -1, 0, 0, 0)
	}
}

// blocked limits password guessing. Repeats of the same wrong answer (retries) count once.
func (t *HostTunnel) blocked(peer uint64) bool {
	t.mu.Lock()
	defer t.mu.Unlock()
	f := t.badPass[peer]
	return f != nil && time.Now().Before(f.until)
}

func (t *HostTunnel) countBadPass(peer uint64, given string) {
	t.mu.Lock()
	defer t.mu.Unlock()
	f := t.badPass[peer]
	if f == nil {
		f = &passFailures{}
		t.badPass[peer] = f
	}
	if f.count == 0 || f.last != given {
		f.last = given
		f.count++
	}
	if f.count >= maxBadPass {
		f.count, f.until = 0, time.Now().Add(badPassBlock)
	}
}

func (t *HostTunnel) handleCtrl(peer uint64, p []byte) {
	s := string(p)
	if strings.HasPrefix(s, "AUTH:") {
		parts := strings.SplitN(s[5:], "\n", 5)
		if len(parts) != 5 || parts[0] != versionTag {
			t.steam.Send(peer, []byte("BAD_VERSION:"+versionTag), chCtrl, true)
			return
		}
		attempt, err := strconv.ParseUint(parts[3], 16, 64)
		if err != nil || attempt == 0 || len(parts[3]) != 16 {
			return
		}
		reply := func(message string) { t.steam.Send(peer, controlMessage(attempt, message), chCtrl, true) }
		if parts[1] != t.compatibility {
			reply("BAD_PACKAGE")
			return
		}
		if parts[2] != t.room {
			reply("BAD_ROOM")
			return
		}
		given := parts[4]
		t.mu.Lock()
		known, active := t.known[peer], t.authorized[peer]
		retired := t.retired[peer][attempt]
		t.mu.Unlock()
		if retired {
			reply("BAD_ROOM")
			return
		}
		if active && known != attempt {
			t.mu.Lock()
			silent := time.Since(t.seen[peer]) > weakAfter
			t.mu.Unlock()
			if !silent {
				reply("DUPLICATE")
				return
			}
			t.forget(peer) // the old launcher stopped answering: Steam vouches for the same account
			active = false
		}
		// A fresh attempt always needs membership. The same authenticated attempt
		// may resume after Steam loses the lobby, but a previous room cannot.
		if known != attempt && t.member != nil && !t.member(peer) {
			reply("WAIT")
			return
		}
		if t.blocked(peer) {
			reply("BAD_PASS")
			return
		}
		if t.password == "" || subtle.ConstantTimeCompare([]byte(given), []byte(t.password)) == 1 {
			t.mu.Lock()
			alreadyAuthorized := t.authorized[peer]
			requested := t.requests[peer]
			delete(t.requests, peer)
			t.authorized[peer] = true
			if known != 0 && known != attempt {
				if t.retired[peer] == nil {
					t.retired[peer] = map[uint64]bool{}
				}
				t.retired[peer][known] = true
			}
			t.known[peer] = attempt
			t.seen[peer] = time.Now()
			delete(t.badPass, peer)
			t.mu.Unlock()
			reply("OK")
			t.sendWorld(peer)
			if !alreadyAuthorized {
				elapsed := int64(-1)
				if !requested.IsZero() {
					elapsed = time.Since(requested).Milliseconds()
				}
				logRoute(t.log, "authorized", 0, elapsed, -1, -1, elapsed, 1, 0, 0)
			}
		} else {
			t.countBadPass(peer, given)
			reply("BAD_PASS")
			t.log("[AUTH] Hatali sifre reddedildi")
		}
		return
	}
	attempt, message, ok := parseControl(p)
	if !ok {
		return
	}
	t.mu.Lock()
	known, active := t.known[peer], t.authorized[peer]
	if known == attempt && active && message == "PING" {
		t.seen[peer] = time.Now()
	}
	t.mu.Unlock()
	if known != attempt {
		return
	}
	switch message {
	case "PING":
		if active {
			t.steam.Send(peer, controlMessage(attempt, "PONG"), chCtrl, true)
			t.sendWorld(peer)
		} else {
			t.steam.Send(peer, controlMessage(attempt, "REAUTH"), chCtrl, true)
		}
	case "BYE":
		t.forget(peer)
		t.mu.Lock()
		delete(t.known, peer)
		if t.retired[peer] == nil {
			t.retired[peer] = map[uint64]bool{}
		}
		t.retired[peer][attempt] = true
		t.mu.Unlock()
		logRoute(t.log, "bye", 0, 0, -1, -1, -1, 0, 0, 0)
	}
}

// ---------------------------------------------------------------- ISTEMCI

type ClientTunnel struct {
	// onState receives "weak", "lost", "ok" and "closed". It must not block or call Stop.
	onState func(string)
	// onWorld receives false when the host's campaign server restarts, true when it is back.
	onWorld     func(up bool)
	world       atomic.Int64 // last WORLD value from the host, 0 = none yet
	hostVersion string       // set when the host refuses this version
	attempt     uint64
	hostClosed  atomic.Bool
	sawHost     bool // any answer arrived while connecting
	stats       sendStats
	ping        time.Duration
	weak, lost  time.Duration
	perf        time.Duration // how often the report lines are written

	steam               Steam
	host                uint64
	chans               []chanPort
	password            string
	compatibility, room string
	log                 func(string)

	mu       sync.Mutex
	socks    map[int]localUDP
	addrs    map[[2]int]*net.UDPAddr // (kanal, kaynak port) -> oyunun adresi
	addrLast map[[2]int]time.Time
	running  bool
	authed   bool
	stop     chan struct{}
	done     chan struct{}
	readers  sync.WaitGroup
}

func NewClientTunnel(s Steam, host uint64, port int, password string, extra []int, log func(string)) *ClientTunnel {
	return &ClientTunnel{ping: pingEvery, weak: weakAfter, lost: lostAfter, perf: perfEvery, steam: s, host: host, chans: buildChannelMap(port, extra), password: password, log: log,
		socks: map[int]localUDP{}, addrs: map[[2]int]*net.UDPAddr{}}
}

// WorldUp is also true for hosts that never report the world state.
func (t *ClientTunnel) WorldUp() bool { v := t.world.Load(); return v == 0 || v%2 == 1 }

func (t *ClientTunnel) noteWorld(msg string) {
	v, err := strconv.ParseInt(strings.TrimPrefix(msg, "WORLD:"), 10, 64)
	last := t.world.Load()
	if err != nil || v <= last {
		return
	}
	t.world.Store(v)
	if last == 0 && v%2 == 1 {
		return // first news and everything is fine
	}
	if t.onWorld != nil {
		t.onWorld(v%2 == 1)
	}
}

// Bind every advertised backend before authenticating the persistent session.
func (t *ClientTunnel) ConnectAndStart(timeout time.Duration) (string, error) {
	t0 := time.Now()
	var authStart time.Time
	routeMS, replyMS := int64(-1), int64(-1)
	attempts, waits, resets, outcome := 0, 0, 0, 0
	duplicate := false
	defer func() {
		authMS := int64(-1)
		if !authStart.IsZero() {
			authMS = time.Since(authStart).Milliseconds()
		}
		logRoute(t.log, "initial", outcome, time.Since(t0).Milliseconds(), routeMS, replyMS, authMS, attempts, waits, resets)
	}()
	for _, cp := range t.chans {
		var conn localUDP
		var err error
		for try := 0; try < 8; try++ { // a game or server that is just closing may still hold the port
			if conn, err = listenLocal(cp.port); err == nil {
				break
			}
			time.Sleep(250 * time.Millisecond)
		}
		if err != nil {
			outcome = 1
			t.log(fmt.Sprintf("[TUNEL-ISTEMCI] Yerel UDP %d acilamadi: %v", cp.port, err)) // taken, or refused by the system
			t.closeSocks()
			return "port", fmt.Errorf("yerel UDP %d acilamadi: %w", cp.port, err)
		}
		_ = conn.SetReadBuffer(1048576)
		_ = conn.SetWriteBuffer(1048576)
		t.socks[cp.ch] = conn
	}
	var attemptBytes [8]byte
	if _, err := rand.Read(attemptBytes[:]); err != nil {
		t.closeSocks()
		return "session", err
	}
	t.attempt = binary.BigEndian.Uint64(attemptBytes[:])
	if t.attempt == 0 {
		t.attempt = 1
	}
	authStart = time.Now()
	t.steam.AcceptSession(t.host)
	auth := authMessage(t.password, t.compatibility, t.room, t.attempt)
	var lastAuth time.Time
	lastReset := time.Now()
	t.log("[TUNEL-ISTEMCI] Host dogrulamasi basladi")
	var lastRouteProbe time.Time
	for time.Since(authStart) < timeout && !t.authed {
		t.steam.Pump()
		if time.Since(lastAuth) >= 250*time.Millisecond {
			t.steam.Send(t.host, auth, chCtrl, true)
			lastAuth = time.Now()
			attempts++
		}
		if routeMS < 0 && time.Since(lastRouteProbe) >= 250*time.Millisecond {
			lastRouteProbe = time.Now()
			if state, ok := t.steam.SessionInfo(t.host); ok && state.State == 3 {
				routeMS = time.Since(authStart).Milliseconds()
			}
		}
		if !t.sawHost && time.Since(lastReset) >= routeTimeout {
			// A session stuck in route finding does not recover by itself: start a new one.
			lastReset = time.Now()
			t.steam.CloseSession(t.host)
			resets++
		}
		for _, m := range t.steam.Receive(chCtrl, 16) {
			if m.Peer != t.host {
				continue
			}
			t.sawHost = true
			if replyMS < 0 {
				replyMS = time.Since(authStart).Milliseconds()
			}
			msg := string(m.Data)
			if v, bad := strings.CutPrefix(msg, "BAD_VERSION:"); bad {
				t.hostVersion = v
				outcome = 2
				t.closeSocks()
				t.steam.CloseSession(t.host)
				return "bad_version", fmt.Errorf("surum farkli: host %s, bu bilgisayar %s", v, versionTag)
			}
			attempt, msg, valid := parseControl(m.Data)
			if !valid || attempt != t.attempt {
				continue
			}
			if strings.HasPrefix(msg, "WORLD:") {
				t.noteWorld(msg)
				continue
			}
			switch msg {
			case "OK":
				t.authed = true
			case "WAIT":
				waits++
			case "DUPLICATE":
				duplicate = true // the host may still be waiting for our previous session to time out
			case "BAD_PACKAGE", "BAD_ROOM":
				outcome = 5
				t.closeSocks()
				t.steam.CloseSession(t.host)
				code := map[string]string{"BAD_PACKAGE": "bad_package", "BAD_ROOM": "bad_room"}[msg]
				return code, fmt.Errorf("session rejected")
			case "BAD_PASS":
				outcome = 3
				t.closeSocks()
				t.steam.CloseSession(t.host)
				return "bad_pass", fmt.Errorf("hatali sifre")
			}
		}
		if !t.authed {
			time.Sleep(30 * time.Millisecond)
		}
	}
	if !t.authed {
		outcome = 4
		if replyMS >= 0 {
			outcome = 5
		}
		t.closeSocks()
		t.steam.CloseSession(t.host)
		if duplicate {
			return "duplicate", fmt.Errorf("session rejected")
		}
		return "timeout", fmt.Errorf("host yanit vermedi")
	}
	authElapsed := time.Since(authStart)
	t.running = true
	t.stop = make(chan struct{})
	t.done = make(chan struct{})
	for ch, conn := range t.socks {
		t.readers.Add(1)
		go func() {
			defer t.readers.Done()
			t.readLocal(ch, conn)
		}()
	}
	go t.loop()
	t.readers.Add(1)
	go func() {
		defer t.readers.Done()
		every(t.perf, t.stop, t.logPerf)
	}()
	t.log("[TUNEL-ISTEMCI] Baglandi")
	t.log(fmt.Sprintf("[COOP-PERF] stage=11 auth_ms=%d tunnel_ms=%d bound_ports=%d required_ports=%d",
		authElapsed.Milliseconds(), time.Since(t0).Milliseconds(), len(t.socks), len(t.chans)))
	return "", nil
}

func (t *ClientTunnel) readLocal(ch int, conn localUDP) {
	framed := make([]byte, sessionHeader+maxDatagram)
	binary.BigEndian.PutUint64(framed[2:sessionHeader], t.attempt)
	for {
		n, addr, err := conn.ReadFromUDP(framed[sessionHeader:])
		if errors.Is(err, net.ErrClosed) {
			return
		}
		if err != nil || addr == nil {
			time.Sleep(10 * time.Millisecond)
			continue
		}
		t.mu.Lock()
		t.addrs[[2]int{ch, addr.Port}] = addr
		if t.addrLast == nil {
			t.addrLast = map[[2]int]time.Time{}
		}
		t.addrLast[[2]int{ch, addr.Port}] = time.Now()
		t.mu.Unlock()
		binary.BigEndian.PutUint16(framed[:2], uint16(addr.Port))
		if ch == chData {
			t.stats.flow.noteUp(time.Now())
		}
		t.stats.send(t.steam, t.host, framed[:sessionHeader+n], ch)
	}
}

func (t *ClientTunnel) loop() {
	defer close(t.done)
	lastPing, lastPong := time.Now(), time.Now() // lastPong: anything heard from the host
	lastClean, lastReset := time.Now(), time.Now()
	var lastPump time.Time
	state := "ok"
	var impairedSince, reauthSince time.Time
	setState := func(next string) {
		if state != next {
			state = next
			if (next == "weak" || next == "lost") && impairedSince.IsZero() {
				impairedSince = time.Now()
			}
			event := next
			elapsed := int64(0)
			if !impairedSince.IsZero() {
				elapsed = time.Since(impairedSince).Milliseconds()
			}
			if next == "ok" {
				event = "restored"
				impairedSince = time.Time{}
			}
			logRoute(t.log, event, 0, elapsed, -1, -1, -1, 0, 0, 0)
			t.log("[TUNEL-ISTEMCI] Baglanti durumu: " + next)
			if t.onState != nil {
				t.onState(next)
			}
		}
	}
	for {
		select {
		case <-t.stop:
			return
		default:
		}
		if time.Since(lastPump) >= 5*time.Millisecond {
			lastPump = time.Now()
			t.steam.Pump()
		}
		for _, m := range t.steam.Receive(chCtrl, 16) {
			if m.Peer != t.host {
				continue
			}
			attempt, msg, valid := parseControl(m.Data)
			if !valid || attempt != t.attempt {
				continue
			}
			lastPong = time.Now()
			if strings.HasPrefix(msg, "WORLD:") {
				t.noteWorld(msg)
				continue
			}
			switch msg {
			case "REAUTH":
				if reauthSince.IsZero() {
					reauthSince = time.Now()
					logRoute(t.log, "reauth", 0, 0, -1, -1, -1, 1, 0, 0)
				}
				t.steam.Send(t.host, authMessage(t.password, t.compatibility, t.room, t.attempt), chCtrl, true)
			case "OK", "BAD_PASS":
				if !reauthSince.IsZero() {
					event, code := "reauth_ok", 0
					if msg == "BAD_PASS" {
						event, code = "reauth_failed", 3
					}
					logRoute(t.log, event, code, time.Since(reauthSince).Milliseconds(), -1, -1, -1, 0, 0, 0)
					reauthSince = time.Time{}
				}
			case "HOST_CLOSING":
				t.hostClosed.Store(true)
				setState("closed")
			}
		}
		if state != "closed" {
			silent := time.Since(lastPong)
			switch {
			case silent >= t.lost:
				setState("lost")
			case silent >= t.weak:
				setState("weak")
			default:
				setState("ok")
			}
			if time.Since(lastPing) >= t.ping {
				lastPing = time.Now()
				if state == "lost" && time.Since(lastReset) >= t.lost {
					// Drop the broken Steam session; the next send opens a fresh one.
					lastReset = time.Now()
					t.steam.CloseSession(t.host)
				}
				t.steam.Send(t.host, controlMessage(t.attempt, "PING"), chCtrl, true)
			}
		}
		if time.Since(lastClean) >= 10*time.Second {
			lastClean = time.Now()
			t.mu.Lock()
			for k, ts := range t.addrLast {
				idleLimit := 5 * time.Minute
				if k[0] == chData {
					idleLimit = 30 * time.Minute
				}
				if time.Since(ts) > idleLimit {
					delete(t.addrLast, k)
					delete(t.addrs, k)
				}
			}
			t.mu.Unlock()
		}
		got := 0
		for ch, conn := range t.socks {
			for _, m := range t.steam.Receive(ch, 128) {
				got++
				if m.Peer != t.host || len(m.Data) <= sessionHeader || binary.BigEndian.Uint64(m.Data[2:sessionHeader]) != t.attempt {
					continue
				}
				lastPong = time.Now()
				if ch == chData {
					t.stats.flow.noteDown(m.Data[sessionHeader:], lastPong)
				}
				src := int(binary.BigEndian.Uint16(m.Data[:2]))
				t.mu.Lock()
				addr := t.addrs[[2]int{ch, src}]
				t.mu.Unlock()
				if addr == nil {
					continue
				}
				conn.WriteToUDP(m.Data[sessionHeader:], addr)
			}
		}
		if got == 0 {
			time.Sleep(1 * time.Millisecond)
		}
	}
}

func (t *ClientTunnel) logPerf() {
	t.log(t.stats.line(t.steam, t.host))
	if flow := t.stats.flow.line(); flow != "" {
		t.log(flow)
	}
}

func (t *ClientTunnel) closeSocks() {
	for ch, c := range t.socks {
		c.Close()
		delete(t.socks, ch)
	}
}

func (t *ClientTunnel) Stop() {
	if t.running {
		t.running = false
		close(t.stop)
		<-t.done
	}
	t.closeSocks()
	t.readers.Wait()
	clear(t.addrs)
	if t.authed {
		t.steam.Send(t.host, controlMessage(t.attempt, "BYE"), chCtrl, true)
		t.steam.Pump()
		time.Sleep(closeLinger)
	}
	t.steam.CloseSession(t.host)
	t.authed = false
	t.log("[TUNEL-ISTEMCI] Durduruldu.")
}
