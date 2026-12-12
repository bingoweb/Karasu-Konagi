# Karasu Konağı — Hasar defteri

Claude'un tasarımı (ADR 0004). Kullanıcı, 5 Aralık 2026: eskime yetersiz kaldı, gerçek nesneler ve yöntemle yol gösterilecek. `docs/DESIGN.md` §5a hangi parçanın ne kadar bozulabileceğini söyler; bu defter her karede **neyin, nerede, hangi nedenle, ne büyüklükte** bozulduğunu söyler. Uygulama yöntemi `docs/codex/BLENDER.md` §5c'dedir.

## 1. Kurallar

1. **Üst sınır hedeftir.** §5a'daki aralıkların üst ucu kullanılır; alt uç kamerada okunmaz. Aşağıdaki ölçüler 1920 piksellik karede okunacak büyüklüktedir; daha küçüğü kamerada kaybolur.
2. **Her hasar bir zincirdir.** Neden → bozulma → düşen parça → altında iz. Eksik kiremit → altında açıkta çıta ve çürümüş tahta → tavanda su halkası → düşmüş tavan tahtası → altında enkaz ve toz. Zinciri yarım kalan hasar yoktur.
3. **Düşen her şey bir yere düşer.** Dökülen sıvanın kırıntısı duvar dibinde yelpaze yapar. Kırık camın parçaları denizlikte ve döşemededir. Eksik korkuluk çubuğu silte gömülüdür. Düşen tahta altındaki eşyanın üstünde durur.
4. **Hiçbir hasar iki kez aynı değildir.** Boyut, biçim, yer ve neden her seferinde farklıdır. Simetri, tekrar eden desen, düzenli aralık, dalga ya da gürültüyle yayılmış bozulma yoktur.
5. **Kırık kenar kırık görünür.** Tahta lifleri boyunca yarılır, sıva kat kat ve pürüzlü kopar, cam sivri üçgenler bırakır, kerpiç ufalanır. Düz kesilmiş kenar yoktur.
6. **Ev ayakta durur.** Kapı geçişi ve basamak sınırları §5a'daki gibidir: her kapı geçişinin 1 m çevresinde ve yürüme çizgisi boyunca silt ve enkaz en çok 3 cm'dir, döşemedeki delik ve eksik tahta yürüme çizgisinin dışındadır, merdivende yürüme çizgisindeki basamak en çok 3 cm değişir. Daha büyük bozulmalar yürüme çizgisinin dışında kalır.
7. **Tek ev.** Aynı hasar iki karede görünüyorsa iki karede de aynı yerde ve aynı büyüklüktedir (ör. harem kanadının göl köşesi, cihannümanın pencereleri).
8. **Korku öğeleri** `docs/KORKU-KARELER.md`'dedir; her karede bu defterle birlikte kurulur.

## 2. Kareler

Gri kapıda (nötr ışık) her kaydın geometride var olduğu karede denetlenir. Son ışıklı karede en az altısı okunur (D5); lamba ve karanlık ötekileri gizleyebilir. Numaralar kayıt kimlikleridir: kare 1'in 3. kaydı `K1-3`.

### Kare 1 — Avlu kapısından konak

1. Ana çatının mahyası ortada 15 cm çöker; saçak çizgisi iki yerde ayrı ayrı dalgalanır, köşelerde 5 cm düşer. Göz çatı düzleminin altındaysa mahya görünmez: önce `plan/konak.json` üzerinde bakış çizgisi denetlenir, görünmeyen kayıt görünen yere taşınır (saçak altı, mertek uçları, göğe karşı kiremit kenarı).
2. Saçak sırasında kiremitlerin %20'si yoktur. Boşluklar kümelenir (en büyüğü 6–8 kiremit). Altında açıkta kalmış çıtalar ve kararmış, yer yer kırık çatı tahtası görünür. Kaymış 4–5 kiremit saçak kenarından taşar.
3. Düşen kiremitler saçağın altında, avlu taşlarında kırık parça yığınları yapar: büyük bir yığın, iki küçük dağınık iz.
4. Bir bölmede 60 cm saçak tahtası düşmüştür, bir ucu hâlâ çivili sarkar; arkasında iki mertek ucu kırık ve liflidir.
5. Cihannümanın iki uç penceresi içeriden, farklı genişlikte, eğri çakılmış eski tahtalarla kapatılmıştır. Doğu ucundan ikinci pencere kanatsız, kara bir boşluktur. Kalan camların %30'u kırıktır, çerçevede sivri parçalar kalmıştır; ortadaki en az üç cam bütündür (`K6-3`, `K6-8`).
6. Üst kat sıvasında 4 döküntü yaması vardır; en büyüğü 60 × 45 cm'dir. Altından kerpiç ve hatıl görünür, her yamanın dibinde kırıntı yelpazesi durur.
7. Saçak suyu, üst kat duvarında saçak altından inen koyu dikey akıntı izleri bırakmıştır. Bu izler bir pencere köşesindeki çatlağa bağlanır.
8. Şahnişin 3° dışa eğiktir; sol payandada boydan boya bir çatlak vardır.
9. Bir kepenk tek menteşede 30° dönmüş, eğri asılı durur.
10. Alt kat taş duvarında su çizgisi bulunur. Altında kireç kabuğu ve yeşil-kara yosun vardır; derzler oyulmuştur, dipte düşmüş üç taş durur.
11. Avlu taşlarının kimi kabarmış, kimi çökmüştür; aralarında kuru ot biter. Göle doğru 8 cm silt eğimi uzanır; dalgaların bıraktığı çerçöp çizgisi göle paralel gider.
12. Dut yarı kurudur; kopmuş bir dalı avluda yatar. Keçe kepenek ikinci bakışta okunur (HIKAYE §7a).
13. Ana kapı menteşede 3 cm düşmüş, eşiğe sürterek bir el aralık kalmıştır.
14. Harem kanadının göl köşesi 18 cm oturmuştur; saçak ve duvar köşesi o yana eğilir, sıva köşeden çatlar (`K5-4` ile aynı köşe).

### Kare 2 — Taşlık ve su çizgisi

1. Kapılardan uzak köşelerde 15 cm silt vardır; kapı geçişlerinin çevresinde ve yürüme çizgisinde en çok 3 cm'dir. Silt kurumuş, çokgen çatlaklarla yarılmıştır; kenarı duvara doğru yükselir.
2. Siltin içinde suyun getirdiği şeyler yatar: kuru dal, yaprak, kırık bir çömlek ağzı, tek bir terlik. Hiçbiri sahne dekoru gibi dizilmemiştir.
3. Merdiven: basamak burunları yürüme çizgisinden uzak uçlarda 4 cm, yürüme çizgisinde en çok 3 cm düşmüştür. Bir basamak boyuna yarılmıştır. Yürüme çizgisinin dışında, merdivenin yanındaki boşlukta bir basamak parçası tek ucundan asılı kalmış, öteki ucu silte değer.
4. Korkuluk çubuklarının %30'u yoktur ve boşluklar düzensizdir. Düşen dört çubuk merdiven dibinde, ikisi yarı silte gömülüdür. Küpeşte ortada 5 cm sarkar.
5. Taşlık direğinin ayağı 4 cm çürüyüp içe çekilmiştir; çürük kısım lifli ve koyudur. Direk 2° eğiktir.
6. Merdiven ayağının üstündeki tavan tahtalarından biri 20 cm sarkar; kökler bu sarkan tahtaların arasından ve gömülü arka duvarın taşları arasından sarkar (HIKAYE §7a). Başka bir yerde bir tavan tahtası yoktur; o boşluktan üst katın kirişleri görünür.
7. Su çizgisi taşı, kapıyı ve yan oda kapılarını aynı yükseklikte keser. Altında kireç kabuğu kabarıp yer yer pul pul dökülmüştür.
8. Yan oda kapılarından biri menteşede düşmüş, açık duran kanadın alt köşesi geçişin dışında silte değer.

### Kare 3 — Mavi saatte sofa

1. Tavanda 40 × 80 cm'lik bağdadi parçası düşmüştür. Boşlukta kırık uçlu bağdadi çıtaları ve saman lifli sıva kenarı görünür. Düşen parça altındaki döşemede kırılmış, sıva, kireç, saman ve çıta parçası olarak dağılmıştır.
2. Tavan tahtalarından ikisi 10–20 cm sarkar; biri bir ucundan kopmuştur.
3. Döşeme şahnişine doğru 5 cm iner. Saatin altındaki gevşek tahta 3 cm kalkıktır (HIKAYE §7a). Yürüme çizgisinin dışında, duvar dibinde bir tahta yoktur; boşluğundan kiriş ve karanlık görünür.
4. Oda kapıları menteşede düşmüştür, ikisi farklı açılarda aralıktır.
5. Pencere köşelerinden çapraz sıva çatlakları çıkar, en uzunu 70 cm'dir. Bir köşede sıva katmanları basamak basamak dökülmüştür.
6. Şahnişin tavan köşesinde yarısı kırılmış bir kırlangıç yuvası vardır; altındaki döşemede pislik birikmiştir.
7. Şahnişin döşemesinde kırık cam parçaları, denizlikte kurumuş yapraklar durur.
8. Döşemenin her yerinde toz vardır. Kapı önlerinde ve duvar diplerinde toz kalınlaşır.

### Kare 4 — Lamba ışığında başoda

1. Sedir ortada 6 cm çökmüştür; ön tahtası bir ucundan fırlamıştır. Minderler yığılmış ve ezilmiştir; birinde, üstünde hâlâ biri oturuyormuş gibi bir çukur vardır. Yırtık ve taşan yün yoktur.
2. Musandıra kapaklarından biri çarpılmış, öteki aralıktır; üst kenarında küf lekesi vardır.
3. Tavan kirişi 8 cm sehim yapar. Bir tavan tahtası eksiktir; düşen tahta sofranın yanında yatar.
4. Güney penceresinde iki cam kırıktır; kanat 2° yamuktur. Kepenk dışarıda eğri durur.
5. Ocağın davlumbazı isle kararmıştır; takasın altındaki sıva dökülmüş, kırıntı ocak taşına yığılmıştır.
6. Sofra, tabaklar ve mangal kalın toz altındadır; tozda fare izleri vardır. Kemirilmiş ekmek kırıntıları sofranın yanında, döşemededir; kürsü yorganının altındaki küflü ekmek dokunulmamıştır (D5).
7. Batı duvarında tavandan inen bir su lekesi ve kabarmış sıva vardır.
8. Döşemenin ortasında 6 cm çukur bulunur; tahtalar kabarmış ve aralanmıştır.

### Kare 5 — Lohusa odası

1. Tavan 12 cm sarkar. Kahverengi su halkası katmanlıdır, her kuruma ayrı bir çizgi bırakmıştır.
2. Halkanın ortasında 50 × 50 cm'lik bir alan çökmüştür. Kırık tahta uçları aşağı sarkar; düşen parçalar döşeğin yanına ve leğenin kenarına dağılmıştır.
3. Döşek ortada 10 cm çöküktür; kenar dikişi sökülmüş, yünü topaklanmıştır.
4. Göl köşesinde 18 cm oturma vardır. Döşeme o köşeye eğilir; sıvada köşeden tavana çapraz bir çatlak, dipte kırıntı yığını vardır.
5. Çivili batı penceresinin tahtaları farklı yaşlardadır; çivilerin çevresi pas akıntısıyla lekelidir. Tahtaların arasından sızan ışık çizgisi yoktur, gece karanlıktır.
6. Bakır leğende yeşil bakır pası ve kurumuş su halkası vardır.
7. Sıva iki yerde dökülmüş, altından kerpiç görünür.
8. Döşemede kurumuş bir su birikintisinin halka izi vardır; ayak izleri bu izin üstündedir.

### Kare 6 — Cihannüma

1. Tavan 10 cm sarkar. Sızıntı deliklerinin çevresinde koyu lekeler vardır; bir delikten tavan tahtasının ucu sarkar.
2. Döşeme göle doğru 1,5° eğiktir. Eğim, döşeme kenarıyla duvar arasında açılan aralıktan okunur.
3. Pencere sırasının iki ucundaki pencereler içeriden eğri tahtalarla kapatılmıştır; tahtaların sayısı ve genişliği iki uçta farklıdır. Doğu ucundan ikinci pencere kanatsızdır (`K1-5`).
4. Pencere kayıtları 1–2° yamuktur, her pencerede ayrı yöne. Denizliklerin ikisi 3 cm inmiş, biri çürüyüp kırılmıştır.
5. Kırık cam parçaları denizliklerde ve döşemede durur. Bazıları ışığı yakalar.
6. Bir köşede kuş tüyleri ve pislik vardır; rüzgârın getirdiği kuru yapraklar köşede kümelenir.
7. Sıva tavan kenarı boyunca ayrılmış, yer yer düşmüştür; kırıntısı döşeme kenarında durur.
8. Ortadaki camlar açık kalır ve avludan görünür; en az üçü bütündür (§5a).

## 3. Yapılmayacaklar

- Sinüs, dalga ya da gürültü alanıyla bütün yüzeye yayılmış bükülme yapılmaz.
- Aynı hasar başka bir odaya kopyalanmaz.
- Düz kesilmiş delik, dikdörtgen sıva yaması ya da damgalanmış tuğla deseni kullanılmaz.
- Altında enkazı olmayan düşük parça bırakılmaz.
- Sahne dekoru gibi dizilmiş enkaz yoktur.
- Batı gotiği yoktur: örümcek ağı perdeleri, gotik mobilya ya da Batı tipi mezar taşı kullanılmaz. Köyün kendi şahideli baş taşları yalnız `docs/KORKU-KARELER.md` Kare 1'deki yerde, göl kıyısında durur.

## 4. Gerçek kaynaklar

Önce `docs/KAYNAKLAR.md` ve `kaynak/` içinde olan kullanılır; eksik olan buradan indirilir. Hepsi ücretsizdir ve herkese açık sitede kullanılabilir. Kimlikler bulunduğu gün kaynağın kendi listesinden okundu; açılmayan ya da bölgeye uymayan kimlik atlanır ve günlükte adı yazılır. Her indirme D5'in 4. adımındaki gibi girer: dizin satırı (boyut, SHA-256), `docs/KAYNAKLAR.md` satırı ve `docs/MALZEME-AVI.md`'de `indirildi (D5)`.

**Poly Haven** (CC0, hesap gerekmez; `https://polyhaven.com/a/<kimlik>`):
- Sıva ve duvar: `damaged_plaster`, `worn_mossy_plasterwall`, `worn_cracked_plaster`, `worn_plaster_wall`, `yellow_plaster_02` (tahta ve çamur üstünde sıva), `rough_plaster_brick_02`, `broken_brick_wall`.
- Kiremit: `roof_07` (eski, kırık, yosunlu), `clay_roof_tiles`, `clay_roof_tiles_02`, `clay_roof_tiles_03`, `ceramic_roof_01`.
- Ahşap: `old_planks_02`, `dark_wooden_planks` (çatlak, kırık), `moss_wood`, `old_wood_floor`, `distressed_painted_planks`, `roof_planks`.
- Pas: `rusted_shutter`, `rusty_metal_02`–`05`, `rust_coarse_01`.
- Çamur, silt, yaprak: `brown_mud_dry`, `brown_mud_leaves_01`, `forest_ground_06`, `cracked_red_ground`, `clay_floor_001`.
- Enkaz: `concrete_debris`. Tuğla ve beton kayıtları yalnız enkaz parçalarının rengi ve kırılma biçimi içindir; duvar yüzeyi olarak kullanılmaz.
- Model: `dry_branches_medium_01`, `dry_quiver_leaf`, `bark_debris_01`, `moss_01`, `nettle_plant`.

**ambientCG** (CC0, hesap gerekmez; `https://ambientcg.com/view?id=<kimlik>`): `Plaster007` ve `PaintedPlaster016` (kırık, eski sıva), `RoofingTiles014B`, `Rust009`, `Moss001`, `Moss002`. Su akıntısı ve leke çıkartmaları: `Leaking012A` ve öteki "Decal" türleri (`https://ambientcg.com/api/v2/full_json?type=Decal&limit=100`).

**Sketchfab** (her sayfa açılır; lisans CC0 ya da CC-BY değilse ya da model yapay zekâ üretimiyse atlanır. CC-BY 4.0: yazar adı `docs/KAYNAKLAR.md`'de ve sitenin Kaynaklar sayfasında yazılır; indirmek büyük olasılıkla ücretsiz hesap ister, bu yüzden kullanıcı indirir; `https://sketchfab.com/3d-models/<kimlik>`):
- Kırık kiremit ve enkaz yığını taraması `c7544d9183c24ed3a716f8255536afa8`.
- Çürük tahta `31cd6e2c92e44c2ebdb28367f9d144f1` ve `f20d249e4fb8415fbbc1f96a9b1ac4b6`.
- Kırık tahta `4a6097fdc19b45c59dc545ae57f78eca` ve `de9f2b52cc0f444ca9e48ba2bd1a4af9`.
- Taş enkaz `7aa1a1c3aebd40c982ac2e3cd201e7a8`.
- İç mekân enkaz taraması `26a39af97df845f49b4a16e33a5fa06a`.

**Fab ve Megascans** yalnız `docs/KAYNAKLAR.md`'deki Fab kuralıyla ve hesap gerektiği için kullanıcı kuyruğundaki tek satırla, yalnız sahneye pişirilerek kullanılır. **Kullanılmaz:** Textures.com, BlenderKit'in "Royalty Free" lisanslı varlıkları. Örümcek ağı yalnız tek tük ve gerçek ölçüde kullanılır; perde gibi asılmaz.

**Referans fotoğraflar** (Wikimedia Commons; her dosyanın lisansı kendi sayfasındadır): Harput evleri (`Category:Harput_Evi`, `Category:Şefik_Gül_Kültür_Evi`, `Category:Harput`), Malatya'nın eski evleri (`Category:Buildings_in_Malatya`), Türkiye'de terk edilmiş ve yıkık evler (`Category:Derelict_houses_in_Turkey`, `Category:Ruins_of_houses_in_Turkey`, `Category:Wooden_houses_in_Turkey`), terk edilmiş iç mekânlar ve su hasarı (`Category:Abandoned_interiors`, `Category:Water-damaged_buildings`, `Category:Peeling_paint`). Kayaköy (`Category:Kayaköy_village`) başka bir yörenin köyüdür: yalnız çökmenin nasıl olduğuna bakılır, biçim alınmaz. Var olmayan kategori atlanır.
