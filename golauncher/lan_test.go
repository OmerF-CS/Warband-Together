package main

import (
	"net"
	"strings"
	"sync/atomic"
	"testing"
	"time"
)

func TestSameNetworkFindsTheWorld(t *testing.T) {
	var open atomic.Bool
	open.Store(true)
	b, err := startLANBeacon("127.0.0.1:0", func() (Lobby, bool) {
		return Lobby{LobbyID: 42, OwnerID: 7, Members: 2, MaxMembers: 16, Name: "Kalradya\x07", HostName: strings.Repeat("a", 80), HasPassword: true, Version: versionTag}, open.Load()
	})
	if err != nil {
		t.Fatal(err)
	}
	defer b.Close()
	to := []*net.UDPAddr{b.conn.LocalAddr().(*net.UDPAddr)}
	rooms, err := askLAN(to, 700*time.Millisecond)
	if err != nil || len(rooms) != 1 {
		t.Fatalf("rooms %v %v", rooms, err)
	}
	r := rooms[0]
	if r.LobbyID != 42 || r.Name != "Kalradya" || len(r.HostName) != 64 || !r.HasPassword || !r.LAN || r.Version != versionTag {
		t.Fatalf("%+v", r)
	}
	open.Store(false)
	time.Sleep(lanQuiet)
	if rooms, _ = askLAN(to, 300*time.Millisecond); len(rooms) != 0 {
		t.Fatalf("a closed world answered: %v", rooms)
	}
}

func TestLANIgnoresStrangersAndNoise(t *testing.T) {
	for addr, ok := range map[string]bool{"192.168.1.5:7238": true, "10.0.0.9:1": true, "172.20.1.1:1": true, "127.0.0.1:1": true, "8.8.8.8:1": false, "172.32.0.1:1": false} {
		a, _ := net.ResolveUDPAddr("udp4", addr)
		if lanAddress(a) != ok {
			t.Errorf("%s: %v", addr, !ok)
		}
	}
	var calls atomic.Int32
	b, err := startLANBeacon("127.0.0.1:0", func() (Lobby, bool) { calls.Add(1); return Lobby{LobbyID: 1}, true })
	if err != nil {
		t.Fatal(err)
	}
	defer b.Close()
	c, err := net.Dial("udp4", b.conn.LocalAddr().String())
	if err != nil {
		t.Fatal(err)
	}
	defer c.Close()
	for _, m := range []string{"hello", lanAsk + "x", ""} {
		_, _ = c.Write([]byte(m))
	}
	for i := 0; i < 20; i++ { // a flood gets one answer
		_, _ = c.Write([]byte(lanAsk))
	}
	time.Sleep(100 * time.Millisecond)
	if calls.Load() != 1 {
		t.Fatalf("%d answers", calls.Load())
	}
	// somebody who answers nonsense
	bad, _ := net.ListenPacket("udp4", "127.0.0.1:0")
	defer bad.Close()
	go func() {
		buf := make([]byte, 99)
		for {
			_, from, err := bad.ReadFrom(buf)
			if err != nil {
				return
			}
			for _, m := range []string{"x", lanAnswer, lanAnswer + "{", lanAnswer + `{"id":"0"}`, lanAnswer + `{"id":"5","name":"` + strings.Repeat("n", 900) + `"}`} {
				_, _ = bad.WriteTo([]byte(m), from)
			}
		}
	}()
	rooms, err := askLAN([]*net.UDPAddr{bad.LocalAddr().(*net.UDPAddr)}, 300*time.Millisecond)
	if err != nil || len(rooms) != 0 {
		t.Fatalf("%v %v", rooms, err)
	}
}

func TestLANAnswerFitsWithTheLongestNames(t *testing.T) {
	a := &App{steam: newSteam(), hostLobby: 1 << 63, hostRoom: strings.Repeat("界", 200), hostPass: "x"}
	a.hostTun = NewHostTunnel(a.steam, 7240, "", nil, func(string) {})
	b, err := startLANBeacon("127.0.0.1:0", a.lanRoom)
	if err != nil {
		t.Fatal(err)
	}
	defer b.Close()
	rooms, _ := askLAN([]*net.UDPAddr{b.conn.LocalAddr().(*net.UDPAddr)}, 400*time.Millisecond)
	if len(rooms) != 1 || rooms[0].LobbyID != 1<<63 || rooms[0].Members != 1 || !rooms[0].HasPassword {
		t.Fatalf("%+v", rooms)
	}
}
