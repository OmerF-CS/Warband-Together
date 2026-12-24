package main

import "net"

// localUDP is what the tunnels need of a socket on this computer.
type localUDP interface {
	Read(b []byte) (int, error)
	Write(b []byte) (int, error)
	ReadFromUDP(b []byte) (int, *net.UDPAddr, error)
	WriteToUDP(b []byte, to *net.UDPAddr) (int, error)
	SetReadBuffer(bytes int) error
	SetWriteBuffer(bytes int) error
	Close() error
}

func localhost(port int) *net.UDPAddr { return &net.UDPAddr{IP: net.IPv4(127, 0, 0, 1), Port: port} }

// listenLocal opens a port of this computer. Wine (macOS, Linux) knows not every option that Go sets on a new
// UDP socket and Go then gives up although the port is free. The plain socket does without them.
func listenLocal(port int) (localUDP, error) {
	conn, err := net.ListenUDP("udp4", localhost(port))
	if err == nil {
		return conn, nil
	}
	if optionUnknown(err) {
		return plainUDP(port, 0)
	}
	return nil, err
}

// dialLocal opens a socket that talks to one port of this computer.
func dialLocal(port int) (localUDP, error) {
	conn, err := net.DialUDP("udp4", localhost(0), localhost(port))
	if err == nil {
		return conn, nil
	}
	if optionUnknown(err) {
		return plainUDP(0, port)
	}
	return nil, err
}
