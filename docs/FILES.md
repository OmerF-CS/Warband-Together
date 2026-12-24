# Dosya listesi (hangi kod nereye, hangi adımda)

Kodun hepsi tek depoda (`CoopCampaign/`). Native dosyalarına sadece birkaç satırlık bağlantı eklenir (`# COOP_CAMPAIGN BEGIN/END`), asıl kod `module_coop_*` dosyalarındadır.

## 1. Module system (Python 2.7, derlenir)

| Dosya | Yeni / değişen | Adım | İçerik | Durum |
|---|---|---|---|---|
| `header_operations.py` ve diğer `header_*.py` | Değişen | 0 | WSE2 SDK `*_addon.py` içerikleri | ✅ |
| `process_operations.py`, `process_skins.py` | Değişen | 0 | WSE2 SDK yamaları | ✅ |
| `module_info.py` | Değişen | 0 | `export_dir` → `Modules/CoopCampaign/` | ✅ |
| `module_constants.py` | Değişen | 1 | Tek satır: `module_coop_constants` içe aktarımı | ✅ |
| `module_coop_constants.py` | Yeni | 1 → 5 | Oyuncu havuzu, mesaj ve slot numaraları, ayarlar | ✅ (Adım 1 kısmı) |
| `module_troops.py` | Değişen | 1 | 16 oyuncu askeri (`coop_player_00..15`) | ✅ |
| `module_parties.py` | Değişen | 1 | 16 oyuncu partisi | ✅ |
| `module_simple_triggers.py` | Değişen | 1, 2 | Katılma/ayrılma, otomatik kayıt, duraklatma | ✅ (Adım 1 kısmı) |
| `module_scripts.py` | Değişen | 0 → 4 | WSE2 betikleri + coop bağlantıları | ✅ (Adım 1 kısmı) |
| `module_coop_scripts.py` | Yeni | 1 → 5 | Asıl coop kodu | ✅ (Adım 1 kısmı) |
| `module_presentations.py` | Değişen | 2 | Tek satır: coop ekranları | — |
| `module_coop_presentations.py` | Yeni | 2, 5 | COOP ana menü, Sunucu aç, Katıl, karakter, oyuncu/lobi listesi | — |
| `module_game_menus.py` | Değişen | 3 | Durum değiştiren seçenekler → istek mesajı | — |
| `module_mission_templates.py` | Değişen | 4 | Tek satır: coop şablonları | — |
| `module_coop_mission_templates.py` | Yeni | 4 | `mt_coop_battle` | — |

## 2. Oyun klasörüne kopyalananlar (`module_files/` → `Modules\CoopCampaign\`)

| Dosya | Adım | İçerik | Durum |
|---|---|---|---|
| `module.ini` | 0 | Native kopyası | ✅ |
| `module_config.ini` | 0 | `bHasMultiplayerCampaign=true` | ✅ |
| `game_variables.txt` | 1 | Native + WSE2 SDK `game_variables.txt_addon.txt` (Risk 1 düzeltmesi) | ✅ |
| `server/server_config.ini` | 1 | Sunucu motor ayarları | ✅ |
| `server/campaign.txt` | 1 | Port 7240, oyuncu sayısı, şifre | ✅ |
| `server/battle_0.txt … battle_3.txt` | 4 | Port 7241+2N, sunucu adı | — |
| `lua/main.lua` | 2 | Lua giriş noktası, `coop` tablosu | — |
| `lua/coop/control.lua` | 2 | Başlatıcı bağlantısı (TCP 7250) | — |
| `lua/coop/time.lua` | 2 | Duraklatmada saati sabit tutma denemesi | — |
| `module_system/module_coop_v47.py` | v47 | Pencere sırası, deneme dünyasında birlik, sessiz anda kayıt, duraklama ölçümü | — |
| `module_system/module_coop_v49.py` | v49 | Arenada düello, tribün, başka dilde kurulmuş dünyanın adları | — |
| `module_system/module_coop_v48.py`, `module_coop_v48_menus.py` | v48 | İlişki çubuğu, işletme, suikastçı, teslim olma, askerle sürdürme, sokak hayatı, eşya yığını | — |
| `golauncher/lan.go` | v48 | Aynı ağdaki dünyaları bulma | — |
| `lua/coop/text.lua` | v46 | Sunucudan gelen satırı oyuncunun dilinde söyler (istemci) | — |
| `lua/coop/battle_ipc.lua` | 4 | Kampanya ↔ savaş sunucuları (TCP 7260, REINFORCE) | — |
| `CoopCampaign.bat` | 2 | Oyun klasörüne geçip başlatıcıyı açar | — |

## 3. Başlatıcı ve araçlar

| Dosya | Adım | İçerik | Durum |
|---|---|---|---|
| `launcher/coop_launcher.py` | 2 | Ana döngü | — |
| `launcher/procs.py` | 2, 4 | Sunucuları aç, izle, çökünce bildir | — |
| `launcher/control.py` | 2 | Oyunla TCP 7250 | — |
| `launcher/steam/steam_api.py`, `lobby.py`, `tunnel.py` | 5 | Steam, lobi/davet, UDP tüneli | — |
| `tools/install_dev.bat` | 0 | `module_files` kurulumu | ✅ |
| `tools/build_and_install.bat` | 0 | Tek komutla derleme + kurulum | ✅ |
| `tools/start_server.bat`, `tools/stop_server.bat` | 1 | Geçici; Adım 2'den sonra başlatıcı yapar | ✅ |
| `docs/PROTOCOL.md`, `TESTS.md`, `CHANGELOG.md`, `FILES.md` | 1 → | Mesaj tablosu, testler, değişiklikler, bu liste | ✅ |

## 4. Elle dokunulmayanlar (oyun ya da sunucu üretir)

- Derleme çıktısı: `Modules\CoopCampaign\*.txt`
- Dünya kaydı: `Documents\Mount&Blade Warband WSE2\CoopCampaign\Savegames\sg00.sav`
- Karakter (`coop_char_<id>`) ve savaş (`coop_battle_<slot>`) dosyaları: WSE2 depolama klasörü, adanmış sunucuda `<oyun klasörü>\WSE\CoopCampaign\`
- Geliştirici ayarları: `Documents\Mount&Blade Warband WSE2\rgl_config.ini` (Adım 0'da bir kez; Adım 1'de `bHasMultiplayerCampaign=true`, `bLoopbackServer=true` eklendi)
