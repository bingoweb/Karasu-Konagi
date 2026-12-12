# Fab'dan konak taramaları (12 Aralık 2026)

Konağın kendi yapı gereçleri için Quixel Megascans'tan alınan ücretsiz taramalar. Hepsi Fab'da "Free", Fab Standard License, "Generated with AI: No"; kullanıcının Fab hesabıyla indirildi. Kurallar `docs/KAYNAKLAR.md` › Kurallar ile aynı: dosyalar tek başına dağıtılmaz, yalnız sahneye pişirilmiş olarak çıkar. Bu dosya ChatGPT'nin tamamladığı D5 kartından sonra `docs/KAYNAKLAR.md` içine taşınır.

Arşivler `kaynak/archives/fab/<ad>.zip`, açılmışları `kaynak/materials/<ad>/` (4K: BaseColor, Normal, Roughness, Displacement, AO, Bump, Cavity, Gloss, Specular) ve `kaynak/models/<ad>/` (glTF, 4K albedo, normal, ORM). `kaynak/` git dışıdır.

| Ad (klasör) | Nerede | Fab | Boyut | SHA-256 (zip) |
|---|---|---|---|---|
| `stone_wall_tc2mbakg` | Moloz taş duvar, avlu ve taşlık | [Stone Wall](https://www.fab.com/listings/86a52ddf-0847-4c8a-b05e-93b876dae1a6) | 90,8 MB | `20ce014acde71580db84025bc3749cc6e02dc51916916b054d9aa36ea2a08351` |
| `mud_plastered_brick_wall_vcekefjlw` | Kerpiç, sıvası dökülen iç duvar | [Mud Plastered Brick Wall](https://www.fab.com/listings/c0d83216-b7ca-4fca-9622-40d4ea8433f1) | 84,0 MB | `825ef1015baef8353b52114f81c74457d65a6ef3bfb99fcc20a46fb25062b0c3` |
| `old_muddy_plaster_ufvhai2lw` | Çamur sıva, oda duvarları | [Old Muddy Plaster](https://www.fab.com/listings/a398d0fe-0119-490c-a05c-7cf11ff617a6) | 92,6 MB | `c8261f75fa5433ccf5d31ec1a26f0ffa2e17077703f38527e3a222da25d662ce` |
| `cracked_wall_plaster_ti2ifacfw` | Çatlak kireç sıva, başoda ve sofa | [Cracked Wall Plaster](https://www.fab.com/listings/24afd982-72fd-4614-a49c-1c2a13399863) | 103,9 MB | `fc6062ded0b7145faf0e85bb969cfa1d5e59e6dd56ba2211fb3b3db6cca29dde` |
| `straw_and_mud_surface_sbzlhbp0` | Saman katkılı sıva, kiler ve ahır | [Straw And Mud Surface](https://www.fab.com/listings/d59d0f75-dc7c-4cd6-b571-166006807e79) | 42,1 MB | `daa0a52de01584dbfe61d204f18da89735319c2b32aef3ab807e884992cdda1c` |
| `dry_cracked_mud_vdynded` | Su çekilince kalan çatlak silt, zemin | [Dry Cracked Mud](https://www.fab.com/listings/b6fa7158-f5e0-40fb-a8cd-961be2114347) | 102,1 MB | `9dc229284501b7d06e0c7bc3657f877f697c1b433a3646dea692aa63d85e6a24` |
| `dry_cracked_mud_wjendin` | İkinci silt (karışım için) | [Dry Cracked Mud](https://www.fab.com/listings/d19e0b7f-e81b-4e0d-af13-7c307141f94c) | 108,6 MB | `0224858345c7ea500312f3b7391071fafdab41926f9357cb84c8eacfe254f75a` |
| `red_roof_tiles_tfqnfggs` | Alaturka kiremit | [Red Roof Tiles](https://www.fab.com/listings/9303c8fc-27ac-4681-ba19-8538254c09ec) | 66,1 MB | `a78e15c7ddcc66c605afbbe26d049ace88b40503cc93f6a6f1f9d248b11e5587` |
| `mossy_roof_tiles_ul0kdffbw` | Yosunlu, eskimiş kiremit | [Mossy Roof Tiles](https://www.fab.com/listings/18fc152c-68df-456a-b1de-73c78f9df81d) | 107,8 MB | `b0d3479f3279b96d962462f9a73a7281b6929be657de922be171a8dd68ad07a2` |
| `old_rotten_wood_vlzhfekn` | Çürük kiriş, döşeme ve merdiven tahtası | [Old Rotten Wood](https://www.fab.com/listings/37389440-c925-4060-9154-be8d2e548c80) | 141,3 MB | `f883fb210d48db2e811c63d96b22b2d37b958aa1b113ab1bf9d062c9c2b47e72` |
| `military_trenches_debris_patch_rock_s_01_ydzleai` (model) | Duvar dibinde taş molozu yığını | [Debris Patch Rock S 01](https://www.fab.com/listings/3b401ef0-0308-4a78-b61d-5f27328826cf) | 29,3 MB | `a0df7f8aadb442442337084a96d74d1e7a0a28c0c78f056d9bb5a224e70fc612` |
| `military_trenches_debris_patch_rock_corner_ydyqbjds` (model) | Köşeye birikmiş moloz | [Debris Patch Rock Corner](https://www.fab.com/listings/9c255b4f-d759-4504-bb68-3371d657d23f) | 31,7 MB | `aa6c5239baf7ab2723a730268e1699df67372335f98986b3a8eae45de86c37a2` |

Hepsinin yapımcısı Quixel Megascans (Epic Games). Batı tipi tuğla ya da beton taramaları bilerek alınmadı.

## Kritik sahneler (kan, et, kumaş, sinek)

Bunları `blender/sahne/tarama.py` yerleştirir: tarama gerçek ölçüsünde basılır, yaşlandırılır, sahneye paketlenir. Kritik sahnelerde kodla boyanmış kan, çamur, kumaş ya da et kullanılmaz (kullanıcı, 2026-12-12). Karasinek dışındakiler Quixel Megascans, Fab Standard License, "Generated with AI: No".

| Ad (klasör) | Nerede | Fab | Boyut | SHA-256 (zip) |
|---|---|---|---|---|
| `hand_smear_se0wefxp` | Kanlı el, parmaklarıyla sürtünmüş (K5) | [Hand Smear](https://www.fab.com/listings/c7c2c077-6765-4e8a-97f5-fc7222bb5c75) | 15,9 MB | `87c8133469a88eb13ada88671f686df1f4dd1bc89e2778dd302475be7fbabbce` |
| `meat_steak_rmuhwqp2` | Çiğ et; K5'teki ciğerin yüzeyi | [Meat Steak](https://www.fab.com/listings/d87e1290-45f2-4d2c-9557-d1c91d1e2ef0) | 14,7 MB | `ac5ae82d87c70c8050853fc3791c1f2e7ed011a2ead756bc8674f2a80a9aed2f` |
| `high_velocity_blood_spatter_sfhuaivp` | Emilmiş kan ve çevresindeki sıçrama; gölcükler | [High Velocity Blood Spatter](https://www.fab.com/listings/a63636c8-61fd-4807-a5d2-344ec409535e) | 25,1 MB | `cef235b6a0a4f110930bd8bf82b839c397d916ee7aaebff4a10d8d57fdb3589b` |
| `high_velocity_blood_spatter_se1ueh1p` | Geniş kan şeridi | [High Velocity Blood Spatter](https://www.fab.com/listings/9168039a-e26c-4d30-b4a1-48e028bc4c48) | 23,2 MB | `9cbc7f3f1689b4b692ecf3f33ce9dc37d0043e188b0d83db8e759039cd4d1a11` |
| `high_velocity_blood_spatter_sgeoahup` | İnce kan şeridi | [High Velocity Blood Spatter](https://www.fab.com/listings/dec333e9-cc82-424b-9736-5cfd29331379) | 22,0 MB | `1fef7465dc0f02b03624da4d95dd9d65ff854e4c41367165b7198b245e8ccbe7` |
| `blood_stain_shemcaac` | İki uzun akıntılı kan lekesi | [Blood Stain](https://www.fab.com/listings/e1f22061-889b-4e80-9f6a-4bc1bd5422eb) | 15,3 MB | `f14be35cdffce3687f995c71b3dc071435ae9e906fc3b4c6d1aa18e7687e392a` |
| `blood_stain_sg2lfbxc` | Tek uzun akıntı ve damlalar | [Blood Stain](https://www.fab.com/listings/be04a904-f372-4f3f-86ef-ec64b275bd4c) | 16,0 MB | `7a1d7af9f0a498bbf2f6510191e174cddda5f66d7c053beb66c02782940b67d1` |
| `blood_stain_sheadaac` | Yere düşmüş damlalar | [Blood Stain](https://www.fab.com/listings/cce4d53a-6581-460a-834d-56e98ea121a4) | 20,3 MB | `f776e7a09b689768f473a0b59c0aae85017aabbf9bbca5ed5d304c2a1c5e5540` |
| `patterned_fabric_uculeewfw` | Kırmızı yollu dokuma; kürsü yorganının yüzü (K4) | [Patterned Fabric](https://www.fab.com/listings/40144ab9-8acf-48e2-a3f4-5caab4ee36d1) | 102,7 MB | `15fa7e9b758259a945df8269fda18b8a70bf89ade890e0501dbc4fe582aed9cf` |
| `fabric_clothes_cotton_plain_weave_white_xfeced0qx` | Beyaz pamuklu; yorgan astarı, örtü, kefen | [Fabric Clothes Cotton Plain Weave White](https://www.fab.com/listings/5b36dee7-0dfc-4d85-929f-85e07554b807) | 109,8 MB | `5576747ea0e7e5256157c98207f500e72d5a056324b9a1cb7f6e477c24d04598` |
| `housefly_florian5000` (model) | Karasinek (K5) | [Housefly](https://www.fab.com/listings/8033878c-de5b-4904-8727-f6979ff3c3db) | 33,7 MB | `c56eb2b6eb33f0f4db193646c22243df44a8056d850e7a5e2bc6d95d91217f87` |

Karasinek CC BY 4.0'dır; adı yapımcı sayfasında anılır: "Housefly", Florian 5000 (Fab).

Köylülerin giysisi ve battaniyesi (K6): `fabric_085` ([Fabric 085](https://ambientcg.com/a/Fabric085), ambientCG, CC0) ve `urban_shanty_town_blanket_fabric_worn_ycblbew` ([Urban Shanty Town Blanket Fabric Worn](https://www.fab.com/listings/7eb429de-cc8f-4497-8024-1bf3e2f76c9e), Quixel Megascans); ikisinin de dosyaları `kaynak/` altındadır.

Fab dışından: `kaynak/materials/hair_calinou/hair_calinou_BaseColor.jpg`, gerçek insan saçının dikişsiz fotoğrafı (K6), [Hair Texture](https://opengameart.org/content/hair-texture), Calinou, CC0, SHA-256 `14a6a0fb8e28a3950c48d2f7d99ce8113a578fba42e96686f136d5de79feb82a`.

Avludaki mezar taşları (K1): Saraybosna ve Tuzi'deki gerçek Müslüman mezar taşlarının fotoğraftan çıkarılmış taramaları, Sketchfab, CC BY 4.0. Yapımcılarının adı yapımcı sayfasında anılır. Ham dosyalar `kaynak/models/` altındadır; `blender/sahne/varlik/tas_yap.py` taşı zemininden ayırır, dikleştirir ve küçültür. Üzerinde okunan ad olan taş kullanılmaz.

| Klasör | Depodaki parça | Eser | Yapımcı | SHA-256 |
|---|---|---|---|---|
| `tas_sarayova_direk_peglamo` | `tas_direk` | [Old tombstone No:2](https://sketchfab.com/3d-models/old-tombstone-no2-80bcbce5b39748b8ab7828ed985888b5) | [peglamo](https://sketchfab.com/peglamo) | `2eb4040977af3896b8a997d5153a18a99044ae4316af83e8d60ae564bcf1f39a` |
| `tas_sarayova_nisan_moco` | `tas_nisan` | [Memorial stone - nišan Sarajevo](https://sketchfab.com/3d-models/memorial-stone-nisan-sarajevo-87689da5280b4a659579f8729a22cd08) | [Amer Moco](https://sketchfab.com/AmerMoco) | `3266c5318f4cfdd6f3518c7bed4498f39ac58777a09fa53a69cdbb3dafa0c25f` |
| `tas_sarayova_sarik_peglamo` | `tas_sarik` | [Old tombstone](https://sketchfab.com/3d-models/old-tombstone-e437c737f5cc49508173ac0f948ba8ca) | [peglamo](https://sketchfab.com/peglamo) | `1a9c756ca55a76c77f3ead4f60fda48caf28670bebe5b69b8038ab5659e249a7` |
| `tas_tuzi_boyunlu` | `tas_boyunlu` | [Sasha's Nishan in Tuzi, Montenegro](https://sketchfab.com/3d-models/sashas-nishan-in-tuzi-montenegro-9dc68e2e6e114c69be44c5e60b66fdf9) | [SA_SHAntich](https://sketchfab.com/SA_SHAntich) | `cea20479fffcb549ad30f57157f18c2bf1fc5e501289c7efb1cdee1c285073f0` |
| `tas_tuzi_gogus` | `tas_gogus` | [Anthropomorphic Stela 1 in Tuzi](https://sketchfab.com/3d-models/anthropomorphic-stela-1-in-tuzi-b82426c75fb84127bf2b0bea1a7d1e2a) | [SA_SHAntich](https://sketchfab.com/SA_SHAntich) | `93aeffbc0e5580d0b66209833086d13e4b2f916b2efc52fdc27d2903464eaa47` |
| `tas_tuzi_hanadi` | `tas_hanadi` | [Hanadi Monolith Nishan, Tuzi](https://sketchfab.com/3d-models/hanadi-monolith-nishan-tuzi-0e3e226b444e4aeea23da52045297da8) | [SA_SHAntich](https://sketchfab.com/SA_SHAntich) | `1b708145642477f08c7c4c29cebca304daa8e2545e9875757093cb6947cb01f6` |
| `tas_tuzi_kollu` | `tas_kollu` | [Hena's Nishan in Tuzi](https://sketchfab.com/3d-models/henas-nishan-in-tuzi-879e557db8134e018042c8b78d7c56f3) | [SA_SHAntich](https://sketchfab.com/SA_SHAntich) | `5e9485dc8407508c830175e052a777b7152b65e14bebd46e541462d69bd9e030` |
