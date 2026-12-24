# -*- coding: utf-8 -*-
# Module System klasorundeki module_triggers.py dosyasina script_coop_client_map_boot_tick tetigini ekler.
# 7240 kampanya haritasina donuste S2C_WELCOME gelene kadar 3 sn Talim Alani (0,0) gorunmesini gizler.
# Kullanim: Module System klasorune kopyalayip -> python patch_triggers.py
import os
import shutil

TARGET = "module_triggers.py"
MARKER = "script_coop_client_map_boot_tick"
SNIPPET = """
  # Co-op Campaign: 7240 donusunde kamera partiye kilitlenene kadar yukleme perdesini ac
  (0, 0, 0, [
    (multiplayer_is_campaign),
    (neg|multiplayer_is_server),
    (eq, "$g_coop_boot_guard_done", 0),
  ], [
    (call_script, "script_coop_client_map_boot_tick"),
  ]),
"""


def main():
    if not os.path.isfile(TARGET):
        print(f"HATA: {TARGET} bu klasorde bulunamadi. Scripti Module System klasorunde calistirin.")
        return
    with open(TARGET, "r", encoding="utf-8", errors="replace") as f:
        src = f.read()
    if MARKER in src:
        print(f"Zaten yamalanmis: {TARGET} icinde {MARKER} mevcut.")
        return
    idx = src.rfind("]")
    if idx == -1:
        print(f"HATA: {TARGET} icinde kapanis ']' bulunamadi.")
        return
    bak = TARGET + ".coop_bak"
    if not os.path.exists(bak):
        shutil.copy2(TARGET, bak)
    new_src = src[:idx] + SNIPPET + src[idx:]
    with open(TARGET, "w", encoding="utf-8") as f:
        f.write(new_src)
    print(f"[OK] {TARGET} guncellendi (yedek: {bak}). Simdi build_module.bat ile derleyin.")


if __name__ == "__main__":
    main()
