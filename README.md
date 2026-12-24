# Mount & Blade: Warband — Co-op Campaign Mod

Mount & Blade: Warband (WSE2) için paylaşımlı kampanya haritası, kalıcı karakterler, ortak savaş/kuşatma sahneleri ve IP gizli Steam SDR bağlantısı sunan çok oyunculu co-op kampanya modu.

> **Creator / Oluşturucu:** OmerF-CS  
> **License / Lisans:** [CC BY-NC-SA 4.0](LICENSE) — Oluşturucu adını (**OmerF-CS**) ve bu repo bağlantısını belirttiğiniz sürece ticari olmayan kullanım ve paylaşım serbesttir. Ticari kullanım için yazılı izin gereklidir.

---

## Özellikler / Features

- **Paylaşımlı Kalradya Haritası:** Tüm oyuncular kendi birlikleri, envanterleri, yoldaşları, işletmeleri ve krallıklarıyla aynı kampanya dünyasında eşzamanlı oynar.
- **Ortak Savaş ve Kuşatma Sunucu Havuzu:** Haritada başlayan meydan savaşları, kuşatmalar, haydut sığınakları, arena/turnuvalar ve han/kale sahneleri arka plandaki WSE2 sahne sunucularında (SQLite IPC ile) eşzamanlı oynanır.
- **IP Gizli Steam Bağlantısı (Steam SDR):** [golauncher/](golauncher/) Go başlatıcısı, Steam Lobby ve Steam Networking Messages rölesi üzerinden port açmadan ve oyuncu IP adreslerini ifşa etmeden bağlantı kurar.
- **Native Uyumluluğu:** Görevler, diyaloglar, şehir/köy menüleri, ticaret, esaret/fidye, evlilik/şölen, oyuncu krallıkları, paralı askerlik/vasallık ve çoklu dil desteği (`TR`, `EN`, `DE`, `ES`, `FR`, `PL`, `RU`, `ZH`).
- **Dünya Kuralları:** Savaş boyutu, dövüş hızı, oyuncu hasarı, dost ateşi, lord katılım kuralı, ganimet çarpanı ve düşünce askerle devam etme ayarları başlatıcıdan dünya bazlı seçilebilir.

---

## Klasör Yapısı / Repository Layout

| Klasör | İçerik |
|---|---|
| `module_system/` | Warband Module System + `module_coop_*.py` co-op kampanya ve savaş betikleri, `variables.txt` kayıt uyumluluk tohumu |
| `module_files/` | WSE2 Lua IPC/dil betikleri (`lua/`), çoklu dil CSV dosyaları (`languages/`), `module.ini`, sosyal animasyon/ses kaynakları ve sunucu şablon ayarları |
| `golauncher/` | Saf Go (standart kütüphane) masaüstü başlatıcı, Steam SDR tüneli ve web arayüzü (`ui/`) |
| `tools/` | Derleme, paketleme, dil üretimi (`make_languages.py`) ve otomatik doğrulama/test betikleri |
| `docs/` | Protokol, değişiklik günlüğü (`CHANGELOG.md`), Native özellik matrisi ve savaş mimarisi dokümanları |

*(Derlenmiş oyun dosyaları, WSE2 ikilileri, `CoopCampaignLauncher.exe`, kayıt dosyaları ve loglar git reposuna dahil edilmez — hazır kurulum paketleri **Releases** bölümünde paylaşılır.)*

---

## Derleme / Building from Source

### Gereksinimler
- Mount & Blade: Warband (1.174) + WSE2
- Python 2.7 (Warband Module System derleyici) + Python 3.10+ (yardımcı araçlar ve testler)
- Go 1.24+ (`golauncher/` derlemesi için)

### Adımlar
1. `module_system/module_info.py` içindeki `export_dir` yolunu kendi Warband `Modules/CoopCampaign/` klasörüne göre ayarla.
2. Module System'i derle:
   ```bat
   cd module_system
   build_module.bat
   ```
3. Go başlatıcıyı derle:
   ```bat
   cd golauncher
   go build -ldflags="-H windowsgui" -o CoopCampaignLauncher.exe .
   ```
4. `module_files/` içeriğini mod klasörüne kopyala (veya `tools/` altındaki doğrulama/paketleme betiklerini çalıştır).

---

## Başka Modlara Uyarlama / Porting to Other Mods

> **Oyuncular için not / Note for players:** Bu mod doğrudan başka bir modun (ör. Gekokujo, Diplomacy, Floris vb.) klasörüne kopyala-yapıştır yapılarak birleştirilemez; Warband modları bağımsız tam derlenmiş dosyalar kullanır.

**Mod geliştiricileri (Modders)** ise bu repoyu temel alarak kendi modlarına veya kaynak kodu açık başka Warband modlarına co-op desteği ekleyebilir:

- **Doğrudan yeniden kullanılabilen altyapı / Reusable core infrastructure:**
  - `golauncher/` — IP gizli Steam SDR tüneli, lobi yönetimi, dünya kuralları ve savaş sunucusu havuzu yönetimi
  - `module_files/lua/` — WSE2 kampanya ↔ savaş sunucusu SQLite IPC köprüsü
  - Oyuncu parti havuzu (`p_coop_player_00..15`), ağ mesaj protokolü, senkronizasyon, esaret/takas ve ortak savaş akışı iskeleti
- **Hedef moda göre uyarlanması gerekenler / What needs porting per mod:**
  - Hedef modun kendi **Module System (`.py`) kaynak kodu** gereklidir.
  - Modun kendi haritası, fraksiyon/şehir/asker/eşya aralıkları, özel menüleri, diyalogları ve özel sistemleri `module_coop_*.py` betikleriyle birleştirilmelidir.

---

## Lisans ve Atıf / License & Attribution

Bu projedeki özgün co-op kodu, Go başlatıcısı, Lua betikleri ve ek kaynaklar **OmerF-CS** tarafından oluşturulmuştur ve **[CC BY-NC-SA 4.0](LICENSE)** ile lisanslanmıştır. Üçüncü taraf bileşenler (Warband Native Module System, WSE2, Steamworks SDK) kendi lisanslarına tabidir; detaylar için [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md) dosyasına bakın.
