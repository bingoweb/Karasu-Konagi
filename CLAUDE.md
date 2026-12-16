# Karasu Konağı — Claude için

Terk edilmiş bir Ağın konağında geçen, tarayıcıda gezilen korku deneyimi; bu klasör projenin kendi Claude projesidir (2026-12-04).

- **Önce:** `proje-zinciri` skill'i, `references/decisions/karasu-konagi.md` (kuralların tam metni) ve `references/profiles/karasu-konagi.md`.
- **İş bölümü (kullanıcı, 2026-12-16):** Kullanıcının artık ChatGPT ve Codex hesabı yok; bütün işi Claude yapar: tasarım, sitenin kodu ve Blender'daki her şey (modelleme, malzeme, ışık, render, dışa aktarma, kritik sahneler `blender/sahne/`, parçalar `blender/parca/`), kendi görünür Blender'ında (9876). Kart ve kuyruk yok; her resim commit'ten önce bağımsız Opus gözünden geçer. Geometri kuralları `docs/codex/GEOMETRY.md`, gerçek malzeme kaynakları `docs/MALZEME-AVI.md`. Ana klasörde ChatGPT'den kalmış commit edilmemiş D5 işi var; ona dokunmadan önce kullanıcıya sorulur.
- **Durum ve belgeler:** `docs/codex/STATUS.md` ve git; kartlar `docs/codex/ROADMAP.md`, Blender ve korku rehberi `docs/codex/BLENDER.md`, hikâye ve görünüş `docs/HIKAYE.md`, `docs/DESIGN.md`. `AGENTS.md`'nin yalnız profilde adı geçen bölümleri okunur.
- **Kural değişince aynı turda:** karar dosyası, `AGENTS.md`, `docs/codex/CODEX-PROMPT.md` ve ChatGPT projesinin Talimatlar alanı.
- **ChatGPT kartın ortasındayken** (kirli ağaç ya da STATUS'ta süren iş) belgeler değiştirilmez; yeni kart `docs/codex/QUEUE-ADDITIONS.md` ile eklenir.
