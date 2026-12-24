package main

import (
	"strings"
	"testing"
	"time"
)

type bitWriter struct {
	b []byte
	n int
}

func (w *bitWriter) put(v uint32, n int) {
	for i := 0; i < n; i++ {
		if w.n%8 == 0 {
			w.b = append(w.b, 0)
		}
		w.b[w.n/8] |= byte(v>>i&1) << (w.n % 8)
		w.n++
	}
}

// campaignPacket has the layout of mbnetPlayer::fillPacket in the campaign server.
func campaignPacket(jam bool, events int) []byte {
	w := &bitWriter{}
	w.put(40, 11)
	w.put(1, 1)
	w.put(3, 8)
	w.put(77, 12)
	w.put(500, 16)
	w.put(499, 16)
	if jam {
		w.put(0, 8)
	}
	w.put(uint32(events+1), 8)
	w.put(4, 4) // ages have 5 bits
	w.put(24, 6)
	w.put(9, 5)
	w.put(0x1234, 16)
	for len(w.b) < 40 {
		w.put(0, 8)
	}
	return w.b
}

func TestGameFlowNamesTheJam(t *testing.T) {
	f, now := &gameFlow{}, time.Now()
	f.noteDown(campaignPacket(false, 2), now)
	for i := 1; i <= 90; i++ {
		f.noteDown(campaignPacket(true, 30), now.Add(time.Duration(i)*33*time.Millisecond))
	}
	f.noteUp(now)
	f.noteUp(now.Add(2 * time.Second))
	line := f.line()
	for _, want := range []string{"down=91 ", "jammed=90 ", "jam_ms=2937 ", "most=30 ", "first=24.1234x90", "up_gap_ms=2000 "} {
		if !strings.Contains(line+" ", want) {
			t.Errorf("%q misses %q", line, want)
		}
	}
	var out strings.Builder
	collectDiagnosticEvents(&out, strings.NewReader("[2026-12-22 21:45:44] "+line+"\n"))
	if !strings.Contains(out.String(), "game_flow down=91") {
		t.Errorf("report misses the line: %q", out.String())
	}
	if f.line() != "" {
		t.Error("a silent line must not be reported")
	}
	// Anything short or strange is counted and left alone.
	for _, b := range [][]byte{nil, {1}, {255, 255, 255}, make([]byte, 5)} {
		f.noteDown(b, now)
	}
}

type silentSteam struct {
	fakeSteam
	answers, asked, starts int
}

func (s *silentSteam) Init(string) error { s.starts++; return nil }
func (s *silentSteam) CreateLobby(int) (uint64, int) {
	if s.asked++; s.starts == 0 {
		return 0, steamNoAnswer
	}
	return 99, steamResultOK
}

func TestSteamConnectionIsRenewedWhenItNeverAnswers(t *testing.T) {
	s := &silentSteam{}
	a := &App{steam: s}
	a.reconnectSteam()
	if lobby, _ := s.CreateLobby(16); lobby != 99 || s.starts != 1 {
		t.Fatalf("lobby=%d starts=%d", lobby, s.starts)
	}
}
