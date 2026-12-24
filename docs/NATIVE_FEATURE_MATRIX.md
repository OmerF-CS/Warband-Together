# Native kampanya özellik matrisi · v25 envanteri

Tarih 19 Aralık 2026. Kaynak v25 çalışma ağacı. Betikle çıkarıldı, kod değiştirilmedi. Önceki v24 matrisi `build/native-matrix-20261219/NATIVE_FEATURE_MATRIX.md` içinde.

**Kısaltmalar:** CS `module_coop_scripts.py`, CD `module_coop_dialogs.py`, CP `module_coop_presentations.py`, CM `module_coop_mission_templates.py`, CC `module_coop_constants.py`, GM `module_game_menus.py`, NS `module_scripts.py`, ST `module_simple_triggers.py`, TR `module_triggers.py`, MT `module_mission_templates.py`, PR `module_presentations.py`.

**İşaretler:** SİL özel kod kalkacak. NATIVE'E BAĞLA Native menü, pencere veya script çalışacak, özel kopya test sonrası silinecek. KALSIN Native karşılığı yok veya altyapı. Kanıtı yalnız kod okuması olan satır canlı doğrulama sayılmaz. "doğrulanmadı" açık kalan noktadır.

**Silme kuralı:** Script, menü, sunum ve global sırası korunmalı. SİL, gövdeyi boşaltıp adı ve sırayı yerinde bırakmak demektir.

## 1. Sayılar

| Tür | Adet | Not |
| --- | --- | --- |
| Elle yazılmış `coop_` / `nr_` script | 390 | 21 tanesi `nr_`. KALSIN 150, NATIVE'E BAĞLA 188, SİL 52 |
| Derlemede üretilen diyalog scripti | 3618 | `coop_dc` 1285, `coop_dk` 874, `coop_dn` 872, `coop_do` 474, `coop_dx` 113 |
| Özel menü | 18 | `mnu_coop_*` |
| Özel sunum | 10 | `prsnt_coop_*` |
| Özel görev şablonu | 1 | `mt_coop_battle` CM:16, 16 tetik |
| Ağ mesajı sabiti | 86 | CC içinde 100-254 arası |
| Çalışmayan özel kod | 42 + 14 | Hiç erişilemeyen + yalnız kendini yeniden açan (bkz. 5) |

`module_scripts.py` içindeki üç `coop_` scripti (NS:50533, 50550, 50567) ve `prsnt_coop_assign_drop_to_group_member` Native Invasion moduna ait. Projeye dahil değil, dokunulmamalı.

### Mimari sınır

Oyuncu normal Warband görünümünü görür. Sunucuyla yalnız kısa girdi ve sonuç konuşulur. NATIVE'E BAĞLA kararı koda göre iki ayrı anlama gelir.

| Alan | İstemci | Sunucu | Kodlar |
| --- | --- | --- | --- |
| Envanter, dükkân, parti, karakter, garnizon | Native pencere açılır, kapanınca sonuç gider | Sonucu kendi verisiyle doğrular, kaydeder, gerçek hali döner | C6, D1-D4 |
| Diyalog, köy, şehir, kale, karşılaşma, görev, kamp, savaş sonu | Yalnız seçimi gönderir, yazıyı ve sonucu gösterir | Native kodu oyuncu adına çalıştırır | A4, B1, B2, C1-C5, C7, E4, E5, F1, G1 |
| 3B savaş ve sahne | Motorun kendi oynanışı | Savaş sunucusu, sonuç kampanyaya | A3, E1-E3 |
| Zamanla işleyen dünya (yemek, maaş, moral) | Yalnız sonucu görür | Tetik oyuncu başına çalışır | F2, F3 |

Menüler için diyalog köprüsüne (B1) benzer bir menü köprüsü henüz yok. C1-C5, E4 ve F1 buna bağlı yeni iştir. Native menü penceresinin sunucudan gelen metin ve seçeneklerle doldurulması doğrulanmadı.

## 2. Özellikler

| Kod | Özellik | Karar | Native karşılığı | Co-op yeri | Risk | Bağımlılık |
| --- | --- | --- | --- | --- | --- | --- |
| A1 | Oturum, kimlik, sahiplik, protokol | **KALSIN** | Yok | `coop_client_on_message` CS:975, `coop_server_on_message` CS:767, `prsnt_coop_loading` CP:671 | Kayıttaki slot numaraları değişmemeli. Sahiplik denetimi bütün C2S yolunun kapısı. | Her şey |
| A2 | Kayıt ve yığın XP koruması | **KALSIN** | `auto_save` motor işlemi | `coop_saved_party_xp` CS:14460, `coop_server_session_checkpoint` CS:11946 | Her kayıt ana döngüyü yaklaşık 200-300 ms durduruyor (18.12 ve 19.12 günlükleri). | A1 |
| A3 | Sunucular arası IPC ve savaş oturumu | **KALSIN** | Yok | `coop_server_session_event` CS:12152, `coop_server_battle_ready` CS:7156 | SQLite yalnız iletişim için. Sonuç onayı kayıttan sonra verilmeli. | A1, A2, `battle_ipc.lua` |
| A4 | Context swap | **KALSIN** | `player_join_faction` NS:31373, `change_player_honor` NS:24778 vb. aynen çağrılır | `coop_ctx_save_and_diff` CS:11258, `coop_alloc_player_kingdom` CS:11175 | 10 global taşınıyor, menüler için yetmez (bkz. 4). Aynı anda tek bağlam açılabiliyor. | A1, bütün bağlanacak menüler |
| A5 | Durum eşitleme (parti, karakter, dünya) | **KALSIN** | Yok | `coop_client_recv_char_sync` CS:10459, `coop_server_send_world_fiefs` CS:10853 | 204 istemci partisini silip baştan kuruyor. Native pencere açıkken gelirse ekranı bozar, bu yüzden `$nr_window` denetimi var. | A1, A4 |
| B1 | Native diyalog köprüsü (3618 üretilmiş script dahil) | **KALSIN** | `module_dialogs.py` 2773 satır, 12 satır dışarıda | `coop_dlg_map_choose` CD:1382, `coop_dlg_map_start` CD:1276, `prsnt_coop_dialog` CP:395 | Örnek alınacak yapı. `$g_coop_dlg_want_attack` ve `$g_leave_encounter` sonucu özel menüye düşüyor. | A4, A3 |
| B2 | Evlilik ve nikâh | **NATIVE'E BAĞLA** | `courtship_event_bride_marry_groom` NS:41699, `mt_wedding` MT:4383 | `coop_server_complete_wedding` CS:11400, `cf_coop_lady_available` CS:11378 | Düğün sahnesi atlanıyor, sonucu `coop_server_complete_wedding` yazıyor. Görev sonucu eşleşmesi doğrulanmadı. | B1 |
| C1 | Yerleşim menüsüne giriş, çıkış ve gönüllü | **NATIVE'E BAĞLA** | `mnu_village` GM:7339, `mnu_town` GM:8515, `mnu_castle_outside` GM:5497, `mnu_recruit_volunteers` GM:7720, `village_recruit_volunteers_recruit` NS:34072 | `coop_server_center_leave` CS:2081, `coop_client_mirror_to_native` CS:2186 | Menü bugün istemcide çalışıyor, sunucu farkı sonradan doğruluyor. Kod sunucuya taşınacak, istemci yalnız seçim yollayacak. `change_screen_*`, `jump_to_scene`, `rest_for_hours*` ayrıca istemciye iletilmeli. | A4, A5, D1 |
| C2 | Köy yağması, zorla erzak, sığır, köy kurtarma | **NATIVE'E BAĞLA** | `mnu_village_hostile_action` GM:7670, `mnu_village_take_food_confirm` GM:8182, `mnu_village_steal_cattle_confirm` GM:8107, `mnu_village_start_attack` GM:8262, `mnu_village_infest_bandits_result` GM:7813, `village_set_state` NS:22137 | `coop_server_raid_village` CS:10677, `coop_server_rescue_village` CS:17537 | Ortak `fac_player_supporters_faction` ilişkisini yazıyor (CS:10737, 10775, 10806). Ganimet ve onur Native hesabından ayrı. | C1, C4, E1 |
| C3 | Kuşatma hazırlığı | **NATIVE'E BAĞLA** | `mnu_castle_besiege` GM:5949, `mnu_construct_ladders` GM:6316, `mnu_construct_siege_tower` GM:6358, `mt_castle_attack_walls_ladder` MT:3042 | `coop_server_siege_center` CS:10823, `cf_coop_siege_target` CS:15163 | Süre formülü özel (14 - Mühendislik). Kule ve içeri taarruz aşamaları yok. Canlı denenmedi. | C1, E1 |
| C4 | Harita karşılaşması ve parti kilidi | **NATIVE'E BAĞLA** | `game_event_party_encounter` NS:2957, `mnu_simple_encounter` GM:3740, `mnu_pre_join` GM:4970, `mnu_join_battle` GM:5009 | `coop_party_encounter` CS:1327, `coop_server_v20_1_tick` CS:10115, `prsnt_coop_battle_join` CP:156 | Kilidin beş ayrı sebebi var, hiçbiri günlüğe yazılmıyor. Native menü `encountered_party_is_attacker` ister. | A4, B1, E1 |
| C5 | Bina ve işletme teklifleri | **NATIVE'E BAĞLA** | `mnu_center_manage` GM:7902, `mnu_center_improve` GM:7999, `get_improvement_details` NS:33961, `process_player_enterprise` NS:46485, `mnu_town` içindeki işletme akışı | `coop_server_market_quote` CS:12777, `coop_client_market_quote` CS:13143, `mnu_coop_project_offer` GM:15308 | Native şehir başına tek işletme tutar (`slot_center_player_enterprise`), co-op oyuncu başına slot kullanıyor. Eski işletme kayıtları korunmalı. | C1, A2 |
| C6 | Garnizon | **NATIVE'E BAĞLA** | `change_screen_exchange_with_party`, `mnu_castle_outside` GM:5497 içindeki `castle_station_troops` | `coop_server_garrison_sync` CS:11529, `coop_server_send_garrison_roster` CS:14820, `mnu_coop_garrison` GM:15693 | İki yol var: Native pencere (120) ve `mnu_coop_garrison` (134). Pencere her durumda açılırsa 134 silinir. | C1, D3 |
| C7 | Kervan ticareti | **NATIVE'E BAĞLA** | `module_dialogs.py` kervan satırları ve `change_screen_trade` | `coop_server_open_caravan_trade` CS:11668 | İstemci 225 gelince yalnız "unavailable" yazıyor (CS:1270). Sunucu yolu yarım. | D2, C4 |
| D1 | Envanter yerleşimi (tek kayıt yolu olacak) | **NATIVE'E BAĞLA** | I penceresi (motorun kendi ekranı) | `coop_server_trade` CS:2755, `coop_client_recv_inventory` CS:2933 | 103 bütün yerleşimi yolluyor, tek uyuşmazlık tümünü reddediyor (CS:12383). | A2, A5 |
| D2 | Dükkân ve pazar | **NATIVE'E BAĞLA** | `mnu_town_trade` GM:11037, `change_screen_trade`, `game_get_item_buy_price_factor` NS:3752 | `cf_coop_market_plan_basket` CS:15591, `coop_server_market_basket` CS:15461 | Pencere zaten Native. Farkı çıkaran `nr_*` zinciri kuşanmayı kaybediyor. Sunucu fiyatı kendi hesaplıyor, bu kalmalı. | D1, A2 |
| D3 | Parti penceresi, terfi, asker bırakma | **NATIVE'E BAĞLA** | P penceresi (motor), `game_get_upgrade_cost` NS:4247 | `nr_personal_finish` CS:16961, `coop_server_party_upgrade` CS:10583 | Değişiklik pencere kapanınca farktan tahmin ediliyor. Aynı hedefe birden çok kaynaktan terfi olursa tümü geçersiz sayılıyor. | D1, A5 |
| D4 | Karakter penceresi, puan harcama | **NATIVE'E BAĞLA** | C penceresi (motor) | `cf_coop_spend_progress_point` CS:14092, `nr_stats` CS:16898 | Puanlar tek tek yollanıyor (131). Pencere açıkken gelen 221 atlanıyor. | D1, A5 |
| E1 | Savaş başlatma, katılma, sahne açma | **KALSIN** | `mnu_order_attack_begin` GM:4112, `mnu_join_battle` GM:5009 yalnız karar aşaması için | `coop_server_enter_scene_do` CS:4154, `coop_server_battle_pack_party` CS:3302 | `slot_battle_meta_*` savaş verisi ilk altı oyuncu partisinin slotlarında tutuluyor. | A3, C4 |
| E2 | Savaş sunucusu: doğma, dalga, görünüm, HUD | **KALSIN** | `mt_lead_charge` MT:2215 tek oyunculu, birebir çalışmaz | `coop_btl_spawn_player` CS:5749, `coop_btl_spawn_wave` CS:6130 | Native şablonlar `main_party` ve `trp_player` ister. | A3 |
| E3 | Birlik emirleri | **NATIVE'E BAĞLA** | `common_battle_order_panel` MT:953, `prsnt_battle` PR:9796, motorun F1-F6 emirleri | `coop_btl_apply_player_order` CS:6478, `coop_btl_on_player_order` CS:6312 | Paket 2: Native tuşlar açık, özel sistem `native_orders=0` ile seçilir. Native emirlerin savaş sunucusunda çalıştığı doğrulanmadı. | E2, `agent_set_group` ataması |
| E4 | Savaş sonu: ödül, ganimet, esir, kayıp | **NATIVE'E BAĞLA** | `mnu_total_victory` GM:4433, `mnu_total_defeat` GM:4819, `mnu_battle_debrief` GM:4292, `party_calculate_loot` NS:15120, `party_give_xp_and_gold` NS:15250 | `coop_server_battle_finish` CS:4603, `coop_claim_reward_rows` CS:13970, `mnu_coop_post_battle` GM:15197 | Paket 2: yenilgi ve çekilme ekranı eklendi, oyunda denenmedi. Esaret ve eşya kaybı hâlâ yok, kullanıcı kararı bekliyor. Ödül çift verilmemeli. | A3, C4, D1 |
| E5 | Arena, turnuva | **NATIVE'E BAĞLA** | `mnu_town_tournament` GM:10064, `mnu_tournament_bet` GM:10281, `fill_tournament_participants_troop` NS:35293, `mt_arena_melee_fight` MT:3919 | `coop_ar_start` CS:8913, `coop_ar_open_master_dlg` CS:8008 | Tur ve ödül kuralı özel, bahis yok. Çok oyunculu dövüş kısmı savaş sunucusunda kalmalı. Ne kadarının bağlanacağı doğrulanmadı. | C1, E2 |
| E6 | 3B sahnede hızlı NPC paneli | **SİL** | Diyalog köprüsü (B1). Han işleri `module_dialogs.py` içinde | `coop_server_center_do` CS:7700, `coop_btl_npc_use` CS:7924, `prsnt_coop_npc_panel` CP:282 | Arena görevlisi (rol 6) ve diyalog gelmezse yedek olarak hâlâ kullanılıyor. Önce B1 ve E5 tamamlanmalı. | B1, E5 |
| F1 | Kamp: kitap, esir katma, sancak | **NATIVE'E BAĞLA** | `mnu_camp` GM:2997, `mnu_camp_action` GM:3248, `mnu_camp_action_read_book` GM:3399, `mnu_camp_recruit_prisoners` GM:3303, `prsnt_banner_selection` PR:8631 | `coop_server_camp_action` CS:9970, `coop_recruit_prisoners` CS:14312, `mnu_coop_camp` GM:14961 | İstemci menüsü + 111. Kitap okuma Native tetiği kapalı (ST `_COOP_SP_ONLY_ST` 79), yerine CS:14427 çalışıyor. | A4, C1 |
| F2 | Erzak, moral, eğitim, firar, dinlenme | **NATIVE'E BAĞLA** | ST:2429 yemek tetiği, `get_player_party_morale_values` NS:24865, `consume_food` NS:30999, `rest_for_hours` | `coop_party_provisions` CS:14510, `coop_daily_party_training` CS:14623 | Native tetikler `p_main_party` üzerinde çalışıyor, oyuncu başına döngü gerekir. Formüller Native ile birebir mi doğrulanmadı. | A4 |
| F3 | Haftalık bütçe, maaş, vergi | **NATIVE'E BAĞLA** | `game_get_total_wage` NS:4171, `calculate_player_faction_wage` NS:21342, `prsnt_budget_report` PR:12358 | `coop_server_weekly_budget_tick` CS:11694, `coop_party_native_wages` CS:12356 | Rapor tek satır mesaj. Çevrimdışı sahipler de hesaplanıyor, bu davranış korunmalı. | A4, C5 |
| F4 | Karakter oluşturma | **KALSIN** | `mnu_start_game_1` GM:927, `mnu_choose_skill` GM:1354, `mnu_start_phase_2` GM:55 zaten kullanılıyor | `coop_server_char_create` CS:7221, `coop_client_send_char` CS:7340, `prsnt_coop_char_name` CP:239 | Native `begin_adventuring` etkileri derlemede kopyalanıyor (CS:23). | A1 |
| F5 | Hile ve geliştirici menüsü | **KALSIN** | Yok | `coop_server_test_action` CS:16365, `nr_capture_cheat` CS:17168, `mnu_coop_developer` GM:15773 | Her istemcide `$cheat_mode` 1 yapılıyor (CS:985), sunucu 13/14/15 isteğini yetki sormadan kabul ediyor (CS:9986). Açık sürümden önce kapatılmalı. | D1-D4 |
| G1 | Krallık adı | **NATIVE'E BAĞLA** | `prsnt_name_kingdom` PR:8587 | `coop_server_rename_kingdom` CS:11787 | Sunucu tarafı hazır, istemciden gönderen yok. Bu yüzden bugün çalışmıyor. | A4 |
| G2 | Oyuncular arası takas ve hediye | **SİL** | Yok | `cf_coop_peer_trade_commit` CS:13687, `coop_server_peer_trade_offer` CS:13607, `mnu_coop_peer_trade` GM:15412 | Menüsünü açan yok. Native karşılığı olmadığı için istenirse ayrı karar gerekir. | D1 |
| G3 | PvP eylemi ve menüsü | **SİL** | Yok | `coop_server_pvp_action` CS:11820 | İstemciden gönderen yok. `cf_coop_peer_trade_pair` savaş başlatmada da kullanılıyor (CS:3559), silinmemeli. | E1 |
| G4 | Eski özel merkez paneli | **SİL** | `mnu_village` GM:7339, `mnu_town` GM:8515 | `coop_server_center_action` CS:473, `coop_server_send_center_menu` CS:349, `prsnt_coop_center_menu` CP:39 | Yalnız kendi içinde dönüyor. | Yok |
| G5 | Hızlı han menüsü | **SİL** | Diyalog köprüsü (B1) | `coop_server_tavern_action` CS:7429, `coop_server_send_tavern_info` CS:7370, `mnu_coop_tavern` GM:14888 | Menüyü açan script çağrılmıyor. | Yok |
| G6 | Eski envanter, karakter, parti, terfi ekranları | **SİL** | Native I, C, P pencereleri (NS:51046 yönlendirmesi) | `cf_coop_equip_swap` CS:14196, `coop_client_inventory_select` CS:16185, `mnu_coop_equipment` GM:15582, `prsnt_coop_inventory` CP:1139 | Yalnız kendi kendini yeniden açıyor. Testlerde hâlâ kullanılıyorlar. | D1, D3, D4 |
| G7 | Eski pazar tahtası ve tek kalem mal menüsü | **SİL** | `mnu_town_trade` GM:11037 | `coop_client_market_basket_toggle` CS:16019, `coop_market_goods_price` CS:12692, `mnu_coop_goods_market` GM:15246, `prsnt_coop_market_board` CP:804 | `prsnt_coop_market_board` hiç açılmıyor. Mal menüsünü açan `buy/sell` isteği yok. | D2 |
| G8 | Emekli saplamalar ve kullanılmayan yardımcılar | **SİL** | Yok | `cf_coop_accept_req` CS:11316, `coop_btl_notify_tactical_order` CS:9562 | ID sırası için kayıt yeri kalmalı. | Yok |

"Co-op yeri" sütunu grubun en büyük parçalarını gösterir. Tam liste Ek A'da.

### Görev şablonu tetikleri · `mt_coop_battle`

| Satır | Tetik | Karar |
| --- | --- | --- |
| CM:22 | Görev öncesi slot kurulumu | KALSIN |
| CM:30 | Görev başı. CM:40-45 Native emir tuşlarını kapatıyor | KALSIN, tuş kapatma E3 ile SİL |
| CM:52 | Oyuncu katılımı, 9 bölük emir slotu | KALSIN, emir slotları E3 ile SİL |
| CM:128 | Oyuncu çıkışı, botları bırakma | KALSIN |
| CM:142 | Ajan doğması, sancak | KALSIN |
| CM:162 | Dost ateşi ve NPC koruması | KALSIN |
| CM:208 | Ölüm ve yaralanma sayımı | KALSIN |
| CM:217 | IPC yoklama (her kare) | KALSIN |
| CM:223 | Doğmamış oyuncu denetimi | KALSIN |
| CM:234 | Emir yenileme, ekipman denetimi, arena | Emir kısmı E3, arena kısmı E5 |
| CM:243 | Takviye dalgası | KALSIN |
| CM:249 | Savaş bitiş denetimi | KALSIN, E4 ile tek dönüş yolu |
| CM:255 | İstemci F1-F6 okuması | E3 ile SİL |
| CM:262 | F ile NPC | E6 |
| CM:270 | Diyalog yenileme | KALSIN |
| CM:277 | Tab ile çekilme, çift basış | E4, Native `mnu_encounter_retreat_confirm` GM:4042 |

### Native dosyalarına eklenen kancalar

| Yer | İş | Karar |
| --- | --- | --- |
| GM:14523-14886 | Derlemede bütün menüleri sarar. Dükkân, bina, sahne, yağma, kuşatma, garnizon ve dinlenme seçeneklerini mesaja çevirir | NATIVE'E BAĞLA (C1-C6). Köy denemesinde yalnız `village` ailesi çıkarılır |
| GM:14913-14957 | Karakter menüleri | KALSIN (F4) |
| NS:2959, 3087 | Karşılaşma ve otomatik savaş kancası | NATIVE'E BAĞLA (C4) |
| NS:3756, 3807 | Dükkân fiyat çarpanı | NATIVE'E BAĞLA (D2) |
| NS:34084 | Gönüllü toplama bildirimi | NATIVE'E BAĞLA (C1) |
| NS:31741, 40903 | Görev sahipliği, evlilik | KALSIN (B1, B2) |
| NS:50957, 50979, 51009, 51046, 51143 | WSE2 motor geri çağrıları | KALSIN |
| ST:4215-4228 | 14 Native tetiği co-op'ta kapatır, kalanları yalnız sunucuda çalıştırır | KALSIN, kapalı olanlar F2 ve F1 ile yeniden açılır |
| ST:4231-4304 | 13 co-op tetiği | KALSIN, yemek, günlük, dinlenme, okuma ve bütçe tetikleri F1-F3 ile kalkar |
| TR:1554-1560, ST:4271-4275 | Aynı `coop_client_on_window_opened` hem TR'de (0,3 sn) hem ST'de (0,25 sn) çalışıyor | Biri SİL |

## 3. Ağ mesajları

Yön sunucu ve istemci satırlarından çıkarıldı. "Yok" o tarafta çalışan kod bulunmadığını gösterir. Kararlar 2. bölümdeki koda bağlıdır.

| No | Sabit | Gönderen | Alan | Kod |
| --- | --- | --- | --- | --- |
| 100 | `c2s_hello` CC:220 | CS:1015 | CS:778 | A1 |
| 101 | `c2s_center_action` CC:221 | CP:129 (ölü) | CS:890 | G4 |
| 102 | `c2s_center_leave` CC:222 | CS:2368 | CS:867 | C1 |
| 103 | `c2s_trade` CC:224 | CS:3116 | CS:834 | D1 |
| 104 | `c2s_recruit` CC:223 | CS:2623 | CS:864 | C1 |
| 105 | `c2s_attack` CC:225 | Yok | CS:870 | G8 |
| 106 | `c2s_char_create` CC:227 | CS:7358 | CS:831 | F4 |
| 107 | `c2s_tavern` CC:228 | CS:7595 (ölü) | CS:828 | G5 |
| 108 | `c2s_join_battle` CC:226 | CP:216, CP:223 | CS:884 | E1 |
| 109 | `c2s_enter_scene` CC:229 | CS:4133 | CS:887 | E1 |
| 110 | `c2s_map_dlg_pick` CC:523 | CS:9624 | CS:895 | B1 |
| 111 | `c2s_camp_action` CC:524 | GM:14971, GM:15021 +18 | CS:898 | F1 |
| 112 | `c2s_raid_village` CC:525 | GM:14692, GM:14709 +2 | CS:910 | C2 |
| 113 | `c2s_siege_center` CC:526 | GM:14774 | CS:913 | C3 |
| 114 | `c2s_tourn_reg` CC:538 | GM:14876 | CS:901 | E5 |
| 115 | `c2s_char_sync` CC:541 | Yok | CS:904 | G8 |
| 116 | `c2s_party_upgrade` CC:542 | CS:16295, CS:17149 | CS:907 | D3 |
| 117 | `c2s_post_battle_pris` CC:638 | Yok | CS:916 | G8 |
| 118 | `c2s_post_battle_loot` CC:639 | Yok | CS:919 | G8 |
| 119 | `c2s_garrison_req` CC:602 | GM:14815 | CS:922 | C6 |
| 120 | `c2s_garrison_sync` CC:603 | CS:11524 | CS:925 | C6 |
| 121 | `c2s_center_improve` CC:627 | Yok | CS:928 | G8 |
| 122 | `c2s_set_banner` CC:628 | CS:11143 | CS:931 | F1 |
| 123 | `c2s_rename_kingdom` CC:629 | Yok | CS:934 | G1 |
| 124 | `c2s_enterprise_buy` CC:630 | Yok | CS:937 | G8 |
| 125 | `c2s_pvp_action` CC:631 | Yok | CS:940 | G3 |
| 126 | `c2s_camp_rest` CC:632 | CS:14930 | CS:943 | F2 |
| 127 | `c2s_post_battle_done` CC:650 | GM:15236 | CS:946 | E4 |
| 128 | `c2s_market_quote` CC:148 | CS:13130 | CS:837 | C5 |
| 129 | `c2s_market_commit` CC:149 | CS:13214 | CS:840 | C5 |
| 130 | `c2s_peer_trade` CC:116 | CS:13820 (ölü) | CS:849 | G2 |
| 131 | `c2s_spend_progress_point` CC:117 | CS:14173 | CS:852 | D4 |
| 132 | `c2s_equip_swap` CC:118 | CS:14306 (ölü) | CS:855 | G6 |
| 133 | `c2s_battle_claim` CC:119 | CS:13912 | CS:858 | E4 |
| 134 | `c2s_garrison_transfer` CC:120 | CS:14920 | CS:861 | C6 |
| 135 | `c2s_market_board` CC:152 | CS:15972 | CS:843 | D2 |
| 136 | `c2s_market_basket` CC:153 | CS:16889 | CS:846 | D2 |
| 200 | `s2c_welcome` CC:240 | CS:15195 | CS:984 | A1 |
| 201 | `s2c_kick` CC:241 | CS:278 | CS:1302 | A1 |
| 202 | `s2c_center_menu` CC:242 | CS:412 (ölü) | CS:1032 | G4 |
| 203 | `s2c_center_close` CC:243 | CS:493 (ölü) | CS:1178 | G4 |
| 204 | `s2c_party_sync` CC:244 | CS:465 | CS:1049 | A5 |
| 205 | `s2c_center_enter` CC:245 | CS:1892 | CS:1149 | C1 |
| 206 | `s2c_center_poll` CC:246 | CS:1939 | CS:1172 | C1 |
| 207 | `s2c_battle_available` CC:249 | CS:3832, CS:3929 +3 | CS:1181 | A3 |
| 208 | `s2c_need_char` CC:248 | CS:804, CS:7302 | CS:1169 | F4 |
| 210 | `s2c_battle_joinable` CC:250 | Yok | Yok | G8 |
| 211 | `s2c_center_update` CC:251 | CS:2542 | CS:1152 | C1 |
| 212 | `s2c_notice` CC:252 | CS:2561 | CS:1161 | A1 |
| 213 | `s2c_inventory` CC:253 | CS:2688 | CS:1155 | D1 |
| 214 | `s2c_center_prices` CC:254 | CS:1819 | CS:1158 | C1 |
| 215 | `s2c_tavern_info` CC:247 | CS:7423 (ölü) | CS:1166 | G5 |
| 216 | `s2c_map_dlg_line` CC:528 | CS:9814, CS:9831 +1 | CS:1223 | B1 |
| 217 | `s2c_map_dlg_opt` CC:529 | CS:9821, CS:17436 +3 | CS:1240 | B1 |
| 218 | `s2c_map_dlg_close` CC:530 | CD:1355, CD:1473 +10 | CS:1254 | B1 |
| 219 | `s2c_camp_info` CC:531 | Yok | Yok | G8 |
| 220 | `s2c_battle_collide` CC:532 | CS:1457, CS:4059 | CS:1210 | C4 |
| 221 | `s2c_char_sync` CC:543 | CS:10454 | CS:1257 | A5 |
| 222 | `s2c_post_battle` CC:640 | CS:11058 | CS:1261 | E4 |
| 223 | `s2c_ctx_delta` CC:572 | CS:11940 | CS:1264 | A4 |
| 224 | `s2c_garrison_open` CC:604 | CS:14881 | CS:1267 | C6 |
| 225 | `s2c_caravan_trade` CC:605 | CS:11687 | CS:1270 | C7 |
| 226 | `s2c_budget_report` CC:633 | CS:11749 | CS:1274 | F3 |
| 227 | `s2c_kingdom_name` CC:634 | CS:11807 (ölü) | CS:1283 | G1 |
| 228 | `s2c_pvp_menu` CC:635 | Yok | CS:1291 | G3 |
| 229 | `s2c_world_fiefs` CC:651 | CS:10888, CS:10914 | CS:1299 | A5 |
| 230 | `btl_s2c_return` CC:257 | CS:5126, CS:8617 +1 | CS:5155 | A3 |
| 231 | `btl_s2c_hud` CC:258 | CS:8416 | CS:5251 | E2 |
| 232 | `btl_c2s_retreat` CC:259 | CM:324 | CS:5100 | E2 |
| 233 | `btl_c2s_order` CC:260 | CS:6800 | CS:5139 | E3 |
| 234 | `btl_c2s_npc_use` CC:416 | CS:8261 | CS:5130 | E6 |
| 235 | `btl_s2c_npc_panel` CC:417 | CS:8001 | CS:5188 | E6 |
| 236 | `btl_c2s_npc_action` CC:418 | CS:8274 | CS:5133 | E6 |
| 237 | `btl_s2c_notice` CC:419 | CS:8213, CS:8334 +4 | CS:5224 | E6 |
| 238 | `btl_s2c_player_look` CC:431 | CS:8395, CS:17694 | CS:5228 | E2 |
| 239 | `btl_s2c_dlg_line` CC:437 | CS:8023, CS:8056 +1 | CS:5204 | B1 |
| 240 | `btl_s2c_dlg_opt` CC:438 | CS:8028, CS:8064 +4 | CS:5207 | B1 |
| 241 | `btl_c2s_dlg_pick` CC:439 | CS:9505 | CS:5136 | B1 |
| 242 | `btl_s2c_dlg_close` CC:440 | CS:8031, CS:8098 +3 | CS:5210 | B1 |
| 243 | `btl_s2c_party_banner` CC:652 | Yok | Yok | G8 |
| 244 | `s2c_world_state` CC:687 | CS:17629 | CS:1296 | A5 |
| 250 | `s2c_market_quote` CC:150 | CS:12926 | CS:1017 | C5 |
| 251 | `s2c_market_result` CC:151 | CS:13105 | CS:1020 | C5 |
| 252 | `s2c_peer_trade` CC:137 | CS:13560 (ölü) | CS:1029 | G2 |
| 253 | `s2c_market_board` CC:154 | CS:15454 | CS:1023 | D2 |
| 254 | `s2c_market_basket_result` CC:155 | CS:15587 | CS:1026 | D2 |

105, 115, 117, 118, 121 ve 124 gibi emekli numaralar başka işe verilmemeli. 101-243 arası bazı numaralar `docs/PROTOCOL.md` içinde hâlâ "planlanan" eski anlamıyla da geçiyor.

### İstemciden gelen isteklerin türü

| Tür | Mesajlar | Karar |
| --- | --- | --- |
| Seçim veya istek | 108, 109, 110, 112, 113, 114, 126, 127, 128, 129, 133, 134, 232, 233, 234, 236, 241 | Uygun. Menü köprüsü gelince 112, 113, 114, 126, 128 ve 129 tek "seçim" mesajında toplanabilir |
| Native pencere sonucu | 103, 106, 116, 119/120, 122, 131, 135/136, 111 içinde 4, 5 ve 7 | Uygun, sunucu doğrulaması kalır |
| İstemcinin hesapladığı dünya farkı | 102: asker azalmasını sunucu istemcinin sayısına göre uyguluyor (CS:2123-2136). 104: gönüllü toplama istemcide yapılıp bildiriliyor. 111 içinde 13 ve 14: altın ve XP miktarını istemci söylüyor (CS:9984) | 102 ve 104 C1 ile kalkar. 13 ve 14 F5 ile kapatılır |

Çalışan mesajlar içinde ilişki, görev, diplomasi veya yoldaş sonucunu doğrudan yazdıran yok. 111/15 geliştirici eylemi bunun dışında (CS:16365). Buna karşılık menülerde hiç bağlanmamış, yalnız istemcide çalışan Native seçenekler var: köyde `collect_taxes_qst`, `train_peasants_against_bandits_qst`, `village_bandits_defeated_accept`, şehirde `join_tournament`, `town_dungeon`, `town_alley`, `town_merchant`, `castle_inspect`, `town_enterprise`, `visit_lady`, `walled_center_move_court`, kalede `approach_gates`, `town_sneak`. Sonuçları sunucuya gitmiyor. Oyuncuya görünüp görünmedikleri doğrulanmadı.

### Araştırma: gerçek diyalog penceresi sunucu metniyle açılabilir mi?

**Kısa cevap: Başlıklara göre mümkün görünüyor, oyunda denenmedi. doğrulanmadı.** Deneme başarısız olursa `prsnt_coop_dialog` CP:395 yerinde kalır.

| Konu | Kanıt | Durum |
| --- | --- | --- |
| Pencereyi haritadan açma | `start_map_conversation` harita ve menüden çağrılabiliyor, WSE2 ile başlangıç durumu ve sunumdan açma parametresi var (`header_operations.py`:1922, 2408) | Kampanya istemcisinde çalıştığı doğrulanmadı |
| Metni dışarıdan alma | Native satırlar zaten yalnız `{s5}` gibi yazmaçla metin basıyor (`module_dialogs.py`:270, 604). `conversation_screen_auto_update_choice` açıklaması metnin dış scriptten gelmesini örnek veriyor (1994) | Ağdan geç gelen metinle doğrulanmadı |
| Değişken sayıda seçenek | `repeat_for_100` ve `store_repeat_object` ile tek satırdan çok seçenek. Köprünün sınırı 20 (CD:43) | Her seçeneğin ayrı metin alması doğrulanmadı |
| Beklerken seçimi kilitleme | `start_conversation_presentation` pencere üstünde sunum açıp seçimi durduruyor (2351) | doğrulanmadı |
| Bugünkü kod | `change_screen_map_conversation` istemcide bilerek kapatılmış (GM:14554), `start_map_conversation` kapatılmamış (GM:4747, 4797, 13624) | Kapatma sebebinin motor sınırı olduğuna dair kayıt yok |
| 3B sahne sunucusu | Kaynak notları çok oyunculu sahnede diyalog sistemi olmadığını söylüyor (CD:4, CS:7365) | Deneme kaydı bulunmadı, doğrulanmadı |
| Dış kaynak | WSE2 forum sayfasında yalnız 1.0.9.7 sürümünde işlemin genişletildiği yazıyor, çok oyunculu kampanyada diyalog konusunda bilgi yok | [Forum](https://forums.taleworlds.com/index.php/topic,384882.0.html) |

Denenecek en küçük yol: `module_dialogs.py` sonuna yalnız gösterim yapan üç satır (NPC metni, tekrarlı oyuncu seçeneği, bekleme). Sonuç bloğu yalnız 110 gönderir, dünya verisi yazmaz. Riskler: yeni satırlar köprü üreticisinin `coop_dc_N` numaralarını ve sonraki script ID'lerini kaydırır, üreticiden dışlanmalı. Pencere açıkken harita zamanı, parti hareketi ve gelen mesajların işlenmesi bilinmiyor. Türkçe uzun metin şimdi parçalı gidiyor (216, 217).

## 4. Oyuncuya özel olması gereken ortak veriler

Bugün ayrılanlar: `coop_ctx_*` içinde 10 global (CC:586-599), yalnız diyalog sırasında 20 global (CD:46) ve 6 bağlam globali (CD:56), 165 geçici diyalog globali, 6 asker slotu (CD:122), köy ilişkisi ve gönüllü payı (CC:675, 678), yoldaş sahibi (CC:412). **Bu ayrım yalnız diyalog köprüsünde çalışıyor.** Menü, tetik ve Native scriptler doğrudan çağrılınca ortak değeri okur ve yazar.

| Veri | Yer | Sonuç | Gerekli iş |
| --- | --- | --- | --- |
| **Globaller: esaret** `$g_player_is_captive` | ST:321, 1212, 1625, 2379, 2429, 3211, 3592, 3671, 4040 | Bir oyuncu için yazılırsa bütün dünya için geçerli olur. Yenilgide esaret bu yüzden bağlanamaz | Context listesine ekle, tetikleri oyuncu döngüsüne al |
| Yağma ve kuşatma `$g_player_raiding_village`, `$g_player_raid_complete`, `$g_player_besiege_town`, `$auto_besiege_town` | ST:37, 321 | İki oyuncu aynı anda yağma veya kuşatma yapamaz | Context listesine ekle |
| Menü akışı `$g_next_menu`, `$auto_enter_town`, `$auto_menu`, `$auto_enter_menu_in_center`, `$g_leave_town`, `$g_mt_mode`, `$g_battle_result`, `$g_enemy_party`, `$g_ally_party`, `$g_last_rest_center`, `$g_town_visit_after_rest`, `$g_improvement_type`, `$g_strength_contribution_of_player` | `mnu_village` ailesi GM:7339-8500 | Menü sunucuda çalışınca oyuncular birbirinin menüsünü değiştirir | Köy denemesinin ilk işi |
| Diyaloğun yazdığı ama ayrılmamış 47 Native global | CD:46-59 | Örnek `$g_leave_encounter`, `$g_center_taken_by_player_faction`, `$supported_pretender`, `$npc_is_quitting`, `$g_invite_faction`, `$encountered_party_hostile` | Tek tek sınıfla. Dünya verisi olanlar ortak kalabilir |
| Mareşallik ve tımar `$g_player_days_as_marshal`, `$g_dont_give_fief_to_player_days`, `$g_dont_give_marshalship_to_player_days`, `$g_player_follow_army_warnings` | ST:3312, 4082 | Tek oyuncu sayacı | Oyuncu slotu |
| Moral ve borç `$g_player_party_morale_modifier_*`, `$g_player_debt_to_party_members` | NS:24865 | Son hesaplanan oyuncunun değeri kalır | Çağrı başına geri yükleme yeterli |
| Tımar talebi `$g_center_to_give_to_player`, `$g_castle_requested_by_player`, `$g_castle_requested_for_troop` | Native menüler | Eşzamanlı fetihte karışır | Context listesine ekle |
| `$cheat_mode` | CS:985 | Her istemcide 1 | F5 |
| **İlişkiler: fraksiyon** `fac_player_faction`, `fac_player_supporters_faction` | CS:3292, 3668, 10708, 10737, 10775, 10806 | Krallıksız oyuncu saldırınca veya yağma yapınca ortak fraksiyona geçiyor, düşmanlığı diğer krallıksız oyuncuları da etkiliyor | Daima `coop_alloc_player_kingdom` fraksiyonu |
| Düşman mı denetimi | `cf_coop_is_hostile_party` CS:3292 | Ortak `fac_player_faction` ilişkisine bakıyor, sonra kişisel ilişki deneniyor (CS:17376) | Yalnız oyuncu fraksiyonuna bak |
| Lord ilişkisi `slot_troop_player_relation` | NS:24519, NS:24424 | Diyalog dışı Native çağrı ortak slotu yazıyor | Aynı slot eşlemesini menü ve tetiklere uygula |
| Yerleşim ilişkisi `slot_center_player_relation` | NS:24578 | Aynı. Co-op'un kişisel yolu CS:17487 | Aynı |
| `slot_town_lord` ile `trp_player` karşılaştırması | 38 basit tetik ve 8 tetik `trp_player`, `p_main_party` veya oyuncu fraksiyonunu kullanıyor | Oyuncunun tımarı Native'e göre oyuncuya ait görünmüyor. Vergi, isyan, garnizon etkileri eksik kalabilir | Her tetik için ayrı karar. doğrulanmadı |
| Köy ve şehir slotları `slot_village_player_can_not_steal_cattle`, `slot_center_coop_force_food_cd` (CC:649), `slot_town_player_odds`, `slot_center_player_enterprise` | CS:10677, NS:46485 | Biri sığır çalınca herkese kapanıyor. Bahis oranı ve Native işletme ortak | Oyuncu başına slot veya bilinçli ortak kural |
| **Görev slotları** | Sahip slotu 60 (CC:460), sürüm 61, son sahip 62 | Aynı Native görevi aynı anda yalnız bir oyuncu alabilir. Bütün `slot_quest_*` hedefleri tek kopya | Kısa vadede tek sahip kuralı kalsın. Gerçek çoklu kopya ayrı tasarım |
| Görev tetikleri | ST:3176 (süre, B1 ile çözülmüş), kalanlar dünya üzerinde | Diyalog dışında biten görevde doğru oyuncuya ödül gittiği doğrulanmadı | Görev ailesi bazında test |
| Savaş verisi `slot_battle_meta_*` | CS:1970, 4611 | İlk altı oyuncu partisinin slotlarında tutuluyor, oyuncu verisi değil ama onun üstünde yaşıyor | Slot çakışması denetimi |

## 5. Çalışmayan özel kod

Yöntem: bütün Native ve co-op kaynakları yüklendi, menü, sunum, tetik, diyalog, motor scripti ve canlı ağ mesajından başlayarak erişilebilirlik çıkarıldı.

| Durum | Parça | Satır |
| --- | --- | --- |
| Hiçbir yerden çağrılmıyor | `prsnt_coop_market_board` CP:804, `coop_count_inv` CS:2721, `coop_count_list` CS:2737, `coop_client_open_tavern` CS:7574, `coop_btl_notify_tactical_order` CS:9562, `coop_btl_scene_ctx_valid` CS:9596, `coop_client_send_char_sync` CS:10576, `cf_coop_accept_req` CS:11316, `coop_market_goods_price` CS:12692, `coop_client_open_character` CS:16244, `coop_client_open_party` CS:16273, `mnu_coop_peer_trade` GM:15411, `mnu_coop_equipment` GM:15581, `mnu_coop_promote` GM:15640 | 689 |
| Yalnız yukarıdakilerden veya göndereni olmayan mesajdan çağrılıyor | `prsnt_coop_center_menu` CP:39, `coop_server_send_center_menu` CS:349, `coop_server_center_action` CS:473, `coop_server_send_tavern_info` CS:7370, `coop_server_tavern_action` CS:7429, `coop_client_tavern_action` CS:7588, `coop_client_recv_tavern_info` CS:7599, `cf_coop_tv_merc_cond` CS:7629, `coop_server_recv_char_sync` CS:10577, `coop_server_recv_post_battle_pris` CS:11107, `coop_server_recv_post_battle_loot` CS:11109, `coop_server_center_improve` CS:11756, `coop_server_rename_kingdom` CS:11787, `coop_server_enterprise_buy` CS:11813, `coop_server_pvp_action` CS:11820, `coop_server_peer_trade_send` CS:13544, `coop_server_peer_trade` CS:13563, `coop_server_peer_trade_offer` CS:13607, `cf_coop_peer_trade_stock` CS:13663, `cf_coop_peer_trade_commit` CS:13687, `coop_client_peer_trade_ui` CS:13758, `coop_client_peer_trade_action` CS:13788, `coop_client_peer_trade_next` CS:13823, `coop_client_market_basket_toggle` CS:16019, `coop_client_market_basket_total` CS:16071, `coop_client_market_basket_selection` CS:16088, `coop_client_market_basket_send` CS:16106, `mnu_coop_tavern` GM:14888 | 1002 |
| Yalnız kendini yeniden açıyor | `prsnt_coop_inventory` CP:1139, `prsnt_coop_character` CP:1455, `prsnt_coop_party` CP:1533, `coop_server_equip_swap` CS:14176, `cf_coop_equip_swap` CS:14196, `coop_client_equip_action` CS:14292, `coop_client_open_inventory` CS:16174, `coop_client_inventory_select` CS:16185, `coop_client_inventory_drop` CS:16222, `coop_client_character_select` CS:16253, `coop_client_party_prisoner_action` CS:16298, `mnu_coop_goods_market` GM:15245, `mnu_coop_progress` GM:15534, `mnu_coop_progress_skills` GM:15555 | 875 |

- Göndereni olmayan C2S: 105, 115, 117, 118, 121, 123, 124, 125. Göndereni ölü menüde olan: 101, 107, 130, 132. Kullanılmayan sabitler: 210, 219, 243. Göndereni olmayan S2C: 228.
- 128 içindeki `buy/sell` dalı yalnız `mnu_coop_goods_market`'ten geliyor. Bu nedenle `cf_coop_market_apply_goods` CS:13027, `cf_coop_market_stock_for_shop` CS:13399 ve `cf_coop_market_transfer` CS:12930 de canlıda çalışmıyor olmalı. doğrulanmadı
- Lua: `battle_send_tactical_order`, `campaign_send_world_sync`, `battle_send_kingdom_req`, `tx_record` yalnız ölü kodda veya hiç kullanılmıyor (`battle_ipc.lua`:797, 808, 819, 871).
- Boş gövdeli: `coop_client_send_post_battle_pris` ve `_loot` (CS:11106, 11108). Menüden hâlâ çağrılıyor ama iş yapmıyor.
- `tools/test_coop_phase_ab.py` bu ekranların bir bölümünü sınıyor. Silme sırasında ilgili testler de kaldırılmalı.

## 6. Bilinen sorunların yeri

| Sorun | Yer | Envanterde bulunan | Durum |
| --- | --- | --- | --- |
| Sunucu çökmesi 18.12 22:35:06 | A2, A3, F2. `coop_server_autosave` CS:289, ardından ST tetikleri | Erişim ihlali, `auto_save` bitip günlük yazıldıktan sonra aynı saniyede. Yığın ana oyun döngüsüne ait görünüyor. 21:30:52 çökmesiyle aynı üst çerçeveleri paylaşıyor (`+0x140046FD1`), o Lua `lua_rawget` içinde. 17.12 23:37 ve 18.12 11:37 çökmelerinin yığın tabanı farklı, başka iş parçacığı gibi. `coop_server_daily_party_tick` CS:14718 de kayıt gibi 24 saatte bir çalışıyor, aynı ana denk gelmiş olabilir. Önceki üç 24 saatlik kayıtta çökme yok. Günlükte betik hatası yok. Bu çökme v24 derlemesinde | Sebep doğrulanmadı |
| Tab kilidi 19.12 13:04:31 | C4, E4. `coop_server_enforce_party_locks` CS:1963 | Beş kilit sebebi var: merkez menüsü 2032, etkileşim 2035, savaş sonu 2038, diyalog 2043, çarpışma beklemesi 2047. Altıncısı aktif savaş 1969. Hiçbiri günlüğe yazılmıyor. Bu olayda savaş #3 kaybedilmiş (kazanan taraf 1), yani savaş sonu kilidi (yalnız zaferde, CS:4888) kod okumasına göre devrede değil. Oyuncuya yenilgi ekranı da gitmiyor. Donmanın sunucu kilidi mi istemci ekranı mı olduğu günlükten ayırt edilemiyor | Sebep doğrulanmadı |
| Aynı aileden üç ayrı kilit açığı (Paket 2 ile düzeltildi, oyunda denenmedi) | CS:4071, 10984, 2046 | 1) Arkadaşı savaşırken Tab ile çekilen oyuncunun partisi savaş bitene kadar haritada sabit kalır (CS:4087 ile 1969). 2) Savaş sonu kilidi yalnız menüdeki "Return to the map" ile açılır, zaman aşımı yok. 3) `slot_party_coop_collide_cd` kayıttan yüklemede sıfırlanmıyor (CS:219-233), eski süre yeni açılışta kilit yapabilir | Koddan görüldü, canlı doğrulanmadı |
| Eşya kuşanma | D1, D2. `nr_close_trade` CS:16715, `coop_validate_inventory_layout` CS:12383 | Yerleşim (103) yalnız alışveriş yoksa gidiyor (CS:16797). Alışveriş varsa CS:16799 eski yerleşimi geri yüklüyor ve sunucuya yalnız 135 gidiyor. Test simülatöründe zırh kuşanıp tahıl alınınca zırh çantaya geri döndü, 103 gitmedi | Paket 1 ile düzeltildi, oyunda denenmedi |
| Emir çakışması (Paket 2: aynı anda tek sistem, varsayılan Native, oyunda denenmedi) | E3. CM:40-45, CS:6680 | Native tuşlar kapatılıp aynı tuşlar `game_key_clicked` ve `key_clicked` ile yeniden okunuyor. Sunucu 1 sn'de bir emri tekrar uyguluyor (CS:6648) | Native emirlerin savaş sunucusunda çalışması doğrulanmadı |
| 5 başarısız test | `tools/test_coop_phase_ab.py` | 89/5 kopyada aynen üretildi. Garnizon (1909): simülatör `party_get_num_prisoners` bilmiyor. Yerleşim (672): test hazırlığı yeni sahiplik koşullarını kurmuyor, kurulunca bu kez `auto_save` desteklenmiyor. `nr_cancel` (2349) ve `nr_price_changed` (2343): beklenti eski davranışa ait. `nr_deltas` (2063): terfi paketi beklenen değerleri taşımıyor | Paket 1 sonrası yalnız garnizon testi başarısız. `nr_deltas` testinde terfiye hazır asker sayısı eksikti |

## 7. Oyuncu sınırı

| Yer | Değer | 8 oyuncu hedefi |
| --- | --- | --- |
| `coop_max_players` CC:13 | 16 | Değişmez. Parti, asker, krallık ve oyuncu başına slot blokları buna bağlı |
| `set_max_players` `module_files/server/campaign.txt` | 16 | Ayardan 8 yazılacak yer |
| `CreateLobby(16)` `golauncher/app.go`:330 | 16 | Aynı ayardan okunmalı |
| `coop_battle_max_slots` CC:353, `battleSlots` `app.go`:17 | 6 | 8 oyuncu ayrı savaşlardaysa 6 sahne yetmeyebilir. doğrulanmadı |
| `iNumPlayersLimit` `server_config.ini` | 250 | İstemciyle aynı kalmalı, sınır için kullanılmaz |

## 8. Önerilen iş sırası

| Sıra | İş | Kodlar | Bitti sayılması için |
| --- | --- | --- | --- |
| 1 | Sunucu çökmesi: kayıt sonrası tetiklere geçici iz günlüğü, varsa `Dumps` dökümü, izole sunucuda tekrar | A2, A3, F2 | Çöken tetik veya işlem adı belli, aynı kayıtla uzun süre çökmesiz |
| 2 | Tab kilidi: kilit sebebini değişince günlüğe yaz, sonra zafer, yenilgi ve Tab için tek dönüş yolu ve zaman aşımı | C4, E4 | Üç sonuçta da oyuncu haritada hareket ediyor, günlükte kilit sebebi var |
| 3a | İki küçük deneme, izole sunucuda: gerçek menü penceresi ve gerçek diyalog penceresi sunucu metniyle açılıyor mu | B1, C1 | Çalışıyor veya çalışmıyor sonucu yazılı |
| 3b | Köy menüsü denemesi: `mnu_village` ve alt menüleri sunucuda oyuncu adına çalışır, istemci yalnız seçim yollar. Önce 4. bölümdeki menü globalleri ayrılır | A4, C1, C2 | İki oyuncu aynı anda farklı köyde, altın, asker ve ilişki karışmıyor, 102 ve 104 köyde kullanılmıyor |
| 4 | Tek envanter kayıt yolu: kuşanma, dükkân, parti, karakter | D1-D4 | Kuşanma ile alışveriş aynı anda doğru kaydediliyor, 5 test yeşil |
| 5 | Savaş sonu Native ekranları, esaret dahil | E4 | Zafer, yenilgi ve çekilme Native menüyle kapanıyor, ödül bir kez |
| 6 | Emirler: önce Native emirlerin savaş sunucusunda çalıştığını deneyen küçük sınama | E3 | Sonuca göre `coop_btl_*order*` silinir veya tek özel sistem kalır |
| 7 | Şehir, kale, karşılaşma, kuşatma, garnizon, bina, kamp | C3-C7, F1 | Köydeki yöntemle menü menü |
| 8 | Erzak, moral, bütçe, arena, kalan ilişkiler | F2, F3, E5, B2, G1 | Oyuncu başına Native hesap |
| 9 | Ölü kodu boşaltma | E6, G2-G8 | ID sırası aynı, testler yeşil |

G2 ile G8 arası bugün çalışmadığı için istenirse 4. adımdan önce de boşaltılabilir.

## Ek A. Script listesi

Satır numaraları CS dosyasındadır, CD ile başlayanlar `module_coop_dialogs.py`. `cf_` öneki korunmuştur.

| Kod | Karar | Scriptler |
| --- | --- | --- |
| A1 | KALSIN | `server_log` 97, `on_game_start` 107, `server_init_diplomacy` 138, `on_savegame_loaded` 197, `kick` 267, `find_party_for_player` 310, `server_player_joined` 557, `server_player_left` 677, `on_message_received` 743, `server_on_message` 767, `client_on_message` 975, `console_command` 1602, `server_telemetry_tick` 1711, `server_notice` 2557, `server_realtime_tick` 8489, `client_map_boot_tick` 9547, `cf_uid_available` 11881, `cf_player_owns_party` 11896, `perf_log` 11995, `perf_return` 12011, `cf_player_can_manage` 14065, `server_welcome` 15184, `server_entry_poll` 15199 |
| A2 | KALSIN | `server_autosave` 289, `server_session_checkpoint` 11946, `cf_economy_checkpoint_ready` 12751, `server_saved_stack_xp` 14448, `saved_party_xp` 14460 |
| A3 | KALSIN | `server_ipc_init` 3135, `server_ipc_poll_now` 3185, `server_ipc_poll_tick` 3242, `btl_init_slot` 5274, `btl_after_mission_start` 5303, `btl_go_idle` 5329, `btl_report_idle` 5359, `btl_ipc_poll_now` 7069, `btl_ipc_poll` 7125, `server_battle_ready` 7156, `server_battle_can_settle` 9582, `server_kingdom_req` 9610, `server_cancel_session` 12023, `server_publish_session` 12035, `cf_server_session_ready` 12092, `cf_server_result_valid` 12108, `server_find_committed_result` 12130, `server_session_event` 12152, `btl_publish_ready` 12230, `btl_publish_end` 12265, `btl_return_players` 12292, `btl_cleanup_scene` 12334 |
| A4 | KALSIN | `alloc_player_kingdom` 11175, `ctx_load` 11217, `ctx_save_and_diff` 11258, `ctx_cleanup` 11303, `client_recv_ctx_delta` 11349, `server_send_ctx_delta` 11915 |
| A5 | KALSIN | `server_send_party_sync` 418, `server_party_hash` 2439, `server_send_char_sync` 10401, `client_recv_char_sync` 10459, `server_send_world_fiefs` 10853, `client_recv_world_fiefs` 10919, `client_refresh_psnap` 11149, `read_renown` 16352, `server_send_world_state` 17607, `client_recv_world_state` 17633 |
| B1 | KALSIN | `btl_dlg_start` 9313, `btl_dlg_pick` 9337, `btl_dlg_recv` 9384, `btl_client_dlg_line` 9454, `btl_client_dlg_opt` 9469, `btl_client_dlg_pick` 9501, `btl_client_social_frame` 9510, `client_dlg_pick_any` 9618, `server_map_dlg_flush` 9750, `cf_quest_owned_by_cur` 11370, `cf_quest_visible_active` 12370, `cf_quest_slots_mutable` 12376, `dlg_dn_disp` CD:702, `dlg_do_disp` CD:706, `dlg_dk_disp` CD:709, `cf_dlg_state_has_npc` CD:718, `dlg_ctx_enter` CD:771, `dlg_ctx_leave` CD:784, `dlg_prep` CD:786, `dlg_push_line` CD:792, `dlg_add_opt` CD:800, `dlg_msg` CD:820, `quest_mark_offer` CD:831, `cf_offer_current` CD:843, `dlg_quest_event` CD:856, `dlg_run` CD:889, `cf_recruit_present_companion` CD:972, `cf_scene_speaker` CD:990, `quest_expire` CD:1064, `dlg_find_player` CD:1088, `dlg_server_start` CD:1123, `dlg_server_choose` CD:1196, `dlg_map_start` CD:1276, `dlg_map_choose` CD:1382, `dlg_lua_clear` CD:1535, `dlg_ctx_restore` CD:1543, satırsız üretilenler: `cf_quest_slot_eq`, `_slot_ge`, `_finished`, `_succeeded`, `_failed`, `_concluded`, `dlg_regs_fresh`, `_resume`, `_save` |
| B2 | NATIVE'E BAĞLA | `cf_lady_available` 11378, `cf_can_marry` 11389, `server_complete_wedding` 11400 |
| C1 | NATIVE'E BAĞLA | `server_send_center_prices` 1799, `client_recv_center_prices` 1824, `server_center_enter` 1847, `server_center_poll_tick` 1909, `server_center_leave` 2081, `client_mirror_to_native` 2186, `client_snapshot` 2263, `client_snap_get` 2284, `client_send_center_leave` 2299, `client_center_enter` 2375, `server_apply_recruit` 2484, `server_send_center_update` 2536, `server_broadcast_center` 2546, `server_recruit_now` 2565, `client_native_recruited` 2608, `client_center_update` 2636, `client_on_menu_leave` 3072, `store_encountered_party` 3121, `native_party_limit` 12344, `cf_economy_visit` 12500, `cf_client_center_owner` 12580, `change_center_relation` 17487 |
| C2 | NATIVE'E BAĞLA | `server_raid_village` 10677, `village_raid_hours` 13390, `raid_loot_goods` 17512, `server_rescue_village` 17537, `server_rescue_done` 17586 |
| C3 | NATIVE'E BAĞLA | `server_siege_center` 10823, `cf_siege_target` 15163 |
| C4 | NATIVE'E BAĞLA | `party_encounter` 1327, `can_simulate_battle` 1560, `server_lock_party_pos` 1946, `server_enforce_party_locks` 1963, `cf_is_hostile_party` 3276, `server_promote_ai_battle` 4026, `server_map_interact_start` 9631, `server_map_interact_end` 9676, `server_map_interact_close_all_on_target` 9723, `server_map_interact_open` 9837, `server_map_dlg_pick` 9861, `server_v20_1_tick` 10115, `nr_encounter_lock` 17323, `nr_encounter_unlock` 17342, `cf_party_hostile_to` 17376, `server_encounter_menu` 17395, `encounter_wants_menu` 17467 |
| C5 | NATIVE'E BAĞLA | `cf_construction_type` 12564, `cf_construction_terms` 12593, `cf_start_center_improvement` 12628, `complete_center_improvement` 12648, `market_confirm` 12760, `server_market_quote` 12777, `cf_economy_apply` 12978, `server_market_commit` 13056, `server_market_result` 13098, `cf_client_market_request` 13108, `client_market_quote` 13143, `cf_client_market_commit` 13204, `client_market_result` 13229, `cf_enterprise_terms` 13249, `cf_native_enterprise_item` 13287, `cf_enterprise_purchase` 13293, `cf_enterprise_snapshot` 13313, `enterprise_settle` 13354, `cf_enterprise_sale_terms` 13464, `cf_enterprise_sale` 13483 |
| C6 | NATIVE'E BAĞLA | `server_garrison_req` 11432, `client_recv_garrison_open` 11467, `client_send_garrison_sync` 11507, `server_garrison_sync` 11529, `cf_garrison_visit` 13528, `cf_garrison_keeps_experience` 13843, `server_send_garrison_roster` 14820, `cf_client_garrison_selection` 14884, `client_garrison_transfer` 14903, `read_regular_stack` 14967, `cf_rebuild_regular_stack` 14990, `cf_probe_regular_stack` 15031, `cf_move_regular_stack` 15047, `server_garrison_transfer` 15108 |
| C7 | NATIVE'E BAĞLA | `server_open_caravan_trade` 11668 |
| D1 | NATIVE'E BAĞLA | `server_send_inventory` 2656, `server_trade` 2755, `client_inv_sig` 2911, `client_recv_inventory` 2933, `client_update_sigs` 3031, `client_check_trade` 3052, `client_send_trade` 3082, `client_on_window_opened` 11112, `validate_inventory_layout` 12383, `cf_inventory_slot_legal` 12442, `write_inventory_entry` 14276, `nr_defer_inventory` 17259, `nr_apply_deferred_inventory` 17279 |
| D2 | NATIVE'E BAĞLA | `server_send_center_merchants` 2693, `cf_is_center_merchant` 2706, `cf_market_merchant` 12523, `cf_market_stock` 12732, `cf_market_transfer` 12930, `cf_market_apply_goods` 13027, `cf_market_stock_for_shop` 13399, `market_price` 13408, `cf_client_open_market` 13418, `cf_market_item_for_shop` 15274, `cf_market_board_terms` 15300, `server_market_board` 15346, `server_market_basket` 15461, `cf_market_plan_basket` 15591, `cf_market_apply_basket` 15816, `client_open_market_board` 15915, `client_market_board_request` 15947, `client_market_board` 15976, `client_market_basket_result` 16137, `nr_inventory_copy` 16564, `nr_count_transfers` 16602, `nr_partial_transfers` 16640, `nr_close_trade` 16715, `nr_price_draft` 16821, `nr_send_stage` 16853, `nr_market_factor` 17227, `nr_expire_market` 17303 |
| D3 | NATIVE'E BAĞLA | `server_party_upgrade` 10583, `client_promote_one` 16285, `nr_personal_begin` 16914, `nr_personal_finish` 16961, `nr_promote_count` 17140, `nr_remove_roster` 17151 |
| D4 | NATIVE'E BAĞLA | `server_spend_progress_point` 14076, `cf_spend_progress_point` 14092, `client_spend_progress_point` 14164, `nr_stats` 16898 |
| E1 | KALSIN | `server_battle_pack_party` 3302, `server_battle_start` 3521, `server_battle_reinforce` 3739, `server_battle_join_req` 3943, `server_fix_stale_battle` 4071, `client_req_scene` 4110, `server_enter_scene` 4147, `server_enter_scene_do` 4154, `server_battle_abort` 5023, `server_scene_social_info` 7649, `server_dict_add_look` 8351, `cf_peer_trade_pair` 13504, `clear_player_battle` 16322, `cf_scene_access` 16339, `nr_battle_marker` 17127 |
| E2 | KALSIN | `battle_server_on_message` 5090, `battle_client_on_message` 5148, `btl_spawn_social_npcs` 5381, `btl_load_battle` 5445, `btl_reinforce_party` 5592, `btl_spawn_player` 5749, `btl_spawn_wave` 6130, `btl_on_agent_killed` 6807, `btl_check_end` 6927, `btl_verify_players` 8283, `btl_send_look` 8377, `btl_send_hud` 8400, `btl_agent_set_banner` 8421, `btl_sync_player_from_disk` 8510, `cf_btl_player_expected` 8591, `btl_announce_banner` 17675 |
| E3 | NATIVE'E BAĞLA | `btl_on_player_order` 6312, `btl_apply_player_order` 6478, `btl_orders_tick` 6648, `btl_client_orders_frame` 6680, `cf_order_owner` 16532 |
| E4 | NATIVE'E BAĞLA | `server_battle_finish` 4603, `server_send_post_battle` 10976, `client_recv_post_battle` 11064, `reward_share` 13869, `reward_regular_troops` 13882, `client_battle_claim` 13905, `server_battle_claim` 13915, `claim_reward_rows` 13970, `apply_stack_casualties` 14932 |
| E5 | NATIVE'E BAĞLA | `ar_open_master_dlg` 8008, `ar_say` 8635, `ar_kit_player` 8645, `ar_kit_troop` 8712, `ar_entry` 8782, `ar_spawn_npc` 8816, `ar_clear_npcs` 8835, `ar_respawn_player` 8845, `cf_ar_may_spawn` 8858, `ar_finish_players` 8871, `ar_reward` 8890, `ar_start` 8913, `ar_tourney_round` 9023, `ar_count` 9082, `ar_on_killed` 9123, `ar_tick` 9159, `ar_practice_end` 9233, `ar_round_end` 9267, `server_tourn_reg` 10294, `server_tourn_tick` 10339 |
| E6 | SİL | `server_center_do` 7700, `server_social` 7872, `btl_npc_use` 7924, `btl_npc_action` 8105, `btl_social_res` 8136, `btl_client_try_use` 8220, `btl_client_npc_action` 8268 |
| F1 | NATIVE'E BAĞLA | `server_camp_action` 9970, `server_set_banner` 11763, `recruit_prisoners` 14312, `cf_book_available` 14374, `read_book_hour` 14395, `server_reading_tick` 14427 |
| F2 | NATIVE'E BAĞLA | `server_morale_food_tick` 10637, `server_camp_rest` 11855, `party_provisions` 14510, `party_morale_target` 14598, `daily_party_training` 14623, `daily_party_morale` 14675, `server_daily_party_tick` 14718, `cf_rest_visit` 14739, `server_rest_tick` 14762, `rest_recovery` 14784, `client_set_rest` 14924 |
| F3 | NATIVE'E BAĞLA | `server_weekly_budget_tick` 11694, `party_native_wages` 12356 |
| F4 | KALSIN | `server_char_create` 7221, `client_start_char` 7319, `start_phase_2_5` 7327, `client_send_char` 7340 |
| F5 | KALSIN | `server_test_action` 16365, `nr_capture_cheat` 17168, `nr_server_grant_cheat_xp` 17199, `nr_send_cheat` 17312 |
| G1 | NATIVE'E BAĞLA | `server_rename_kingdom` 11787 |
| G2 | SİL | `server_peer_trade_send` 13544, `server_peer_trade` 13563, `server_peer_trade_offer` 13607, `cf_peer_trade_stock` 13663, `cf_peer_trade_commit` 13687, `client_peer_trade_ui` 13758, `client_peer_trade_action` 13788, `client_peer_trade_next` 13823 |
| G3 | SİL | `server_pvp_action` 11820 |
| G4 | SİL | `server_send_center_menu` 349, `server_center_action` 473 |
| G5 | SİL | `server_send_tavern_info` 7370, `server_tavern_action` 7429, `client_open_tavern` 7574, `client_tavern_action` 7588, `client_recv_tavern_info` 7599, `cf_tv_merc_cond` 7629 |
| G6 | SİL | `server_equip_swap` 14176, `cf_equip_swap` 14196, `client_equip_action` 14292, `client_open_inventory` 16174, `client_inventory_select` 16185, `client_inventory_drop` 16222, `client_open_character` 16244, `client_character_select` 16253, `client_open_party` 16273, `client_party_prisoner_action` 16298 |
| G7 | SİL | `market_goods_price` 12692, `client_market_basket_toggle` 16019, `client_market_basket_total` 16071, `client_market_basket_selection` 16088, `client_market_basket_send` 16106 |
| G8 | SİL | `count_inv` 2721, `count_list` 2737, `btl_notify_tactical_order` 9562, `btl_scene_ctx_valid` 9596, `client_send_char_sync` 10576, `server_recv_char_sync` 10577, `client_send_post_battle_pris` 11106, `server_recv_post_battle_pris` 11107, `client_send_post_battle_loot` 11108, `server_recv_post_battle_loot` 11109, `cf_accept_req` 11316, `server_center_improve` 11756, `server_enterprise_buy` 11813 |

`coop_` öneki listede kısaltıldı, `nr_` adları tamdır.

| Kod | Menüler | Sunumlar |
| --- | --- | --- |
| A1 | - | `prsnt_coop_loading` CP:671 |
| B1 | - | `prsnt_coop_dialog` CP:395 |
| C4 | - | `prsnt_coop_battle_join` CP:156 |
| C5 | `mnu_coop_project_offer` GM:15308, `mnu_coop_enterprise` GM:15338 | - |
| C6 | `mnu_coop_garrison` GM:15693 | - |
| E4 | `mnu_coop_post_battle` GM:15197 | - |
| E6 | - | `prsnt_coop_npc_panel` CP:282 |
| F1 | `mnu_coop_camp` GM:14961, `mnu_coop_camp_action` GM:15814, `mnu_coop_camp_books` GM:14983, `mnu_coop_camp_prisoners` GM:15077 | - |
| F4 | - | `prsnt_coop_char_name` CP:239 |
| F5 | `mnu_coop_developer` GM:15773, `mnu_coop_test_army` GM:15787, `mnu_coop_test_map` GM:15794 | - |
| G2 | `mnu_coop_peer_trade` GM:15412 | - |
| G4 | - | `prsnt_coop_center_menu` CP:39 |
| G5 | `mnu_coop_tavern` GM:14888 | - |
| G6 | `mnu_coop_equipment` GM:15582, `mnu_coop_promote` GM:15641, `mnu_coop_progress` GM:15535, `mnu_coop_progress_skills` GM:15556 | `prsnt_coop_inventory` CP:1139, `prsnt_coop_character` CP:1455, `prsnt_coop_party` CP:1533 |
| G7 | `mnu_coop_goods_market` GM:15246 | `prsnt_coop_market_board` CP:804 |
