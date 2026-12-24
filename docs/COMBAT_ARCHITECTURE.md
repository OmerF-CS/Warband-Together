# WSE2 mimarisi, savaş gecikmesi ve kabul

İncelenen yapı WSE2 1.1.5.8, yerel Dedicated Campaign ve Dedicated Scene çalıştırıcıları, üretim Lua/SQLite kodu, Native Module System ve Go başlatıcıdır. Eski teknik rapordaki 40 ms sahne yoklama değeri güncel kaynakta 25 ms’dir. SQLite olay günlüğü ile Warband `.sav` ayrı depolama sınırlarına sahiptir.

Git geçmişi `070f59d` ile, basit başlatıcı ve UID eşleşmesinin eklendiği Adım 1.6’da bitiyor. Altı sahne, Go geçidi ve A/B/C/D değişikliklerinin büyük kısmı mevcut çalışma ağacında. [Önceki mimari raporu](../COOP_CURRENT_ARCHITECTURE_REPORT.md), [protokol](PROTOCOL.md) ve [geliştirme durumu](AI_DEVELOPMENT_STATE.md) güncel kaynak ve izole test çıktılarıyla karşılaştırıldı. Aktif adayın Go başlatıcısı `golauncher` altında. Eski Python başlatıcı kodu da depoda bulunuyor. Native Module System’i Python 2.7 opcode dosyalarına derliyor. WSE2 bu çıktıyı çalıştırıyor, Lua ise süreçler arası SQLite olaylarını ve slot sahipliğini taşıyor.

## Mimari kararı

| Aday | WSE2 ile uygulanabilirlik | Süreç kaynağı ve gecikme | Veri, bakım ve dağıtım |
| --- | --- | --- | --- |
| A. Kampanya ve altı sahne süreci | Çalışıyor. Altı bağımsız sahne yuvası ve eşzamanlı kampanya tasarımda mevcut. 16 oyunculu yük testi açık. | Her sahnenin ayrı simülasyon döngüsü ve çalışma kümesi var. Soğuk harita yükü READY gecikmesine giriyor. | Sahne arızası işlem seviyesinde yalıtılıyor. Kampanya kalıcı dünya otoritesi. Mevcut Workshop dosya düzeni. |
| B. Tek WSE2 süreci | 1.1.5.8 için destek doğrulanamadı. SDK’daki mission başlatma ve geçerli sahne işlemleri, oyuncu başına bir sahne örneği seçen sunucu API’si sunmuyor. | Aynı anda Praven savaşı, Sargoth hanı, kampanya haritası ve ayrı kuşatma örneği gösterilemedi. Bellek, gecikme ve kapasite tahmini için dayanak yok. | Doğrulanmış kayıt uyumluluğu veya mevcut eşzamanlılık korunumu yok. |
| C. Go/Steam geçidi | Var. Kanal 0 kampanya, 1 kontrol, 2–7 sahne. Ev sahibi yönlendirmesi Steam eşi, kanal ve UDP kaynak portuna bağlı. | Başlatıcı bir Steam oturumu içinde yerel UDP uç noktalarını çoğulluyor. Kent, savaş ve harita geçişlerinde WSE2 istemcisi hedef backend’e oyun bağlantısı açıyor. | Geçit kalıcı oyun verisine yazmıyor. Steam doğrulaması ve WSE2 oyuncu kabulü ayrı. Mevcut kanal/çerçeve biçimi korunuyor. |
| D. Optimize edilmiş hibrit | Önerilen aday. Native kampanya, bağımsız sahneler, geçit ve mevcut sıcak bekleme. | Hazır meydan ve hanı elde tutmak motorun harita yükleme yolunu azaltıyor. Kilit meşgulken sahne IPC yazıları erteleniyor. Tahmine dayalı yükleme ve uyuyan süreç politikası için yük kanıtı bekleniyor. | Slot 0 meydan için öncelik alır. Tüm slotlar gerektiğinde kullanılabilir. Generation, worker kimliği, kalıcı sonuç ve kaydın ardından onay protokolü korunuyor. |

Yerel `header_operations.py` içinde `start_multiplayer_mission(470)` tek mission ve sahne alır, `store_current_scene(2211)` geçerli sahneyi döndürür, `multiplayer_connect_to_server(3415)` hedef adresi ve kampanya modunu alır. Gerçek motor kayıtlarında bir süreçte ardışık sahne değişimleri görüldü. Tek süreç araştırması bu destek sınırında kapatıldı. [WSE2 SDK](https://github.com/Ruslan-700/WSE2-Releases/blob/master/Warband/WSE2%20SDK/header_operations_addon.py) · [WSE2 sürümleri](https://github.com/Ruslan-700/WSE2-Releases/releases)

## Savaş yolu ve teşhis

```text
Warband istemcisi → yerel UDP → misafir Go → Steam Networking Messages
  → ev sahibi Go → yerel UDP → WSE2 Scene Server
                                               ↕ seyrek kontrol ve kalıcı sonuç
                                          Lua / SQLite WAL → WSE2 Campaign
```

- Hareket, saldırı, blok, mermi ve isabet paketleri WSE2 savaş oturumuna gider. Hedef, can ve kayıp işlemleri sahne ajanları üzerinde yürür. `module_coop_mission_templates.py` içindeki vurma ve düşen ajan tetikleyicileri sahneye ait işlemler yürütür. İncelenen düzenli vuruş yolunda eşzamanlı kampanya çağrısı bulunmadı. Takviye, giriş/yükleme, sosyal işlemler, sahne sonucu ve kalıcı dünya değişiklikleri IPC kullanır. WSE2’nin kapalı motorundaki paket sıklığı ve isabet çözümleme adımları bu incelemede gözlenmedi.
- Go veri paketlerini `UnreliableNoNagle | UnreliableNoDelay | AutoRestartBrokenSession` ile, AUTH/OK/BYE gibi kontrolleri güvenilir olarak gönderir. Warband’ın kendi UDP protokolü tünelde opak kalır. Her veri kanalında tur başına 128 mesaj alınabilir. Boş turda 2 ms uyku var. Yerel UDP soketleri 1 MiB tampon talep eder. Steam çağrıları Windows bağlayıcısında bir mutex ile sıralanır. Alınan Steam payload’u mesaj serbest bırakılmadan kopyalanır. Bu mekanizmalar incelendi. Steam kuyruk derinliği, GC duraklaması ve işletim sistemi tarafından kabul edilen gerçek UDP tampon büyüklüğü canlı yükte ölçülmedi. [ISteamNetworkingMessages](https://partner.steamgames.com/doc/api/ISteamNetworkingMessages?l=english&language=english) · [Steam gönderim bayrakları](https://partner.steamgames.com/doc/api/steamnetworkingtypes?l=english&language=english)
- Sahne döngüsünün 25 ms kontrolünde heartbeat, olay silme ve teslimata bağlı yazılar ortak SQLite dosyasına erişir. Bir başka süreç yazma kilidini tutarken önceki 1.000 ms `busy_timeout` sahne callback’ini bekletebiliyordu. Üretim Lua’sı, Warband Lua DLL’i ve gerçek geçici SQLite ile 200 ms kilit ölçüldü. Her tarafta 16 örnek.

| Lua callback | Önce medyan / p95 / maksimum | Aday medyan / p95 / maksimum |
| --- | ---: | ---: |
| Boş sahne poll | 0,28 / 0,58 / 0,58 ms | 0,31 / 0,73 / 0,73 ms |
| Kilit altında diyalog teslimi | 259,64 / 264,97 / 264,97 ms | 0,82 / 1,12 / 1,12 ms |

Kilit kalkınca ertelenen 16/16 diyalog olayı metniyle teslim edildi. Heartbeat, READY ve END yeniden denenebildi. WSE2 mission döngüsündeki bir bekleme nedeni böylece çoğaltıldı. Tarihsel canlı Workshop isabet gecikmesinin tek nedeni hâlâ açık. Oyuncu isabeti veya gerçek SDR bu düzende ölçülmedi. `synchronous=FULL` ve diske yazma duruyor. READY/END tekrar denemeleri ve tek seferlik sosyal işlemlerin mevcut CPU/disk maliyeti ayrı izlenmeli. Ham karşılaştırma `build/scene-writer-contention-final.json`.

- Başlatıcı tüm gerekli loopback portlarına bağlanmadan AUTH göndermiyor. Bir sahne portu çakışması artık bağlantı kurulurken hata veriyor ve kısmi soketleri kapatıyor. AUTH başarılıysa ek 30 ms uyku kaldırıldı. Kapanış, UDP okuyucularını bekliyor. Varsa yalnızca kayıtlı yerel uç noktaya yanıt gidiyor. Veri kanalının paket bayrakları korunuyor.
- Takviye ve sahneye geç katılan oyuncu için diskte okunan snapshot’ın savaş kimliği ve generation alanları mevcut sahneyle eşleşmeli. `wse_game_saved` callback’ine ek dosya doğrulaması, sonuç kaydetme ve SQLite onay sırası duruyor. İşlem veya güç kaybı durumunda iki dosya sistemi işlemi için atomik kayıt garantisi bulunmuyor.

## Sentetik ağ ölçümü

Her hücre 100 UDP isteğinden dönen yanıt ve yanıtların p95 RTT’sini gösterir. Profiller iki yönün her birine kayıp olasılığı ve belirtilen aralıkta gecikme sapması ekledi. İki Go tüneli ve UDP echo backend’i üretim yönlendirmesini kullandı. Steam taşıması testte kontrollü bir arayüzle temsil edildi.

| Nominal RTT / tek yön kaybı / jitter | Kampanya yanıt / p95 | Sahne yanıt / p95 |
| --- | ---: | ---: |
| 0 ms / %0 / 0 ms | 100 / 6,1 ms | 100 / 4,4 ms |
| 30 ms / %0 / 0 ms | 100 / 38,7 ms | 100 / 33,4 ms |
| 80 ms / %1 / ±20 ms | 97 / 108,3 ms | 100 / 107,7 ms |
| 150 ms / %3 / ±20 ms | 93 / 179,2 ms | 93 / 182,0 ms |
| 250 ms / %5 / ±50 ms | 93 / 331,5 ms | 86 / 314,6 ms |
| 400 ms / %5 / ±50 ms | 89 / 478,6 ms | 92 / 469,7 ms |

Doğrudan loopback 100/100, 1,68 ms medyan ve 3,29 ms p95 verdi. Sentetik planlayıcı kanalda 100’e kadar paket bekletti ve 350 ms tam kesintiden sonra 30/30 yanıt döndü. Tüm senaryolarda bir AUTH ve veri/kontrol modlarında sıfır uyuşmazlık gözlendi. Kesinti gerçek Steam oturum kapanmasını, WSE2 yeniden bağlantısını veya oyun durumunun kurtarılmasını tetiklemedi. Ham kayıt `build/tunnel-impairment.txt`.

## Gerçek WSE2 süreç yükü ve kapasite

Aynı `multi_scene_7` haritasında dört saniyelik örnekler alındı. Native DM örneğinde sıfır ajan kullanıldı. Co-op senaryolarında üretim prosedürüyle 0, 30, 60, 100 ve 150 asker için snapshot verildi, ardından üretim takviye dalgaları için 4–20 saniye beklendi. Sütunlar her düzende gözlenen tüm örneklerin aralığını verir. Söz konusu asker sayısı snapshot hedefidir. Gerçek canlı ajan sayısı, iç motor tick’i ve iş parçacığı başına süre kaydedilemedi. Bellek sütunu süreç çalışma kümelerinin toplamıdır ve paylaşılan fiziksel sayfalar birden fazla kümeye girebilir.

| Düzen | 4 saniyede toplam CPU süresi | Çalışma kümesi toplamı | Yalnızca aktif Scene/DM CPU süresi |
| --- | ---: | ---: | ---: |
| Kurulu orijinal Native WSE2 DM, 0 ajan | 171,9 ms | 147,0 MiB | 171,9 ms |
| Co-op paketindeki Native DM şablonu, 0 ajan | 218,8 ms | 166,5 MiB | 218,8 ms |
| Tek Co-op Scene | 265,6–375,0 ms | 166,8–167,9 MiB | 265,6–375,0 ms |
| Kampanya + 1 Scene | 421,9–687,5 ms | 293,8–296,0 MiB | 234,4–343,8 ms |
| Kampanya + 6 Scene, biri ölçüm sahnesi | 1.578,0–2.109,4 ms | 1.127,2–1.128,7 MiB | 156,2–390,6 ms |

Tam havuzda boş worker’ların eklediği toplam CPU ve bellek görünür. Tek örnekli pencerelerde aktif sahnenin CPU aralıkları örtüşüyor. Boş worker’ları durdurmanın canlı isabet gecikmesine yararı ölçülmedi. Aynı denemede altı worker, meydan, han ve kuşatma isteklerini 1.152–4.904 ms içinde READY yaptı ve altı slot eşzamanlı ACTIVE görüldü. Slot 0 talebe ayrılabildi. Gerçek oyuncu kabulü ve istemci deneyimi ayrıca bekliyor. `build/wse-workers-20261216-142329-467015/wse-worker-benchmark.json`.

Orijinal Native satırı kurulu Native modülünün yerel kopyasıyla, son adayın çalışma testi tamamlandıktan sonra ölçüldü. `build/native-control-20261216-143436-039946/stock-native-control.json`.

## Geçiş ölçümü

Harici araç START yayınlama çağrısından SQLite’da READY görülmesine kadar tek monoton saat kullandı. İkinci sütundaki p95 değerleri ayrı Scene Server saatiyle ölçülen START alımı→READY aralığıdır.

| Aday sahne | Harici n / medyan / p95 / maksimum | Scene sürecinde p95 |
| --- | ---: | ---: |
| Önceden açık meydan | 20 / 1.746 / 4.965 / 5.193 ms | 17 ms |
| Elde tutulan han | 19 / 1.179 / 2.522 / 2.522 ms | 23 ms |
| İlk han | 1 / 3.122 / 3.122 / 3.122 ms | 3.042 ms |
| Kuşatma | 1 / 4.331 / 4.331 / 4.331 ms | 3.300 ms |

41/41 aday isteği READY aldı. Önceki küçük koşuda üç soğuk han 4.114 ms medyan, 4.879 ms p95 verdi. Aynı 41 istekli akış eski pakette ikinci READY sonrası iptal edilmiş slotun 25 saniyede temizlenememesiyle kesildi. İki ölçümden eşleşmiş bir hız oranı çıkarmak mümkün olmadı. Sıcak sahnelerin dış gecikmesinin iç hazırlık süresinden büyük görünmesi nedeniyle yayınlama çağrısı ve yayın dönüşünden sonraki gözlem süresi yeni koşularda ayrı kaydediliyor. Oyun istemcisinin bağlanma, yüklenme, spawn ve kampanyaya dönüş süreleri canlı test gerektiriyor. Ham veriler `build/release-20261216-141508-441089/runtime-141917-458381` ve `build/release-20261216-095418-658822/runtime-142221-104683`.

41 istekli aday koşusunun başında bir kare tanı denemesi de çalışıyordu. Ayrı son paket koşusunda 9/9 READY görüldü. Hazır meydan n=4 medyan 909 ms/p95 2.386 ms, elde tutulan han n=3 medyan 366 ms/p95 415 ms, ilk han 4.146 ms ve kuşatma 5.206 ms. START çağrısı 1,3–3,4 ms sürdü. Dış gözlemdeki geri kalan süre Scene yoklamasını, hazır oluşu ve SQLite sorgusunun gözlem zamanını birlikte kapsıyor. `build/release-20261216-142932-163875/runtime-143330-245852/transition-runtime.json`.

## Gerçek oyun kabul prosedürü

1. Aynı WSE2 sürümünü ve hash’li aday paketi iki bağımsız Steam hesabında kullan. Ayrı makineler ve mümkünse ayrı internet bağlantılarıyla çalış. Eski Workshop sürümünü ve adayı ayrı test dünyalarında aynı harita, ajan sayısı, silah, sunucu ayarı ve katılımcılarla karşılaştır. Bir gidiş dönüşte ek olarak aynı yerel ağda doğrudan WSE2 için referans al.
2. Her testte host ve guest FPS, WSE2 görünen ping, Steam rota bilgisi erişilebiliyorsa rota, sahne PID, slot, savaş kimliği, generation, WSE2 kayıtları, ağ koşulu ve zaman kaynağını tut. İki oyuncu için aynı silah ve hedef mesafesinde en az 30 vuruş, 30 blok ve mermi örneği al. Misafirin tek kaydında saldırı girdisinden düşman canı/isabet geri bildirimine kadar kare say. Karşı oyuncu kaydını blok/hasar uyumu için kullan. Sunucu simülasyon aralığı, UDP RTT ve görüntüdeki isabet gecikmesini ayrı karşılaştır.
3. A ve B haritada yürüsün, aynı hana girsin, iki ayrı iç mekâna ayrılsın, aynı savaşa girsin ve iki bağımsız savaşı eşzamanlı açsın. Kuşatmaya girip çıksınlar. Her geçişte isteğin, sunucu READY’nin, WSE2 bağlantısının, spawn’ın, ilk kontrol edilebilir karenin, sonucun ve kampanya dönüşünün zamanını kaydet. İşlem saatleri farklıysa aynı süreçteki zaman farkını veya tek harici gözlemciyi kullan. Hash’i üretim manifestiyle eşleştir.
4. İki hesap için kasıtlı bağlantı kopması, savaşta ve kampanyaya dönerken yeniden bağlanma, başlatılamayan sahne, Scene crash ve Campaign restart senaryolarını ayrı çalıştır. Aynı UID ile çift giriş ve 16 dolu sahiplik sınırını test et. Silah, envanter, altın, asker, parti, krallık, tekil sonuç ve geri dönen UID’yi kontrol et.
5. Önceki Workshop sürümündeki gerçek kaydın ayrı kopyasında adayla yükseltme yap. Açılış, kayıt, yeniden açılış, eski karakter ve sahiplik, han/savaş/kuşatma dönüşü ve yinelenmeyen sonuç için önceki değerleri karşılaştır. SQLite migrasyonu ve Native kayıt başarıları farklı kontrollerdir.
6. Başarılı çift istemci denemesinden sonra 8 ve 16 oyuncuya çık. Altı sahne doluyken kampanyayı, slot 0’ın meşru talebe verilebilirliğini ve boşalan yuvanın yeniden alınmasını doğrula. Dengeli RTT/kayıp profilleriyle ölçümü tekrarla. Oyun içi yanlış sonuç, yanlış UID’ye yazma, yeniden giriş kaybı ve görünür bekleme bulgularını ayrı kaydet.

Eski `sg00.sav` için SHA-256 eşleşen yerel bir test kopyası `build/legacy-save-copy-20261216-141721-827` altında hazırlandı. WSE2’nin kayıt kökü OneDrive’a eşitlenen sistem Belgeler klasörüne çözülüyor. Bu özel kayıt için senkronize edilmeyen bir WSE2 test profili gerekiyor.

`tools/run_all_tests.bat` girişleri `fast`, `lua`, `go`, `network`, `performance --module-dir <module>`, `compile`, `runtime --module-dir <module>`, `recovery`, `all --with-runtime`. Lua kilit ölçümü `python -B tools/measure_scene_writer_contention.py --baseline <checkpoint-lua> --output <json>` ile yinelenebilir.

## Değişen dosyalar

- Sahne IPC ve snapshot `module_files/lua/coop/battle_ipc.lua`, `module_system/module_coop_scripts.py`.
- Geçit ve test `golauncher/tunnel.go`, `golauncher/steam_windows.go`, `golauncher/tunnel_test.go`.
- Türkçe paket metinleri `module_files/languages/tr/quick_strings.csv`.
- Test ve yayın araçları `tools/test_coop_ipc.py`, `tools/run_coop_runtime.py`, `tools/measure_scene_writer_contention.py`, `tools/measure_wse_workers.py`, `tools/validate_release.py`.
- İnceleme ve devam kaydı `docs/COMBAT_ARCHITECTURE.md`, `docs/AI_DEVELOPMENT_STATE.md`.

## v23 · Kampanyaya ilk giriş ve ölçüm

v22 gerçek denemesinde SDR kimlik doğrulaması görüldü. İstemci, yeni dünya hazır satırından önce açıldı ve ilk oyuncu kampanya telemetrisinde partisiz kaldı. v23 taze dünya ve HAZIR satırından sonra lobi ve istemciyi açar. HTTP IPC kancası, simülasyon saati beklemeden hazır olmayı ve aktif UID için eksik giriş durumunu kontrol eder. İstemci testinde Steam oda sonucu, tünel AUTH, WELCOME, HELLO ve ilk oynanabilir kareyi ayrı kaydedin. Geçmiş içgörü ve READY ölçümleri, gerçek yakın dövüş veya giriş gecikmesi için sonuç sayılmaz. [Kritik sorunlar](CRITICAL_ISSUES.md)
