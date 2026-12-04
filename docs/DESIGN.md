# Karasu Konağı — Tasarım belgesi

> Görünen her şeyin tek kaynağı bu belgedir: renk, yazı, boşluk, hareket, çizim, ses ve metin. Karar sahibi kullanıcıdır; tasarımı Claude yapar. Ajan bu belgede olmayan hiçbir görsel öğeyi, metni ya da hareketi kendi kafasından eklemez; eksik görürse öneri yazar.

## 1. Kavram ve felsefe

- Tasarım kavramı: <ürünün amacından türeyen özgün fikir, tek cümle>
- Felsefe: <neyi önemseriz, neyi kesinlikle önemsemeyiz>
- Ürüne özgü imza: <hiçbir başka üründe olmayan bir görsel ya da etkileşim ayrıntısı>

Kullanıcının diğer projelerinden kopya yapılmaz; genel "yapay zekâ görünümü" (mor degradeler, cam kartlar, ortalanmış kahraman alanı ve üç özellik kartı, emoji simgeler, her yerde aynı yazı tipi) kullanılmaz.

## 2. Palet ve belirteçler

| Belirteç | Açık tema | Koyu tema | Kullanım |
|---|---|---|---|
| `--renk-zemin` | <#…> | <#…> | sayfa zemini |
| `--renk-yuzey` | <#…> | <#…> | kart ve paneller |
| `--renk-metin` | <#…> | <#…> | ana metin |
| `--renk-vurgu` | <#…> | <#…> | birincil eylem |
| `--renk-hata` | <#…> | <#…> | hata ve uyarı |

**Karşıtlık denetimi:** her metin/zemin çifti için WCAG oranı yazılır (normal metinde en az 4,5:1, büyük metinde ve arayüz bileşenlerinde en az 3:1). Ölçülmemiş çift belgeye girmez.

| Çift | Oran | Geçti mi? |
|---|---|---|
| <metin / zemin> | <…:1> | <evet/hayır> |

## 3. Tipografi

| Rol | Yazı tipi | Boyut / satır aralığı | Ağırlık |
|---|---|---|---|
| Başlık | <…> | <…> | <…> |
| Gövde | <…> | <…> | <…> |
| Sayı / kod | <…> | <…> | <…> |

**Türkçe karakter denetimi:** seçilen her yazı tipi şu örnekle gerçek ekranda sınanır ve sonuç buraya yazılır: `ÇĞİIÖŞÜ çğıiöşü` ile `İstanbul, ığdır, ŞİŞE, çiğ köfte`. Noktalı ve noktasız i/İ/ı/I ayrımı ile birleşik işaretlerin doğru çizilmesi zorunludur. Büyük harfe çevirmede `tr-TR` kuralı kullanılır.

## 4. Boşluk ve biçim dili

- Boşluk ölçeği: <örn. 4 · 8 · 12 · 16 · 24 · 32 · 48>
- Köşe yarıçapları: <…>
- Gölge ve katman kuralları: <…>
- Yerleşim ızgarası, en küçük dokunma hedefi (en az 44 × 44 piksel) ve odak halkası: <…>

## 5. Hareket ilkeleri

- Hareket bir anlam taşır (geri bildirim, süreklilik, dikkat yönlendirme); süs için hareket yoktur.
- Yalnızca `transform` ve `opacity` canlandırılır; yerleşimi değiştiren özellikler canlandırılmaz.

| Hareket | Süre | Eğri | Gecikme | Not |
|---|---|---|---|---|
| <giriş> | <… ms> | <cubic-bezier(…)> | <…> | <…> |

- **Azaltılmış hareket:** `prefers-reduced-motion` açıkken her hareketin karşılığı yazılır (kaldırılır, solma ile değiştirilir ya da kısaltılır).
- **Cihaz bütçesi:** en zayıf hedef cihazda kare hızı en az <60/30> kare/sn, ilk etkileşime kadar en çok <… ms>; bütçeyi aşan hareket sadeleştirilir.
- Zamanlayıcılar, dinleyiciler ve animasyon kareleri bileşen kapanırken temizlenir.

## 6. Çizim ve grafik sistemi

- Çizim dili: <elle çizim, vektör, boyalı, fotoğraf…> ve neden.
- Görsellerin kaynağı ve üretim yolu: <…> (yalnızca gerçek, üretilmiş ve denetlenmiş görseller; kod yalnızca ışık ve efekt ekler, görünüşü yapmaz).
- Dosya biçimleri, boyutlar ve yoğunluklar: <…>
- Her görsel kullanılmadan önce istenen şeyi gösterdiği, hatasız olduğu (anatomi, yazı, kesilme) ve yasak biçim içermediği denetlenir.

## 7. Simgeler

- Simge ailesi: <ürüne özgü özel set ya da seçilmiş tek bir aile>; çizgi kalınlığı, köşe ve boyut ızgarası: <…>
- Emoji ya da karışık simge kümeleri süs olarak kullanılmaz.
- Her simgenin metin karşılığı (erişilebilir ad) vardır.

## 8. Ses ve mikro metin kuralları

- Ses tonu: <sıcak/sade/ciddi…> ve örnek üç cümle.
- Metinler yalın, doğru ve TDK yazım kurallarına uygun Türkçe ile yazılır: `de/da`, `ki`, `mi` ayrı ve doğru yazılır, özel adlara gelen ekler kesme işaretiyle ayrılır, tırnakta «…» ya da “…” tutarlı kullanılır.
- Hata iletisi üç şeyi söyler: ne oldu, neyin güvende olduğu, şimdi ne olacak. Teknik terim, hata kodu ve iç ayrıntı gösterilmez.
- Boş, yükleniyor ve hata durumlarının metinleri ayrı ayrı yazılır:

| Durum | Metin |
|---|---|
| Boş | <…> |
| Yükleniyor | <…> |
| Hata | <…> |

- Ses ve müzik varsa: kaynak, ses düzeyi, kapatma yolu ve sessiz mod davranışı yazılır.

## 9. Asla yapma listesi

- Mor/çivit/pembe degrade, parlayan küre, cam efektli kart.
- Ortalanmış kahraman alanı + iki düğme + üç simgeli kart düzeni.
- Süs olarak emoji ya da hazır simge kütüphanesi.
- Belgede adı geçmeyen yazı tipi, renk, süre ya da eğri.
- Ölçülmemiş karşıtlık, Türkçe karakter sınanmamış yazı tipi.
- Yerleşimi canlandırmak, kapanırken temizlenmeyen zamanlayıcı.
- <projeye özgü yasaklar>
