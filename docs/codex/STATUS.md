# Karasu Konağı — Codex status

> Single live status for agent work (ChatGPT via Talvora or Codex). English. Newest Log entry on top.
> Cards: `docs/codex/ROADMAP.md`. Product, story, design, architecture, sources and decisions (Turkish): `docs/*.md`, `docs/adr/`.
> Protocol: AGENTS.md → **CONTINUE PROTOCOL**. Shortcut for the user: "Karasu Konağı'na devam et".

## Fixed facts

| | |
|---|---|
| Local folder | `C:\Users\tayla\Repos\Karasu-Konagi` |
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

In progress: (none)

## Agent queue

Legend: `[ ]` todo · `[x]` done · `[~]` done but waiting for evidence (`(Claude)` or `(user)` names who; the agent's own `[~] live pending: <what>` and `[~] CI pending` it finishes first in the next message) · `[?]` blocked on an open question · `[-]` won't do · ⛔ phase gate: stop until the user says it is approved.

> **Only open work lives here.** At every audit Claude removes finished queue lines, finished cards, answered findings and old Log entries; git keeps them.

- [x] K1 — Foundation: web skeleton, gate and CI with `modern-tara`, tool wrappers
- [ ] K2 — Bring over the trial's sources, tools and approved exterior
- [ ] K3 — Architecture and folklore evidence from real sources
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

- **Before K2:** in the ChatGPT chat that builds the trial house (`orman-evi-chatgpt`), say that the trial ends here and its Blender window may be closed.
- **G0:** look at the six key frames and the story summary; say "onaylıyorum" or what to change.
- **G1:** walk the first part with headphones, on the computer and on the phone.

## Open questions

(none)

## Findings for Claude

- K1: Vite reports a 525.75 kB minified entry chunk (130.15 kB gzip); no budget breach, but future scene loading should split the engine and content.
- K1: the specified black title-only frame has no photographic subject, regional assets or lighting; dread is intentionally limited (self 5, independent 6); actual horror design begins at K4.

## Log

- 2026-12-04 — K1, ChatGPT via Talvora: pinned Vite/Three/TS7/Vitest, oxlint 1.96.0; chose strict manifest validation with documented source names, file sizes and SHA256. Minimal black opening as specified, no additional runtime packages.
- Tests: eight unit tests, typecheck and lint clean; deliberate TS2322, failed test and undocumented manifest source each made full gate exit 1, then restored. Modernised: 16 prefer-template findings; final scan 0. Full gate `Hepsi geçti.`, EXIT:0 (UTF-8 redirect corrected); 40 paths, 0 assets.
- Evidence: `kanit/K1/opening.jpg` (43,306 bytes), `var/agent/k1-opening.png` opened 1920×1080; actual browser title and H1 exactly Karasu Konağı. Self/independent craft 9/9, dread 5/6, other criteria N/A (no scene); readable Turkish and centered layout. Independent review `var/agent/k1-goz-1.json`.
- Context7: /mrdoob/three.js (renderer and camera), /vitejs/vite (HTML entry and build), /vitest-dev/vitest (toThrow), /puppeteer/puppeteer (Chrome launch and screenshots); exact queries recorded in verification.json. CI uses pinned pnpm and Node, full gate named Tam kapı.
- Rebuild: `pnpm install --frozen-lockfile`; `pnpm run kapi`; `pnpm run preview`; `pnpm exec node araclar/kare.ts http://127.0.0.1:4173/ opening var/agent/k1-opening.png`.

- 2026-12-04 — Claude, project bootstrap: repository, rule files, product, story spine, design direction, source list and the whole first-phase queue. User decisions of the day: browser; explore and solve the secret; dusk into night; fictional konak inspired by real ones; the trial's sources move here; flooded village and al karısı together; 20–25 rooms; ElevenLabs up to 10,000 credits; no religious ban in this project; publishing after the first part is approved; ChatGPT designs and codes everything.
