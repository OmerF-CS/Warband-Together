# Changelog

## Adım 1 — Sunucu Açılır, Host Bağlanır, İki Oyuncu Haritada (2026-12-12)

- `module_coop_constants.py` eklendi ve `module_constants.py` içine tek satırla bağlandı (`coop_max_players=16`, `slot_player_coop_state=100`, `C2S_HELLO=100`, `S2C_WELCOME=200`, `S2C_KICK=201`, bit genişlik sabitleri).
- `module_troops.py` ve `module_parties.py` sonuna 16'lık oyuncu asker ve parti havuzu (`trp_coop_player_00..15`, `p_coop_player_00..15`) eklendi.
- `module_simple_triggers.py` sonuna `ti_server_player_joined` ve `ti_on_player_exit` kampanya sunucusu tetikleri eklendi.
- `module_coop_scripts.py` eklendi ve `module_scripts.py`'ye minimal bağlantılar kuruldu:
  - `coop_on_game_start` (hayalet `p_main_party` koruması ve sayaç ilklendirme)
  - `coop_server_player_joined` / `coop_server_player_left` / `coop_kick`
  - `coop_on_message_received` / `coop_server_on_message` / `coop_client_on_message` (`S2C_WELCOME` ↔ `C2S_HELLO` sürüm el sıkışması)
  - `coop_party_encounter` ve `coop_can_simulate_battle` (Adım 1 geçici karşılaşma ve harita savaşı çökme koruması — Kural 14, 15, 17)
  - `coop_console_command` (`coop_stats` konsol komutu — Kural 16)
- `tools/start_server.bat` ve `tools/test_lan5.bat` kampanya sunucusu / doğrudan `UDP 7240` test betikleri eklendi.
- `server_config.ini` ve `client/rgl_config.ini` ağ bit genişliği parametreleri (`iNumPlayersLimit=250`, `bBreakWarbandCompatibility=true`, `bLoopbackServer=true`) eşitlenerek 3 saniye sonraki bağlantı kopması giderildi.
- `module_simple_triggers.py` ve `module_triggers.py` sonuna Bölüm 5 Kural 9 koruması eklendi (Native dünya simülasyon zamanlayıcıları istemcide çalıştırılmaz; `rgl_log.txt` sıfır `SCRIPT ERROR` doğrulandı).
- `coop_console_command` (`coop_stats`) içinde `bAutoSplitModuleConsoleCommands=false` iken `-1` gelen `:num_parts` kontrolü ve boşluk kırpma (`str_store_trim`) düzeltildi.
- `module_coop_constants.py`, `module_coop_scripts.py` ve `module_simple_triggers.py` içine detaylı telemetri günlükleri eklendi (katılma/ayrılma/HELLO el sıkışma süresi ms, oyuncu IP, WSE2 sürümü, anlık ping ms, harita `(X,Y)` konumu, oturum süresi sn ve oyuncu bağlıyken 15 sn'de bir otomatik `TELEMETRI` satırı).
- `tools/pack_step1_client.py` eklendi ve ikinci oyuncu testi (T1.4) için `dist/CoopCampaign_Adim1_Client.zip` (4.53 MB, Portekizce `LEIA-ME_PT.txt`, `play_coop_client.bat` ve `connect_direct_ip.bat` dahil) üretildi.
- `docs/PROTOCOL.md` ve `docs/TESTS.md` (Adım 0 GEÇTİ + Adım 1 T1.1/T1.2/T1.3/T1.5/T1.6 GEÇTİ) güncellendi.

## Adım 0 — Geliştirme Ortamı ve Derleme (2026-12-12)

- `CoopCampaign` Git deposu ve klasör yapısı (`module_system/`, `module_files/`, `launcher/`, `tools/`, `docs/`) oluşturuldu.
- Resmi TaleWorlds Warband Native Module System 1.171 taban alındı.
- Resmi WSE2 1.1.5.8 SDK eklentileri ve yamaları `module_system/` içine birleştirildi.
- `Modules\CoopCampaign`, `module_files/`, geliştirici ayarları (`rgl_config.ini`, `server_config.ini`, `campaign.txt`), `tools/install_dev.bat` ve `tools/build_and_install.bat` kuruldu ve tüm Adım 0 kabul testleri geçti.

## v41 (2026-12-22, oyunda denenmedi)

- Ortak masa: oyuncular arası takas (eşya, dinar, asker, esir, iki onay), savaş alanından seçme, lorda asker verme, zindana esir koyma.
- Oyuncuya özel bildirimler: davet, barış teklifi, mareşal çağrısı, toprak kararı, yoldaş dönüşü, sözleşme bitişi, savaş ilanı.
- Krallık: saray ve bakan, vasal fethinde krala sorma, toprak dağıtma, krallıkların birleşmesi, yıkılan krallıkta yeminin bitmesi.
- Zindan sahnesi, kaçırma dövüşü, arkadaş fidyesi. Lordla düello. Kuşatmada teslim görüşmesi, "askerler saldırsın", müttefik kuşatmasına katılma.
- Düşman şehrine kılık değiştirerek girme, casus görevi, gece pususu, handa sarhoş kavgası, eğitim alanında kendi askerlerinle alıştırma.
- Turnuva ve arena ödülleri Native, turnuvada kendine bahis. Raporlar sunucudaki doğru sayılarla.
- Güçlü düşmandan çekilen asker kaybeder. Savaşılan krallığın askerleri küser. Orduya katılan esirlerin bir kısmı gece kaçar.
- Bütün Native görevleri yeniden teklif ediliyor.
- Mareşallik: NPC krallığında lordlar oyuncu vasalı mareşal seçebilir, oyuncuya sorulur. Kral olan oyuncu kendi ordusunun mareşalidir, bakan yoluyla bir lordu ya da vasalı olan arkadaşını atayabilir.
- Taht iddiacıları: salonda bulunur, davası üstlenilir, krallık düşünce tahta çıkar ve oyuncunun krallığı ona katılır.
- Lordun oyuncu hakkındaki düşüncesi artık Native betiklerinde de okunuyor. Lonca ustasından işletme alırken yerin sahibiyle ilişki kontrolü eskiden boş bir değere bakıyordu.
- Başlatıcıda oda arama ve filtre.

## v41e (2026-12-22, oyunda denenmedi)

- Turnuva baştan yazıldı: şehirde liste, herkes hazır olunca ya da 60 saniyede başlama, 64 katılımcı, 2-4 takım, şehrin kendi silahları, turlar arasında hazır olma, bahis, katılımcı listesi, çekilme. Elenen izler.
- Haritada bir birliğe çarpınca konuşma açılır. Yerden çıkan oyuncu yerin dibinde durur.
- Kuşatmada saldıranların desteği kendi kamplarında, savunanlarınki kampın çok gerisinde doğar.
- 19 satırdan uzun konuşma listeleri sayfalanır.
- Ziyafet: davetsiz oyuncu salona giremez, oyuncunun ziyafeti kurulur, kiler o yerin sandığıdır.
- Kale avlusu ve kapıda lordla görüşme.
- Deneme menüsüne "Burada turnuva düzenle" ve "Burada ziyafet ver" eklendi.
- Native denetimi: `NATIVE_DENETIMI_V41.md`.

## v42 (2026-12-22, oyunda denenmedi)

- Garnizon penceresi Native gibi: birlik dolunca "al" düğmesi kapanır, esirler de görünür ve taşınır, pencerede yapılan terfi kalır.
- Esir sınırı pencerede oyuncunun kendi esir yönetimi becerisinden okunur.
- Reddedilen terfi nedenini söyler ve kayda geçer (`TERFI RED`).
- Elindeki esir lordu satın almak isteyen lord artık onu gerçekten alıyor. Eskiden parayı veriyor, esir sende kalıyordu.
- Konuşurken birini esir almak için boş yer artık doğru hesaplanıyor. Eskiden hep dolu sayılıyordu.
- Lordu olmayan kaleye, onu alan vasal asker koyabilir. Kral, vasalının garnizonunu boşaltamaz. İkisi de Native kuralı.
- Protokol 42. v41 ile birlikte oynanamaz, v41c ve v41f dünyaları açılır.
- v41f'teki bütün düzeltmeler bunun içindedir.

## v41f (2026-12-22, oyunda denenmedi)

- Savaş hazır olduğu hâlde haritada kalan oyuncu 4 saniyede bir yeniden çağrılır, önünde duran pencere kapatılır.
- İki oyuncu bir savaşa, düelloya ya da arenaya aynı anda girince ikisi de dışarıda kalıyordu. Oyunun her açılışta aynı "rastgele" bağlantı numarasını seçmesindendi (oyun exe yaması).
- Kral, bakanına söyleyerek kendi yerlerini de derebeylerine verebilir. Eskiden yalnız sahipsiz yerler listeleniyordu.
- Pazar penceresi açıkken askerlerin yediği yiyecek artık alışverişin tamamını bozmaz.
- Garnizondan asker alırken birlik dolunca bunu söyler. Eskiden "liste değişti" yazıyordu.
- Düello ya da savaştan sonra haritada kilitlenen oyuncu artık ayrılabiliyor. Eskiden bu, başkalarının savaşını bitiriyordu (sunucu exe yaması).
- Steam oda isteğine cevap vermezse başlatıcı Steam bağlantısını yeniler ve yeniden dener. Olmazsa ne yapılacağını söyler.
- Başlatıcı paketin adını gösterir (v41f) ve kaydına yazar. Aynı protokolün paketleri dışarıdan ayırt edilemiyordu.
- Başlatıcı 30 saniyede bir harita hattının durumunu yazar (`[TUNEL-OYUN]`), olay raporuna da girer.
- v41c dünyaları açılır. v41e onları bozuyordu: yeni genel değişkenler eskilerin arasına girmişti. v41e kullanılmamalı.

## v43 (2026-12-23, oyunda denenmedi)

22 Aralık akşamı bildirilen 11 hata ve bağlantı.

- Envanterden atılan eşya gerçekten gidiyor. Sunucu eskiden listede olmayan her şeyi geri koyuyordu.
- Gece tuzağında, kılık değiştirip yakalanınca ve zindan baskınında tek başınasın, vergi isyanında yanında üç adam var. Köylerde de gece tuzağı olabilir.
- Fidyeciye, Ramun'a ve Galeas'a esir satılıyor. Motorun sayma işlemi verilen birliğe bakmıyor, hep boş ana birliği sayıyordu.
- Silah ustalığı puanları motorun fiyatıyla hesaplanıyor. Eskiden sunucu iki üç kat fazla puan alıyor, kalanı geri dönüyordu. Çeviklik puanı artık 5 ustalık puanı veriyor.
- Ganimet: küçük birliğin payı artık kesilmiyor (üçte bire kadar düşüyordu), kervandan mal, köylüden ve haydut ininden yiyecek çıkıyor. Dünya kuralı: Native, 2 kat, 3 kat.
- Sahnede karakteri görünmeyen oyuncu 6 saniye sonra yeniden doğar.
- Birlik ekranından yoldaşla konuşma açılıyor. C, P ve I pencerelerinin kapandığı artık görülüyor. Kaybolan menü 1 saniyede geri geliyor, haritada Enter ile yazışma pencere açtıktan sonra da çalışıyor.
- Handaki şehirliler kendi sözlerini söylüyor, kaledeki leydiler oyuncuyu gardiyan sanmıyor.
- Köylü eğitiminde iki taraf da sopa ve çizmeyle, eğitim alanında yalnız sopayla dövüşüyor.
- Bağlantı: sahne sunucusu da yamalandı, savaşta uzaktaki oyuncuya saniyede 10 yerine 30 paket gidiyor. Başlatıcının ana ekranında "Doğrudan bağlantı" seçeneği var (kapalı gelir, herkes açmalı).
- Protokol 43. v42 ile birlikte oynanamaz, v41c, v41f ve v42 dünyaları açılır.

## v44 (2026-12-23, oyunda denenmedi)

- Düğün: evlenen oyuncu için kilise sahnesi. Haritadaki herkese haber gider. Evlenen kale salonuna girince kilise açılır, ötekiler arkasından girer. 60 saniye sonra Native töreni başlar: gelin babasıyla merdivenden iner, sunağa yürür, söz verilir. Evlenen kişi Native filminin çekimlerini görür, ötekiler salonda serbesttir.
- Törenden sonra kale salonunda iki gün ziyafet. Gelin gelinliğiyle orada.
- Hanlarda, salonlarda, kilisede, sokakta: F1 otur ya da kalk, F2 ye, F3 iç, F4 dans et, F5 alkışla, F6 selam ver. Yakında bank ya da sandalye varsa oraya, masaya dönük oturulur. Yoksa yere oturulur.
- Yemek handa 5, içki 2 dinar. Salonda parasız. Günde bir kez +3 moral, +10 can.
- Ziyafette lordlar ve leydiler de dans eder, içer, alkışlar.
- Kale salonunda herkes sivil kıyafetle durur (Native `af_castle_lord`). Önceden zırh ve miğferle duruyorlardı.
- Müzik: han, şehir, ziyafet, arena, savaş, düğün ve harita kendi müziğini çalar.
- Eğitim alanları haritadan kalktı. `$g_coop_training_grounds` 1 yapılırsa geri gelir.
- Native karşılaştırmasından düzeltilenler: `docs/NATIVE_DENETIMI_V43.md`.
- Test dünyası: hile menüsünde "Bu krallıktan bir leydiyle burada evlen".

## v45 (2026-12-23, oyunda denenmedi)

- Birlikte kadeh kaldırma (F7), bilek güreşi (F8), içki yarışı (F9). Yanındaki oyuncuya teklif gider, o da aynı tuşa basınca başlar. Lordlar ve handaki kişiler hemen kabul eder. Leydiler yalnız kadeh kaldırır.
- Bilek güreşi en fazla 12 saniye. J tuşuna basılır, güç az da olsa etki eder (güç 10: 35, güç 30: 45 birim). Saniyede en fazla 12 basış sayılır.
- İçki yarışı: beş kupayı ilk bitiren kazanır. Kupa dolarken basan geriler. Kaybeden yere çöker.
- Kazanan günde bir kez +3 moral alır. Yendiği lordun gözünde +1.
- Savaştan sonra Native zafer ve esaret müziği çalar.
- Oyunun dili başlatıcıdan seçilir: Türkçe, İngilizce, Çince (basit), Rusça, Almanca, Lehçe, Fransızca, İspanyolca. Başlatıcıda ayrıca Portekizce var. Rusçada yalnız modun kendi yazıları çevrili, Native Rusça içermez.
- İngilizce oynayanlara giden Türkçe görev satırları düzeltildi.
- Art arda işlem testleri: takas, zindan ve yarım bırakılan teklifler 1200 adım; sahnede oturma, yemek, dans, yarışma 1500 adım. Eşya, asker, esir ve para sayısı değişmiyor, kimse yerinde kilitli kalmıyor.
- Yoldaşı garnizona bırakma isteği kaldırıldı.

## v48 (2026-12-23, oyunda denenmedi)

- Konuşma penceresinde Native'deki ilişki çubuğu: sayı, çubuk ve sözcük. Yoldaşta moral.
- İşletme: ustanın sahnesi (`coop_scene_business`), her oyuncuya ayrı depo, üretim emri ve haftalık hesap. Satış ve alış pazarın fiyatını etkiler.
- Handa suikastçı, her oyuncuya ayrı. Kuşatılınca teslim olma seçeneği.
- Düğün ve oturma: oyuncu yerine kayarak geçer, oturma uzaklığı 260'tan 180 cm'ye indi, oturanın dönmesi animasyonda kilitlendi.
- Savaşta yaralı düşen oyuncu 3 saniye sonra kendi askerlerinden rastgele biriyle sürdürür, savaş sonuna kadar her düşüşte. Yoldaş seçilmez. Yalnız savaş sahnesinde.
- Sokaklar: 8 yürüyen kişi bölgenin kıyafetiyle, gece yok, 4 muhafız, sokak sesleri, gündüz açık şehir kapısı, para isteyen muhtaç kişi.
- Kale avlusunda ziyarette kuşatma eşyası yok (`remove_siege_objects`). Aynı sahnede kuşatma olursa sahne yeniden kurulur.
- Meydan savaşında eşya yığını (F): önce dolu sadak, sonra çantadaki silahlar.
- Kendi askerini öldürmenin moral cezası. Köy yakılınca ve garnizon çıkış yapınca haber. Zafer müziği sahnede başlar.
- Başlatıcı: LAN (UDP 7238, yalnız kutu işaretliyken yayın yapar, katılma yine Steam üzerinden), yeni resim, sade ana ekran, "Ayarlar" menüsü.
- Native karşılaştırması koddan yeniden çıkarıldı: `NATIVE_DENETIMI_V48.md`.
- Çince: her karakterden sonra boşluk (Çinli bir oyuncu bildirdi). Oyun satırı yalnız boşlukta böler, Native'in Çince dosyaları da böyle. `tools/make_languages.py` kendisi ekler, `texts.json` boşluksuz kalır.

## v47 (2026-12-23, oyunda denenmedi)

- Birlik penceresi: kapanırken "listemi yolla" isteği yanlışlıkla 1 asker geliştirme isteği olarak gidiyordu, sunucu her seferinde reddediyordu (`TERFI RED: asker=0 sayi=1`). Artık sayı 0.
- Deneme dünyasında pencere içi Ctrl+X: sunucunun bilmediği tecrübeyle yapılan geliştirme çözülemezse istemci birliğin son hâlini yollar (111, eylem 8). Sunucu yalnız deneme dünyasında kabul eder.
- Garnizon: `p_temp_party` sunucuda lord savaşlarının hesabında da kullanılıyor ve motor her değişikliği oyunculara kopyalıyordu. Açık penceredeki garnizon siliniyor, yerine o savaşın esirleri geliyordu. Yalnız hesapta kullanılan 18 parti artık `pf_dont_send_to_clients` taşır (`module_parties.py`, eski dünyalarda `coop_server_private_parties`).
- Garnizon penceresi `change_screen_exchange_members`, lorda verme `change_screen_give_members` ile açılır (Native). Eski işlem savaş sonu penceresiydi: başlığı yanlıştı, kapanınca menüden çıkarıyordu.
- Garnizonu boşalmış görünen ama kimsenin alınmadığı pencere sunucuya yollanmaz (`coop_client_garrison_lost`). Garnizonun ve birliğin sırası da kaydedilir (111, eylem 7 ve 9).
- Kayıt: biri haritada at sürüyorsa bekler, en çok 180 saniye (`coop_save_quiet`). Savaş sonucu bekliyorsa beklemez.
- Çok asker geliştirince her istek için değil, sonda bir kez birlik listesi gider. SQLite `synchronous=NORMAL`.
- Ölçüm: sunucuda 150 ms'yi geçen her duraklama `DURAKLAMA` satırı, istemcide bağlantı kaydında `stage=140`.
- Rapor: docs/PERFORMANS_V47.md

## v46 (2026-12-23, oyunda denenmedi)

- Dil: başlatıcı, sunucuları ve oyunu açmadan önce her seferinde kendi dilini `language.txt` dosyasına yazar. Oyunun içinden değiştirilen dil bir sonraki açılışta başlatıcınınkine döner.
- Herkes kendi dilinde: sunucu S2C_WELCOME ile dilini söyler. Dili farklı olan istemci gelen satırın hangi metinden yapıldığını bulur (`lua/coop/text.lua`) ve kendi metniyle söyler. Listeleri başlatıcı `WSE\CoopCampaign\coop_text_<dil>.txt` olarak yazar (`golauncher/texts.go`). Çevrilen yerler: konuşma, menü, bildirim, görev yazısı, yer ve savaş adı, haritadaki birlik adı. Aynı dildeyken hiçbir şey yapılmaz.
- Ayar dosyası olmayan yeni kullanıcıda başlatıcı Windows'un dilinde açılır.
- Mac (Wine): Go'nun UDP soketi Wine'da `wsaioctl 10045` ile açılmıyordu, başlatıcı bunu "port dolu" sanıyordu. Bu durumda doğrudan Winsock soketi kullanılır (`golauncher/udp*.go`). Wine 9 altında tünel testleri geçti, Mac'te denenmedi.
- H ile alkış: ayakta, bankta ve yerde. Kendi animasyonları ve kendi sesi (`tools/make_clap_sound.py`). Bunun için `module.ini` içinde `scan_module_sounds = 1`. Yarışmayı kazananı yakındaki konuklar alkışlar.
- "Birlikte yol al": iki arkadaş birbirine değdikçe konuşma penceresi açılıyordu (23 Aralık 05.09 kaydı). Artık yalnız tıklayınca açılır.
- Unvan: `troop_set_title_according_to_faction` krallık sırasıyla unvan seçiyor, oyuncu krallıkları listeden taşıp kadın unvanı alıyordu. Oyuncu krallığında artık Lord/Leydi. Dünya açılınca eski adlar düzeltilir (`coop_titles_repair`), istemcide de ad değişir (`coop_lord_title`). Aynı taşma günlükteki krallık resminde de vardı.
- Mareşal olan oyuncu kendi seferberlik çağrısını almıyor (`_not_himself`, module_coop_life.py).
- Oyuncu adı: motor emir satırına çok oyunculu profil adını yazıyordu. Kampanya ve sahne sunucusu karakter adlarını `add_anonymous_player` ile önceden bildirir, bağlanan herkes öyle görünür.
- Yüzler: `spawn_agent` her ajana rastgele bir tohum veriyor, yüz iki anahtarın karışımı oluyor. Kahramanların ikinci anahtarı boştu, kel leydilerin nedeni bu. `module_troops.py` sonunda (`_coop_faces`) ve oyuncu yüzü yazılırken ikinci anahtar birincinin aynısı yapılır. Yüzler Native ile aynı.
- Kuşatma: merdiven başına 20 yer (8'di), yer en çok 12 saniye tutulur (`coop_queue_turn_ms`), oyuncunun beklettiği asker yer tutmaz, merdiven yoksa sıra yok, bekleme 35 metrede.
- Kazıklar (`spr_spike_group_a`, `spr_spike_a`) bütün sahnelerde `spr_empty` olur.
- Turnuva: arena ustasındaki eski seçenek 16 kişilik dövüşü açıyordu, artık yol gösterir (`str_coop_v46_tourney_how`). Tur başında henüz doğmamış oyuncu 20 saniye ayakta sayılır.
- Lorda asker ve esir verme (`coop_give_roster`, `mnu_coop_give`) ve zindan, garnizonun Native birlik penceresini kullanır. Yeni mesaj yok: 224 ve 120, `center` yerine lordun birliği. Sunucu yalnız konuştuğu lorda ve yalnız verme yönünde kabul eder.
- Sosyal sahneden çıkan oyuncunun ajanı `agent_fade_out` ile silinir (`coop_btl_visitor_gone`), motorun bıraktığı cesetler saniyede bir temizlenir (`coop_btl_no_corpses`, yalnız barış sahneleri, arena dövüşü sürerken değil).
- Vekil: `coop_own_minister` her oyuncu krallığına ayrı kişi verir (hızlı savaş kahramanları, 11 kişi). Eski dünyalar açılışta düzelir. Başkasının vekili konuşmaz. Yer verme ve yeri kendine alma artık her vekille olur (Native'den bilerek farklı).
- Salondaki kıyafetler kampanyadan gelir (`coop_scene_people`). Eskiden sahne sunucusu yalnız modülün başlangıç eşyalarını biliyordu, 38 leydinin elbisesi yoktu.

## v49 (2026-12-23, oyunda denenmedi)

- Turnuva ve arena: dövüşçülere `agent_set_no_death_knock_down_only` veriliyordu. Native bunu yalnız eğitim alanında kullanır, düşen kalkar. v18'den beri arenada, v41'den beri turnuvada kimse gerçekten yenilemiyordu (23 Aralık 21.42 kaydı: üç oyuncu da ilk turda elendi). Kaldırıldı.
- Dövüşmeyen herkes tribünde: ziyaretçi 50, usta 52 numaralı giriş (Native; 22 arenanın hepsinde var). `slot_player_coop_ar_out` 2 = tribünde. `coop_ar_stand_tick` düşeni 3 saniye sonra oraya koyar ve takım 7 yapar, yoksa NPC'ler ona saldırır.
- `coop_ar_blow`: dövüş sırasında yalnız dövüşenlerin vuruşu sayılır, turnuvada takım arkadaşına zarar yok.
- Turun atları tur bitince gider (`coop_ar_gone`, `coop_ar_strays`). Turnuvada giydirilen sıradan askerin kendi eşyası geri konur, aynı sunucuda sonra savaş oynanıyor.
- Arenada düello: oyuncuya F, kendi ya da arena silahları, 30 saniye içinde cevap. `$g_coop_ar_state` 5, yerler 56 ve 58 (Native mt_arena_challenge_fight). En çok 5 dakika. Bahis yok.
- Huruç seçeneği kaldırıldı (istek). Satır duruyor, koşulu hiç tutmaz. Süren kuşatmaya sonradan giren savunucu zaten surların dışında, kuşatanın arkasında başlar.
- Dünya kuralı: "Düşünce askerle devam": kapalı, rastgele, zayıf, orta, güçlü (`$g_coop_btl_as_soldier`, seçim o an sahadaki askerlerin seviyesine göre). Eski dünyalarda rastgele sayılır.
- Tab kaçış değil. Meydan savaşından Tab ile çıkan karşılaşma ekranına düşer: saldır, askerleri gönder ya da teslim ol. "Ayrıl" ve "geri çekil" satırları o turda yoktur (`slot_party_coop_fled_hard`). Arkadaşları hâlâ dövüşüyorsa `coop_fled` menüsü açılır: geri dön ya da teslim ol (`coop_fled_set`, `coop_fled_tick`). Savaş onsuz kazanılırsa serbest kalır. Kuşatmada saldıran kampına döner, düello, talim, haydut ini ve oyuncuya karşı savaş dışarıda.
- Lord kuralı 3 "Çağırdıkların", yeni dünyalarda varsayılan: oyuncunun yanına yalnız ona eşlik eden lord katılır. Eski dünyalar kayıtlı kuralını korur.
- Oyuncu kralın krallığına kendiliğinden geçen lord `slto_inactive` olur, kralın salonunda bekler (`coop_lord_hall`), Native konuşmasıyla kabul ya da reddedilir. Native bunu `trp_player` ile karşılaştırdığı için oyuncu krallıklarında hiç çalışmıyordu.
- Kuşatılan yerin kapısı kapalı (`coop_gate_shut`): şehir, kale, gizli giriş. NPC lordlar da kuşatılan yere girip savunana eklenmez. Süren kuşatmada savunmaya katılan dışarıda, kuşatanın 90 m gerisinde doğar. Kuşatmadan önce içeride olan surlarda (`@p{n}_in`).
- Dil: Portekizce seçilince oyunun dili "en" yazılır, eskiden önceki dil kalıyordu.
- Dil: `coop_world_names` dünya açılırken ilk kalenin adından kaydın dilini bulur. Ev sahibinin dilinden farklıysa birlik, yer, lord ve leydi adlarını çevirir.

## v50 (2026-12-23, oyunda denenmedi)

- Haritada iki oyuncunun takası hiç açılmıyordu (23 Aralık 23.38 kaydı, v41'den beri). Pencereyi istemcide `coop_client_table_tick` açar, o da yalnız `S2C_CENTER_POLL` gelince çalışır. Sunucu bu iletiyi masada oturan oyuncuya yollamıyordu. Şehirde, savaş ganimetinde ve zindanda bu yüzden fark edilmedi.
- Masa açıkken aynı iki birlik yeniden konuşma açmaz.
- README'lere ilk açılış ve eski sürümden geçiş adımları eklendi.
- Herkesin saati sunucununkiyle aynı: her istemci zamanı kendi sayıyordu, pencere ve savaş arkasında duruyordu. Kampanya sunucusu saniyede bir `get_campaign_time` değerini yollar (`coop_clock_send`), istemci 3 kampanya dakikasından fazla farkı `set_campaign_time` ile düzeltir. Takas penceresi gibi oyunda denenmedi.
- Takas masasında üstte takılı zırh, silah ve at da verilir, adının yanında "(üstünde)" yazar. Alan çantasına alır.
- Dükkânda geri çevrilen alışverişte (başkası aynı malı önce aldıysa) aynı pencerede giyilenler artık üstte kalır.

## v51 (2026-12-24, oyunda denenmedi)

- Savaş başı: motor her oyuncu numarasının son emrini saklıyor. Oyuncu o savaşta bir şey söylemeden önce sınıfların bir kısmı "dur", bir kısmı "hücum" olabiliyordu. `coop_btl_first_order` söylenmemiş her sınıfa hücum verir (doğuşta ve ilk 6 saniye, `coop_first_order_ms`). Oyuncunun askerleri lordların 2 saniyelik taktik beklemesine katılmaz.
- Terfinin geri gitmesi (24 Aralık kaydı: sunucuda hiç `TERFI_RED` yok, istek gelmemiş). (1) Harita, P penceresi bildirildikten sonra 3 kareden fazla çizerse pencereyi kapanmış sayıyordu, terfiler yollanmıyordu. `coop_client_party_late` bunları sonradan yakalar, yalnız terfi yollar, eksilen adamı asla kovmaz. (2) Yolda olan eski `S2C_PARTY_SYNC` yeni terfiyi geri alıyordu. Gönderimden sonra 1,2 saniye (`coop_party_quiet_ms`) gelen eski liste kullanılmaz, sonra birlik yeniden istenir. Hangisinin yaşandığı kayıttan belli değil. Artık yapılan terfi de `TERFI` satırıyla yazılır.
- Tab ile kaçış: haritayı yavaş yükleyen (12 saniye) oyuncu kurtuluyordu. Bağlanırken birliği birkaç birim kayıyor, birlik onarımı da bekleyen düşmanı serbest bırakıyordu. `coop_back_near` onu düşmanın yanında tutar, `coop_party_sweep` bekleyen düşmana dokunmaz (`coop_back_awaits`). Ekran yine açılmazsa nedeni `SAVASTAN_DONUS yok` satırındadır.
- Her savaşın sonunda sahne sunucusu bir satır yazar: `SAVAS_SONU` (kalan askerler, oyuncu sayısı, süre).

## v52 (2026-12-24, oyunda denenmedi)

Yalnız asker yükseltme. v51 düzeltmesi eksikti (ChatGPT incelemesi buldu, simülasyonla doğrulandı).

- Eski liste terfiyi geri alıyordu: v51 koruması yalnız P penceresi açıkken çalışıyordu. Artık istemcinin her birlik isteği numaralıdır, sunucu listesinde son yanıtladığı numarayı taşır. İstemci, beklediği numara gelene kadar öteki listeleri kullanmaz: pencere açıkken, kapandıktan sonra ve geç algılanan pencerede. 5 saniye yanıt gelmezse yeniden ister (`coop_party_reply_ms`).
- Geç algılanan pencerede terfiyle birlikte asker gönderilince hiçbiri yollanmıyordu. Artık ikisi de gider. Terfi yoksa eksilen asker yine yollanmaz.
- Aynı üst askere dönüşen iki türden biri terfi edip öteki gönderilince yanlış asker seçilebiliyordu. Harcanan para hangisinin terfi ettiğini söyler (`coop_roster_fit`). Fiyatları eşitse ayırt edilemez.
