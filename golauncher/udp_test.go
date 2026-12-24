package main

import (
	"errors"
	"net"
	"testing"
	"time"
)

// On Windows and Linux this is the socket of Go. Built for Windows and run under Wine it is the plain one.
func TestLocalSocketsOfATunnel(t *testing.T) {
	probe, err := listenLocal(0)
	if err != nil {
		t.Fatal(err)
	}
	probe.Close()
	const port = 17240
	server, err := listenLocal(port)
	if err != nil {
		t.Fatal(err)
	}
	if again, err := listenLocal(port); err == nil {
		again.Close()
		t.Fatal("two sockets on one port")
	}
	client, err := dialLocal(port)
	if err != nil {
		t.Fatal(err)
	}
	if client.SetReadBuffer(1<<20) != nil || server.SetWriteBuffer(1<<20) != nil {
		t.Fatal("buffer")
	}
	buf := make([]byte, 2048)
	for i := 0; i < 200; i++ {
		if _, err := client.Write([]byte{1, 2, byte(i)}); err != nil {
			t.Fatal(err)
		}
		n, from, err := server.ReadFromUDP(buf)
		if err != nil || n != 3 || buf[2] != byte(i) || !from.IP.Equal(net.IPv4(127, 0, 0, 1)) {
			t.Fatal(n, from, err)
		}
		if _, err = server.WriteToUDP(make([]byte, 1400), from); err != nil {
			t.Fatal(err)
		}
		if n, err = client.Read(buf); n != 1400 || err != nil {
			t.Fatal(n, err)
		}
	}
	for _, conn := range []localUDP{server, client} { // closing wakes up who reads
		end := make(chan error, 1)
		go func() { _, err := conn.Read(make([]byte, 16)); end <- err }()
		time.Sleep(50 * time.Millisecond)
		conn.Close()
		select {
		case err := <-end:
			if !errors.Is(err, net.ErrClosed) {
				t.Fatal(err)
			}
		case <-time.After(3 * time.Second):
			t.Fatal("still reading")
		}
	}
	if server, err = listenLocal(port); err != nil { // free again
		t.Fatal(err)
	}
	server.Close()
}
