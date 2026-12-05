# Karasu Konağı — Claude için

Terk edilmiş bir Ağın konağında geçen, tarayıcıda gezilen korku deneyimi; bu klasör projenin kendi Claude projesidir (2026-12-04).

- **Önce:** `proje-zinciri` skill'i, `references/decisions/karasu-konagi.md` (kuralların tam metni) ve `references/profiles/karasu-konagi.md`.
- **İş bölümü (ADR 0003, 2026-12-05):** Kodu, modeli, görseli, sesi ve Blender'daki her işi, altı anahtar kare (D5) dahil, ChatGPT yapar ("Karasu Konağı'na devam et"). Claude kod yazmaz, model kurmaz, görsel üretmez, Blender'ı hiç açmaz; yönü ve kartları yazar, önerileri yanıtlar, "Karasu Konağı'nı denetle" denince denetler, gerçek malzeme avında kaynak bulur (`docs/MALZEME-AVI.md`).
- **Durum ve belgeler:** `docs/codex/STATUS.md` ve git; kartlar `docs/codex/ROADMAP.md`, Blender ve korku rehberi `docs/codex/BLENDER.md`, hikâye ve görünüş `docs/HIKAYE.md`, `docs/DESIGN.md`. `AGENTS.md`'nin yalnız profilde adı geçen bölümleri okunur.
- **Kural değişince aynı turda:** karar dosyası, `AGENTS.md`, `docs/codex/CODEX-PROMPT.md` ve ChatGPT projesinin Talimatlar alanı.
- **ChatGPT kartın ortasındayken** (kirli ağaç ya da STATUS'ta süren iş) belgeler değiştirilmez; yeni kart `docs/codex/QUEUE-ADDITIONS.md` ile eklenir.
