# Karasu Konağı — Gerçek doku ve nesne planı

> 17 Aralık 2026. Kaba ev (`blender/kaba/`) bölge bölge gerçek taramalarla giydirilir. Her bölge bitince Blender'da kurulur, render alınır, bağımsız Opus gözünden geçer, sonra sıradakine geçilir. Kaynaklar yalnız CC0 (Poly Haven, ambientCG) ve gerekirse CC BY; her indirilen dosya `docs/KAYNAKLAR.md`'ye yazılır. İndirilenler ana klasördeki `kaynak/` kütüphanesine gider.

**Çözünürlük:** yerden ve duvardan uzak yüzeyler 2K, oyuncunun burnunu dayadığı yüzeyler (kan, ten, sofra, kurna) 4K. 4K bir doku 60–120 MB, 2K'sı 15–30 MB tutar; bu kural kütüphanenin yeniden şişmesini önler.

## Sıra

| # | Bölge | Doku (yeni indirilecek) | Nesne (yeni indirilecek) | Elde olan, korunan |
|---|---|---|---|---|
| 1 | **Orman ve yol** | forest_floor, forest_leaves_02/04, leaves_forest_ground, pine_bark, knotted_pine_bark, mud_forest, muddy_tracks, stony_dirt_path, mossy_rock | pine_tree_01, fir_tree_01, fir_sapling, pine_sapling_medium, pine_roots, fern_02, shrub_01–04, nettle_plant, grass_medium_01/02, boulder_01, rock_07/09, tree_stump_02; gece gökyüzü: rogland_moonlit_night, narrow_moonlit_road | dead_tree_* (4), dead_branches, dead_shrubs, root_cluster_01/02, single_root, tree_stump_01, moss_01, rock_moss_set_01/02, forest_ground, decay_leaves, bark, moss_wood, crow |
| 2 | **Göl ve kıyı** (batan araba dahil) | damp_beach_sand, dry_riverbed_rock, large_pebbles, brown_mud_rocks_01 | coast_rocks_01/02, modular_wooden_pier (çürük iskele), covered_car (araba için biçim kaynağı) | river_small_rocks, mud, damp_sand, mud_cracked_dry_riverbed_002, rotting_wooden_post |
| 3 | **Teras, taş duvarlar, avlu, dilek ağacı** | stacked_stone_wall, rock_wall_08, mossy_cobblestone, gravel_road | namaqualand_boulder_02/03, stone_fire_pit | mossy_stone, mossy_cobbles, old_stone_wall/02, rustic_stone_wall_02, namaqualand_boulder_05, stone_01, lichen_rock |
| 4 | **Küçük ev: yıkama evi** | plastered_stone_wall, stone_tiles_02, wood_planks_grey | wooden_bucket_02, metal_jug, jug_01, wooden_bowl_01 | wooden_bucket_01, historic_medieval_farm_cauldron_iron_03, brass_pot_01/02, kan ve ten taramaları |
| 5 | **Ana evin dışı** (taş gövde, kırmızı kiremit, balkon, bacalar) | castle_wall_varriation, red_slate_roof_tiles_01, weathered_planks, rough_pine_door | large_castle_door (kapı biçimi), Lantern_01, wooden_lantern_01 | clay_roof_tiles/02/03, red_roof_tiles, mossy_roof_tiles, ceramic_roof_01, wood_shutter, rusted_shutter, painted_wooden_door, rotted_wood |
| 6 | **Kule, şapel, kemikhane, mezarlık** | castle_brick_broken_06, rubble, mossy_stone_wall | — (haç, çan, mezar taşları kodla, taş doku ile) | tas_sarayova_*, tas_tuzi_* (mezar taşları), roof_rubble_pile_debris, broken_spruce_beam |
| 7 | **Ana evin içi** (oda oda: giriş, mutfak, yıkanma yeri, başoda, sofa, lohusa odası, ölü odaları, aynalar, fotoğraf odası, yatakhane, mescit) | plastered_wall_03/05, worn_planks, plank_flooring_04, terracotta_floor_tiles, white_plaster_rough_02 | Television_01, vintage_radio_transceiver, tea_set_01, WoodenTable_02, wooden_stool_01, GothicBed_01, GothicCabinet_01, ornate_mirror_01, mantel_clock_01, vintage_grandfather_clock_01, wooden_candlestick, brass_candleholders, old_bed_frame, vintage_oil_lamp, scandinavian_masonry_heater, wicker_basket_01, wooden_bookshelf_worn, Camera_01 (fotoğraf odası) | geçmişten gelen mobilyalar (dolap, şifonyer, masa, sandalye, piyano, sandık, kitaplar, çerçeveler, soba, ütü, dikiş makinesi, telefon, bavul, kanepe, yatak), bütün kan taramaları, duvar kâğıtları, sıvalar, döşemeler |
| 8 | **Yeraltı** (mahzen, yıkama dehlizi, su yolu, kemik dehlizi, sürünme dehlizi) | rock_wall_13, wet mud: brown_mud_03, excavated_soil_wall | wooden_barrels_01, old_military_crate (tuz fıçıları, sandıklar) | excavated_soil_wall, leakage, leaking_012a, rust_*, metal_047b |

İnsan bedenleri (ölüler, yaşayanlar, parçalanmış cesetler) bu indirme listesinde değil: mevcut figürler korunur, yenileri kendi taramalarımızdan ve MPFB ile yapılır.

## Bölge 1, orman: parçalar

1. **Açıklık** (18 Aralık 2026): kuruldu, bağımsız göz denetimi 6,5/10. Kullanıcı yola geçmeyi seçti; ev ve arkadaki ağaçlar gerçeğiyle değişince açıklığa dönülür ve şu dört kusur kapatılır:
   - Su birikintisinin sol ve alt kenarındaki ince parlak çizgi; kıyıya çamur payı ve üstüne sarkan ot.
   - Birbirine benzeyen ot kümeleri; başka ot türleri, yatık alanlar ve yoldan kapıya giden izin seçilmesi.
   - Toprak yığını gibi duran kayalar; gri, yosunlu, toprağa gömülü yeni taramalar.
   - Teras duvarının üstünde düz bir şerit gibi kesilen sis.
2. **Gölden eve çıkan yol** (`blender/kaba/yol.py`): otların yuttuğu eski araba yolu (kullanıcı seçimi, 18 Aralık 2026). Sırası:
   - Çamurlu iki teker izi ve izlerden göle sızan kara su: kuruldu; gerçek teker izi taraması `aerial_mud_1`.
   - Ortada ve kenarlarda ot: kuruldu.
   - Ölüyü taşıyanların çıplak ayak izleri: gerçek taramadan, çamura basılı; ziyaretçi fenerini yakınca görünür (`KAM_yol_fener`). Göz denetimi: izler 6,5/10, yolun geneli 6/10.
   - Kalanlar: izlerin derinliği ve kenar çamuru birbirinden farklı olsun, fenerin ışığı en iyi ize düşsün; tekerlek izlerinde göğü yansıtan su, ay ışığında turuncu kalan çamur, sisin içine giden bir sürükleme izi.
   - Yolun iki yanında seyrek ve derin orman (kullanıcı seçimi, 18 Aralık 2026): kuruldu, göz denetimi 7/10. Kalanlar: yakın gövdelerde kabuk ve ay ışığı kenarı, gövde diplerinde kök ve çalı, ucundaki sis ışığı daha geniş ve aya bağlı, en uzak gövdeler daha seçilir, tekerlek izlerinde daha keskin çamur.
   - Sırtı dönük ölüler (kullanıcı seçimi, 18 Aralık 2026: önce tek kişi, sonra kalabalık; film gerçekliğinde, hareketli ve etkileşimli): `blender/sahne/orman_oluleri.py` altı bedeni gerçek insan ölçüleri, derinin altına oturtulan gerçek iskelet (`kemik.py`) ve kaydedilmiş insan hareketiyle (`hareket.py`) yapar, `blender/kaba/oluler.py` yola dizer. Göz denetimi (19 Aralık 2026): yolun başı 7, ortası 5,5, sonu 6, bu aşama için kabul; fenerli yakın çekim 4,5 ve yakından bakılan bedenler 3,5 ile 5,5 arası, **kabul edilmedi**. Sonra beden yüzeyi elle yontulmuş gerçek anatomi modeline oturtuldu (`yontma_yap.py`). **İnsan ayrıntıları burada bırakıldı, kullanıcı daha sonra dönecek** (19 Aralık 2026). Dönülünce: aç yaşlı adamın kolları ve kaburgaları, saç dibinin keskin sınırı, çenedeki bağın boşta duran ucu, kefen kıvrımları, sırttaki demirin gölgesi, uzaktaki aç silüetin manken gibi durması, elle yontulmuş modelin ellerinin de alınması; denetimin (fenerli kare 6, yolun sonu 7) söyledikleri: sırttaki demir boyalı şerit gibi, hacim, pas ve deriye basan gölge ister; omuz dikişi görünür; parmaklar ayrı değil; sırt fazla atletik, daha çökük ve solgun olmalı; kalabalıkta boy, eğim ve kol duruşu çeşitlenmeli; ardından yakın denetim ve başını çeviren ölünün hareketli çekimi (`OLU_donus`). Her ölünün üzerinde oyunun okuyacağı kural yazılıdır: kaç metre yürününce belirdiği (`belirme`) ve bakılmazken sırayla hangi noktalara geldiği (`duraklar`). Oyun kodundaki karşılığı henüz yazılmadı.
   - Dilek ağacı (kullanıcı seçimi, 19 Aralık 2026: yolun üstüne kapanan ölü ağaç): `blender/sahne/dilek_agaci.py` gerçek ağaç taramasının yapraklarını söker, yola doğru eğer, kumaş hesabıyla dökülmüş çaput, kurdele, saç örgüsü ve bebek başlıklarını dallara bağlar; `blender/kaba/dilek.py` yolun 60. metresine koyar. Her parçanın dönme noktası düğümüdür, `asili` türünü, `faz` salınımdaki yerini oyuna söyler. Göz denetimi (19 Aralık 2026): ağaç 7, kabul; yol ortasındaki bebek başlığının yakın çekimi, gerçek kalıptan dikilip kumaş hesabıyla düşürülünce 5'ten 6,5'e çıktı, **kabul sınırı 7, kalanı ayrıntı turuna bırakıldı**: dokuma ve ince kenar görünsün, fırfır düzenli büzülsün, içindeki parlak leke gitsin, boncuğun iğnesi ve ipin düğümü seçilsin, fener yolu da aydınlatsın. Kalan: ortadaki çaput kümesi seyrelsin, gövdede budak ve kırık dal, çaputlara zayıf ay kenarı; salınımın ve ziyaretçiye dönen başlığın oyunda çalışması, sesi.
   - Orman tabanı (19 Aralık 2026; kullanıcının kart seçimi "Eğrelti ve devrik gövdeler"): `blender/kaba/taban.py` yolun iki yanına ölü eğrelti, devrik gövde, sökülmüş kök ve yosun serer; `blender/kaba/egrelti.py` kartal eğreltisini gerçek yapısıyla kurar (ücretsiz taraması bulunamadı). 77. metredeki sürünme izi zeminin içine oyulur; `SURUNME_izi` izin çizgisini, `SURUNME_toprak` nesnesinin `eller` özelliği el izlerinin yerini oyuna söyler. Göz denetimi: yoldan bakış 7, kabul; fenerli iki yakın bakış dört turda 5'te kaldı, **kabul edilmedi, ayrıntı turuna bırakıldı**: yakındaki yapraklar ayrı ayrı gerçek yaprak olsun, parmak oluklarının içi düz ve kenarı kabarık olsun, avuç parmaklara bağlansın, fener ele düşsün, açık renk kabuk parçaları azalıp koyulaşsın, ayaktan bakınca iz sisin içine kadar seçilsin.
   - Kareler `blender/kaba/cek.py` ile, arka planda ayrı bir Blender'da çekilir; açık Blender'da çekim ekran kartının belleğini doldurup onu kapattı.
3. **Evin çevresi** (kullanıcı seçimi, 19 Aralık 2026: evin arkasında kırk boş mezar):
   - Kırk mezar (`blender/kaba/arka.py`): yaşa göre uzayan çukurlar kazılmış toprağın gerçek taramasıyla, eskileri çökmüş ve kara su dolu; çentikli baş tahtaları, ağızlarına avuç avuç serpilmiş, yağmurda erimiş kaya tuzu (kullanıcı, 19 Aralık 2026: düz çizgi gibi duran halka gerçekliği bozuyordu), baştan sona kırmızı ip, sonuncuda kürek, fener ve su dolu beden izi. `MEZAR_40` her mezarın yerini, boyunu ve derinliğini oyuna söyler.
   - Harçsız taş bahçe duvarı (`blender/kaba/duvar.py`): gerçek duvar taramasından kabartılmış, yer yer yıkık, üstünde gerçek taşlar. Açıklığın "düz şerit" kusurunu da kapatır.
   - Evin dış duvarlarında gerçek moloz taş taraması; kapı, pencere ve çatı ana evin dışına (bölge 5) bırakıldı.
   - Göz denetimi (19 Aralık 2026, beş kare): üst pencereden 6, baştan 4, doğu yanı 6, sonuncu mezar 5, sonuncunun dibi 4. **Kabul edilmedi; düzeltme `EV1` kartında.** En büyük kusur su: eski mezarlardaki kara su taş levha gibi, beden izindeki su siyah kâğıt gibi duruyor. Tuz yakından gerçek tane olarak kabul edildi, yalnız her kenarda aynı bant olarak yineleniyor.
4. **Şapel yolu** (kullanıcı seçimi, 19 Aralık 2026: tabut dinlenme taşları): `EV2` kartında.
5. **Göl kıyısı:** kullanıcının seçimi bekleniyor, kartı seçimden sonra yazılır.

## Kütüphane temizliği

17 Aralık 2026: kullanıcının onayıyla A, B ve D silindi (yaklaşık 12 GB); C (`korku-evi`) kaldı. Varlıklar yalnız Poly Haven'dan değil, oyunda kullanıma izin veren her kaynaktan alınır (ambientCG, ücretsiz Fab/Megascans, Sketchfab CC0 ve CC BY, Poly Pizza, Kenney, OpenGameArt); lisans ve yapımcı `docs/KAYNAKLAR.md`'ye yazılır.

### Silinenler

| Grup | Yer | Boyut | Neden | Risk |
|---|---|---|---|---|
| A | `Kalem\projeler\orman-evi-chatgpt\kaynak` | 8,7 GB | İçindeki 32 doku, 43 model ve 2 arşivin hepsi Karasu'nun `kaynak/` klasöründe aynı adla duruyor; tamamen kopya | Yok; asıl kopya Karasu'da kalır |
| B | `Karasu-Konagi\kaynak\archives` (fab, ambientcg, sketchfab) | 2,1 GB | İndirilen zip'ler; hepsi `materials/` ve `models/` altında açılmış durumda | Düşük; yeniden indirilebilir (Fab için hesapla) |
| C | `Kalem\kaynak-ortak\korku-evi` | 4,5 GB | 59 Fab, 10 Sketchfab zip'i; Karasu'nun hiçbir betiği kullanmıyor | Orta; ortak klasör, başka bir Kalem işi kullanabilir; Fab olanlar yalnız hesapla geri gelir |
| D | `Karasu-Konagi\kaynak` içinde eski kerpiç Ağın evine ait 24 öğe (kerpiç duvar, çatlak kırmızı toprak, kuru tarla çamuru, gündüz gökyüzleri, fabrika ve siper molozu, çarşı kumaşı, gecekondu kanepesi vb.) | 1,25 GB | Yeni taş ev ve gece ormanına uymuyor; korunan figürlerin betikleri bunları kullanmıyor | Düşük |

Toplam: A+B+D 12 GB, C ile 16,5 GB. `uretim/D5` (ChatGPT'den kalan iş) ve korunan figürlerin kullandığı 47 öğe silinmez.
