# Karasu Konağı — Claude için

Terk edilmiş bir Ağın konağında geçen, tarayıcıda gezilen korku deneyimi; bu klasör projenin kendi Claude projesidir (2026-12-04).

- **Önce:** `proje-zinciri` skill'i, `references/decisions/karasu-konagi.md` (kuralların tam metni) ve `references/profiles/karasu-konagi.md`.
- **İş bölümü (kullanıcı, 2026-12-05):** Konağın mimarisini, korku unsurlarını ve bütün tasarımı Claude yapar; sitenin bütün kodunu Claude yazar ve test eder (`[C]` satırları). ChatGPT yalnız Blender'da çalışır: Claude'un yazılı tasarımına göre modelleme, malzeme, ışık, render ve dışa aktarma, bunların araçları ve indirmeleri (altı anahtar kare D5 dahil; "Karasu Konağı'na devam et"). Claude Blender'da kendi Blender'ında (9876) iki şey kurar: kritik sahneleri (her insan figürü ve beden parçası, her anahtar karenin sert korku öğesi, HİKAYE E25, E27, E29, E30–E32; `blender/sahne/`; kullanıcı, 2026-12-11, proje kuralı) ve ChatGPT'nin tekrar tekrar başaramadığı küçük parçaları (`blender/parca/`); işi ChatGPT bunların çevresinde sürdürür. Geometri kuralları `docs/codex/GEOMETRY.md`. Blender işinin geri kalanını kartla yaptırır, "Karasu Konağı'nı denetle" denince denetler, gerçek malzeme avında kaynak bulur (`docs/MALZEME-AVI.md`).
- **Durum ve belgeler:** `docs/codex/STATUS.md` ve git; kartlar `docs/codex/ROADMAP.md`, Blender ve korku rehberi `docs/codex/BLENDER.md`, hikâye ve görünüş `docs/HIKAYE.md`, `docs/DESIGN.md`. `AGENTS.md`'nin yalnız profilde adı geçen bölümleri okunur.
- **Kural değişince aynı turda:** karar dosyası, `AGENTS.md`, `docs/codex/CODEX-PROMPT.md` ve ChatGPT projesinin Talimatlar alanı.
- **ChatGPT kartın ortasındayken** (kirli ağaç ya da STATUS'ta süren iş) belgeler değiştirilmez; yeni kart `docs/codex/QUEUE-ADDITIONS.md` ile eklenir.
