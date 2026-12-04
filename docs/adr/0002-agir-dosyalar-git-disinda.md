# ADR 0002 — Ağır dosyalar git dışında

- **Durum:** Kabul edildi (4 Aralık 2026)
- **Bağlam:** Kaynak arşivleri gigabaytlarca, her pişirme yeni büyük dosyalar üretiyor. Git geçmişi bunlarla kullanılmaz hâle gelir.
- **Karar:** `kaynak/`, `uretim/` ve `public/varlik/` git dışındadır. Git'te betikler, plan, kanıt kareleri ve `varlik-listesi.json` (dosya adı, boy, SHA-256) durur. Kaynaklar `docs/KAYNAKLAR.md` üzerinden yeniden indirilir, sahne betiklerle yeniden kurulur. GitHub denetimi ağır dosya olmadan çalışır; yerel tam kapı dosyaların varlığını ve özetini de sınar.
- **Sonuçlar:** Elle yapılıp betiğe yazılmayan iş yok sayılır.
