#!/usr/bin/env python3
"""v57: the picture behind "Connecting to server": module_files/Resource/coop_ui.brf.

The engine opens its server list whenever the game goes from the map to a scene and back. The list and its buttons stand outside the
screen (module_files/game_variables.txt, multiplayer_client_*), and its background, the mesh mp_ui_bg, is replaced by the picture that
the loading screen of the mod shows as well (load_screen_2 of Native). Usage: make_ui_brf.py <target.brf>
"""
import struct, sys

text = lambda s: struct.pack('<I', len(s)) + s.encode('ascii')


def quad(name, material, width, height):
  pos = [(0.0, 0.0, 0.0), (width, 0.0, 0.0), (width, height, 0.0), (0.0, height, 0.0)]
  uv = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
  out = [text(name), struct.pack('<I', 0x30000), text(material), struct.pack('<I', 4)]
  out += [struct.pack('<3f', *p) for p in pos] + [struct.pack('<III', 0, 0, 4)]
  out += [struct.pack('<II3f3fB2f', i, 0xFFFFFFFF, 0.0, 0.0, 1.0, 1.0, 0.0, 0.0, 1, *uv[i]) for i in range(4)]
  return b''.join(out + [struct.pack('<I', 2), struct.pack('<6i', 0, 1, 2, 2, 3, 0)])


if __name__ == '__main__':
  with open(sys.argv[1], 'wb') as f:
    f.write(text("rfver ") + struct.pack('<I', 1) + text("mesh") + struct.pack('<I', 1) + quad("mp_ui_bg", "load_screen_2", 1.0, 0.75002) + text("end"))
