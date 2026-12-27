package main

import (
	"bytes"
	_ "embed"
	"encoding/binary"
	"fmt"
	"math"
	"os"
	"path/filepath"
	"regexp"
	"sort"
	"strconv"
	"strings"
)

// v56b. The letters of the game are one picture and a list. Only the picture of the Chinese game has Chinese signs, so what a
// Chinese player wrote stayed empty for everybody else; and that picture has no ğ, ş or Cyrillic. Both pictures lie in every
// installation. For the language of this player the launcher puts them together and lays the result into the folder of the
// mod, where WSE2 looks first: Data\languages\<code>\font_data.xml and Textures\languages\<code>\font.dds.dds.

//go:embed gb2312.txt
var commonChinese string // the 3755 signs of the first level of GB 2312: nearly everything that is written

type letter struct{ code, u, v, w, h, pre, up, post int }

type fontSheet struct {
	head    string // the list before its letters
	tail    string
	letters []letter
	has     map[int]bool
	wide    int
	high    int
	picture []byte
}

var fontLetter = regexp.MustCompile(`<character code="(\d+)" page="0" u="(\d+)" v="(\d+)" w="(\d+)" h="(\d+)" preshift="(-?\d+)" yadjust="(-?\d+)" postshift="(-?\d+)" */>`)
var fontHigh = regexp.MustCompile(`height="\d+"`)

func readFont(list, picture string) (*fontSheet, error) {
	data, err := os.ReadFile(list)
	if err != nil {
		return nil, err
	}
	f := &fontSheet{has: map[int]bool{}}
	if f.picture, err = os.ReadFile(picture); err != nil {
		return nil, err
	}
	p := f.picture
	if len(p) < 128 || string(p[:4]) != "DDS " || string(p[84:88]) != "DXT3" {
		return nil, fmt.Errorf("%s: unexpected picture", filepath.Base(picture))
	}
	f.high, f.wide = int(binary.LittleEndian.Uint32(p[12:])), int(binary.LittleEndian.Uint32(p[16:]))
	if f.wide%4 != 0 || f.high%4 != 0 || f.wide > 8192 || f.high > 8192 || len(p) < 128+f.wide*f.high {
		return nil, fmt.Errorf("%s: unexpected size", filepath.Base(picture))
	}
	text := string(data)
	for _, m := range regexp.MustCompile(`<character code="(\d+)"`).FindAllStringSubmatch(text, -1) {
		code, _ := strconv.Atoi(m[1])
		f.has[code] = true
	}
	for _, m := range fontLetter.FindAllStringSubmatch(text, -1) {
		var n [8]int
		for i := range n {
			n[i], _ = strconv.Atoi(m[i+1])
		}
		l := letter{n[0], n[1], n[2], n[3], n[4], n[5], n[6], n[7]}
		if l.w <= f.wide && l.h <= f.high && l.w > l.u && l.h > l.v {
			f.letters = append(f.letters, l)
		}
	}
	end := strings.Index(text, "</FontDetails>")
	if end < 0 || len(f.letters) < 200 {
		return nil, fmt.Errorf("%s: unexpected list", filepath.Base(list))
	}
	f.head, f.tail = strings.TrimRight(text[:end], " \t\r\n"), text[end:]
	return f, nil
}

// shape reads how much of a dot is covered (0..15), from the four bits that DXT3 has for it.
func (f *fontSheet) shape(x, y int) float64 {
	if x < 0 || y < 0 || x >= f.wide || y >= f.high {
		return 0
	}
	at := 128 + (y/4*(f.wide/4)+x/4)*16 + (y%4*4+x%4)/2
	b := f.picture[at]
	if x%2 == 1 {
		b >>= 4
	}
	return float64(b & 15)
}

type fontPlan struct {
	scale      float64 // size of the added letters
	margin     int     // room round a letter that belongs to it: the outline of the western picture
	base, from float64 // height of the line the letters stand on, in the picture and in the other one
	outline    bool
	typed      bool // Chinese signs that stand without spaces
	mips       int
	even       bool // v61b: letters that stand as wide as those of the Chinese picture, see evenCell
}

// The boxes in the Chinese list are three dots smaller on every side than the letters in its picture: the game reads
// and draws three dots more. What was added with its full size stood too high, too small, and with a piece of its
// neighbour beside it (27.12.2026, Turkish text in a Chinese game). x there is 14 dots high and stands one below the
// line, the middle of every letter lies 6 dots behind its beginning, and the next one follows after 18.
const (
	evenInset  = 3
	evenHigh   = 0.53
	evenWide   = 0.56
	evenMost   = 15
	evenFoot   = -1
	evenMiddle = 6
	evenAfter  = 18
)

// ink: the part of the box of a letter in which something is drawn.
func (f *fontSheet) ink(l letter) (u, v, w, h int) {
	u, v = l.w, l.h
	for y := l.v; y < l.h; y++ {
		for x := l.u; x < l.w; x++ {
			if f.shape(x, y) > 7 {
				u, v, w, h = min(u, x), min(v, y), max(w, x+1), max(h, y+1)
			}
		}
	}
	return
}

// addLetters draws the letters of other that f does not have below the picture of f.
func (f *fontSheet) addLetters(other *fontSheet, plan fontPlan, wanted func(int) bool) (list string, picture []byte, added int) {
	type box struct {
		letter
		x, y, w, h int
	}
	var boxes []box
	for _, l := range other.letters {
		if f.has[l.code] || !wanted(l.code) {
			continue
		}
		grow := func(n int) int { return int(math.Ceil(float64(n)*plan.scale)) + 2*plan.margin }
		if plan.even {
			u, v, w, h := other.ink(l)
			if w <= u || h <= v {
				continue
			}
			l.pre, l.up = 0, l.up-(v-l.v) // from here on the box is what is drawn
			l.u, l.v, l.w, l.h = u, v, w, h
			wide := min(int(math.Round(float64(w-u)*evenWide)), evenMost)
			boxes = append(boxes, box{letter: l, w: max(wide, 2*evenInset+1), h: max(int(math.Round(float64(h-v)*evenHigh)), 2*evenInset+1)})
			continue
		}
		boxes = append(boxes, box{letter: l, w: grow(l.w - l.u), h: grow(l.h - l.v)})
	}
	sort.SliceStable(boxes, func(i, j int) bool { return boxes[i].h > boxes[j].h })
	gap := 2
	if plan.even {
		gap = 4
	}
	x, y, row := gap, f.high+gap, 0
	for i := range boxes {
		if x+boxes[i].w+gap > f.wide {
			x, y, row = gap, y+row+gap, 0
		}
		boxes[i].x, boxes[i].y = x, y
		x, row = x+boxes[i].w+gap, max(row, boxes[i].h)
	}
	high := (y + row + 63) / 64 * 64
	if len(boxes) == 0 || high > 8192 {
		return "", nil, 0
	}
	// dots of the new part: how much is covered, and how dark (the outline)
	rows := high - f.high
	alpha, light := make([]uint8, f.wide*rows), bytes.Repeat([]byte{255}, f.wide*rows)
	var out strings.Builder
	out.WriteString(fontHigh.ReplaceAllString(f.head, fmt.Sprintf(`height="%d"`, high)))
	for _, b := range boxes {
		top := b.y - f.high
		if plan.even {
			sx, sy := float64(b.letter.w-b.u)/float64(b.w), float64(b.letter.h-b.v)/float64(b.h)
			left, high := 0.0, 0.0
			if float64(b.letter.w-b.u)*evenWide < float64(b.w)-0.5 { // a dot stays a dot
				sx = 1 / evenWide
				left = (float64(b.w) - float64(b.letter.w-b.u)/sx) / 2
			}
			if float64(b.letter.h-b.v)*evenHigh < float64(b.h)-0.5 {
				sy = 1 / evenHigh
				high = (float64(b.h) - float64(b.letter.h-b.v)/sy) / 2
			}
			for j := 0; j < b.h; j++ {
				for i := 0; i < b.w; i++ {
					value := other.sampleBoth(float64(b.u)+(float64(i)+0.5-left)*sx, float64(b.v)+(float64(j)+0.5-high)*sy, sx, sy, b.letter)
					alpha[(top+j)*f.wide+b.x+i] = uint8(math.Round(value))
				}
			}
			up := int(math.Round(float64(b.up+1)*evenHigh+evenFoot+high)) - evenInset
			fmt.Fprintf(&out, "\r\n    <character code=\"%d\" page=\"0\" u=\"%d\" v=\"%d\" w=\"%d\" h=\"%d\" preshift=\"%d\" yadjust=\"%d\" postshift=\"%d\" />",
				b.code, b.x+evenInset, b.y+evenInset, b.x+b.w-evenInset, b.y+b.h-evenInset, evenMiddle-b.w/2+evenInset, up, evenAfter)
			continue
		}
		for j := 0; j < b.h; j++ {
			for i := 0; i < b.w; i++ {
				value := other.sample(float64(b.u)+(float64(i-plan.margin)+0.5)/plan.scale, float64(b.v)+(float64(j-plan.margin)+0.5)/plan.scale, 1/plan.scale, b.letter)
				alpha[(top+j)*f.wide+b.x+i] = uint8(math.Round(value))
			}
		}
		if plan.outline {
			r := plan.margin
			for j := 0; j < b.h; j++ {
				for i := 0; i < b.w; i++ {
					if alpha[(top+j)*f.wide+b.x+i] < 6 {
						continue
					}
					for dy := -r; dy <= r; dy++ {
						for dx := -r; dx <= r; dx++ {
							if dx*dx+dy*dy <= r*r && j+dy >= 0 && j+dy < b.h && i+dx >= 0 && i+dx < b.w {
								light[(top+j+dy)*f.wide+b.x+i+dx] = 73
							}
						}
					}
				}
			}
		}
		n := func(v int, add float64) int { return int(math.Round(float64(v)*plan.scale + add)) }
		m := float64(plan.margin)
		after := b.post
		if plan.typed { // the texts of the Chinese game have a space after every sign, what a player types has none
			after = max(after, b.pre+b.letter.w-b.u+3)
		}
		up := int(math.Round((float64(b.up)-plan.from)*plan.scale + plan.base + m))
		fmt.Fprintf(&out, "\r\n    <character code=\"%d\" page=\"0\" u=\"%d\" v=\"%d\" w=\"%d\" h=\"%d\" preshift=\"%d\" yadjust=\"%d\" postshift=\"%d\" />",
			b.code, b.x, b.y, b.x+b.w, b.y+b.h, n(b.pre, -m), up, n(after, 0))
	}
	out.WriteString("\r\n" + f.tail)

	head := append([]byte(nil), f.picture[:128]...)
	binary.LittleEndian.PutUint32(head[12:], uint32(high))
	binary.LittleEndian.PutUint32(head[20:], uint32(f.wide*high))
	var body []byte
	oldAt, w, h, r := 128, f.wide, f.high, rows
	levels := 0
	for levels < plan.mips {
		old := w * h // every block of the picture as it was
		body = append(append(body, f.picture[oldAt:oldAt+old]...), encodeDXT3(alpha, light, w, r)...)
		levels++
		oldAt, w, h, r = oldAt+old, w/2, h/2, r/2
		if w%4 != 0 || h%4 != 0 || r%4 != 0 || h == 0 || oldAt+w*h > len(f.picture) {
			break
		}
		alpha, light = halve(alpha, w*2, r*2), halve(light, w*2, r*2)
	}
	binary.LittleEndian.PutUint32(head[28:], 0)
	flags, caps := binary.LittleEndian.Uint32(head[8:])&^0x20000, binary.LittleEndian.Uint32(head[108:])&^0x400008
	if levels > 1 {
		binary.LittleEndian.PutUint32(head[28:], uint32(levels))
		flags, caps = flags|0x20000, caps|0x400008
	}
	binary.LittleEndian.PutUint32(head[8:], flags)
	binary.LittleEndian.PutUint32(head[108:], caps)
	return out.String(), append(head, body...), len(boxes)
}

// sampleBoth: the covering of the part that one dot of the new letter stands for.
func (f *fontSheet) sampleBoth(x, y, sx, sy float64, l letter) float64 {
	sum := 0.0
	for j := 0; j < 4; j++ {
		for i := 0; i < 4; i++ {
			a, b := int(math.Floor(x+(float64(i)-1.5)/4*sx)), int(math.Floor(y+(float64(j)-1.5)/4*sy))
			if a >= l.u && b >= l.v && a < l.w && b < l.h {
				sum += f.shape(a, b)
			}
		}
	}
	return sum / 16
}

// sample: the covering at a place, over an area when the letter gets smaller. Nothing of the neighbours.
func (f *fontSheet) sample(x, y, step float64, l letter) float64 {
	at := func(i, j int) float64 {
		if i < l.u || j < l.v || i >= l.w || j >= l.h {
			return 0
		}
		return f.shape(i, j)
	}
	if step > 1 {
		sum, n := 0.0, 0
		for j := int(math.Floor(y - step/2)); float64(j) < y+step/2; j++ {
			for i := int(math.Floor(x - step/2)); float64(i) < x+step/2; i++ {
				sum += at(i, j)
				n++
			}
		}
		return sum / float64(max(n, 1))
	}
	x, y = x-0.5, y-0.5
	i, j := int(math.Floor(x)), int(math.Floor(y))
	a, b := x-float64(i), y-float64(j)
	return (at(i, j)*(1-a)+at(i+1, j)*a)*(1-b) + (at(i, j+1)*(1-a)+at(i+1, j+1)*a)*b
}

func halve(dots []uint8, w, h int) []uint8 {
	out := make([]uint8, w/2*(h/2))
	for y := 0; y < h/2; y++ {
		for x := 0; x < w/2; x++ {
			sum := int(dots[2*y*w+2*x]) + int(dots[2*y*w+2*x+1]) + int(dots[(2*y+1)*w+2*x]) + int(dots[(2*y+1)*w+2*x+1])
			out[y*(w/2)+x] = uint8((sum + 2) / 4)
		}
	}
	return out
}

func encodeDXT3(alpha, light []uint8, w, h int) []byte {
	gray := func(v uint8) uint16 { return uint16(v>>3)<<11 | uint16(v>>2)<<5 | uint16(v>>3) }
	out := make([]byte, 0, w*h)
	for by := 0; by < h; by += 4 {
		for bx := 0; bx < w; bx += 4 {
			var block [16]byte
			low, high := uint8(255), uint8(0)
			for i := 0; i < 16; i++ {
				at := (by+i/4)*w + bx + i%4
				block[i/2] |= alpha[at] & 15 << (i % 2 * 4)
				low, high = min(low, light[at]), max(high, light[at])
			}
			a, b := gray(high), gray(low)
			binary.LittleEndian.PutUint16(block[8:], a)
			binary.LittleEndian.PutUint16(block[10:], b)
			if a > b {
				var pick uint32
				for i := 0; i < 16; i++ {
					t := int(high-light[(by+i/4)*w+bx+i%4]) * 3 / max(int(high-low), 1)
					pick |= [4]uint32{0, 2, 3, 1}[t] << (2 * i)
				}
				binary.LittleEndian.PutUint32(block[12:], pick)
			}
			out = append(out, block[:]...)
		}
	}
	return out
}

func fontFiles(root, lang string) (list, picture string) {
	mod := filepath.Join(root, "Modules", modName)
	return filepath.Join(mod, "Data", "languages", lang, "font_data.xml"), filepath.Join(mod, "Textures", "languages", lang, "font.dds.dds")
}

// writeFont makes the letters for one language. Without them the game draws with its own, as before.
func writeFont(root, lang string, log func(string)) {
	if root == "" {
		return
	}
	west := []string{filepath.Join(root, "Data", "font_data.xml"), filepath.Join(root, "Textures", "font.dds")}
	china := []string{filepath.Join(root, "Data", "languages", "cns", "font_data.xml"), filepath.Join(root, "Textures", "languages", "cns", "font.dds")}
	list, picture := fontFiles(root, lang)
	stamp := "<!-- " + strings.Replace(filesStamp(append(append([]string{}, west...), china...)), "#v1", "#font4", 1) + " -->"
	if old, err := os.ReadFile(list); err == nil && strings.HasSuffix(strings.TrimSpace(string(old)), stamp) {
		if st, err := os.Stat(picture); err == nil && st.Size() > 1<<20 {
			return
		}
	}
	a, err := readFont(west[0], west[1])
	var b *fontSheet
	if err == nil {
		b, err = readFont(china[0], china[1])
	}
	if err != nil {
		log(fmt.Sprintf("[DIL] Yazi tipi birlestirilmedi: %v", err))
		return
	}
	common := map[int]bool{}
	for _, r := range commonChinese {
		common[int(r)] = true
	}
	plan, wanted := fontPlan{scale: 1.6, margin: 5, base: 0, from: 2, outline: true, typed: true, mips: 7}, func(c int) bool { return c < 0x4e00 || c > 0x9fff || common[c] }
	if lang == "cns" {
		a, b = b, a
		plan, wanted = fontPlan{mips: 1, even: true}, func(int) bool { return true }
	}
	text, dds, added := a.addLetters(b, plan, wanted)
	if added == 0 {
		return
	}
	// The list last: without a picture that fits it must not be read.
	os.Remove(list)
	for _, path := range []string{picture, list} {
		if err = os.MkdirAll(filepath.Dir(path), 0o755); err == nil {
			data := dds
			if path == list {
				data = []byte(strings.TrimRight(text, "\r\n ") + "\r\n" + stamp + "\r\n")
			}
			err = writeFileAtomic(path, data)
		}
		if err != nil {
			os.Remove(list)
			os.Remove(picture)
			log(fmt.Sprintf("[DIL] Yazi tipi yazilamadi: %v", err))
			return
		}
	}
	log(fmt.Sprintf("[DIL] Yazi tipine %d harf eklendi (%s).", added, lang))
}
