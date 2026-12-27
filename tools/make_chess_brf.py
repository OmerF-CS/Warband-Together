#!/usr/bin/env python3
"""v56b: the chess table, its board and the twelve men as meshes: module_files/Resource/coop_chess.brf.

Everything is made here from numbers. Colours are vertex colours on two spots of the texture "objects" of Native: a plain
white one and the planks, so the mod needs no texture of its own. Lengths in metres, z up, white sits at -y.
Usage: make_chess_brf.py <target.brf>
"""
import math, struct, sys

SQUARE, TOP, SEAT, STOOL = 0.06, 0.80, 0.52, 0.66   # one square, height of the board, of the stools, how far they stand
WHITE_UV, WOOD = (0.478, 0.522), (0.70, 0.72, 0.27, 0.25) # counted from below
LIGHT, DARK, RIM, TABLE, STOOLS = 0xE6C99A, 0x7A4A2A, 0x4A2B17, 0xB08058, 0xA07850
IVORY, EBONY = 0xF4E8CC, 0x40302A
GLOW = 0.8
GREEN, YELLOW = 0x5AC84A, 0xE8C83C


class Mesh:
  def __init__(self, name): self.name, self.pos, self.vert, self.face = name, [], [], []

  def point(self, p, colour, normal, uv=WHITE_UV):
    self.pos.append(p)
    self.vert.append((len(self.pos) - 1, 0xFF000000 | colour, normal, uv))
    return len(self.vert) - 1

  def flat(self, points, colour, uvs=None):
    """a flat piece with its corners against the clock, seen from outside"""
    a, b, c = points[0], points[1], points[2]
    n = cross(sub(b, a), sub(c, a))
    n = unit(n)
    at = [self.point(p, colour, n, uvs[i] if uvs else WHITE_UV) for i, p in enumerate(points)]
    for i in range(1, len(at) - 1): self.face.append((at[0], at[i], at[i + 1]))

  def box(self, x0, y0, z0, x1, y1, z1, colour, wood=False):
    p = lambda i: ((x0, x1)[i & 1], (y0, y1)[i >> 1 & 1], (z0, z1)[i >> 2 & 1])
    for quad in ((4, 5, 7, 6), (0, 2, 3, 1), (0, 1, 5, 4), (3, 2, 6, 7), (2, 0, 4, 6), (1, 3, 7, 5)):
      pts = [p(i) for i in quad]
      uvs = None
      if wood:
        u, v, w, h = WOOD
        long = max(math.dist(pts[0], pts[1]), math.dist(pts[1], pts[2]), 0.01)
        du, dv = math.dist(pts[0], pts[1]) / long, math.dist(pts[1], pts[2]) / long
        uvs = [(u, v), (u, v + h * du), (u + w * dv, v + h * du), (u + w * dv, v)]
      self.flat(pts, colour, uvs)

  def lathe(self, profile, colour, n=16):
    """profile: (radius, height) from below upwards; a point given twice makes an edge"""
    rings = []
    for k, (r, z) in enumerate(profile):
      before = profile[k - 1] if k and profile[k - 1] != (r, z) else None
      after = profile[k + 1] if k + 1 < len(profile) and profile[k + 1] != (r, z) else None
      a, b = before or (r, z), after or (r, z)
      dr, dz = b[0] - a[0], b[1] - a[1]
      size = math.hypot(dr, dz) or 1.0
      nr, nz = dz / size, -dr / size
      rings.append([self.point((r * math.cos(t), r * math.sin(t), z), colour, (nr * math.cos(t), nr * math.sin(t), nz))
                    for t in (2 * math.pi * i / n for i in range(n + 1))])
    for low, high in zip(rings, rings[1:]):
      for i in range(n):
        for f in ((low[i], low[i + 1], high[i + 1]), (low[i], high[i + 1], high[i])):
          a, b, c = (self.pos[k] for k in f)
          if sum(x * x for x in cross(sub(b, a), sub(c, a))) > 1e-18: self.face.append(f)

  def plate(self, outline, half, z, colour):
    """an outline in x, z (against the clock), as thick as 2 * half in y"""
    front, back = [(x, -half, z + h) for x, h in outline], [(x, half, z + h) for x, h in outline]
    n = len(outline)
    for side, points, normal in ((0, front, (0, -1, 0)), (1, back, (0, 1, 0))):
      at = [self.point(p, colour, normal) for p in points]
      for a, b, c in ears(outline): self.face.append((at[a], at[b], at[c]) if not side else (at[a], at[c], at[b]))
    for i in range(n):
      j = (i + 1) % n
      self.flat([front[i], back[i], back[j], front[j]][::-1], colour)

  def bytes(self):
    out = [text(self.name), struct.pack('<I', 0x30000), text("coop_chess"), struct.pack('<I', len(self.pos))]
    out += [struct.pack('<3f', *p) for p in self.pos]
    out.append(struct.pack('<III', 0, 0, len(self.vert)))
    for index, colour, normal, uv in self.vert:
      side = unit(cross((0, 0, 1), normal)) if abs(normal[2]) < 0.99 else (1.0, 0.0, 0.0)
      out.append(struct.pack('<II3f3fB2f', index, shaded(colour, normal), *normal, *side, 0, *uv))
    out.append(struct.pack('<I', len(self.face)))
    out += [struct.pack('<3i', a, b, c) for a, b, c in self.face]
    return b''.join(out)


sub = lambda a, b: tuple(x - y for x, y in zip(a, b))
cross = lambda a, b: (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
unit = lambda a: tuple(x / (math.sqrt(sum(y * y for y in a)) or 1.0) for x in a)
text = lambda s: struct.pack('<I', len(s)) + s.encode('ascii')


def shaded(colour, normal):
  """A tavern is dark, so the board has a light of its own: it is painted into the colours, the material ignores the lamps."""
  up = max(0.0, sum(a * b for a, b in zip(normal, unit((0.35, 0.3, 0.9)))))
  power = GLOW * (0.52 + 0.48 * up)
  return 0xFF000000 | sum(int(min(255, (colour >> k & 255) * power)) << k for k in (0, 8, 16))


def material():
  return text("coop_chess") + struct.pack('<I', 0) + text("simple_shader") + text("objects") + 4 * text("none") + struct.pack('<4f', 1.0, 0, 0, 0)


def ears(points):
  area = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
  left, out = list(range(len(points))), []
  while len(left) > 3:
    for k in range(len(left)):
      a, b, c = left[k - 1], left[k], left[(k + 1) % len(left)]
      A, B, C = points[a], points[b], points[c]
      if area(A, B, C) <= 0: continue
      if any(area(A, B, points[p]) >= 0 and area(B, C, points[p]) >= 0 and area(C, A, points[p]) >= 0 for p in left if p not in (a, b, c)): continue
      out.append((a, b, c)); left.pop(k); break
    else: raise ValueError("outline")
  return out + [tuple(left)]


def smooth(*points):
  return [(r / 1000.0, z / 1000.0) for r, z in points]

BASE = [(0, 0), (19, 0), (19, 0), (19, 4), (19, 4), (15, 7), (15, 7), (15, 10)]
MEN = { # radius and height in millimetres
  "pawn": BASE + [(9, 14), (6.5, 22), (6.5, 27), (11, 29), (11, 29), (11, 31), (11, 31), (6, 32), (9.5, 36), (11, 41), (9.5, 46), (6, 49.5), (0, 51)],
  "knight": BASE + [(14, 13), (14, 15), (14, 15), (0, 15)],
  "bishop": BASE + [(10, 15), (7, 26), (6.5, 38), (12.5, 40), (12.5, 40), (12.5, 43), (12.5, 43), (7, 44), (11, 50), (12, 56), (9.5, 64), (4, 71), (2.5, 72), (4, 75), (3, 78), (0, 79)],
  "rook": BASE + [(12.5, 14), (11, 24), (11, 38), (15.5, 42), (15.5, 42), (15.5, 56), (15.5, 56), (10.5, 56), (10.5, 56), (10.5, 49), (10.5, 49), (0, 49)],
  "queen": BASE + [(11, 16), (7.5, 30), (7, 50), (13, 53), (13, 53), (13, 56), (13, 56), (8, 58), (11, 68), (15.5, 80), (15.5, 80), (10, 82), (6, 85), (4.5, 88), (5, 92), (0, 95)],
  "king": BASE + [(12, 16), (8.5, 32), (8, 55), (14, 58), (14, 58), (14, 61), (14, 61), (9.5, 63), (12, 74), (15, 86), (15, 86), (9, 91), (0, 93)],
}
HORSE = [(-13, 0), (12, 0), (12, 8), (9, 18), (4, 25), (9, 24), (16, 20), (20, 23), (21, 28), (14, 38), (9, 46), (5, 49), (4, 55), (-1, 50), (-8, 44), (-13, 32), (-15, 16)]


def meshes():
  table = Mesh("coop_chess_set")
  half = 4 * SQUARE
  table.box(-half - 0.09, -half - 0.05, TOP - 0.06, half + 0.09, half + 0.05, TOP - 0.02, TABLE, True)
  for sx in (-1, 1):
    for sy in (-1, 1):
      x, y = sx * (half + 0.055), sy * (half + 0.015)
      table.box(x - 0.022, y - 0.022, 0.0, x + 0.022, y + 0.022, TOP - 0.06, TABLE, True)
  table.box(-half - 0.022, -half - 0.022, TOP - 0.02, half + 0.022, half + 0.022, TOP - 0.001, RIM)
  for square in range(64):
    x, y = (square % 8 - 4) * SQUARE, (square // 8 - 4) * SQUARE
    table.flat([(x, y, TOP), (x + SQUARE, y, TOP), (x + SQUARE, y + SQUARE, TOP), (x, y + SQUARE, TOP)], LIGHT if (square % 8 + square // 8) % 2 else DARK) # a1 is dark
  for side in (-1, 1):
    y = side * STOOL
    table.box(-0.2, y - 0.17, SEAT - 0.04, 0.2, y + 0.17, SEAT, STOOLS, True)
    for sx in (-1, 1):
      for sy in (-1, 1): table.box(sx * 0.16 - 0.02, y + sy * 0.13 - 0.02, 0.0, sx * 0.16 + 0.02, y + sy * 0.13 + 0.02, SEAT - 0.04, STOOLS, True)
  out = [table]
  for side, colour in (("w", IVORY), ("b", EBONY)):
    for name in ("pawn", "knight", "bishop", "rook", "queen", "king"):
      man = Mesh("coop_chess_%s_%s" % (side, name))
      man.lathe(smooth(*MEN[name]), colour)
      if name == "knight": man.plate([(x / 1000.0, z / 1000.0) for x, z in HORSE], 0.0085, 0.015, colour)
      if name == "king":
        man.box(-0.0022, -0.0022, 0.092, 0.0022, 0.0022, 0.108, colour); man.box(-0.0065, -0.0022, 0.098, 0.0065, 0.0022, 0.1025, colour)
      if name == "rook":
        for k in range(4):
          t = math.pi / 4 + k * math.pi / 2
          x, y = 0.013 * math.cos(t), 0.013 * math.sin(t); man.box(x - 0.0036, y - 0.0036, 0.055, x + 0.0036, y + 0.0036, 0.061, colour)
      if name == "queen":
        for k in range(8):
          t = k * math.pi / 4
          x, y = 0.0135 * math.cos(t), 0.0135 * math.sin(t); man.box(x - 0.002, y - 0.002, 0.079, x + 0.002, y + 0.002, 0.085, colour)
      out.append(man)
  dot = Mesh("coop_chess_dot") # where the chosen man may go: a ring, so that it shows round a man too
  ring(dot, 0.0165, 0.0215, GREEN)
  mark = Mesh("coop_chess_mark") # the chosen man, the last move
  a, b = SQUARE / 2 - 0.0005, SQUARE / 2 - 0.006
  for k in range(4):
    turn = lambda x, y: [(x, y, 0.001), (-y, x, 0.001), (-x, -y, 0.001), (y, -x, 0.001)][k]
    mark.flat([turn(-a, -a), turn(a, -a), turn(b, -b), turn(-b, -b)], YELLOW)
  return out + [dot, mark]


def ring(mesh, low, high, colour, n=24):
  for i in range(n):
    s, t = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
    mesh.flat([(low * math.cos(s), low * math.sin(s), 0.002), (high * math.cos(s), high * math.sin(s), 0.002), (high * math.cos(t), high * math.sin(t), 0.002), (low * math.cos(t), low * math.sin(t), 0.002)], colour)


def main(path):
  made = meshes()
  with open(path, 'wb') as f:
    f.write(text("rfver ") + struct.pack('<I', 1) + text("material") + struct.pack('<I', 1) + material() + text("mesh") + struct.pack('<I', len(made)) + b''.join(m.bytes() for m in made) + text("end"))
  print(path, sum(len(m.face) for m in made), "triangles")


if __name__ == "__main__": main(sys.argv[1])
