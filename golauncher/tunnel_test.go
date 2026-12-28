package main

import (
	"encoding/binary"
	"encoding/json"
	"fmt"
	"math/rand"
	"net"
	"sort"
	"strconv"
	"strings"
	"sync"
	"testing"
	"time"
)

type scheduledPacket struct {
	message NetMsg
	due     time.Time
}

type simulatedLink struct {
	mu        sync.Mutex
	random    *rand.Rand
	inbox     map[uint64]map[int][]scheduledPacket
	rtt       time.Duration
	jitter    time.Duration
	loss      int
	blocked   bool
	dead      bool // nothing at all gets through, reliable or not
	closed    int
	authCount int
	dropAuth  bool
	badMode   int
	maxQueue  int
	dropped   int
}

type simulatedSteam struct {
	Steam
	id   uint64
	link *simulatedLink
}

func newSimulatedLink() *simulatedLink {
	return &simulatedLink{
		random: rand.New(rand.NewSource(1234)),
		inbox:  map[uint64]map[int][]scheduledPacket{1: {}, 2: {}},
	}
}

func (s simulatedSteam) Pump()                     {}
func (s simulatedSteam) AcceptSession(uint64) bool { return true }
func (s simulatedSteam) CloseSession(uint64) bool {
	s.link.mu.Lock()
	defer s.link.mu.Unlock()
	s.link.closed++
	return true
}
func (s simulatedSteam) SessionInfo(uint64) (SessionStats, bool) { return SessionStats{State: 3}, true }

func (s simulatedSteam) Send(peer uint64, data []byte, channel int, reliable bool) int {
	link := s.link
	link.mu.Lock()
	defer link.mu.Unlock()
	if channel == chCtrl && s.id == 2 && len(data) >= 5 && string(data[:5]) == "AUTH:" {
		link.authCount++
		if link.dropAuth && link.authCount == 1 {
			return 0
		}
	}
	if link.dead {
		link.dropped++
		return 1
	}
	if reliable != (channel == chCtrl) {
		link.badMode++
	}
	delay := link.rtt / 2
	if !reliable {
		if link.blocked || link.random.Intn(100) < link.loss {
			link.dropped++
			return 1
		}
		if link.jitter > 0 {
			delay += time.Duration(link.random.Int63n(int64(2*link.jitter)+1)) - link.jitter
		}
	}
	queue := append(link.inbox[peer][channel], scheduledPacket{
		message: NetMsg{Peer: s.id, Data: append([]byte(nil), data...)},
		due:     time.Now().Add(delay),
	})
	link.inbox[peer][channel] = queue
	link.maxQueue = max(link.maxQueue, len(queue))
	return 1
}

func (s simulatedSteam) Receive(channel, limit int) []NetMsg {
	link := s.link
	link.mu.Lock()
	defer link.mu.Unlock()
	queue := link.inbox[s.id][channel]
	waiting := queue[:0]
	var received []NetMsg
	now := time.Now()
	for _, packet := range queue {
		if len(received) < limit && !packet.due.After(now) {
			received = append(received, packet.message)
		} else {
			waiting = append(waiting, packet)
		}
	}
	clear(queue[len(waiting):])
	link.inbox[s.id][channel] = waiting
	return received
}

func localSocket(t *testing.T) *net.UDPConn {
	t.Helper()
	conn, err := net.ListenUDP("udp4", &net.UDPAddr{IP: net.IPv4(127, 0, 0, 1)})
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { conn.Close() })
	return conn
}

func localPort(conn *net.UDPConn) int {
	return conn.LocalAddr().(*net.UDPAddr).Port
}

func echoBackend(t *testing.T, marker byte) int {
	t.Helper()
	conn := localSocket(t)
	go func() {
		buffer := make([]byte, 32)
		for {
			n, addr, err := conn.ReadFromUDP(buffer[1:])
			if err != nil {
				return
			}
			buffer[0] = marker
			conn.WriteToUDP(buffer[:n+1], addr)
		}
	}()
	return localPort(conn)
}

func TestClientTunnelRequiresEveryPortBeforeAuth(t *testing.T) {
	campaignReservation, takenScene := localSocket(t), localSocket(t)
	campaignPort := localPort(campaignReservation)
	campaignReservation.Close()
	link := newSimulatedLink()
	client := NewClientTunnel(simulatedSteam{id: 2, link: link}, 1, campaignPort, "", []int{localPort(takenScene)}, func(message string) { t.Log(message) })
	code, err := client.ConnectAndStart(time.Second)
	if code != "port" || err == nil || link.authCount != 0 || len(client.socks) != 0 {
		t.Fatalf("binding failure: code=%q err=%v auth=%d sockets=%d", code, err, link.authCount, len(client.socks))
	}
}

func TestClientTunnelRetriesFirstAuthSend(t *testing.T) {
	reservation := localSocket(t)
	port := localPort(reservation)
	reservation.Close()
	link := newSimulatedLink()
	link.dropAuth = true
	host := NewHostTunnel(simulatedSteam{id: 1, link: link}, port, "test", nil, func(string) {})
	host.Start()
	defer host.Stop()
	client := NewClientTunnel(simulatedSteam{id: 2, link: link}, 1, port, "test", nil, func(string) {})
	if code, err := client.ConnectAndStart(2 * time.Second); err != nil {
		t.Fatalf("auth retry failed: %s %v", code, err)
	}
	defer client.Stop()
	link.mu.Lock()
	defer link.mu.Unlock()
	if link.authCount < 2 {
		t.Fatal("expected retry")
	}
}

type tunnelMetrics struct {
	Sent     int     `json:"sent"`
	Received int     `json:"received"`
	MedianMS float64 `json:"median_ms"`
	P95MS    float64 `json:"p95_ms"`
	MaxMS    float64 `json:"max_ms"`
}

func sampleUDP(t *testing.T, port, count int, marker byte, budget time.Duration) tunnelMetrics {
	t.Helper()
	socket := localSocket(t)
	destination := &net.UDPAddr{IP: net.IPv4(127, 0, 0, 1), Port: port}
	sentAt := make([]time.Time, count)
	for i := range sentAt {
		packet := binary.BigEndian.AppendUint16(nil, uint16(i))
		sentAt[i] = time.Now()
		if _, err := socket.WriteToUDP(packet, destination); err != nil {
			t.Fatal(err)
		}
	}
	if err := socket.SetReadDeadline(time.Now().Add(budget)); err != nil {
		t.Fatal(err)
	}
	seen := make(map[int]bool, count)
	var timings []float64
	buffer := make([]byte, 32)
	for len(seen) < count {
		n, from, err := socket.ReadFromUDP(buffer)
		if err != nil {
			if timeout, ok := err.(net.Error); ok && timeout.Timeout() {
				break
			}
			t.Fatal(err)
		}
		if n != 3 || buffer[0] != marker || from.Port != port {
			t.Fatalf("misrouted UDP packet: %x from %v", buffer[:n], from)
		}
		sequence := int(binary.BigEndian.Uint16(buffer[1:]))
		if sequence >= count || seen[sequence] {
			t.Fatalf("unexpected UDP sequence %d", sequence)
		}
		seen[sequence] = true
		timings = append(timings, float64(time.Since(sentAt[sequence]))/float64(time.Millisecond))
	}
	stats := tunnelMetrics{Sent: count, Received: len(timings)}
	if stats.Received > 0 {
		sort.Float64s(timings)
		stats.MedianMS = timings[(len(timings)-1)/2]
		stats.P95MS = timings[(95*len(timings)+99)/100-1]
		stats.MaxMS = timings[len(timings)-1]
	}
	return stats
}

func TestTunnelSyntheticNetwork(t *testing.T) {
	hostCampaign, hostScene := echoBackend(t, 1), echoBackend(t, 2)
	campaignReservation, sceneReservation := localSocket(t), localSocket(t)
	campaign, scene := localPort(campaignReservation), localPort(sceneReservation)
	campaignReservation.Close()
	sceneReservation.Close()
	direct := sampleUDP(t, hostScene, 100, 2, time.Second)
	if direct.Received != direct.Sent {
		t.Fatalf("direct loopback lost packets: %+v", direct)
	}
	raw, _ := json.Marshal(direct)
	t.Logf("direct_loopback %s", raw)
	link := newSimulatedLink()
	quiet := func(string) {}
	host := NewHostTunnel(simulatedSteam{id: 1, link: link}, hostCampaign, "test-password", []int{hostScene}, quiet)
	host.Start()
	t.Cleanup(host.Stop)
	client := NewClientTunnel(simulatedSteam{id: 2, link: link}, 1, campaign, "test-password", []int{scene}, quiet)
	if code, err := client.ConnectAndStart(time.Second); err != nil {
		t.Fatalf("authentication failed: %s %v", code, err)
	}
	t.Cleanup(client.Stop)
	for _, profile := range []struct{ rtt, loss, jitter int }{
		{0, 0, 0}, {30, 0, 0}, {80, 1, 20}, {150, 3, 20}, {250, 5, 50}, {400, 5, 50},
	} {
		t.Run(fmt.Sprintf("rtt_%d_loss_per_direction_%d_jitter_%d", profile.rtt, profile.loss, profile.jitter), func(t *testing.T) {
			link.mu.Lock()
			link.rtt = time.Duration(profile.rtt) * time.Millisecond
			link.loss = profile.loss
			link.jitter = time.Duration(profile.jitter) * time.Millisecond
			link.maxQueue, link.dropped = 0, 0
			link.mu.Unlock()
			budget := time.Duration(profile.rtt+2*profile.jitter+500) * time.Millisecond
			for i, port := range []int{campaign, scene} {
				stats := sampleUDP(t, port, 100, byte(i+1), budget)
				raw, _ := json.Marshal(stats)
				t.Logf("channel_%d %s", i, raw)
				if (profile.loss == 0 && stats.Received != stats.Sent) || stats.Received < 70 {
					t.Fatalf("unexpected forwarding loss: %+v", stats)
				}
			}
			link.mu.Lock()
			t.Logf("synthetic_queue_peak_per_channel=%d synthetic_dropped_one_way=%d", link.maxQueue, link.dropped)
			link.mu.Unlock()
		})
	}
	link.mu.Lock()
	link.blocked = true
	link.mu.Unlock()
	if blackout := sampleUDP(t, scene, 20, 2, 350*time.Millisecond); blackout.Received != 0 {
		t.Fatalf("traffic unexpectedly crossed blackout: %+v", blackout)
	}
	link.mu.Lock()
	link.blocked, link.loss = false, 0
	link.mu.Unlock()
	if recovered := sampleUDP(t, scene, 30, 2, time.Second); recovered.Received != recovered.Sent {
		t.Fatalf("session did not recover: %+v", recovered)
	} else {
		raw, _ := json.Marshal(recovered)
		t.Logf("after_350ms_blackout %s", raw)
	}
	link.mu.Lock()
	defer link.mu.Unlock()
	if link.authCount != 1 || link.badMode != 0 {
		t.Fatalf("unexpected session or reliability behavior: auth=%d reliable_mismatches=%d", link.authCount, link.badMode)
	}
	t.Logf("auth_count=%d reliability_mismatches=%d", link.authCount, link.badMode)
}

// The report lines go to a file. A slow disk (or a virus scanner holding the file) must not hold back the
// players' packets while a line is written.
func TestReportLinesDoNotStallTheTunnel(t *testing.T) {
	for _, slowSide := range []string{"host", "guest"} {
		t.Run(slowSide, func(t *testing.T) {
			backend := echoBackend(t, 1)
			reservation := localSocket(t)
			port := localPort(reservation)
			reservation.Close()
			writing, release := make(chan struct{}, 1), make(chan struct{})
			logger := func(side string) func(string) {
				return func(line string) {
					if side != slowSide || !strings.HasPrefix(line, "[TUNEL-PERF]") {
						return
					}
					select {
					case writing <- struct{}{}:
					default:
					}
					<-release
				}
			}
			link := newSimulatedLink()
			host := NewHostTunnel(simulatedSteam{id: 1, link: link}, backend, "", nil, logger("host"))
			host.perf = 100 * time.Millisecond
			host.Start()
			t.Cleanup(host.Stop)
			client := NewClientTunnel(simulatedSteam{id: 2, link: link}, 1, port, "", nil, logger("guest"))
			client.perf = 100 * time.Millisecond
			if code, err := client.ConnectAndStart(2 * time.Second); err != nil {
				t.Fatalf("authentication failed: %s %v", code, err)
			}
			t.Cleanup(client.Stop)
			t.Cleanup(func() { close(release) }) // runs first: Stop waits for the writer
			if stats := sampleUDP(t, port, 5, 1, time.Second); stats.Received != 5 {
				t.Fatalf("no traffic before the report: %+v", stats)
			}
			select {
			case <-writing:
			case <-time.After(3 * time.Second):
				t.Fatal("no report line")
			}
			if stats := sampleUDP(t, port, 20, 1, time.Second); stats.Received != 20 {
				t.Fatalf("packets wait for the report line: %+v", stats)
			}
		})
	}
}

// A scene server that is down when the first packet arrives must still be able
// to answer on the same mapping once it has started.
func TestHostTunnelSurvivesBackendRestart(t *testing.T) {
	reservation := localSocket(t)
	port := localPort(reservation)
	reservation.Close()
	link := newSimulatedLink()
	host := NewHostTunnel(simulatedSteam{id: 1, link: link}, port, "", nil, func(string) {})
	defer host.readers.Wait()
	conn := host.connFor(hostKey{2, chData, 5000}, port)
	if conn == nil {
		t.Fatal("no backend socket")
	}
	defer conn.Close()
	conn.Write([]byte("early"))
	time.Sleep(100 * time.Millisecond)
	backend, err := net.ListenUDP("udp4", &net.UDPAddr{IP: net.IPv4(127, 0, 0, 1), Port: port})
	if err != nil {
		t.Fatal(err)
	}
	defer backend.Close()
	if _, err := backend.WriteToUDP([]byte("late"), conn.(*net.UDPConn).LocalAddr().(*net.UDPAddr)); err != nil {
		t.Fatal(err)
	}
	time.Sleep(200 * time.Millisecond)
	got := simulatedSteam{id: 2, link: link}.Receive(chData, 8)
	if len(got) != 1 || string(got[0].Data[sessionHeader:]) != "late" {
		t.Fatalf("return path lost after backend restart: %v", got)
	}
}

func TestRouteMeasurementReportsRetryAndNoCredential(t *testing.T) {
	reservation := localSocket(t)
	port := localPort(reservation)
	reservation.Close()
	link := newSimulatedLink()
	link.dropAuth = true
	link.rtt = 80 * time.Millisecond
	host := NewHostTunnel(simulatedSteam{id: 1, link: link}, port, "PRIVATE_PASSWORD", nil, func(string) {})
	host.Start()
	defer host.Stop()
	var lock sync.Mutex
	var lines []string
	client := NewClientTunnel(simulatedSteam{id: 2, link: link}, 1, port, "PRIVATE_PASSWORD", nil, func(s string) { lock.Lock(); lines = append(lines, s); lock.Unlock() })
	if code, err := client.ConnectAndStart(2 * time.Second); err != nil {
		t.Fatal(code, err)
	}
	client.Stop()
	lock.Lock()
	defer lock.Unlock()
	found := false
	for _, line := range lines {
		if strings.Contains(line, "PRIVATE_PASSWORD") {
			t.Fatal("credential logged")
		}
		if strings.Contains(line, "[COOP-ROUTE] event=initial") {
			t.Log(line)
			_, value, ok := strings.Cut(line, "attempts=")
			tries := 0
			if ok {
				tries, _ = strconv.Atoi(strings.Fields(value)[0])
			}
			found = strings.Contains(line, "code=0") && tries >= 2 && !strings.Contains(line, "reply_ms=-1")
		}
	}
	if !found {
		t.Fatal(lines)
	}
}
