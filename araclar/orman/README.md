# Orman yolunu üreten betikler

Orman yolunun tarayıcıdaki verisi (`yol/` klasörü) bu betiklerle üretilir. Ham taramalar, Blender sahnesi ve ara dosyalar büyük olduğu için depoda değildir; betikler onları üç ortam değişkeninden bulur:

| Değişken | Ne gösterir |
|---|---|
| `KARASU_CALISMA` | Çalışma klasörü: `orman/` altında ara dosyalar, `canli/public/yol/` altında tarayıcının okuduğu veri |
| `KARASU_DEPO` | Bu deponun kökü (yolun sonundaki kalabalığın yerleri `src/orman/oluler.ts` dosyasına yazılır) |
| `KARASU_KAYNAK` | Ham taramalar ve üretilen modeller (`kaynak/`) |

Python betikleri `uv run --offline --no-project --with numpy --with scipy --with pillow python -X utf8 <betik>` ile, `bpy` kullananlar Blender ile (`blender -b -P <betik> -- …`) çalışır. Her betiğin ilk satırı ne yaptığını ve bir daha çalıştırılıp çalıştırılamayacağını söyler. Çoğu `yerler.json` ile `esya.json` dosyalarını yazar: ikisi aynı anda çalıştırılmaz.

## Sıra

1. **Zemin:** `yol_yer.py`, `maske_yumusat.py`, `ortak/serit_ince.mjs`, `yol_veri.py`, `yol_yuk.py`, `dis_toprak.py`. Ayak izleri `iz_yap.py`.
2. **Sürünme izi:** `iz_zincir.sh` (`iz_el2.py`, `surunme_yap.py`, `iz_yuk.py`) ve izin üstündeki bezler için `dilek/keten.py`.
3. **Ağaçlar:** `agac_ham.py`, uzaktakiler için `ortak/agac_resim.py` ve `ortak/agac_yaz.py`, sonra `agac_otur.py`, `agac_ek.py`, `cevre_ek.py`.
4. **Otlar:** `ot_env.py`, `ot_ver.py`, `ot_resim.py`, `ot_ham.py`, `egrelti_ince.py`; yerleri `orta_ot.py`, `kenar_ot.py`, `bank_ot.py`, `otlari_oturt.py`, `yakin_ot.py`, `ort_cali.py`, `serpme.py`, `cali_boy.py`; hepsinden sonra `tutam.py` (el izlerinin üstündeki otları kaldırır, `ot_ham.py` onları geri getirir).
5. **Dilek ağacı:** `ortak/dilek_paket.mjs`, `dilek/uc_yap.py`, `dilek/dal_al.py`, `dilek/dal_kalin.py`, `dilek/caput_yap.py`, `dilek/kivir.py`; en son `dilek/uc_kes.py` (ince dala asılı olup havada duruyor gibi görünen parçaları keser; dokunulmamış kopyalardan çalışır); bebek başlığı `baslik/koy5.py`. `dilek/bagli_mi.py` boşta asılı duran bir şey kalıp kalmadığını ölçer.
6. **Kefenliler:** her gövde için `olu/kefen_yap2.py`, `olu/pisir.sh`, `olu/koy.py`; sonra modelle gelen boyalı gölgeyi geri alıp bezi fotoğraftan lekeleyen `olu/kefen_leke.py`; hepsinden sonra `esler.py`, yolun sonundaki kalabalık için `kalabalik.py`, ağaç diplerindeki ölüler için `dikilen.py` (yerleri `src/orman/dikilenler.ts` dosyasında elle düzeltildi: ancak `yeni` sözüyle yeniden yazar).
7. **Yakındaki ölü:** `olu/bas_yap.py`, `olu/yakin_yap.py`, `olu/pisir.sh yakin`, `olu/pisir.sh bas`, `olu/leke.py` (toprak ve su akıntısı, fotoğraftan), `olu/koy_yakin.py`, `olu/sac_yap.py`, `olu/ip_yap.py`. Saç ve ip, `olu/boyun_kilif.py`'nin kumaştan ölçtüğü uzaklığa göre yatar.
8. **Uzaktaki eğrelti, ot ve çalının resimleri:** `kart_cek.ts` onları oyunun kendi motorunda, kendi ağlarından sekiz yandan çeker (`araclar/kart.html` sayfası açık olmalı); `kart_doldur.py` kenarlarını doldurup `yol/` klasörüne yazar. Bu üç bitkiden birinin ağı değişince ikisi de yeniden çalışır.
9. **Salıncak ve arkadan gelen kadın:** `salincak/zincir.sh` tahtayı ve ipleri kurup pişirir; `salincak/yer_zinciri.sh` salıncağı ağacıyla yerine koyar, çevresindeki otları ayarlar, kadının ve ağaç diplerindeki ölülerin duracağı yerleri açar (`izleyen_yer.py`), yolun sonunda geriye bakınca görünen zemini düzenler (`geri_bak.py`) ve kadının saçını keser (`olu/sac_kadin.py`). `src/orman/izleyen.ts` ya da `dikilenler.ts` değişince yeniden çalışır. `dilek/bez_kes.py` dilek ağacının ucunda havada duran bezleri katlar. `uzak_dip.py` uzak ağaçların ayağını denetler.
10. **Sesler:** `ses.py` ormanın rüzgârını ve tek sesleri `kaynak/ses/` altındaki kayıtlardan keser, `yol/ses/` klasörüne yazar.
11. **Paket:** `yol/` klasörü `uretim/orman/` altına kopyalanır; `pnpm run paketle:orman` oyunun yüklediği parçaları yapar. Tarif `araclar/paketle/orman.json`: yeni bir levha gelirse ölçüsü oraya da yazılır.

Bir şey yerinden oynarsa geçmiş görünüşler (`kanit/YOL/`) yeniden çizilip eskisiyle karşılaştırılır.
