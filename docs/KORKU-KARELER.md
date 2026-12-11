# Karasu Konağı — Altı karenin korku öğeleri

> Bu belge Claude'un tasarımıdır (2026-12-11, kullanıcı: "yöreselliğe uygun çok korkutucu öğeler ekle, korku sansürsüz olmalı"). Ajan değiştirmez; yanlış ya da kurulamayan madde "Findings for Claude" satırına yazılır. `docs/ESKIME.md` evin nasıl çürüdüğünü, bu belge o çürümenin içinde neyin beklediğini söyler. Kurallar `docs/codex/BLENDER.md` §5b'dir: yumuşatma yok, karartma yok; tek sınırlar çocuğa gösterilen şiddet, cinsel içerik ve gerçek kişidir.

## 1. Kurallar

1. **Her öğe yöreden ve hikâyeden doğar.** Al karısı inanışı (HİKAYE §2: demir, kırmızı kurdele, tuz, ateş; lohusanın ciğerinin suya götürülmesi), Keban'ın yuttuğu köy ve onun mezarlığı, Harput evinin kendi eşyası (kürsü, sini, tandır ekmeği, kepenek, şahideli mezar taşı). Batı gotiği yoktur: haç, Batı tipi mezar taşı, örümcek ağı perdesi, kafatası yığını, şeytan simgesi kullanılmaz.
2. **Hikâyeyle çelişmez.** Evin boğulmuş yüzleri yalnız cihannümadaki iki köylüdür (E29); Zehra'nın yüzü duvara dönüktür (E27); ıslak yalın ayak izleri yalnız lohusa odasındadır. Bu belgedeki öteki öğelerde yüz yoktur; el, saç, tırnak, diş, kan, beden izi ve beden biçimi vardır.
3. **Kritik sahneler Claude'undur** (kullanıcı, 2026-12-11, proje kuralı): "sert" diye işaretli her öğeyi, her insan bedenini ve beden parçasını Claude kendi Blender'ında kurar (`blender/sahne/`); ajan yerine boş bir işaretçi koyar.
4. **Önce kütle, sonra ayrıntı.** Her öğe gri karede kütlesiyle okunur (D5 adım sırası); malzeme ve kan rengi malzeme aşamasındadır. İnsan bedeni ya da bedenin parçası ≥ 9 kalite eşiğini geçmeden siteye girmez; gri karede doğru boyda, doğru duruşta bir vekil kütle olarak kurulur.
5. **Her karede iki tür korku:** ilk bakışta görülen bir sert öğe ve ikinci bakışta fark edilen bir yanlış ayrıntı. Sert öğe karede en az 120 piksel, ince ayrıntı en az 40 piksel tutar. Kameranın bir pikseli d metre uzakta yaklaşık d × 0,9 mm'dir (20,8 mm mercek, 36 mm algılayıcı, 1920 piksel): 3 m'de 120 piksel 32 cm, 6 m'de 65 cm demektir. Bu yüzden sert öğe beden ölçeğindedir ya da kameranın yakın üçte birindedir; el, diş ya da tırnak boyunda bir şey sert öğe olamaz.
6. **Tek ev.** Bir öğe sitenin aynı mekânında aynı yerde ve aynı büyüklükte durur.
7. **Kurmadan önce ölç.** Her öğenin yeri kurulmadan önce kameradan izdüşürülür (`blender/d5/camera_check.py`). Yazılı yerde ölçüyü tutmayan öğe büyütülmez ve kendiliğinden taşınmaz; izdüşüm sınırlarıyla "Findings for Claude" satırına yazılır ve Claude yerini değiştirir.

## 2. Kareler

### Kare 1 — Avlu kapısından konak

1. **Su açmış mezarlık (sert).** Avlunun göle inen ucunda, silt çizgisinin altında köyün eski mezarlığının üst ucu sudan çıkmıştır: 6–7 şahideli baş taşı (60–110 cm, bir ikisinin başı sarıklı), hepsi göle doğru farklı açılarla yatmış, biri devrik. İkisinin arasındaki mezarı su açmıştır: çökük bir çukur, çürümüş tabut tahtaları ve içinden avluya doğru suyun sürüklediği uzun, kirli gri bir kefen bezi; bezin ucu avlu taşlarının ilk sırasına takılıdır. Kemik görünmez, kefenin bir yerinde bezin içini dolduran bir biçim vardır.
2. **Demirle mühürlenmiş kapı (ikinci bakış).** Avlu kapısının iç yüzüne, ailenin onu içeride tutmak için çaktığı demir doludur: 3 nal, 2 orak ağzı, açık bırakılmış bir makas, onlarca dövme çivi; her birinin çevresinde kararmış, çürümüş kırmızı kurdele düğümleri. Demirlerin çevresinde tahtada içeriden açılmış derin tırnak oyukları vardır, kapının yola bakan eşiğine doğru yoğunlaşır. (Kare 1'in kamerası kapının içinden konağa bakıyorsa bu yüz kadrajın kenarındadır; değilse bu madde site için yazılır ve D5'te kurulmaz.)

### Kare 2 — Taşlık ve su çizgisi

1. **Silte gömülü beden izi (sert).** Merdiven dibinde, yürüme çizgisinin dışında, kurumuş siltte bir insan boyunda (1,70 m) yüzüstü bir çöküntü: baş, omuzlar, bir kol merdivene uzanmış. Çöküntünün içinde silt daha koyu ve hâlâ nemlidir; kolun ucunda beş parmağın derin izi silti ilk basamağa doğru taramıştır.
2. **Basamaktaki tırnaklar (ikinci bakış).** İlk iki basamağın burnunda, parmak izinin ulaştığı yerde, tahta lifleri boyunca dört derin tırnak çiziği; çiziklerden birinin ucunda tahtaya saplanmış, kökünden kopmuş bir insan tırnağı.
3. **Köklere karışmış saç.** Gömülü arka duvardan sarkan köklerin (Claude'un `kokler` parçası) arasına uzun, ıslak, keçeleşmiş siyah saç tutamları dolanmıştır; en uzunu 1,2 m, ucu silte değer.

### Kare 3 — Mavi saatte sofa

1. **Merdivenden inen sürüklenme (sert; 2026-12-12'de kameradan ölçülerek düzeltildi; Claude kurdu: `blender/sahne/suruklenme.py`).** Çatı merdiveninden aşağı sürüklenmiş bir bedenin bıraktığı 40–60 cm geniş, koyu, kurumuş kan ve çamur izi. Basamak üstleri bu kameradan yan kirişin arkasında kaldığı için iz orada da vardır ama görünmez; korkuyu taşıyan kısım merdivenin dibinden başlar: bedenin durduğu yerde koyu bir gölcük, sonra döşeme boyunca kameraya doğru kıvrılıp merdivenin altının karanlığına giren, sürtünme çizgili, kenarları tahtaya emilmiş bir şerit (kameradan 4–6 m, 100 pikselden geniş, 900 piksel boyunda). Şeridin iki yanında döşemeye geçirilmiş tırnak izleri (dört parmak, 30–45 cm sürünmüş) ve yarım avuç izleri: kişi sürüklenirken tutunmaya çalışmıştır.
2. **Döşemenin altındaki el (ikinci bakış).** Saatin altındaki gevşek tahta 6 cm kalkıktır; aralığın karanlığında, aşağıdan tahtanın kenarını kavrayan dört şişmiş, kireç bağlamış, tırnaksız parmak. Bu öğe uzaktır ve küçük okunur; ikinci bakışın öğesidir.
3. **Isınmak isteyenlerin elleri (ikinci bakış).** Kadrajdaki en yakın oda kapısının iki yanındaki sıvada, 1,0–1,7 m yükseklikte, üst üste binmiş 30–40 el izi; su çizgisinin kireç kabuğundan yapılmış gibi kabarık, beyazımsı; hepsi kapıya doğru eğik, en alttakiler sürünür gibi. Bu kapı başodanın kapısı değilse izler yine oradadır: su evin her kapısını denemiştir.

### Kare 4 — Lamba ışığında başoda

1. **Kürsüdeki üç yer (sert).** Kürsü yorganı üç oturma yerinde, içinde hâlâ birileri oturuyormuş gibi diz ve kalça biçiminde kabarık durur; yorgan yarım asırda siltle kaskatı olmuştur. Yorganın sedire bakan kenarından bir yetişkin ayağı çıkar: çıplak, mumsu, ayak bileği ters yöne dönük, tırnakları kararmış. Sofrada kimse yoktur (E16); ayak, yorganın altındadır.
2. **Örtülü fotoğraflar (ikinci bakış).** Fotoğrafları örten bez (Claude'un `dugum` parçasıyla bağlı) üçüncü fotoğrafın üstünde ıslakmış gibi yapışır ve arkasında gerçek boyda (25–30 cm) bir yüzün kabartması belirir; bez bir Cloth benzetimiyle yüzün üstüne oturur, piksel ya da blok kabartma değildir: göz çukurları, burun, olması gerekenden fazla açılmış bir ağız. Fotoğraf düzdür; kabartma bezin kendisindedir.
3. **Çorbadaki saç (ikinci bakış).** Donmuş çorbanın yüzeyinde, dimdik duran kaşığın çevresine dolanmış uzun siyah saç; çorbanın kenarında bir insan dişi.

### Kare 5 — Lohusa odası

1. **Ciğerin yolu (sert).** Döşekten göl penceresine doğru, döşeme tahtalarının lifleri boyunca emilmiş, kararmış, sürüklenmiş bir kan izi (25–35 cm geniş, kenarları tahta derzlerinde dağılır). İz çivili batı penceresinin altında biter: en alttaki iki tahta içeriden sökülmeye çalışılmış, çivi delikleri yırtık, tahtada tırnak oyukları. Denizlikte koyu, pıhtılaşmış, avuç büyüklüğünde bir et parçası ve çevresinde kurumuş sinekler.
2. **İşe yaramamış korumalar (ikinci bakış).** Döşeğin başucunun üstünde duvara çakılı demir orak ikiye kırılmış, iki parçası döşeğe düşmüştür; kapı kasasında kırk çentik ve kararmış kırmızı kurdele (E27); döşeğin çevresine dökülmüş tuz halkası, ciğerin yolunun geçtiği yerde silinmiştir.
3. Zehra (E27) bu karenin bedenidir; gri karede döşekte, yüzü duvara dönük, doğru boyda bir vekil kütledir.

### Kare 6 — Cihannüma

1. **Pencerelerden giren saç (sert).** Tahtayla kapatılmış uç pencerelerin tahta aralıklarından, dışarıdan içeri uzun, ıslak, siyah saç sızar: aralıklardan demetler hâlinde iner, denizlikten döşemeye akar ve döşemede köklerin yayılması gibi odanın ortasına, sedire doğru 2–3 m uzanır. Kadın görünmez; saçın geldiği yer penceredir.
2. **Sedirdeki ağırlık.** E29'un iki köylüsü sedirde birbirine sokulmuştur (gri karede vekil kütle). Önlerindeki döşemede, pencereye dönük diz çökmüş iki kişinin ıslak diz ve el izleri; izlerden saça doğru sürünme çizgileri.

## 3. Kaynak

- Al karısı ve lohusayı koruma (kırmızı, demir, makas ve bıçak, lohusanın yalnız ve karanlıkta bırakılmaması) Anadolu'da yaygın derlemelerdir; Elazığ'a özgü derleme: "Elazığ Halk Kültüründe Doğum Âdetleri" (Turkish Studies; TRDizin 273960). Yöreye özgü ayrıntısı bulunamayan uygulama (ör. orak) genel Anadolu derlemesine dayanır ve öyle yazılır.
- Keban'ın 1974'te su tutması ve köylerin boşaltılması; kuraklıkta suyun çekilmesiyle eski yerleşimlerin yeniden görünmesi (Keban Barajı kaynakları, `docs/KAYNAKLAR.md`).
- Şahideli baş taşı ve sarıklı taş biçimleri için Elazığ ve Harput mezarlıklarının Wikimedia Commons fotoğrafları kullanılır; lisans `docs/KAYNAKLAR.md`'ye yazılır.
- Beden, çürüme ve kan gerçek adli tıp ve film makyajı referanslarına dayanır (BLENDER §5b.4).
