# Higgsfield nasıl kullanılır

Resimler önce kullanıcının sınırsız hakkıyla, bizim yazdığımız metinle üretilir; geri kalanını planın kredileriyle biz üretiriz. Krediler tutumlu harcanır: aynı şey iki yapıcıdan birden istenmez, önce fiyat sorulur, önce eldeki resim ve modeller kullanılır. Kredi satın alınmaz, plan yükseltilmez, site programla tıklanmaz (sınırsız resim hakkı için de: kuralları otomatik kullanımı yasaklıyor). Gerçek taramalar temel kalır; çıkan her şey fizik, ağ, lisans ve bağımsız göz denetiminden geçer, [KAYNAKLAR](KAYNAKLAR.md)'a yazılır.

Fiyatlar 2026-12-29'da `generate cost` ile ölçüldü (Plus planı). Fiyat değişebilir: her yeni hizmette önce sorulur.

## Yollar

| Yol | Ne sağlar | Durum |
|---|---|---|
| Komut aracı | Resim, üç boyutlu model, iskelet, hareket, ses, film; toplu ve ekransız iş için en hızlısı | Kurulu, bütün üretim buradan |
| Blender eklentisi | İskelet takma, hareketi iskelete aktarma, deriyi oturtma, uzaklık kademeleri | Kurulu, ekransız Blender'da çağrılır |
| MCP bağlantısı (`mcp.higgsfield.ai/mcp`) | Kiralık ekran kartı, hazır Blender becerileri, video sesleri | Bu projeye eklendi |
| Blender köprüsü (`bridge.higgsfield.ai/mcp`) | Açık Blender penceresine komut ve üretim; aynı işi ekransız Blender ile komut aracı yapar | Gerekmedikçe açılmaz |

## İş başına en verimli yöntem

| İş | Yöntem | Kredi |
|---|---|---|
| İnsan ve eşya biçimi | Model yalnız resimde görüneni yapar: önce resim düzeltilir. Bir yüz seçilir, öteki yüzler onu örnek alarak çizdirilir, dört yüz birden modele verilir (Tripo H3.1, `detailed`). Sıra: ön, önü resmin soluna bakan yan, arka, önü sağa bakan yan; sıra önce iki yanı farklı tek bir modelde denenir | resim 0,75–2, model 18 |
| Açık, ince kumaş | Tek ön resimden TRELLIS 2 (1536 çözünürlük): içi boş kalır, dantel ve ip çıkar | 11 |
| Yırtık çaput | Bir resimde birkaç şerit, aynısı düz yeşil zeminde yeniden çizdirilir, saçaklarıyla kesilip kavisli kartlara konur: 537 çaput | 4 |
| Hassas biçim | Sade bir zeminde, nesne kıpırdamadan, tek kesintisiz tam tur film; kareleri her yönün örneği olur | 84 (12 sn): yalnız çok yakından görülen kahraman parçada |
| Malzemeyi yenileme | Ölçülü ağ ve açılımı korunur, yalnız boyası örnek resimlerden yenilenir (`enable_original_uv`) | 9,5 |
| İskelet | Yalnız kolları ve bacakları ayrı duran insanda; gerçek boy metreyle verilir | 5 |
| Hazır hareket | Kitaplıktan 678 hareket, iskeletle birlikte | 8 |
| Yazıyla hareket | Kısa ve tek eylemli tarif, sonra kendi iskeletimize aktarılır | 2,5 |
| Ses | Önce serbest kayıt aranır; bulunmayan özel ses üretilir | 0,16–3,8 |
| Film çekimi | Kamera ve yerler önce Blender'da gri kutularla kurulur, o film örnek verilir; görünüş ayrı resimlerden gelir | süreye göre |
| Ağır Blender işi | Kiralık kart: L40S 71, RTX PRO 6000 98, H100 120 kredi/saat, saniyeyle ödenir; boş makineden ilk kareye 14 dakika. Sahne ve betik hazır olmadan kiralanmaz, işler tek seferde toplanır | saatle |

## Yolda ölçülen püf noktaları

- **Kredisiz resim:** planın sınırsız hakkı komut aracında geçmez. Kullanıcı 29 Aralık'ta bunu kendi isteğiyle kendi sohbetinde açtı (seedream_v5_pro, 2k): resimler 0 krediyle çıktı, sonuçları komut aracıyla hesaptan alındı. 30 Aralık'ta yeniden açtı ve sonuna kadar kullanılmasını istedi: metni biz yazarız, sonuçları hesaptan alırız; aynı resim krediyle yapılmaz.
- 30 Aralık'ta istenen 100 resmin hepsi çıktı, 92'si kullanılır. Yanlış anlaşılan sözler: "blind stained glass" vitray oldu, "rural family" ülkesi yazılmayınca başka ülkeden ve çocuklu çıktı, "roots" havuca benzedi, "surface" yetmeyince yüzey açılı çekildi. Bunun için ülke ve kişilerin yaşı tek tek, yüzeyde "camera exactly perpendicular, like a flatbed scan" yazılır; eşyanın modele yetmesi için dört düz yanı da istenir.
- Dördüncü yüz eksikse öteki yanın aynadaki görüntüsü yeter (yaşlı kadında kusursuz çıktı).
- Yakından görünen bir yüz ya da baş ayrı, kendi resimlerinden modellenir ve elde duran gövdenin kesilen boynuna oturtulur; gövdeyi yeniden üretmek gerekmez. Resmin kenarı tepeyi kesmişse tepe elde boyanıp tamamlanır.
- Yan resimlerde ön resmin kimliği örnek verilir ve hangi ayrıntının o yanda göründüğü açıkça yazılır; yazılmayan ayrıntı (baştaki delik gibi) yanlış yana gider.
- TRELLIS'in ağında üçgenlerin yönü karışıktır: normaller yeniden hesaplanır.
- Hep aynı yanı görünen yakın bir nesnede fotoğrafın kendisi, yalnız derinliği modelden alınan bir ağa giydirilir; üretilen ağın kendisinden gerçek durur.
- Üretilen kumaşın kıvrımları oyulmuş ahşap gibi durur: kıvrımları yumuşatmak, pişmiş karanlığı açmak ve gerçek bir dokuma eklemek düzeltir (`duzgun`, `solgun`, `dokuma`).
- Saç, ip ve yırtık bez modelden değil fotoğraftan yapılır: düz yeşil zeminde çizilen tutam ya da halat kesilip kumaştan ölçülen uzaklığa yatan ince şeritlere giydirilir.
- Kötü okunan bir gövde yeniden üretilmeden önce kadraja ve eldeki öteki gövdelere bakılır: yakındaki ölünün sırtı, bağlı gövdeye geçilip ipler kadraja alınınca okundu, kredi harcanmadı.

## Kurallar

- Oyunun karesi hiçbir zaman üretilmiş resim değildir; hedef resim yalnız ölçüdür.
- Örnek resim: düz gri zemin, gölgesiz yumuşak ışık, bütün gövde kadrajda, çok uzun mercek.
- Üretilen model oyuna girmeden boyu ölçülür, tabanı yere oturtulur, üçgeni ve dokusu bütçeye indirilir.
- Yüklenmeyenler: gerçek kişi fotoğrafı, çıplak beden, çocuk, yapay zekâya kapalı (NoAI) varlık, kişisel bilgi, projenin adı.

- Bir işin bittiğine çıkış koduna değil, sonuç satırına ve gelen dosyaya bakılarak karar verilir. Hata veren iş kredi yemez; sırada uzun bekleyen iş için ikinci bir yapıcıya aynı şey ısmarlanmaz.

## Kaynaklar

[Kiralık kart](https://higgsfield.ai/gpu) · [kart fiyatları ve ölçümler](https://omidsaffari.com/blog/higgsfield-gpu-harness) · [MCP yardımı](https://higgsfield.ai/creator-hub/help-center/integrations/what-is-higgsfield-mcp) · [Blender eklentisi](https://higgsfield.ai/plugins/blender) · [resmî beceriler](https://github.com/higgsfield-ai/skills) · [önce gri kutu, sonra film](https://higgsfield.ai/@sega_cut/blogs/build-a-3d-scene-in-claude-make-it-real-in-higgsfield-the-full-guide) · [Blender'dan Three.js'e](https://chaseai.io/blog/claude-3d-blender-threejs-workflow) · [eklenti denemesi](https://erikataranto.com/en/blog/higgsfield-blender) · [model karşılaştırması](https://threejsresources.com/compare/meshy-vs-tripo)
