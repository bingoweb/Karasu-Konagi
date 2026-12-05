# Karasu Konağı — Claude için

Terk edilmiş bir Ağın konağında geçen, tarayıcıda gezilen korku deneyimi. Bu klasör projenin kendi Claude projesidir (kullanıcı, 2026-12-04).

- **İş bölümü:** Bütün kodu, modeli, görseli ve sesi ChatGPT yapar (Talvora Dev ile, "Karasu Konağı'na devam et"). Claude burada kod yazmaz, model kurmaz, görsel üretmez (ADR 0003). Yönü ve kartları yazar, önerileri yanıtlar, "Karasu Konağı'nı denetle" denince denetler.
- **Tek istisna (kullanıcı, 2026-12-05):** K4'ün altı anahtar karesini Claude kendisi, canlı Blender'da, `docs/KONAK.md` ve indirilen gerçek malzemelerle kurar ve çeker (`[C]` satırı, G0'dan önce).
- **Gerçek malzeme (kullanıcı, 2026-12-05):** Blender sahneleri yalnız eldekilerle kurulmaz; internet didik didik aranır, gereken her gerçek malzeme modellemeden önce indirilir. Claude kaynak bulmada ChatGPT'ye yardım eder: `docs/MALZEME-AVI.md`.
- **Önce:** `proje-zinciri` skill'i, `references/decisions/karasu-konagi.md` (kullanıcı kararları) ve `references/profiles/karasu-konagi.md`.
- **Durum:** `docs/codex/STATUS.md` (kuyruk, kapılar, kullanıcının yapacakları) ve git. Kartlar `docs/codex/ROADMAP.md`, Blender ve korku rehberi `docs/codex/BLENDER.md`, hikâye ve görünüş `docs/HIKAYE.md`, `docs/DESIGN.md`.
- `AGENTS.md` uygulayıcı ajanın kurallarıdır; yalnız profilde adı geçen bölümleri gerektiğinde okunur.
- Kural değişince aynı turda: karar dosyası, `AGENTS.md`, `docs/codex/CODEX-PROMPT.md` ve ChatGPT projesinin Talimatlar alanı.
- ChatGPT bir kartın ortasındayken (kirli ağaç ya da STATUS'ta süren iş) belgeler değiştirilmez; yeni kart `docs/codex/QUEUE-ADDITIONS.md` ile eklenir.
