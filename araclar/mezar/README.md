# Kırk mezarı üreten betikler

Evin arkasındaki kırk mezarın tarayıcıdaki verisi (`mezar/` klasörü) bu betiklerle üretilir. Ortam değişkenleri (`KARASU_CALISMA`, `KARASU_DEPO`, `KARASU_KAYNAK`) `araclar/orman/README.md`'dekilerle aynıdır; ara dosyalar çalışma klasörünün `mezar/` altındadır. Her betiğin ilk satırı ne yaptığını söyler.

1. **Blender'dan sayılar:** kurulu sahnede `yol_duz.py`, `ver.py`, `ver2.py`, `parca.py`, `kabuk.py`.
2. **Zemin, çukurlar, su ve beden izi:** `yap.py`, sonra `parca_ince.mjs`. Ev, kule ve bahçe duvarı: `duvar.py`, sonra yine `parca_ince.mjs`. Taramaların yığını: `resim.py`.
3. **Eşyalar:** `kesek.sh` toprak keseklerini kırar, `tahta_uneven.py` tahtalara bıçak çentiklerini açar; ortak pişirici (`araclar/orman/ortak/`) `pisir.json`, `tarif.json`, `tahta3.json` ile dokularını yapar; `kurek_boya.py` küreğin pasını ve çamurunu sürer.
   **Tahtalar:** `tahta_olc.py` (Blender) kırk tahtanın yerini, eğikliğini ve çentiklerini okur, `tahta_kur.py` her birini gerçek bir kalas gibi yeniden kurar, `parca_ince.mjs` inceliklerini yazar. Dokusu `grey_wood` taramasıdır: `exr_oku.py` yüksekliğini açar, `kalas_katman.py` yığının yedinci katmanına koyar.
4. **Yerler:** `yerles.sh` sırasıyla ipi, eşyaları, yerleri, yaprakları, tuzu ve yamacı kurar; ilk hatada durur. Resim ancak o bitince çekilir.

Bir şey yerinden oynarsa geçmiş görünüşler (`kanit/MEZAR/`) yeniden çizilip eskisiyle karşılaştırılır.
