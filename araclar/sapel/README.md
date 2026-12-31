# Şapel yolunu üreten betikler

Evin arkasından şapele çıkan yolun tarayıcıdaki verisi (`sapel/` klasörü) bu betiklerle üretilir. Ortam değişkenleri (`KARASU_CALISMA`, `KARASU_KAYNAK`) `araclar/orman/README.md`'dekilerle aynıdır; ara dosyalar çalışma klasörünün `sapel/` altındadır. Deneme sayfası `araclar/sapel.html`'dir.

1. **Blender'dan sayılar:** kurulu sahnede `ver.py` (toprak, orman, eşyaların yeri), `parca.py` ve `parca2.py` (taş, mum, ip, tabut; havada asılı tabutun ipleri), `iz_ver.py` (taşıyıcıların çıplak ayak izleri).
2. **Zemin:** `yap.py`, sonra `parca_ince.mjs`; ikisi ve yerler birlikte `zincir.sh`. Taşların altındaki toprak, çevredeki en alçak nokta bulunup yumuşatılarak doldurulur, yoksa taşın içinden diken gibi çıkar. Uzaktaki ev, mezarlıktaki evin kaba hâlidir: `ev_iz.py`.
3. **Dokular:** ortak pişirici (`araclar/orman/ortak/`) `pisir*.json` ve `tarif*.json` ile. Tabutun ince tahtaları yumuşatılmadan pişirilir.
4. **Yerler:** `yerles.sh` sırasıyla eşyaları, asılı tabutun iplerinin düğümden uzaklığını (`ip_ucu.py`), yaprakları (`serpme.py`), eğreltileri, dökülmüş yaprakları (`yaprak.py`), mumları, fitillerin yerini ve dumanın resmini (`duman.py`) ve taşların yosun tutamlarını (`tas_yosun.py`) koyar; ilk hatada durur. **`leke.py` ve `bag.py` hep en sonda koşar:** `yer.py` pişmiş derileri her seferinde yeniden kopyalar, tabutun lekeleri, ipin ve balmumunun rengi ondan sonra düzeltilir. `bag.py` tabutların bağlarını tabutun kendi biçiminin çevresine, havadaki tabutun dört boş ipini ve yedinci taştakini orta çizgilerinden yeniden kurar; eski kayıtlarını (`paket/esya.json` içindeki `havada_ip` ve `ipler_*`) `ip_eski.json` ve `ipler_eski.json` dosyalarından okur.
   **Eğreltiler:** `egrelti.py` tek bir fotoğraftan on kuru yaprak keser, kıvrılan şeritlere asar. **Mumlar:** `mum_yap.py` yanmış mumları fotoğraflarından tornalar; üstlerine tabut gelince yok olanların listesini yazar.
   **Yakın dokular:** `tas_ince.py` granitin, `yosun_ince.py` yosunun ince dokusunu taramadan çıkarır; oyun bunları pişmiş taşların üstüne serer. `dosek.py` eğrelti döküntüsünden bir zemin katmanı yapar. `leke_yumusat.py` tabutun Blender'daki leke sınırlarını yumuşatır, pişirmeden önce koşar. `tahta.py` eski bir tahta duvarın taramasından sekiz tahtayı aralarındaki boşluklar olmadan alt alta dizer; oyun tabutların tahtasını bundan giydirir.
5. **Ayak izleri:** taşlar yerinden oynarsa `iz_harita.py` yeniden koşar.

Bir şey yerinden oynarsa geçmiş görünüşler (`kanit/SAPEL/`) yeniden çizilip eskisiyle karşılaştırılır.
