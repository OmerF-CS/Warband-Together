package main

import (
	"errors"
	"net"
	"sync"
	"syscall"
	"unsafe"
)

const (
	wsaeInval       = syscall.Errno(10022)
	wsaeOpNotSupp   = syscall.Errno(10045)
	wsaeNoProtoOpt  = syscall.Errno(10042)
	sioUDPConnReset = 0x9800000C
)

func optionUnknown(err error) bool {
	var sys syscall.Errno
	return errors.As(err, &sys) && (sys == wsaeOpNotSupp || sys == wsaeInval || sys == wsaeNoProtoOpt)
}

// wineUDP is a blocking socket on 127.0.0.1. Every tunnel reads each of its sockets in a goroutine of its own.
type wineUDP struct {
	s      syscall.Handle
	peer   *net.UDPAddr
	mu     sync.RWMutex // Close waits for a write that is on its way
	closed bool
}

func plainUDP(port, peer int) (localUDP, error) {
	s, err := syscall.Socket(syscall.AF_INET, syscall.SOCK_DGRAM, syscall.IPPROTO_UDP)
	if err != nil {
		return nil, err
	}
	if err = syscall.Bind(s, &syscall.SockaddrInet4{Port: port, Addr: [4]byte{127, 0, 0, 1}}); err != nil {
		syscall.Closesocket(s)
		return nil, err
	}
	// As far as it is known: a server that is not there yet must not end the reading.
	flag, got := uint32(0), uint32(0)
	_ = syscall.WSAIoctl(s, sioUDPConnReset, (*byte)(unsafe.Pointer(&flag)), 4, nil, 0, &got, nil, 0)
	c := &wineUDP{s: s}
	if peer != 0 {
		c.peer = localhost(peer)
	}
	return c, nil
}

func (c *wineUDP) isClosed() bool {
	c.mu.RLock()
	defer c.mu.RUnlock()
	return c.closed
}

func (c *wineUDP) ReadFromUDP(b []byte) (int, *net.UDPAddr, error) {
	for {
		if c.isClosed() {
			return 0, nil, net.ErrClosed
		}
		var from syscall.RawSockaddrAny
		size, flags, n := int32(unsafe.Sizeof(from)), uint32(0), uint32(0)
		buf := syscall.WSABuf{Len: uint32(len(b)), Buf: &b[0]}
		err := syscall.WSARecvFrom(c.s, &buf, 1, &n, &flags, &from, &size, nil, nil)
		if c.isClosed() {
			return 0, nil, net.ErrClosed
		}
		if err != nil {
			return 0, nil, err
		}
		sa, err := from.Sockaddr()
		if err != nil {
			return 0, nil, err
		}
		in, ok := sa.(*syscall.SockaddrInet4)
		if !ok || (c.peer != nil && in.Port != c.peer.Port) {
			continue // not the one it talks to
		}
		return int(n), &net.UDPAddr{IP: net.IPv4(in.Addr[0], in.Addr[1], in.Addr[2], in.Addr[3]), Port: in.Port}, nil
	}
}

func (c *wineUDP) WriteToUDP(b []byte, to *net.UDPAddr) (int, error) {
	c.mu.RLock()
	defer c.mu.RUnlock()
	if c.closed {
		return 0, net.ErrClosed
	}
	if len(b) == 0 {
		return 0, nil
	}
	sa := &syscall.SockaddrInet4{Port: to.Port}
	copy(sa.Addr[:], to.IP.To4())
	n := uint32(0)
	buf := syscall.WSABuf{Len: uint32(len(b)), Buf: &b[0]}
	err := syscall.WSASendto(c.s, &buf, 1, &n, 0, sa, nil, nil)
	return int(n), err
}

func (c *wineUDP) Read(b []byte) (int, error) {
	n, _, err := c.ReadFromUDP(b)
	return n, err
}

func (c *wineUDP) Write(b []byte) (int, error) { return c.WriteToUDP(b, c.peer) }

func (c *wineUDP) SetReadBuffer(bytes int) error {
	return syscall.SetsockoptInt(c.s, syscall.SOL_SOCKET, syscall.SO_RCVBUF, bytes)
}

func (c *wineUDP) SetWriteBuffer(bytes int) error {
	return syscall.SetsockoptInt(c.s, syscall.SOL_SOCKET, syscall.SO_SNDBUF, bytes)
}

func (c *wineUDP) Close() error {
	c.mu.Lock()
	defer c.mu.Unlock()
	if c.closed {
		return net.ErrClosed
	}
	c.closed = true
	return syscall.Closesocket(c.s)
}
