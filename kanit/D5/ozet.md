# D5 — Geometri ara denetimi

## 9 Aralık — Sıva döküntüsü ve canlı OpenGL oturumu

64 tarama profilli parça dört grupta (22/13/17/12), gerçek avlu zemini üzerinde 60 karede yerleşti. Yaklaşık 14,1723 L kaybın 8,7709 L'si temsil edildi; yüzey temas farkı 0,4475–0,4500 mm, en büyük son hareket 0,001 mm. Kayıt EXIT:0. Kalan ince kırıntılar ve akıntı izleri henüz yok. Kullanıcının "tamam" onayıyla yalnız proje oturumu OpenGL'e geçirildi. 9877 bağlantısı, iki ayrı gerçek ön plan görüntüsü ve render sonrası modelleme ekranı doğrulandı. Vulkan sistemden kaldırılmadı; kalıcı kararlılık henüz kanıtlanmadı.

`uretim/D5/materials-06-avlu.png` — canlı CPU Cycles, 1920×1080, 48 örnek, 78,30 s, EXIT:0. Tam boy JPEG incelendi. Yeni görüntüleme altyapısına bağlı görünür bir render bozulması yok; kontrollü hız karşılaştırması yapılmadı. Yakın çalışma görüntüsünde sıva parçalarının dokusunda üçgen çizgileri ve uzama var. Cephe hâlâ fazla düzgün. Görsel kabul yok; sonraki adım kırıntı dokularını ve ince döküntüleri iyileştirmek.

## 9 Aralık — Sıva kırıklarının ince kenarları

Mevcut taşıyıcı dolgu, 15 cm hatıl, açıklıklar ve 493.452 kerpiç tarama yüzü korundu. Malatya 2124 ve gerçek kerpiç taraması yeniden incelendi. Dört sınır, taramadan alınan 301/216/255/181 örnekle, sekiz derinlik halkası ve en çok 8 mm yanal kaymayla işlendi. 11.436 kırık yüzeye taramanın fotoğraf UV'leri aktarıldı. Kapalı sıva hacimleri doğrulandı; toplam kayıp hacmi yaklaşık 14,172 litre, kesin döküntü kütlesi değildir. `var/agent/D5-facade-rims.json` ölçüleri, `facade-rims` yeniden kurulum adımını tutar.

`uretim/D5/materials-05-cephe-detay.png` — canlı Blender, 1920×1080, 48 örnekli CPU Cycles, 163,85 s, EXIT:0. Tam boy JPEG açıldı ve 03 ile karşılaştırıldı. Eş kalınlıklı kahverengi çerçeve giderildi, kırık sınırı daha doğal. Geniş sıva yüzeyi ve doğrama hâlâ temiz, hatıl fazla düzgün, döküntüler ve akıntı izleri yok. Kendi puanlarım 5/6/5/4/6/2/5. Dört bağımsız dış cephe incelemesi zaten kullanıldığından yeni bağımsız tur yok; nihai kabul yok. Sonraki adım dört döküntü yelpazesinin fiziksel yerleşimi.

## 9 Aralık — Fiziksel cephe sıvası ve gerçek kerpiç

Malatya 2124 ve 2007 fotoğrafları yeniden açıldı; bölgesel karşılaştırma, Ağın rölövesi değildir. Mevcut Pared interior adobe taramasının gerçek fotoğraf ve geometri izdüşümü incelendi. GU-G1 ve GU-KB'nin 56,95075 m² ölçülü duvar yüzeyi, mevcut açıklıklar korunarak 18 mm kireç sıva, 14 mm toprak sıva, 15 cm ahşap hatıl ve taşıyıcı dolgu olarak ayrıldı. Dört kayıp 60×45, 41×34, 48×36, 36×30 cm. Kaynak izdüşümünden elle izlenen sınırlar ve 493.452 gerçek tarama yüzü, korunmuş UV'ler ve 12 mm'ye uyarlanmış derinlik kullanıldı. Kaynağın özgün metrik ölçeği doğrulanmış değildir; fiziksel kayıp ölçülerine uyarlandı. Plaster007, Clay Plaster ve mevcut ahşap fotoğraf kaplamaları kullanıldı. `var/agent/D5-facade-losses.json` kayıp ve yüz sayılarını içeriyor. Sıva katmanları kapalı hacim olarak doğrulandı; kayıt EXIT:0.

`uretim/D5/materials-03-cephe-detay.png` ve `materials-04-avlu.png`: görünür Blender, 1920×1080, 48 örnek, CPU Cycles, gürültü giderme, 146,09/85,72 saniye, EXIT:0; JPEG kopyaları tam boy açıldı. Bağımsız Sol puanları (fotoğraf/yöre/malzeme/eskime/ışık/tekinsizlik/işçilik) 03: 5/6/5/4/7/3/4; 04: 5/7/4/4/7/3/4. Kendi puanlarım 03: 4/6/4/3/6/2/3; 04: 4/6/4/3/6/2/4. Kerpiç ve ahşap görünür ancak eş kalınlıklı köşeli kırık çevresi yapaydır; ana köşedeki kaplama geçişi ve fazla düzgün saçaklar da kusurdur. Sonraki adım gerçek kırık kenarların değişken derinlikli iyileştirilmesi ve dört kaybın döküntülerinin zemine yerleşmesi. Bu iki kare ara malzeme incelemesidir, gri kapı veya nihai film karesi kabulü değildir.

## 9 Aralık — Gerçek kaplamaların Cycles incelemesi

Kullanıcının her kaplama sonrası yüksek kaliteli render isteğiyle avludan ayrı inceleme kamerası kullanıldı (göz 1,62 m; ana altı kamera değişmedi). Gerçek HDRI ve yönü ölçülü gün batımı ışığıyla 1920×1080, 32 örnek, gürültü giderme açık iki canlı CPU Cycles render alındı: `uretim/D5/materials-01-avlu.png` ve `materials-02-avlu.png`, 61,68 ve 61,85 saniye, EXIT:0. İkisi de tam çözünürlüklü JPEG olarak açıldı. İlk karede sağ kanadın taş dokusu yatay şeritlere dönüşüyordu; metre koordinatlı yüz UV'si ile giderildi. Avlu duvarlarına döşeme dokusu yerine taş duvar taraması atandı; 105 taş malzeme yuvası (7 yeni sınıflandırma), toplam 2.239 yuva korundu. İkinci karede uzama yok.

Bağımsız Sol değerlendirmesi (fotoğraf/yöre/malzeme/eskime/ışık/tekinsizlik/işçilik): 01 için 4/6/3/3/6/3/3; 02 için 5/7/4/3/6/3/5. Kendi değerlendirmem 3/6/3/3/5/2/2 ve 4/6/3/3/5/2/4. En büyük kalan kusur sağ kanadın tekrar eden sıva deseni, düz cephe ve gerçek kırık katmanların yokluğu. Kalkmış kiremit, sarkan saçak tahtası ve yüzeysel sıva dökülmesi okunuyor; diğer eskime izleri zayıf. Geometri, çevre ve korku tamamlanmadı; bunlar ara malzeme incelemesi, gri kapı veya film karesi kabulü değil.

## 9 Aralık — Gerçek malzemelerle çalışma görünümü

Kullanıcının kararıyla geometri çalışması artık gerçek dokularla gösteriliyor. İki fotoğraf kaynak levhası incelendi; mevcut lisanslı kaynaklar arasından Rocks025 (1,9 m), White Rough Plaster (1 m), Plaster007 (1 m), Old Planks 02 (2 m), Old Wood Floor (3 m), Clay Roof Tiles 02 (2,5 m), Brown Mud Dry (1,3 m), Ground108 (1,5 m), Monastery Stone Floor (1,8 m) ve Rust Coarse 01 (2,2 m) seçildi. 2.239 malzeme yuvası: 98 taş, 62 dış sıva, 38 iç sıva, 1.663 doğrama/taşıyıcı ahşap, 101 döşeme/tavan, 177 kiremit, 49 toprak, 4 yol, 27 taş döşeme, 20 demir. Metre ölçekli UV, taşta kutu izdüşümü, yönlü ahşap ve kiremitlerin kendi geometrisine kil fotoğrafı; renk, pürüzlülük ve kabartma haritaları bağlı. Orijinal tarama dosyaları korunuyor. `surface-preview` gerçek malzemeleri, `surface-grey` özgün tanı malzemelerini geri getirir.

`var/agent/D5-surface-overview.jpg` ve `D5-surface-pass-visible.png` tam boy incelendi; kaplamalar görünür ve kayıt başarılı. Geometri aynı: cephe hâlâ maket gibi muntazam, sıvadaki tekrarlar belirgin, derin kayıplar ve gerçek kerpiç/hatıl henüz yapılmadı, su ve eşya yer tutucuları kaplanmadı. Bu, ışıklandırılmış film karesi veya görsel kabul değildir. Sonraki hasar adımları dokulu çalışma görünümünde devam edecek; tanı kapısı ayrıca korunuyor.

## 9 Aralık — Denizlikten düşen ahşaplar

G6'nın eksik çıkma alanının altında gerçek ladin taramasından 9,18, 6,23, 4,26 ve 2,46 cm boylarında dört parça yerleştirildi. Kutu hacimleri toplamı 428 cm³, yaklaşık kayıp zarfı 620 cm³; bunlar birebir kırık eşleri veya kesin kayıp kütlesi değil. Gerçek döşeme üzerinde 60 kare, 36 alt adım, 50 iterasyon; temas 0,496–0,500 mm, son beş kare hareket sıfır, mevcut camların sınırlayıcı zarflarına en küçük uzaklık 32,68 mm. Fizik dünyası kaldırıldı ve kayıt EXIT:0. Ölçüler `var/agent/D5-cih-sill-debris.json` içindedir. İlk görüş kapalıydı; dört parçanın tamamına ulaşan ışınlarla 0,52 m yakın görüş seçildi, `D5-cih-wood-detail.png` açıldı. Benzer tarama silüetleri ve döşemedeki çizgilenme görsel kusur olarak kaldı; son kabul yok.

## 9 Aralık — Denizlik birleşimi ve kırılan camların fiziksel yerleşimi

G6'da düzgün ek blok kaldırıldı, mevcut gerçek ladin taraması tek parça olarak 23,61 cm uzunlukta, 8,40 cm çıkmada ve 3 cm düşüşte uyarlandı. Önceki taramaya göre eksen ölçekleri 2,45689/1,61333/0,749995; 16.271 noktanın 880'i taşıyıcı çekirdeğin sınırları içinde. Özgün tarama UV'leri ve tarama malzemesi korunuyor; bu eş oranlı bir ölçüm değil, denizlik biçimine uyarlamadır. `D5-cih-refined-visible.png` tam boy incelendi: ek blok kalkmış, kırık lifler tek parça okunuyor; çevrenin eskitmesi tamamlanmadı.

11 eksik cam alanı 138 üçgene ayrıldı; 0,2730793 m² (eksik alan 0,2730794 m²), 2,5 mm kalınlık, 1,70675 kg. İlk yüksekten düşüşte bir parça savruldu, ikinci deneme aşırı tutucu daire yerleşiminde durdu; ikisi de geri alındı. Son denemede üçgenlerin düzlem izdüşümleriyle çakışma önlendi, gerçek döşeme kutuları ve sarkık denizlik üzerinde kısa yerçekimi çökelmesi hesaplandı (60 kare, 48 alt adım, 60 iterasyon). 135 parça döşemede, 3 denizlikte; en büyük son beş kare hareketi 0,409 mm, yüzey farkları 0,344–3,754 mm. Tam yükseklikten düşüş değil, son çökelmedir. `var/agent/D5-cih-glass-debris.json` her parçanın ölçüsünü, kayıp cam kaynağını ve son konumunu saklar. `D5-cih-glass-visible.png` kısmi gri çalışma alanını gösteriyor; son G2 yakın plan ekran yakalaması yalnız pencere başlığını içerdi. Görsel kabul ve gri kapı henüz yok. Kayıt EXIT:0; eksik denizlik ahşabının yerleşimi bekliyor.

## 9 Aralık — Canlı görünümün geri kazanılması ve denizlikler

Önceki pencerenin takılı kalan avlu görüntüsü tekrar gözlendi. Normal kapatma sonrası yalnız proje penceresi temiz başlangıçla, Vulkan açık olarak yeniden açıldı. `D5-fresh-vulkan.png`, `D5-cih-owned-focus.png` ve `D5-cih-sills-visible.png` (var/agent) tam boy incelendi: pencere sırası, G2 yakın planı ve G6 kırık denizlik görünümü gerçekten değişiyor. Sorunun kalıcı olarak giderildiği veya sürücü kaynaklı olduğu henüz kanıtlanmadı.

Malatya ve Gaziantep referansları yeniden incelendi; G2 ve G6 kasaları farklı yönlerde 1,65° ve 2° eğildi, başlık yer değişimleri 2,52 ve 3,05 cm. Her iki denizlik çıkmasının ucu 3 cm aşağı indi. G6'nın taşıyıcı tabanı yerinde; gerçek ladin taraması 0,1800248 eş oranlı ölçekle yaklaşık 9,61 × 5,95 × 6 cm. Sınır kutusu birleşim örtüşmesi 4 mm, eksik çıkma uzunluğu 16,39 cm. Kırık lifler okunuyor ancak bitişikteki temiz, köşeli ahşapla birleşimi yapay; temas dayanımı kanıtlanmış değildir. Kalan kırık ahşap ve cam parçalarının fiziksel yerleşimi bekliyor. `var/agent/D5-cih-sills.json` ölçüleri ve dönüşümleri tutuyor. Canlı kayıt EXIT:0; gri kapı veya görsel kabul yok.

## 9 Aralık — Cihannümanın ortak pencere sırası

Tam boy açılan `malatya-2123.jpg`, `malatya-2007.jpg` ve `gaziantep-derelict.jpg` gerçek ahşap kayıt, ince çerçeve, eksik kanat ve yaşlı yüzey biçimleri için bölgesel karşılaştırmadır; Ağın'a ait ölçülü cihannüma rölövesi değildir. Planın yedi adet 55 × 95 cm açıklığı korundu. 197 parça iki kareye aynı nesneler olarak bağlandı: 25 sağlam ve 11 kırık 2,5 mm cam (36 camın %30,56'sı), doğudan ikinci kanat ve altı camı yok, ortadaki 18 cam sağlam. Bir uçta üç düşey, diğerinde dört yatay tahta ile farklı onarımlar yapıldı. Kırık camların ayrılan parçalarının geometrisi `var/agent/D5-cih-glass-loss.json` içinde; fiziksel çökelme ve kasa/denizlik deformasyonu henüz yapılmadı. Cam kırıkları tekil modellenmiş geometridir; gerçek kırık cam taraması olarak sunulmaz.

Canlı kayıt EXIT:0, ancak Blender'ın kendi ekran yakalaması siyah; işletim sistemi görünümünde önceki avlu alanı görülüyor. `D5_06_cihannuma` aktif kamera ve CAMERA görünümü doğrulandı, tek yenileme geçerli görüntü vermedi. Görüntü sorunu çözülmeden görsel kabul verilmeyecek; gri kapı başlamadı.

## 9 Aralık — Merteklerden düşen gerçek ahşap kırıntıları

İki mertek kaybının ölçüsüne göre UV'li gerçek ladin taraması eş oranlı olarak 0,0431785 ve 0,2061600 ölçeklendi (en uzun boyut 2,3 ve 11,0 cm). Bunlar gerçek kırığın birbirini tamamlayan parçalarının taraması değil, ölçülü yerleşim için seçilmiş küçük ahşap kırıntılarıdır. Gerçek avlu döşemesi çarpışma yüzeyi olarak kullanıldı; 60 kare, 24 alt adım ve 40 çözüm iterasyonu. Son beş karede ölçülen hareket sıfır, yüzey temas farkı yaklaşık 1 mm, yürüyüş hattından uzaklık 3,10 ve 2,75 m. Canlı Vulkan Blender kayıt sonucu EXIT:0. Tam çatı yüksekliğinden düşüş değil, zemin yakınındaki son çökelme hesaplandı.

Kayıt: `var/agent/D5-fallen-timber.json`. Modern geçmeli kiremit profilleri yeniden görüldü ve bütün parçalar reddedildi; gerçek geleneksel kil enkazı bekliyor. Blender ön planda olmadığı için pencere görüntüsü alınmadı; görsel kabul veya gri kapı iddiası yoktur.

## 8 Aralık — Mahya, saçak birleşimleri ve düzensiz kiremit kayıpları

139 ayrı kavisli mahya ve eğik birleşim kiremidi, 44 ayrı alın tahtası ve tek çivide 32° sarkan 60 cm kırık tahta canlı Blender'da kuruldu. K1-4'ün iki gerçek taranmış merteği yerinde korundu. Kapak biçimi ve 30,2–32,8 cm genişlikleri yapım tercihi; özgün Ağın çatı kapağı ölçümü değil. K1-2'nin 139 saçak konumundan 28'i, hasar noktasına göre eşit aralıklı olmayan 5/8/7/8 kümelerine ayrıldı; beş kiremit farklı açılarda ve mesafelerde kaydırıldı. 9.484 olağan kiremit örneği korundu, iki canlı kayıt EXIT:0.

Tam boy açılan katı görünüm kayıtları: `var/agent/D5-fascia-viewport.png`, `D5-hip-viewport.png` ve `D5-eave-adjusted.png`. Son görünümde birleşimlerin büyük ölçüde kapandığı ve sarkan tahtanın okunduğu görüldü. Sağlam kiremit sıraları halen fazla muntazam; kırık kenarlardaki küçük parçalar, düşen ahşap ve gerçek kil enkazı eksik. Kiremit taraması adayları kullanıcı kuyruğunda; mevcut modern profilli enkazın bütün kiremitleri kullanılmayacak. Gri kapı ve bağımsız göz bekliyor.

## 8 Aralık — Gerçek mertek taramalarının yerleşimi

Canlı Blender'da üç lisanslı tarama incelendi: `var/agent/D5-real-scan-viewport.png`, `D5-scan-beam.png`, `D5-scan-rubble.png`. Kırık ladin taramasındaki UV'li 23.527 yüzlü ağ kullanıldı; aynı sınırları örten UV'siz 423 yüzlü düşük ayrıntılı ağ kullanılmadı. Kaynak birimleri, 12 cm mertek genişliğine eş oranlı 0,36305 ölçeklendi; özgün taramanın fiziksel ölçeği doğrulanmış değildir. `kaynak/model-index.json` içindeki `olcek.K1-4` ve `var/agent/D5-rafter-scan-placement.json` yerleşim kayıtlarını tutar.

İki mertek ucu sırasıyla 2,3 ve 11,0 cm geride; birleşim sınır kutularında 4,3 cm boyuna örtüşme var (mühendislik bağlantı dayanımı ölçümü değildir). `var/agent/D5-rafter-scan-viewport.png` tam boy açıldı; iki lifli uç görülüyor. Saçak alın tahtası, düşen ahşap, kiremit parçaları, mahya örtüsü ve genel eskime eksik. Kiremit enkazı taramasında modern geçmeli kiremitler bulundu; bütün hâlde kullanılmayacak, ancak ayırt edilemeyen küçük gerçek kil kırıkları ayrıca değerlendirilebilir. Ücretsiz kavisli kırık kiremit taraması için Poly Haven ve Sketchfab aramaları uygun hazır ağ doğrulamadı. Gri kapı turu başlamadı.

## 8 Aralık — Üçüncü denetimden sonraki ölçülü çatı ara adımı

Eski prosedürel denemeler kabul edilmemiştir. Yeni zincir, ölçülü gri gövdeden `blender/d5_kur.py` (clay-only, roof-geometry) ile canlı Blender'da çalıştı. Malatya 2009 ve 2123 fotoğrafları tam boy incelendi; geleneksel oluk/kapak kiremit ölçüleri KAYNAKLAR'daki üretici verileriyle karşılaştırıldı. Yöresel özgün kiremit boyutunun ölçümü değildir.

9.484 değerlendirilmiş ayrı kiremit örneği, 942 tahta/mertek/çıta; güney saçakta 139 konumdan 28'i eksik (%20,14), 5 kaymış; mahya ve köşe destek düşümleri 15 ve 5 cm. Eksik parçaların dünya koordinatları `var/agent/D5-roof-loss.json` içinde. Canlı kayıt EXIT:0.

Öz denetim: `var/agent/D5-roof-viewport.png` 1600 piksel katı görünüm; açıldı, render değildir. Kiremitler fazla düzgün, hasar kümeleri benzer aralıklı, mahya ve eğik birleşim örtüleri eksik. K1-3 gerçek enkaz ve K1-4 taranmış kırık mertekler henüz yerleştirilmedi. Bu nedenle hiçbir hasar kaydı tamamlanmış sayılmadı, gri kapı turu başlatılmadı. Aşağıdaki eski çalışmalar yalnız tarihsel kayıttır.

Bu dosya, D5'in altı karelik gri kapısının henüz tamamlandığını göstermez. Aşağıdaki yakın planlar nötr ışıklı ara denemelerdir. Üretim dosyaları ve referans fotoğrafları git dışında kalır.

## Hasar dayanakları

| Hasar kimliği | Fotoğraf dayanağı (`uretim/referans/D5/`) | Gözlenen ve kullanılan özellik |
|---|---|---|
| K1-1, K1-2 | `malatya-2009.jpg` | Kiremit sıraları, taşıyıcı ahşap ve saçak ilişkisi; fotoğraf sayısal sehim ölçüsü değildir. |
| K1-4 | `malatya-2123.jpg` | Saçak altındaki düzensiz açıklıklar; kopmuş mertek uçları henüz modellenmedi. |
| K1-6, K5-7 | `malatya-2124.jpg`, `malatya-2007.jpg` | Sıva kaybı, altlığın ve ahşap karkasın açılması; dolgunun bileşimi fotoğraftan tek başına belirlenemez, yöre yapım tekniği MIMARI.md M2/M12'den alınır. |
| K1-7, K3-5 | `malatya-2123.jpg`, `malatya-2007.jpg`, `water-flaking-render.jpg` | Açıklık köşelerinden başlayan çatlak, suyun yerel güzergâhı ve ince pullanma; son fotoğrafın tuğla altlığı kullanılmaz. |
| K1-10, K2-7 (bekliyor) | `water-efflorescence.jpg`, `malatya-2123.jpg` | Kapiler nem, yerel kabuksu kayıp ve dip derzleri; su seviyesi ve kireç kabuğunun kimyası fotoğraftan ölçülmez. |
| K3-1, K5-2 (bekliyor) | `konya-01.jpg`, `konya-02.jpg` | Yalnız düşen parçaların boyut çeşitliliği ve yerçekimiyle birikmesi; modern betonarme ve pişmiş tuğla yapı malzemesi olarak yasak. |

Lisansların tamamı `docs/KAYNAKLAR.md` ve yerel `uretim/referans/D5/index.json` içinde. Diğer hasarların referans eşleştirmesi ve bütün altı gri kapı karesi henüz bekliyor.

## Sıva yakın planları — ikinci deneme

`uretim/D5/plaster-study-2-main-lintel-drip.png` ve `plaster-study-2-lohusa-window-edge.png`: görünür Blender, 1280 × 720, 16 örnek, 18,47 ve 21,27 saniye. İlk denemeyle aynı yakın planlar ve iki gerçek fotoğraf bağımsız göz tarafından tam boy açıldı. Rapor: `var/agent/D5-decay-plaster-eye-2.json`.

| Kare | Fotoğraf | Yöre | Nedensel eskime | Eski/yıpranmış | Nötr ışık | Tekinsizlik | İşçilik |
|---|---:|---:|---:|---:|---:|---:|---:|
| Dış sıva | 3 | 4 | 5 | 4 | 9 | 2 | 3 |
| Lohusa sıvası | 3 | 4 | 5 | 4 | 9 | 2 | 4 |

**Kabul edilmedi:** çatlaklar artık açıklıklarla birleşiyor, ama ince sıva yerine üçgen yüzeyli kalın kabuk görünümü var; kerpiç ve hatıl görsel olarak ayırt edilemiyor. Gerçek kireç döküntüleri henüz yerde değil, yalnız yerleşim maskesi var. Üçüncü geometri düzeltmesi kırık kesit kalınlığını, çok ölçekli ince parçaları, yerel toprak erozyonunu ve görünen hatılı ele almalı.

## Ana çatı ara denetimi

İki render canlı olarak tamamlandı (1280 × 720, 16 örnek, 12,38 ve 18,19 saniye). Her ikisi ve gerçek Malatya fotoğrafı tam boy açıldı; bağımsız rapor `var/agent/D5-decay-roof-eye-1.json`.

| Kare | Fotoğraf | Yöre | Nedensel eskime | Eski/yıpranmış | Nötr ışık | Tekinsizlik | İşçilik |
|---|---:|---:|---:|---:|---:|---:|---:|
| Avlu kapısı | 3 | 6 | 2 | 2 | 5 | 2 | 5 |
| Saçak yakın planı | 5 | 7 | 4 | 3 | 8 | 2 | 5 |

**Kabul edilmedi:** eğik mahya birleşimlerinde kapak aralıkları, kiremitlerde fazla düzenli hizalanma, saçak altı ve çıtaların zayıf okunması. Avlu kapısından mahya görünmüyor; hasar gerçek saçak altı ve mertek uçlarında okunmalıdır, kamera değiştirilmez.

## Ana çatı ve saçak — ikinci ara denetim

327 kısa köşe kiremiti, 128 mahya kapağı ve kireç yatakları; 464 yerel oturuş değişikliği, 116 mertek, 41 alın tahtası. Güney saçakta 60 cm kayıp, iki kırık mertek ucu ve tek çivide 27° sarkan tahta. Üç yeni 1280 × 720 nötr canlı render (12,68 / 17,26 / 15,38 s; tamamı EXIT:0) tam boy açıldı. Bağımsız rapor `var/agent/D5-decay-roof-eye-2.json`.

| Kare | Fotoğraf | Yöre | Nedensel eskime | Eski/yıpranmış | Nötr ışık | Tekinsizlik | İşçilik |
|---|---:|---:|---:|---:|---:|---:|---:|
| Avlu kapısı | 4 | 7 | 4 | 3 | 6 | 2 | 5 |
| Saçak üstü | 5 | 7 | 5 | 4 | 8 | 3 | 6 |
| Kırık saçak altı | 5 | 7 | 5 | 5 | 8 | 4 | 5 |

**Kabul edilmedi.** Mahya büyük ölçüde kapandı; sarkan parça yakında okunuyor. Kalan kusurlar: düzenli saçak çizgisi, yerel kama boşlukları, yapay lif dişleri ve sıvanın kalın kristalimsi görünümü. Yeni gerçek kaynaklar indirildi, henüz sahneye uygulanmadı. Daha güçlü eskime için tekil oyuklar yerine birbirine bağlı hasarlar, gerçek malzeme farkları ve düşen parçalar gerekli.

## Avlu ve taş örgüsü — birinci ara denetim

K1-5/9/10/11: 1.071 taş duvara yerleştirildi, üç taş düştü, 1.353 avlu taşı işlendi. 36 cam konumunun 11'i kırık, ortadaki 18'i sağlam; iki uç pencere tahtalı, bir kanat eksik. Kepenk 30° dönük. `uretim/D5/facade-study-1-gate.png` ve `facade-study-1-stones.png`, 1280 × 720, 16 örnek, 11,74 ve 18,93 saniye; canlı render ve tam boy inceleme. Malatya 2123 ve 2009 referansları yeniden açıldı.

| Kare | Fotoğraf | Yöre | Nedensel eskime | Eski/yıpranmış | Nötr ışık | Tekinsizlik | İşçilik |
|---|---:|---:|---:|---:|---:|---:|---:|
| Avlu kapısı | 4 | 6 | 4 | 3 | 8 | 3 | 5 |
| Taş yakın planı | 3 | 5 | 5 | 4 | 8 | 2 | 4 |

**Kabul edilmedi.** Bağımsız göz: 64ee6192102f475b880093606393650d. Pahlar ve sıralar fabrikasyon taş izlenimi veriyor; derzler fazla derin, döşeme yüksek ve düzenli, üç düşmüş taş dik duruyor. Kireç kabuğu, silt, ot ve fiziksel enkaz zinciri henüz yok. Gerçek taramalardan türetilen taş biçimleri ve düzensiz harç yatağı öncelikli; çatı, kepenk ve pencere hasarları sabit göz noktasında daha okunur olmalı. Kullanıcının indirdiği beş tarama henüz bu sahneye yerleştirilmedi.

## Avlu ve taş örgüsü — tarama geometrisiyle ikinci ve üçüncü ara denetim

Şefik 1165 taş ayrıntısı ve Harput 82084 fotoğrafı gerçek taş örgüsünün sıkı oturuşunu, küçük dolgu taşlarını ve yerel harç aralarını gösteriyor; Yaycı ve Malatya fotoğrafları duvar kayıplarının yerel nedenlerini destekliyor. Kaynaklar daha önce kataloglanan üç CC0 Poly Haven modeli: Rock Moss Set 01, Rock Moss Set 02 ve Stone 01. 17 ayrı ağ bileşeni ve 204 yönlendirilmiş biçim. Üçüncü deneme: 971 duvar taşı, üç düşen taş, 1.126 avlu taşı. Açıklıkların ölçüleri korunuyor.

İki turda dört görünür 1280 × 720, 16 örnekli render tam boy açıldı: `uretim/D5/facade-study-2-gate.png`, `facade-study-2-stones.png` (12,48 / 20,29 s), `facade-study-3-gate.png`, `facade-study-3-stones.png` (14,20 / 21,93 s); EXIT:0. Bağımsız gözler: 6e2e1b5d3846406f9b7cbe5329c8c954 ve 5f07502f51b549fd85947b6ddea23072.

| Kare | Fotoğraf | Yöre | Nedensel eskime | Eski/yıpranmış | Nötr ışık | Tekinsizlik | İşçilik |
|---|---:|---:|---:|---:|---:|---:|---:|
| V2 avlu kapısı | 3 | 6 | 4 | 3 | 7 | 3 | 4 |
| V2 taş yakın planı | 3 | 5 | 3 | 3 | 7 | 2 | 4 |
| V3 avlu kapısı | 5 | 7 | 5 | 4 | 8 | 3 | 5 |
| V3 taş yakın planı | 4 | 6 | 4 | 5 | 8 | 3 | 4 |

**Kabul edilmedi.** Tek biçimli taş itirazı büyük ölçüde giderildi; üçüncü yakın planda bazı taşların şişkin yüzleri, benzer koyu derzleri ve avlu taşlarının zeminle kesişen ince kabukları yapay. Harç erozyonu, küçük kama taşları, gerçek yatak, silt ve moloz henüz tamamlanmadı. Bu nötr geometri tanısıdır; gerçek yüzeyler, kir, nem ve sahne ışığı uygulanmadı.

## Taş ve avlu — dördüncü geometri denetimi

1.126 döşeme taşı taramanın ışınla örneklenen yüzeyi ve kapalı kalın gövdeyle yenilendi; 971 duvar taşı ve üç düşen taş korundu. Derzlere küçük kama taşları, avluya çakıl ve 8 cm'ye kadar silt yatağı eklendi. İki görünür 1280 × 720 ara render tam boy açıldı: `uretim/D5/facade-study-4-gate.png`, `facade-study-4-stones.png` (13,98 / 22,27 s). Bağımsız göz: f8b74576aa9e4bd080dc73a36b78d124 (Astra tercihinden önce Sol).

| Kare | Fotoğraf | Yöre | Nedensel eskime | Eski/yıpranmış | Nötr ışık | Tekinsizlik | İşçilik |
|---|---:|---:|---:|---:|---:|---:|---:|
| V4 avlu kapısı | 4 | 7 | 5 | 4 | 8 | 3 | 6 |
| V4 taş yakın planı | 4 | 6 | 5 | 5 | 8 | 3 | 6 |

**Kabul edilmedi.** İnce kabuk biçimli döşeme kesişmeleri büyük ölçüde kalktı, ancak taşların yumuşak yüzleri, kayıp yuvasının düzlüğü ve siltin okunurluğu yetersiz; gerçek malzeme ve nedensel enkaz henüz tamamlanmadı. Dört avlu geometri denemesi kayda alındı; gri kapı ve bitmiş sahne bekliyor.

## Saçak enkazı ve taşlık tortusu — iki ara denetim

K1-3, K1-6, K1-11, K2-1 ve K2-2 kısmen işlendi: üç gerçek kiremit taraması, 60 karelik katı cisim hesabında 78 oturan kırıntı (99 parçadan 21'i geçici çarpışma yüzeyinin dışında/dibinde kaldığı için silindi). 74 çokgen tortu levhası yerine gerçek 1,5 m ölçekli CC0 kurumuş çamur taramasından iki kesintisiz yüzey (56.540 köşe, en yüksek 15/12,6 cm); gerçek kuru dal yerleştirildi. Beş tam HD kare canlı render edildi ve tam boy açıldı: `debris-study-1-eave-fall.png`, `debris-study-1-hall.png`, `debris-study-1-silt.png`, `debris-study-2-eave-fall.png`, `debris-study-2-silt.png` (uretim/D5). Bağımsız göz GPT-6.2-Astra, yüksek muhakeme: 23c2d183171649ca8cf2920742b769d7 ve 960fe294afcd4d239b3355eff491a423.

| Kare | Fotoğraf | Yöre | Nedensel eskime | Eski/yıpranmış | Nötr ışık | Tekinsizlik | İşçilik |
|---|---:|---:|---:|---:|---:|---:|---:|
| V1 saçak | 5 | 5 | 4 | 6 | 8 | 4 | 4 |
| V1 taşlık | 4 | 4 | 5 | 4 | 6 | 5 | 5 |
| V1 tortu | 3 | 4 | 5 | 4 | 7 | 3 | 4 |
| V2 saçak | 4 | 5 | 4 | 5 | 7 | 3 | 4 |
| V2 tortu | 5 | 4 | 6 | 5 | 6 | 2 | 5 |

**Kabul edilmedi.** Gerçek çamur rölyefi çatlakları iyileştirdi; yürüme hattının 3 cm sınırında sert kot geçişi var. Kiremit yığını hâlâ tek parça görünüyor; çevresine ayrı kırıklar ve gerçek zemin teması gerekiyor. Taşlık merdiveni, duvar yüzeyleri, kökler ve kalan hasar zincirleri henüz işlenmedi. Gri kapı bekliyor.

## Taşlık merdiveni — yöresel işçilik denemesi

K2-3/K2-4: 16 rıht, zemine oturan iki taşıyıcı, 12 tornalı parmaklık, iki baba ve profilli küpeşte; altı eksik konum korundu. 1920 × 1080 `uretim/D5/stair-study-2-hall.png`, canlı render 44,81 saniye, EXIT:0. Bağımsız Sol yüksek muhakeme denetimi f24bd6bb10ee4f9c8bed32cd1b50f3dd iki render ve üç M1 arşiv fotoğrafını tam boy açtı. Fotoğraf/yöre/neden/eskime/ışık/tekinsizlik/işçilik: 2/5/3/3/4/3/5. Kabul edilmedi: rıht açıklıkları azaldı ve parmaklık biçimleri iyileşti; zemine yük aktarımı, tok ahşap profiller, düşmüş parçalar ve diğer hasar zincirleri eksik. Referanslar birebir Ağın rölövesi değil, yöresel karşılaştırmadır.

## Taşlık direği ve tavanı — K2-5 ve K2-6 kısmi uygulama

Şefik Gül iç mekânı (`sefik-1146.jpg`), terk edilmiş ahşap iç mekân (`abandoned-wood-interior.jpg`), terk edilmiş iç mekân (`abandoned-interior.jpg`), Malatya ve Gaziantep fotoğrafları bağımsız Sol cccf65c7e5404550a0b9ae2f4620ba74 tarafından özgün boyutta incelendi. Yerel örnekteki yuvarlak, düzensiz kirişler ve boyuna ahşap yarıkları biçim referansıdır; direğin kesin özgün biçimi veya kök türü tespit edilemedi. CC0 `medieval_wood` 2K yükseklik taraması direğin gerçek milimetre ölçekli lif rölyefinde kullanıldı; kök kümelerinin toprağı ve yaprakları tavana taşınmadı. Ölçülü P1, 4 cm yerel kayıp, 2° eksen eğimi; 28 ayrı tavan tahtası, altı kiriş, 20 cm sarkma, bir eksik tahta; üç ana ve 12 yan kök. Bir tahta 60 karelik yerçekimiyle çökelme hesabı sonucunda gerçek yüzeye oturtuldu; tam yükseklikten düşüş veya sel akışı hesaplanmadı. Arka taş duvarın gerçek taş derzlerinden kök çıkışı, kalan merdiven kırığı, su çizgisi ve yan kapı henüz tamamlanmadı. Canlı `uretim/D5/stair-study-4-hall.png` 1920 × 1080, 48,14 saniye, EXIT:0. Sol yüksek muhakeme denetimi 9f6a6a86c1ad44ecbbb320ca09e7f905: fotoğraf/yöre/neden/eskime/ışık/tekinsizlik/işçilik 4/4/5/5/5/4/5. Altı eskime izi görünür, ancak geniş düz yüzeyler maket hissi veriyor, su çizgisi eksik; eksik tahta ve üst kirişler, köklerin duvar derzlerinden çıkışı ve yarı gömülü çubuklar yeterince okunmuyor. Kabul edilmedi. Dördüncü taşlık tanı karesi; sırada kalan hasar defteri ve sonra gri kapı.

## Taşlık arka duvarı, ortak su çizgisi ve kiler kapısı

Özgün beş fotoğrafı Sol yüksek muhakeme denetimi f1355f0ddd61474da595f06bab154032 tam boy açtı: `sefik-1165-stone.jpg`, `water-efflorescence.jpg`, `water-flaking-render.jpg`, `harput-82084.jpg`, `sefik-1146.jpg`. Düzensiz büyük taşlar, aralarındaki küçük sıkıştırma taşları, değişken derz derinliği ve kesintili mineral kabuğu örnek alındı. Kök türü doğrulanmadı. `rock_moss_set_01`, `rock_moss_set_02`, `stone_01` CC0 taramalarından 329 kapalı taş, 397 sıkıştırma taşı ve gerçek kireç harç yatağı; ölçülü arka duvarın 27,285 m²'lik taşlık yüzünde yerel 34 mm karın, üç taş derzinden çıkan ana kök ve dokuz ince dal. Kiler kapısı beş ayrı tahta, profilli kayıt, iki demir menteşe, perçin ve mandal; 105° açık, serbest uç 30 mm düşmüş, ölçülen tortu temas farkı 0,294 mm. Plan L3b +0,45 m kuru tarihî iz kotu olarak seçildi; arka duvar, diğer altı duvar yüzü, beş kapı, merdiven ve direk üzerinde toplam 679 fiziksel mineral pulu yerleştirildi. `D5_WorldFloodDatum` grubu oluşturuldu; gri kapıdan sonra yüzey malzemelerine bağlanacak. Üç canlı modelleme adımı kaydedildi, EXIT:0; bu yeni geometri henüz görsel olarak kabul edilmedi. Dördüncü eski taşlık tanı karesi sonrasında yeni tekrar çekilmedi; gerçek gri kapı görseli kalan hasar defteri tamamlandığında değerlendirilecek. K2-3 asılı basamak parçası ve K2-2 eşyalarının eksiksizliği bekliyor.

## Sofa — K3-3 döşeme, kısmi uygulama

Özgün `M1-p023-i09.jpg`, `M11-p009-i01.jpg`, `M11-p009-i02.jpg` ve iki terk edilmiş iç mekân fotoğrafını Sol yüksek muhakeme denetimi 620f70bc07944993952d1caa5054eb36 tam boy açtı. Uzunlamasına döşeme, tahtalara dik alt taşıyıcılar, tablalı doğramalar ve tavan kuşakları örnek alındı; Harput örneği Ağın'ın ölçülü birebir kopyası olarak sunulmadı. 19 ölçülü döşeme hücresinde 62,8976 m², 387 ayrı tahta, 80 taşıyıcı; 5 cm oturma, bir eksik tahta yürüyüş hattından 1,5189 m uzakta, bir gevşek tahta en çok 3 cm kalkık. Saat için batı duvarında geçici konum belirlendi. Blender modeli kaydedildi, EXIT:0. Yeni kare henüz render edilmedi ve görsel kabul verilmedi. Kullanıcının canlı görünüm uyarısı üzerine kamera sofaya geçirildi (D5_03_sofa.001, EXIT:0), iş alanı ve ayrıntı odaklama eklendi.

## Sofa — K3-5 yaygın sıva kaybı, üçüncü ara uygulama

Önceden kayıtlı CC0 `worn_cracked_plaster` 2K taraması, `malatya-2123.jpg`, `malatya-2007.jpg` ve `water-flaking-render.jpg` referansları; tuğla altlığı kullanılmadı. Harput yapı malzemeleri için [Kültür Portalı](https://www.kulturportali.gov.tr/turkiye/elazig/kulturenvanteri/harput-evi-81-ada-5-6-parseller), kireç sıvasının nemle kabarması ve alt tabakadan ayrılması için [Historic England](https://historicengland.org.uk/advice/technical-advice/flooding-and-historic-buildings/repair-and-emergency-works/repair/) teknik açıklaması kontrol edildi. Önceki 26 duvar parçası korunarak enine sofa da dahil 41 parçada toplam 110,3424 m² sıva geometrisi, 74,1793 m² açık alt katman ve en çok 31,5 mm kayıp oluşturuldu. Çatlak 65,601 cm. Üst katta göl suyu çizgisi oluşturulmadı. `uretim/D5/sofa-walls-wide-3.png` ve `uretim/D5/sofa-cross-gallery-wide-3.png` 1920×1080, görünür render EXIT:0; bunlar ara çalışma kareleridir.

## Gri kapı

Bekliyor. Ana çatının yerel geometri denemesi, avlu kapısı ve saçak yakın planı olarak `uretim/D5/roof-study-1-gate.png` ve `roof-study-1-eave.png` dosyalarında. K1-1/K1-2 kısmen uygulandı; ana çatı altında gerçek tahtalar ve çıtalar, 7.715 kiremit/mahya örneği, 98/489 eksik saçak parçası, 5 kaymış parça, değerlendirilen tahta düşüşü en çok 14,8635 cm. K1-3/K1-4 ile diğer karelerin hasar zincirleri henüz tamamlanmadı. Bu ara görüntüler gri kapı sayılmaz.
