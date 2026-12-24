package main

import (
	"bytes"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"regexp"
	"strings"
	"time"
)

// Public random report labels identify a play session, never an account or an AUTH credential.
var reportLabel = regexp.MustCompile(`^(?:[0-9a-f]{16}|unavailable)$`)
var linkLine = regexp.MustCompile(`\[COOP-LINK\] (stage=[0-9]{1,3} conn=-?[0-9]{1,4} slot=-?[0-9]{1,2} bid=[0-9]{1,10} gen=[0-9]{1,10} kind=-?[0-9]{1,3} t[ _]ms=[0-9]{1,13} code=-?[0-9]{1,10})(?:[ \r\n]|$)`)
var connLine = regexp.MustCompile(`\[COOP-CONN\] (run=(?:[0-9a-f]{16}|unavailable) attempt=(?:[0-9a-f]{16}|unavailable) role=(?:host|guest) event=[a-z_0-9]{1,48} ms=[0-9]{1,13} duration_ms=-?[0-9]{1,13} code=-?[0-9]{1,10})(?:[ \r\n]|$)`)
var tunnelLine = regexp.MustCompile(`\[COOP-ROUTE\] (event=(?:initial|request|authorized|refused|silent|bye|weak|lost|restored|closed|reauth|reauth_ok|reauth_failed) code=-?[0-9]{1,10} elapsed_ms=-?[0-9]{1,13} route_ms=-?[0-9]{1,13} reply_ms=-?[0-9]{1,13} auth_ms=-?[0-9]{1,13} attempts=[0-9]{1,7} waits=[0-9]{1,7} resets=[0-9]{1,7})(?:[ \r\n]|$)`)
var observeLine = regexp.MustCompile(`\[COOP-OBS\] (run=(?:[0-9a-f]{16}|unavailable) attempt=(?:[0-9a-f]{16}|unavailable) role=(?:host|guest) game=[0-9]{1,7} observed_ms=[0-9]{1,13} stage=[0-9]{1,3} conn=-?[0-9]{1,4} slot=-?[0-9]{1,2} bid=[0-9]{1,10} gen=[0-9]{1,10} kind=-?[0-9]{1,3} t[ _]ms=[0-9]{1,13} code=-?[0-9]{1,10})(?:[ \r\n]|$)`)

// Never copy arbitrary text following a metric into an exported report.
func connectionLine(line string) (string, bool) {
	for _, pattern := range []struct {
		re    *regexp.Regexp
		label string
	}{
		{linkLine, "[COOP-LINK]"}, {connLine, "[COOP-CONN]"},
		{tunnelLine, "[COOP-ROUTE]"}, {observeLine, "[COOP-OBS]"},
	} {
		if match := pattern.re.FindStringSubmatch(line); match != nil {
			return pattern.label + " " + strings.ReplaceAll(match[1], "t ms=", "t_ms="), true
		}
	}
	return "", false
}

func (a *App) connectionMetric(event string, duration time.Duration, code int) {
	a.mu.Lock()
	run, attempt, role, start := a.metricRun, a.metricAttempt, a.diagnosticRole, a.metricStart
	a.mu.Unlock()
	a.connectionMetricFor(run, attempt, role, start, event, duration, code)
}

func (a *App) connectionMetricFor(run, attempt, role string, start time.Time, event string, duration time.Duration, code int) {
	if start.IsZero() || !reportLabel.MatchString(run) || !reportLabel.MatchString(attempt) || (role != "host" && role != "guest") {
		return
	}
	a.logf("[COOP-CONN] run=%s attempt=%s role=%s event=%s ms=%d duration_ms=%d code=%d",
		run, attempt, role, event, time.Since(start).Milliseconds(), duration.Milliseconds(), code)
}

// The client and launcher have independent clocks. Observe the client's numeric markers
// using the launcher's monotonic clock and preserve the client's own timestamp as well.
// Read only newly appended log bytes; the short anchor detects in-place truncation/rewrite.
type clientLogCursor struct {
	offset  int64
	anchor  []byte
	partial []byte
}

func newClientLogCursor(path string) clientLogCursor {
	var c clientLogCursor
	f, err := os.Open(path)
	if err != nil {
		return c
	}
	defer f.Close()
	st, err := f.Stat()
	if err != nil {
		return c
	}
	c.offset = st.Size()
	c.remember(f)
	return c
}

func (c *clientLogCursor) remember(f *os.File) {
	n := min(c.offset, int64(64))
	c.anchor = make([]byte, n)
	if n > 0 {
		if _, err := f.ReadAt(c.anchor, c.offset-n); err != nil {
			c.anchor = nil
		}
	}
}

func (c *clientLogCursor) poll(path string, emit func(string)) {
	f, err := os.Open(path)
	if err != nil {
		return
	}
	defer f.Close()
	st, err := f.Stat()
	if err != nil || !st.Mode().IsRegular() {
		return
	}
	same := st.Size() >= c.offset
	if same && len(c.anchor) > 0 {
		got := make([]byte, len(c.anchor))
		_, err := f.ReadAt(got, c.offset-int64(len(got)))
		same = err == nil && bytes.Equal(got, c.anchor)
	}
	if !same {
		c.offset, c.partial, c.anchor = 0, nil, nil
	}
	n := min(st.Size()-c.offset, int64(128<<10))
	if n <= 0 {
		return
	}
	data := make([]byte, n)
	read, err := f.ReadAt(data, c.offset)
	if err != nil && err != io.EOF {
		return
	}
	c.offset += int64(read)
	c.remember(f)
	data = append(c.partial, data[:read]...)
	for {
		i := bytes.IndexByte(data, '\n')
		if i < 0 {
			break
		}
		line := string(data[:i])
		if fields := linkLine.FindStringSubmatch(line); fields != nil {
			emit(strings.ReplaceAll(fields[1], "t ms=", "t_ms="))
		}
		data = data[i+1:]
	}
	// A malformed or enormous line cannot hold unbounded data in memory.
	if len(data) > 4096 {
		data = nil
	}
	c.partial = append(c.partial[:0], data...)
}

func clientMetricPath(root string) string {
	return filepath.Join(root, "WSE", modName, "coop_metrics_client.log")
}

func (a *App) watchClientConnection(process *procHandle, cursor clientLogCursor, started time.Time, game int, run, attempt, role string) {
	if !reportLabel.MatchString(run) || !reportLabel.MatchString(attempt) || (role != "host" && role != "guest") {
		return
	}
	path := clientMetricPath(a.root)
	ticker := time.NewTicker(200 * time.Millisecond)
	defer ticker.Stop()
	observe := func(fields string) {
		a.log(fmt.Sprintf("[COOP-OBS] run=%s attempt=%s role=%s game=%d observed_ms=%d %s", run, attempt, role, game, time.Since(started).Milliseconds(), fields))
	}
	for {
		a.mu.Lock()
		current := a.gameCmd == process
		a.mu.Unlock()
		if !current {
			return
		}
		cursor.poll(path, observe)
		select {
		case <-process.done:
			a.mu.Lock()
			current = a.gameCmd == process
			a.mu.Unlock()
			if current {
				cursor.poll(path, observe)
			}
			return
		case <-ticker.C:
		}
	}
}
