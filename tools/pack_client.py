# -*- coding: utf-8 -*-
"""Warband Co-op Campaign - istemci (arkadas) paketi olusturucu.

Derlemeden (build_and_install.bat) SONRA calistirin:
    CoopCampaign\\tools\\paket_olustur.bat

Cikti: CoopCampaign\\dist\\CoopCampaign_Client_v<protokol>.zip
ZIP, arkadasin Warband klasorune (Modules klasorunun oldugu yere) acilir.
"""
import os
import re
import sys
import zipfile

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(TOOLS_DIR)                     # ...\MountBlade Warband\CoopCampaign
WARBAND_DIR = os.path.dirname(REPO_DIR)                   # ...\MountBlade Warband
MOD_DIR = os.path.join(WARBAND_DIR, "Modules", "CoopCampaign")
DIST_DIR = os.path.join(REPO_DIR, "dist")

# Modul klasorunden alinacak dosyalar (Native kaynaklari arkadasin kendi Native'inden kopyalanir)
MOD_ROOT_EXT = (".txt", ".ini", ".bmp")
MOD_SKIP_DIRS = {"Data", "languages", "Music", "Resource", "SceneObj", "Sounds", "Textures"}
# server/: arkadas da dunya kurabilsin diye sunucu ayarlari (yalnizca .txt/.ini; yedekler ve loglar haric)
MOD_KEEP_DIRS = {"client", "lua", "server"}

LAUNCHER_FILES = [
    "launcher/__init__.py",
    "launcher/app.py",
    "launcher/apply_coop_patch.py",
    "launcher/check_env.py",
    "launcher/steam/__init__.py",
    "launcher/steam/steam_api.py",
    "launcher/steam/tunnel.py",
    "tools/start_coop_launcher.bat",
]

START_BAT = r"""@echo off
setlocal
cd /d "%~dp0"
rem Warband Co-op Campaign: Steam baslatici (Radmin / IP gerekmez)
if not exist "mb_warband_wse2_x64.exe" (
  echo [HATA/ERROR/ERRO] ZIP'i Warband klasorune acin ^(Modules klasorunun oldugu yer^).
  echo Extract the ZIP into the Warband folder ^(where the Modules folder is^).
  echo Extraia o ZIP na pasta raiz do Warband ^(onde fica a pasta Modules^).
  pause
  exit /b 1
)
for %%D in (Data languages Music Resource SceneObj Sounds Textures) do (
  if not exist "Modules\CoopCampaign\%%D" if exist "Modules\Native\%%D" (
    echo Native kopyalaniyor / copying / copiando: %%D ...
    xcopy "Modules\Native\%%D\*" "Modules\CoopCampaign\%%D\" /E /I /Y /Q >nul
  )
)
call "%~dp0CoopCampaign\tools\start_coop_launcher.bat"
"""

README_TR = """Warband Co-op Campaign - Arkadas Paketi (protokol v{proto})
=========================================================

GEREKENLER
- Steam'de Mount & Blade: Warband + WSE2 1.1.5.8 (Warband klasorunde kurulu).
- Python 3.12 64-bit: https://www.python.org/downloads/
  Kurulumda "Add python.exe to PATH" kutusunu isaretle.
  Microsoft Store'daki python CALISMAZ.
- Steam acik ve giris yapilmis olmali. Baskasinin dunyasina katilmak icin o kisi Steam arkadas listende olmali.

KURULUM
1) ZIP'in TAMAMINI Warband klasorune ac
   (mb_warband_wse2_x64.exe ve Modules klasorunun oldugu yer). Soru gelirse "Degistir".
2) COOP_BASLAT.bat'a cift tikla.
   Ilk seferde Native dosyalarini kopyalar ve senin WSE2'nden yamali exe'yi uretir (~1 dk).

OYNAMA
1) Launcher'da "Arkadasina Katil" -> "Acik dunyalar" listesinden bir dunya sec -> "Katil".
   Liste bossa "Yenile"ye bas ya da arkadasinin Steam davetini kabul et.
2) "Baglandi" yazinca oyun kendisi acilir ve haritaya baglanir.
3) Ilk girista karakterini olustur, krallik sec, adini yaz.
4) Launcher penceresini oyun boyunca ACIK birak (Steam tuneli onda calisiyor).

KENDI DUNYANI KUR (sen ev sahibi ol)
1) Launcher'da "Dunya Kur" -> isim ver -> olustur. (En fazla 10 dunya; istersen silebilirsin.)
2) "Dunya yukleniyor" bitince "Oyunu Ac" ile gir.
3) Arkadaslarin "Arkadasina Katil" listesinde dunyani gorur ya da "Davet Et" ile Steam'den davet edersin.
4) Dunya, sen launcher'i kapatana kadar acik kalir. Ilerleme otomatik kaydedilir.

SORUN OLURSA bana su dosyalari gonder:
- CoopCampaign\\launcher\\launcher.log ve launcher_error.log
- Warband klasorundeki rgl_log.txt
"""

README_EN = """Warband Co-op Campaign - Friend Package (protocol v{proto})
=========================================================

REQUIREMENTS
- Mount & Blade: Warband on Steam + WSE2 1.1.5.8 installed in the Warband folder.
- Python 3.12 64-bit: https://www.python.org/downloads/
  Tick "Add python.exe to PATH" during setup. The Microsoft Store python does NOT work.
- Steam running and logged in. To join someone's world, they must be on your Steam friends list.

INSTALL
1) Extract the WHOLE ZIP into the Warband folder
   (where mb_warband_wse2_x64.exe and the Modules folder are). Replace files if asked.
2) Double-click COOP_BASLAT.bat (same as START_COOP.bat).
   The first run copies Native files and builds the patched exe from YOUR WSE2 (~1 min).

PLAY
1) In the launcher: "Join a Friend" -> in "Open worlds" pick a world -> "Join".
   If the list is empty press "Refresh" or accept your friend's Steam invite.
2) When it says "Connected", the game opens and connects to the world map by itself.
3) First time: create your character, pick a kingdom, type your name.
4) Keep the launcher window OPEN while playing (the Steam tunnel runs in it).

HOST YOUR OWN WORLD
1) In the launcher: "Create World" -> give it a name -> create. (Up to 10 worlds; you can delete them.)
2) When "Loading the world" finishes, press "Open Game".
3) Friends see your world under "Join a Friend", or press "Invite" to send a Steam invite.
4) The world stays open until you close the launcher. Progress is saved automatically.

IF SOMETHING BREAKS send me:
- CoopCampaign\\launcher\\launcher.log and launcher_error.log
- rgl_log.txt from the Warband folder
"""

README_PT = """Warband Co-op Campaign - Pacote do Amigo (protocolo v{proto})
=========================================================

PRE-REQUISITOS
- Mount & Blade: Warband na Steam + WSE2 1.1.5.8 instalado na pasta do Warband.
- Python 3.12 64-bit: https://www.python.org/downloads/
  Marque "Add python.exe to PATH" na instalacao. O python da Microsoft Store NAO serve.
- Steam aberta e logada. Para entrar no mundo de alguem, essa pessoa precisa estar na sua lista de amigos da Steam.

INSTALACAO
1) Extraia o ZIP INTEIRO na pasta do Warband
   (onde ficam mb_warband_wse2_x64.exe e a pasta Modules). Substitua os arquivos se perguntar.
2) De dois cliques em COOP_BASLAT.bat (igual a INICIAR_COOP_STEAM.bat).
   Na primeira vez ele copia os arquivos do Native e cria o exe com patch a partir do SEU WSE2 (~1 min).

COMO JOGAR
1) No launcher: "Entrar com Amigo" -> em "Mundos abertos" escolha um mundo -> "Entrar".
   Se a lista estiver vazia, clique em "Atualizar" ou aceite o convite da Steam do seu amigo.
2) Quando aparecer "Conectado", o jogo abre e conecta no mapa sozinho.
3) Na primeira vez: crie seu personagem, escolha um reino e digite seu nome.
4) Deixe a janela do launcher ABERTA enquanto joga (o tunel da Steam roda nela).

CRIE SEU PROPRIO MUNDO
1) No launcher: "Criar Mundo" -> de um nome -> criar. (Ate 10 mundos; da para apagar.)
2) Quando "Carregando o mundo" terminar, clique em "Abrir Jogo".
3) Seus amigos veem o seu mundo em "Entrar com Amigo", ou use "Convidar" pela Steam.
4) O mundo fica aberto ate voce fechar o launcher. O progresso e salvo automaticamente.

SE DER ERRO, me envie:
- CoopCampaign\\launcher\\launcher.log e launcher_error.log
- rgl_log.txt da pasta do Warband
"""


def read_protocol_version():
    path = os.path.join(REPO_DIR, "module_system", "module_coop_constants.py")
    with open(path, "r", encoding="utf-8") as f:
        m = re.search(r"^coop_protocol_version\s*=\s*(\d+)", f.read(), re.M)
    return int(m.group(1)) if m else 0


def main():
    if not os.path.isfile(os.path.join(MOD_DIR, "scripts.txt")):
        print("[HATA] Derlenmis modul yok: %s\\scripts.txt  (once build_and_install.bat)" % MOD_DIR)
        return 1
    proto = read_protocol_version()
    os.makedirs(DIST_DIR, exist_ok=True)
    zip_path = os.path.join(DIST_DIR, "CoopCampaign_Client_v%d.zip" % proto)
    n = 0
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        # 1) Modul (derlenmis)
        for name in sorted(os.listdir(MOD_DIR)):
            full = os.path.join(MOD_DIR, name)
            if os.path.isfile(full) and name.lower().endswith(MOD_ROOT_EXT):
                z.write(full, "Modules/CoopCampaign/" + name)
                n += 1
        for sub in sorted(MOD_KEEP_DIRS):
            base = os.path.join(MOD_DIR, sub)
            if not os.path.isdir(base):
                continue
            for root, _dirs, files in os.walk(base):
                for fn in files:
                    if fn.lower().endswith((".log", ".pyc")):
                        continue
                    if sub == "server" and not fn.lower().endswith((".txt", ".ini")):
                        continue
                    full = os.path.join(root, fn)
                    rel = os.path.relpath(full, MOD_DIR).replace("\\", "/")
                    z.write(full, "Modules/CoopCampaign/" + rel)
                    n += 1
        # 2) Launcher
        for rel in LAUNCHER_FILES:
            full = os.path.join(REPO_DIR, rel.replace("/", os.sep))
            if not os.path.isfile(full):
                print("[HATA] Eksik dosya: %s" % full)
                return 1
            z.write(full, "CoopCampaign/" + rel)
            n += 1
        # 3) Baslatici + talimatlar
        z.writestr("COOP_BASLAT.bat", START_BAT.replace("\n", "\r\n"))
        z.writestr("INICIAR_COOP_STEAM.bat", START_BAT.replace("\n", "\r\n"))
        z.writestr("START_COOP.bat", START_BAT.replace("\n", "\r\n"))
        z.writestr("BENIOKU_TR.txt", README_TR.format(proto=proto).replace("\n", "\r\n"))
        z.writestr("README_EN.txt", README_EN.format(proto=proto).replace("\n", "\r\n"))
        z.writestr("LEIA-ME_PT.txt", README_PT.format(proto=proto).replace("\n", "\r\n"))
        n += 6
        names = set(z.namelist())
    for need in ("server/battle_0.txt", "server/battle_1.txt", "server/campaign.txt", "server/server_config.ini"):
        if "Modules/CoopCampaign/" + need not in names:
            print("[UYARI] Pakette eksik: Modules/CoopCampaign/%s (arkadas dunya kuramaz)" % need)
    size_mb = os.path.getsize(zip_path) / (1024.0 * 1024.0)
    print("[OK] %s  (%d dosya, %.1f MB)" % (zip_path, n, size_mb))
    return 0


if __name__ == "__main__":
    sys.exit(main())
