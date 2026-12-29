# Karasu Konağı — Evin tarifi

> Kullanıcı kararları, 17 Aralık 2026: ev, kullanıcının verdiği taş köy evi resminin **üslubuyla** yeniden tasarlanır (moloz taş, kırmızı kiremit, ahşap sundurma ve balkon, ayrı küçük taş yapı, kuru taş bahçe duvarı, kayalı toprak seki); ama küçük değildir: büyük, ürkütücü, acayip, odaları, dehlizleri ve gizli geçitleri olan, ilk görüşte ürperten bir yapıdır. Eski L biçimli konak, şahnişin, cihannüma ve evin dibindeki göl bırakıldı (git geçmişinde durur). Hikâye `docs/HIKAYE.md`, mekânlar ve hareket `docs/ODALAR.md`. Önce bütün oyun kaba kurulur (`blender/kaba/kur.py`); ince ayrıntı projenin sonunda oda oda yapılır.

## 1. Tek bakışta

Karanlık, sık bir ormanın ortasındaki bir açıklığın arkasında, yükseltilmiş kayalı bir toprak sekinin üstünde, üç kuşak ölü yıkayıcının elinde büyüyüp yayılmış bir taş yığını. Ortada üç katlı, kırma kiremit çatılı, dört bacalı ana gövde ve ön yüzünü baştan sona saran ahşap balkon. Önünde, batıda, alnı öne bakan yüksek beşik çatılı kanat ve uzun ahşap sundurması. Doğuya doğru alçak ve uzun bir kanat: sekiz küçük penceresi aynı aralıkla dizilmiş ölü odaları. Arkada, kuzeybatıda, ana gövdeye üstü kapalı ahşap bir köprüyle bağlanan dört katlı, piramit çatılı eski güvercinlik kulesi. Önde, sağda, ayrı küçük taş yıkama evi; evde yanan tek ışık onun penceresindedir. Göl evden görünmez: ormanın içinden, yaklaşık iki yüz metre aşağıda, kara bir parıltıdır.

İlk görüş: ziyaretçi ormandan açıklığa çıkınca evi aşağıdan, bütün genişliğiyle görür. Balkonda, kapıya dönük, kımıldamadan duran biri vardır.

## 2. Arazi

- Orman: kara çam, meşe ve ölü kavaklar; gövdeler sık, aralarında kaya, devrik ağaç, çalı. Bazı dallarda çaput, kurdele, küçük haç.
- Açıklık: sekinin önünde, eski yoldan gelen patikanın açtığı, yalnız birkaç kuru ağacın kaldığı alan.
- Göl (Karasu): güneybatıda, patikanın sonunda; kıyısında ziyaretçinin arabası yarı batık, ve su yolu dehlizinin taş ağzı.
- Yıkık şapel ve mezarlığı: kuzeydoğuda, ormanın içinde, yaklaşık yetmiş metre ötede; altında kemiklik.
- Seki: yaklaşık 68 × 52 m, çevresinden iki metre kadar yüksek, eğimli toprak yamaçları ve yuvarlak iri kayalarla. Üstünde alçak kuru taş duvar, ön ortada tahta kapı ve sekiye çıkan taş basamaklar. Köşelerde kırmızı başlı kazıklar ve aralarında kırmızı ip: Hatun'un tuz ve kurdele sınırı. Arkada duvar yoktur, orman sekinin dibine kadar gelir.
- Kırk mezar: kuleye giden köprünün dibinden başlar, evin arkası ile doğusu boyunca dolanır, yıkama evinin doğusunda biter (`blender/kaba/arka.py`). Boyları ziyaretçinin kırk yaş gününün boylarıdır, hepsinin ayak ucu göle bakar.
- Şapel yolu: evin arkasından, sekinin duvarsız kuzey kenarından ormana girer, altmış metre kadar sonra yıkık şapelin güney kapısına varır; kenarında yedi dinlenme taşı durur (`blender/kaba/sapel_yolu.py`).

## 3. Kütle

| Parça | Tarif |
|---|---|
| Ana gövde | 22 × 14 m, üç kat (zemin, birinci, ikinci) ve tavan arası; kırma kiremit çatı, dört taş baca. İkinci katın ön yüzünü baştan sona saran, payandalı, direkli, kendi saçaklı ahşap balkon; korkuluğun çubuklarından bazıları eksik. |
| Batı kanadı | 11 × 11 m, iki kat; alnı öne bakan dik beşik çatı. Altta başoda, üstte taziye yatakhanesi. Doğu yüzü boyunca uzun ahşap sundurma, önden üç taş basamak; evin asıl kapısı sundurmadadır. Başodadan mutfağa bir kapı açılır. |
| Ölü odaları | Doğuda, 20 × 8 m, tek kat, alçak beşik çatı. Kuzeyde koridor, güneyde sekiz hücre; her hücrede bir teskere ve yüksek, dar bir pencere. Tavanla çatı arasında hücrelerin üstünden geçen sürünme boşluğu. |
| Kule | Kuzeybatıda, 6 × 6 m, dört kat, piramit kiremit çatı; üst katı dört yana açık güvercinlik. Zemin kapısı kilitlidir; kuleye yalnız lohusa odasından çıkan üstü kapalı ahşap köprüden girilir. |
| Yıkama evi | Önde, doğuda, 6 × 6 m, tek kat, kendi beşik çatısı ve bacası; tek kapı, tek pencere. Yerinde, su yoluna inen bir ızgara. |

Ölçüler kaba kurulumun ölçüleridir; oran ve yerleşim korunur, ayrıntıda değişebilir.

## 4. Yeraltı ve gizli yollar

- **Mahzen:** ana gövdenin doğu yarısının altında, ahırdan taş merdivenle inilir. Kışın toprak donunca gömülemeyen ölüler burada, tuz küplerinde beklerdi.
- **Yıkama dehlizi:** mahzenden doğuya, ölü odalarının altından geçip yıkama evinin ızgarasının altına çıkar.
- **Su yolu:** yıkama evinin altından ormanın altına, göle kadar inen uzun, alçak dehliz. Yetmiş yıl boyunca ölülerin yıkama suyu buradan göle aktı. Ağzı göl kıyısındadır; gecenin başında içine yalnız bakılır, sonunda ziyaretçi buradan çıkar.
- **Sami'nin oyuğu:** yıkama dehlizinin ucundan kırkıncı mezarın dibine, elle kazılmış, altı metrelik dar bir delik; toprağı ahırdaki çuvallardadır.
- **Kemiklik dehlizi:** mahzenden kuzeydoğuya, şapelin altındaki kemikliğe; kemiklikten şapelin içine dar bir merdiven çıkar.
- **Sürünme dehlizi:** başodadaki kürsünün altındaki kapaktan, mutfağın altından mahzenin batı duvarına; diz üstü geçilir.
- **Duvar içi geçit:** birinci katta Hatun'un odası ile lohusa odası arasında çift duvar; Hatun'un dolabının arka tahtasından girilir, lohusa odasındaki bir panodan çıkılır. Duvardaki delikten yatak görünür.
- **Yük kuyusu:** mutfağın köşesinden tavan arasına kadar çıkan dar bir kuyu; ipi ve kovası vardır, bir insan sığar.
- **Ölü odalarının çatı boşluğu:** son hücrenin tavanındaki kapaktan girilir; hücrelerin üstünden geçerken tahta aralıklarından aşağısı görülür.

## 5. Yüzey ve eskime

- **Duvarlar:** moloz taş, köşelerde iri taşlar; derzler oyulmuş, dipte yosun. Ana gövde ormana doğru hafifçe yatmıştır; çatlak balkondan çatıya çıkar.
- **Ahşap:** direkler, korkuluklar, köprü ve kepenkler grileşmiş, çürümüş; bir kepenk tek menteşeden sarkar.
- **Çatılar:** kiremitlerin bir kısmı kayıp, mahyalar yer yer çökük; kulenin çatısında kuş pisliği ve delikler.
- **Işık:** ev yaşar: yıkama evinin penceresinde mum, birinci kattaki sofanın penceresinde televizyonun mavi titreşimi, mutfak bacasında ince bir duman; oyun boyunca öteki pencerelerde mum ışıkları belirip söner (`docs/ODALAR.md`).
- Eskimenin her izinin görünür bir nedeni vardır: kök, yağmur, oturma, kırk yıl.

## 6. Gecenin yürüyüşü

Sıra hikâyenindir (`docs/HIKAYE.md` §3.10).

1. **Eve giriş:** kıyı → orman yolu → açıklık → bahçe kapısı → taş yol → sundurma → **başoda** (batı kanadı) → **mutfak** ve kuzeyindeki **yıkanma yeri** → **taşlık** (ana merdiven).
2. **Kaçış ve dönüş:** taşlığın arka kapısından evin arkasına → **kırk mezar** → **şapel yolu** → **şapel** → **kemiklik** ve dehlizi → **mahzen** → **ahır** → doğudaki kapıdan **ölü odaları** koridoru → yeniden taşlık.
3. **Yukarı:** birinci katta **sofa**, **misafir odası**, **beşik odası**, **lohusa odası** (ve kule köprüsü); duvarın içindeki geçitten **Hatun'un odası**. İkinci katta **aynalar odası**, **fotoğraf odası**, **ev mescidi**, **balkon**; batı kanadının üstünde **taziye yatakhanesi**. Dar merdivenle **tavan arası**.
4. **Aşağı:** yük kuyusundan mutfağa → dışarı → **kırkıncı mezar** → Sami'nin oyuğu → yıkama dehlizi → ızgaradan **yıkama evi** → su yolu → yeniden **kıyı**.

Oyun başladığı yerde, kıyıda biter. Oda oda gezmekte ziyaretçi serbesttir; sırayı yalnız kapanan ve açılan yollar kurar.
