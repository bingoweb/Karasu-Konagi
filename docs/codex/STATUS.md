# Karasu Konağı — Codex status

> Single live status for agent work (ChatGPT via Talvora or Codex). English. Newest Log entry on top.
> Cards: `docs/codex/ROADMAP.md`. Product, story, design, architecture, sources and decisions (Turkish): `docs/*.md`, `docs/adr/`.
> Protocol: AGENTS.md → **CONTINUE PROTOCOL**. Shortcut for the user: "Karasu Konağı'na devam et".

## Fixed facts

| | |
|---|---|
| Local folder | `C:\Users\tayla\Repos\Karasu-Konagi` |
| Konak design | docs/KONAK.md (user, 2026-12-05) wins over DESIGN.md §2 and over "approved exterior" / "approved direction" in K2 and K5. The agent never edits it. K4 frame 1 = the konak from the courtyard gate (KONAK §7.1). In K5 and K8 "cumba" = the straight central şahnişin, "under the cumba" = the entrance, "fountain" = the well and the çamaşır taşı. The trial's house, picture and measures are never a reference or an image input. |
| Remotes | `origin` = local Gitea `ssh://git@127.0.0.1:2222/taylan/Karasu-Konagi.git` (primary) · `github` = `https://github.com/bingoweb/Karasu-Konagi.git` (**private**; still never commit secrets or personal data) |
| Branch | `main` only. Do not create branches. |
| Commit identity | `Taylan Soylu <6751394+bingoweb@users.noreply.github.com>` (do not change) |
| Push | **Authorized** (user decision 2026-12-04): after each card `git push origin main` and `git push github main`; never force. |
| Audit baseline | None yet. The first audit's range starts at the first commit; afterwards the newest `audit/YYYY-MM-DD-NN` tag is the baseline. Only Claude touches those tags. |
| Executors | ChatGPT with the Talvora connector **or** Codex, identical rules. Log entries name the executor. |
| Gate | Full: `pnpm run kapi` · fast (inner loop): `pnpm run kapi:hizli` · success line: `Hepsi geçti.` Run as the signed-in user. K1 builds both. CI step name: `Tam kapı`. |
| Versions | Node 26.13.1 · pnpm 12.26.0 · uv 0.13.10 · Blender 5.3.0 (`C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`) · Chrome `C:\Program Files\Google\Chrome\Application\chrome.exe` · npm newest on 2026-12-04: three and @types/three 0.187.0, vite 8.4.1, typescript 7.0.2, vitest 5.1.2, puppeteer-core 26.0.0, @gltf-transform/cli 4.5.1 |
| Live Blender | this project's own visible window, MCP for Blender on `127.0.0.1:9877`. Port 9876 belongs to other work. |
| Release pipeline | None yet. Publishing is set up by Claude after G1, with the user's permission. |
| Secrets | Never read, print, copy, move or commit keys, tokens, passwords or `.env` content. |

## In progress

(none)

## Agent queue

Legend: `[ ]` todo · `[x]` done · `[~]` done but waiting for evidence (`(Claude)` or `(user)` names who; the agent's own `[~] live pending: <what>` and `[~] CI pending` it finishes first in the next message) · `[?]` blocked on an open question · `[-]` won't do · ⛔ phase gate: stop until the user says it is approved.

> **Only open work lives here.** At every audit Claude removes finished queue lines, finished cards, answered findings and old Log entries; git keeps them.

- [x] K1 — Foundation: web skeleton, gate and CI with `modern-tara`, tool wrappers
- [x] K2 — Bring over the trial's sources, tools and approved exterior
- [x] K3 — Architecture and folklore evidence from real sources
- [ ] K4 — Story bible, design book and six key frames
- [ ] G0 — ⛔ User gate: the user approves the direction (key frames and story)
- [ ] K5 — Measured plan of the whole konak and its checker
- [ ] K6 — Walking engine on the grey plan, desktop and touch
- [ ] K7 — Blender pipeline: shell from the plan, live, packed for the site
- [ ] K8 — Courtyard, façade, hillside and the lake
- [ ] K9 — Taşlık, main stair and sofa
- [ ] K10 — Başoda
- [ ] K11 — Lohusa odası
- [ ] K12 — Light from sunset to night, and the oil lamp
- [ ] K13 — Living world: wind, water, birds, things to touch
- [ ] K14 — Sound of the first part
- [ ] K15 — The woman with the needle: one shot that holds up
- [ ] K16 — First clues, the first rise of the water, the first great scare
- [ ] K17 — First part as one piece: speed, phone, full walk, evidence
- [ ] G1 — ⛔ User gate: the user walks the first part and approves it

## User queue

- **K2 / later asset acquisition:** if needed, free Sketchfab account downloads: [Realistic Human Eye](https://sketchfab.com/3d-models/realistic-human-eye-417cbd1aac554ea189966250b784ab6f) and [Turkish Coffee](https://sketchfab.com/3d-models/turkish-coffee-713fc7115df140fa89380f80808d550b); both CC BY candidates, not yet accepted. No registration blocks current work.
- **G0:** look at the six key frames and the story summary; say "onaylıyorum" or what to change.
- **G1:** walk the first part with headphones, on the computer and on the phone.

## Open questions

(none)

## Findings for Claude

- K2: independent catalogue review has sub-8 source-quality scores (not final scene scores); faint shrub is rejected, Western furniture and narrow strip parquet excluded, distant-only scans conditional on scale and region. Technical catalogue is complete, but production assets must pass their own shot review. No old exterior or picture used, per KONAK.md.
- K1: Vite reports a 525.75 kB minified entry chunk (130.15 kB gzip); no budget breach, but future scene loading should split the engine and content.
- K1: the specified black title-only frame has no photographic subject, regional assets or lighting; dread is intentionally limited (self 5, independent 6); actual horror design begins at K4.

## Log

- 2026-12-05 — K3, ChatGPT via Talvora: six original research PDFs, four measured relationship sketches of documented houses, construction and ageing, period objects/clothing, lake ecology, evacuation and folklore with explicit source/estimate/unknown distinctions; 20 starting dimensions for K5. Chose comparative regional evidence rather than copying a real house; KONAK.md unchanged.
- 97 distinct reference photographs (4,866,230 bytes), six categories, per-photo source URL and SHA-256; verified rebuilt archive with zero hash changes. Rebuild: `uv run --with pymupdf==2.2 python scripts/k3-references.py`; archive under `uretim/referans/`, never shipped. Diagrams opened and corrected for overlap and labels; no production film frame or photorealism score at this research stage.
- Limitations: Selcuk thesis PDF host unreachable; alternative Firat University plans inspected. Exact date-specific Ağın clothing, November species list, evacuation image and several historic opening/section dimensions not found; do not present estimates as original survey data. Context7 /astral-sh/uv; map candidate: pymupdf 2.2, official page/pixmap/licence docs verified.
- Tooling fixed: restored one-line In progress after context reader failed; UTF-8 log output. Baseline 6edff52 CI runs 47435080644/47435080617 green. Eight web tests, typecheck/lint, photo archive check, modern scan 0 findings, full gate `Hepsi geçti.` EXIT:0; 70 paths checked, zero shipped assets.

- 2026-12-05 — K2, ChatGPT via Talvora: copied only reusable sources (730 files, 5,217,124,982 bytes, 81 licence entries). User's KONAK.md decision overrides old house reference; removed all prior exterior references and preserved source archives only in the read-only trial location.
- Chose neutral inventory previews and metre-based construction components rather than premature house modelling. 75 assets inspected; 27 candidates, 16 conditional distant-only, 32 rejected. All four final catalogues opened, evidence `kanit/K2/catalog-*.jpg`, independent review `var/agent/K2-goz-4.json`; limitations documented in BLENDER.md §12. Missing sources and two CC BY account download candidates recorded.
- Live Blender 5.3.0, addon 2.2/protocol 18, 9877 loopback; verified one-command launch with model-probe.blend. Still, five-frame sequence, HDR bake, three stone forms, three curved tiles, 8 mm hole and 0.324-texel UV repair all verified. No other Blender session modified.
- Tests: 12 Python checks, 8 web tests; modern scan 0 findings; full gate `Hepsi geçti.` EXIT:0, 67 paths, 0 shipped assets. Baseline K1/new KONAK decision CI runs 47426531548/47426531782 green. Context7 `/blender/blender`, `/astral-sh/uv` recorded. Rebuild: `scripts/aktar-k2.ps1`; `scripts/blender-canli.ps1 -K2Model`; project-local `blender/mcp_client.py` and named probe scripts; `pnpm run kapi`.

- 2026-12-04 — K1, ChatGPT via Talvora: pinned Vite/Three/TS7/Vitest, oxlint 1.96.0; chose strict manifest validation with documented source names, file sizes and SHA256. Minimal black opening as specified, no additional runtime packages.
- Tests: eight unit tests, typecheck and lint clean; deliberate TS2322, failed test and undocumented manifest source each made full gate exit 1, then restored. Modernised: 16 prefer-template findings; final scan 0. Full gate `Hepsi geçti.`, EXIT:0 (UTF-8 redirect corrected); 40 paths, 0 assets.
- Evidence: `kanit/K1/opening.jpg` (43,306 bytes), `var/agent/k1-opening.png` opened 1920×1080; actual browser title and H1 exactly Karasu Konağı. Self/independent craft 9/9, dread 5/6, other criteria N/A (no scene); readable Turkish and centered layout. Independent review `var/agent/k1-goz-1.json`.
- Context7: /mrdoob/three.js (renderer and camera), /vitejs/vite (HTML entry and build), /vitest-dev/vitest (toThrow), /puppeteer/puppeteer (Chrome launch and screenshots); exact queries recorded in verification.json. CI uses pinned pnpm and Node, full gate named Tam kapı.
- Rebuild: `pnpm install --frozen-lockfile`; `pnpm run kapi`; `pnpm run preview`; `pnpm exec node araclar/kare.ts http://127.0.0.1:4173/ opening var/agent/k1-opening.png`.

- 2026-12-04 — Claude, project bootstrap: repository, rule files, product, story spine, design direction, source list and the whole first-phase queue. User decisions of the day: browser; explore and solve the secret; dusk into night; fictional konak inspired by real ones; the trial's sources move here; flooded village and al karısı together; 20–25 rooms; ElevenLabs up to 10,000 credits; no religious ban in this project; publishing after the first part is approved; ChatGPT designs and codes everything.
