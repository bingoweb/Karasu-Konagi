# ADR 0001 — Tarayıcıda gerçek zamanlı sahne, Blender betikleri, tek plan dosyası

- **Durum:** Kabul edildi (kullanıcı, 4 Aralık 2026: "Tarayıcıda")
- **Bağlam:** Konak bağlantıyla, kurulumsuz, telefonda da gezilecek. Geliştirme bilgisayarında ayrı ekran kartı yok.
- **Karar:** TypeScript, three.js ve Vite. Bütün modeller, pişirilmiş ışık ve figürler Blender 5.3 Python betiklerinden çıkar. `plan/konak.json` tek ölçü kaynağıdır; duvar, kapı, merdiven, çarpışma, oda görünürlüğü ve testler ondan doğar. Plan denetimi geçmeden duvar kurulmaz.
- **Sonuçlar:** Başka oyun motoru kullanılmaz. Gerçek zamanlı gölge az, pişirilmiş ışık çoktur. Önceki evde merdiven önü 30-74 cm kalmıştı; plan denetimi bu hatayı baştan keser.
