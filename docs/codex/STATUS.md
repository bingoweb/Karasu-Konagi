# Karasu Konağı — Codex status

> Single live status for agent work (ChatGPT via Talvora or Codex). English. Newest Log entry on top.
> Cards: `docs/codex/ROADMAP.md`. Product, story, design, architecture, sources and decisions (Turkish): `docs/*.md`, `docs/adr/`.
> Protocol: AGENTS.md → **CONTINUE PROTOCOL**. Shortcut for the user: "Karasu Konağı'na devam et".

## Fixed facts

| | |
|---|---|
| Local folder | `C:\Users\tayla\Repos\Karasu-Konagi` |
| House, story, places | Reset of 2026-12-17 (user): `docs/KONAK.md` (the stone house), `docs/HIKAYE.md`, `docs/ODALAR.md` win over every older text on an Ağın konak, the flood, the needle and the six key frames. The agent never edits them. The whole game is built rough first, region by region (`docs/VARLIK-PLANI.md`, `blender/kaba/`); fine detail comes room by room at the end. |
| Remotes | `origin` = local Gitea `ssh://git@127.0.0.1:2222/taylan/Karasu-Konagi.git` (primary) · `github` = `https://github.com/bingoweb/Karasu-Konagi.git` (**private**; still never commit secrets or personal data) |
| Branch | `main` only. Do not create branches. |
| Commit identity | `Taylan Soylu <6751394+bingoweb@users.noreply.github.com>` (do not change) |
| Push | **Authorized** (user decision 2026-12-04): after each card `git push origin main` and `git push github main`; never force. |
| Audit baseline | None yet. The first audit's range starts at the first commit; afterwards the newest `audit/YYYY-MM-DD-NN` tag is the baseline. Only Claude touches those tags. |
| Executor | **Claude alone** (user, 2026-12-26: "chatgpt değil her şeyi sen yapacaksın"). ChatGPT and Codex take nothing from this queue. |
| Gate | Full: `pnpm run kapi` · fast (inner loop): `pnpm run kapi:hizli` · success line: `Hepsi geçti.` Run as the signed-in user. K1 builds both. CI step name: `Tam kapı`. |
| Versions | Node 26.13.1 · pnpm 12.26.0 · uv 0.13.10 · Blender 5.3.0 (`C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`) · Chrome `C:\Program Files\Google\Chrome\Application\chrome.exe` · npm newest on 2026-12-04: three and @types/three 0.187.0, vite 8.4.1, typescript 7.0.2, vitest 5.1.2, puppeteer-core 26.0.0, @gltf-transform/cli 4.5.1 |
| Blender | EV cards: background Blender through `blender/kaba/tur.sh` (BLENDER §13). Everything else: this project's own visible window, MCP for Blender on `127.0.0.1:9877`. Port 9876 belongs to other work. |
| Live work-area view | User correction (2026-12-06): the viewport must show the actual room or detail under construction, not remain at the previous camera. At each new work area use `LiveView.focus_camera` or `focus_detail` once, then allow user orbiting. The sofa view was switched successfully in the owned Blender (9877) using `blender/d5_show_sofa.py`. |
| Release pipeline | None yet. Publishing is set up by Claude after G1, with the user's permission. |
| Secrets | Never read, print, copy, move or commit keys, tokens, passwords or `.env` content. |

## In progress

Claude: the shore's playable form (`src/kiyi/`, `src/goruntu/`). All nine of its views have passed 7 with an independent eye (`kanit/KIYI/ozet.md`) and are not marked again. Its data lies packed in `public/varlik/kiyi/`, outside git (a clone without it shows the failure screen). Next here: at least 30 pictures a second, and less than 20 MB before the first step. Beside it: the forest road, picture and playable form in one stretch; and the physics check of the other places (`docs/VARLIK-PLANI.md` item 5, `blender/arac/fizik_bak.py`).

## Agent queue

Legend: `[ ]` todo · `[C]` Claude's item, you stop there · `[x]` done · `[~]` done but waiting for evidence (`(Claude)` or `(user)` names who; the agent's own `[~] live pending: <what>` and `[~] CI pending` it finishes first in the next message) · `[?]` blocked on an open question · `[-]` won't do · ⛔ phase gate: stop until the user says it is approved.

> **2026-12-26:** every line is Claude's. The lines marked `[?]` from D5 to G1 were written for the old house and wait until they are rewritten for the new one; never start one. Work goes region by region as `EV<n>` (`docs/VARLIK-PLANI.md`).
>
> **Only open work lives here.** At every audit Claude removes finished queue lines, finished cards, answered findings and old Log entries; git keeps them.

- [x] EV3 — The shore: the car in the lake, the reeds, the mouth of the water channel (Claude)
- [x] EV3S — The dead's shoes set on the finished shore (Claude)
- [?] D5 — Six key frames in Blender (P-1 decided; old and worn, DESIGN §5a)
- [?] G0 — ⛔ User gate: the user approves the direction (key frames and story)
- [?] D3 — One set of live Blender tools instead of five trials
- [?] D4 — Every real material of the first part, downloaded before modelling
- [?] K7 — Blender pipeline: shell from the plan, live, packed for the site
- [?] K8 — Courtyard, façade, hillside and the lake
- [?] K9 — Taşlık, main stair and sofa
- [?] K10 — Başoda
- [?] K11 — Lohusa odası
- [?] K12 — The night, and the oil lamp
- [?] K13 — Living world: wind, water, birds, things to touch
- [?] K15 — The woman with the needle: one shot that holds up
- [?] K16 — First clues, the first rise of the water, the first great scare
- [?] [C] K7S — Site side of K7 to K11: loading and walking the packed places (Claude)
- [?] [C] K12S — Site side of K12: live light and frame rate (Claude)
- [?] [C] K13S — Site side of K13: wind, water, birds, touch, input (Claude)
- [?] [C] K14 — Sound of the first part (Claude)
- [?] [C] K15S — Site side of K15: the shot in the running site (Claude)
- [?] [C] K16S — Site side of K16: events, clues, reading view, timed map (Claude)
- [?] [C] K17 — First part as one piece: speed, phone, full walk, evidence (Claude)
- [?] G1 — ⛔ User gate: the user walks the first part and approves it

## User queue

- **EV3 / the shore:** begun with Claude's recommendation, "ölülerin ayakkabıları" (2026-12-25), because the user wrote "devam et"; he may still choose something else.
- **D5 / free Fab account:** [Quixel clay roof fragment](https://www.fab.com/listings/28fdbe77-2a45-4272-b831-31305eb5f454), [artfletch historic tile fragment](https://www.fab.com/listings/f65c7824-538c-48ac-a447-eac331e2b14e). Download GLB if free and licence permits project use; leave on Desktop. Candidates only; region and mesh not yet verified. Do not purchase.
  Rejected additional candidate: Azael Trujillo clay roof tile pile (Fab, dba7df01-5418-4e2b-94de-871ad59000da); free listing but no public licence terms and not Quixel. Do not download.
- **D5 / free Sketchfab account:** download candidates, license and availability verified from public model metadata on 2026-12-05: [Ottoman chest](https://sketchfab.com/3d-models/425cbed37caf400581e738e760a8ea84), [Ottoman timber door](https://sketchfab.com/3d-models/a3e6d23dfbf747d8aeb7f1bfb19a97fe), [kerosene lamp](https://sketchfab.com/3d-models/9f109d603ba441b898e39dac7b350337), [Turkish
  runner](https://sketchfab.com/3d-models/8509133148294571a5ac062a6bdf6d98), [Istanbul copper shop](https://sketchfab.com/3d-models/7ebcee84337b492786e4e97210f01f99), [mulberry scan](https://sketchfab.com/3d-models/d53c30be5afc4edab11c54e924333bf7) (364352 points, zero faces; optional reconstruction reference, not a ready mesh). Additional verified downloadable decay candidates (CC BY 4.0):
  [rotten wood plank](https://sketchfab.com/3d-models/31cd6e2c92e44c2ebdb28367f9d144f1) (scan quality unverified), [interior debris scan](https://sketchfab.com/3d-models/26a39af97df845f49b4a16e33a5fa06a). All remaining candidates CC BY; meshes not downloaded or accepted yet. No purchase. Five user-acquired scans (adobe, rotted wood, broken spruce, rotting post, roof rubble) received, verified
  and imported 2026-12-06; no further download of these is needed.
- **K2 / later asset acquisition:** if needed, free Sketchfab account downloads: [Realistic Human Eye](https://sketchfab.com/3d-models/realistic-human-eye-417cbd1aac554ea189966250b784ab6f) and [Turkish Coffee](https://sketchfab.com/3d-models/turkish-coffee-713fc7115df140fa89380f80808d550b); both CC BY candidates, not yet accepted. No registration blocks current work.
- **G0:** look at the six key frames (D5, Blender) and the story summary; say "onaylıyorum" or what to change.
- **G1:** walk the first part with headphones, on the computer and on the phone.

## Open questions

(none)

## Findings for Claude

- Fast gate on 2026-12-11 discovered 222 duplicate tests in `.claude/worktrees/relaxed-booth-2d3500/`; 444 passes do not represent 444 distinct main-tree tests. No site/gate changes made.
- K4 pictures: 25+ generated candidates over A1–A4, none accepted; withdrawn by the user's decision, frames move to D5.
- K4 second audit, independent read-only text review (final job 0a9a3de2324246ea99f2074e3a40d6e3): dread 8/10, variety 8/10, up from 7/6 in round one. Three photos, persistent reversed reflection, three shadows, returning cloth and unavoidable Meryem stop the reader. Meryem and the photographed woman are distinct by clothing, hair, stitches and simultaneous presence. Photographs alone
  disclose neither needle function nor the saved baby's identity; the later testimony and marginal note disclose rescue, both choice motives work (leaving the needle is more explicit). The reviewer mistakenly grouped later evidence under 'before the last words'; actual B4/I13 and attic order remains as specified. Early human-like shapes and repeated head-turning remain familiar; A/B voices
  are not fully distinguishable by text alone, C/D are stronger; production voices and visual dread await later cards. This is text review, not film quality.
- K4 audit text review (three rounds, final job db2de53c6ed043eca1527421388dc0bf): dread 8, variety 7. Empty-table shadows, tied cloth, the visitor's own sounds in the basin and unavoidable seated villagers stop the reader. The secret is not clear before I13; separate voice and dry-directed tracks suggest the opposite outcome, I15 confirms rescue and mother's 1998 margin identifies her. Both
  choices have reasons, but release is emotionally stronger; exact supernatural mechanism and Zehra's motivation remain inferred, and repeated wet-body/limb imagery may blunt later scenes. Voice roles and cadence are distinct in text; actual voices still untested. Three-review limit reached; proceed honestly, do not claim final film quality.
- K2: independent catalogue review has sub-8 source-quality scores (not final scene scores); faint shrub is rejected, Western furniture and narrow strip parquet excluded, distant-only scans conditional on scale and region. Technical catalogue is complete, but production assets must pass their own shot review. No old exterior or picture used, per KONAK.md.
- K1: Vite reports a 525.75 kB minified entry chunk (130.15 kB gzip); no budget breach, but future scene loading should split the engine and content.
- K1: the specified black title-only frame has no photographic subject, regional assets or lighting; dread is intentionally limited (self 5, independent 6); actual horror design begins at K4.

## Log

- 2026-12-29 — The shore's data is packed, Claude: 625 MB of raw files became 141 MB in parts with an index (`araclar/paketle`, Rust, gate step `test:paketle`; `pnpm run paketle` in the main folder, where `uretim/kiyi` lies). Photographs and sheets are AVIF, meshes and tables keep every number except the fog's lowest bits; the browser undoes it with its own decoders (`src/kiyi/kok.ts`, `paket.ts`). A part is named by its content, asked for three times, given up after 20 s of silence; the sound comes only when he enters. Every part begins with a mark of its own (`KARASU1`), for a server that sniffs took the parts for pictures. Where the browser refuses the pointer lock, dragging turns the view. The nine saved views were drawn out of the package and lie 1.3 to 3.9 of 255 from the earlier ones. The limit is now 150 MB a region instead of 120 MB for the whole game (ADR 0005).
- 2026-12-29 — The shore loads in 28 s instead of 69 s (Iris Xe, a browser that has never seen it), Claude: pictures are packed by the card itself into BC7 with all their levels (`src/goruntu/doku.ts`; a quarter of the memory, the nine saved views unchanged; the mud's heights stay exact, because they decide where water stands), rooms and stacks of numbers go to the card in one write (`hacimYap`; three sends all of them once a sheet), and the card's programs are made side by side while the curtain is still closed (`yanYanaDerle`). What is left is mostly script: three builds some 390 shader texts.
- 2026-12-29 — The shore can be walked, Claude: it lives in the browser on WebGPU (`src/kiyi/`, the renderer's passes in `src/goruntu/`; start `src/kiyi/oyun.ts`, developer's page `araclar/kiyi.html`), out of the same reckoned numbers as in Blender. Fog, beam and shadows are marched live and carried by reckoned air; the dead raise their heads in the dark of a blink; the lantern can be taken, carried and set down, also at the empty place; the hair is single strands; his boots' prints are pressed from the scan of their soles. New rules of the user: every scene is made ready for the game in the same stretch, every view until it passes 7 with an independent eye, what has passed is saved and never marked again. The nine views passed with 7.0 to 7.5 (`kanit/KIYI/`). `hakem` read the walkable code: all eleven findings are mended (a lost device while loading, a map that did not come, less motion, a scale that swung, written sound beside the heard one). Walked like a visitor (`sceneReady` to the end and back): no stop longer than 0.25 s after the curtain has opened. For that the passes read their sizes instead of being built anew for each scale (`cizim.ts`, `olcekle`), what he meets later is drawn once in the dark, and no more than three pictures wait for the card. The grey house is now at `?camera=opening`.
- 2026-12-27 — The shore a third time, Claude, on the user's word that its light must be cinematic and its fog never still (now a rule for every scene). Loose things fall in a tool of our own (`blender/arac/dusur`, Rust and Rapier, gate step `test:dusur`): each stone and branch in its scanned shape, shaken by waves, taken away if it finds no rest; `otur.py` seats the whole wood. `fizik_bak.py` weighs as well: 1,057 things, none in the air, six pairs more than 12 mm into each other, seven not wholly carried. Fog: cells of 2 cm and small whirls where the beam is seen from its side (round blobs before), carried by reckoned air (`esinti.py`), each still taken in the moment its beam looks best. The lake mirrors the lamp as bright as an eye sees it. The visitor's lantern stands before the channel's mouth, whose draught draws the lake's steam in (`bugu.py`). The hair in the bride's shoe is new, 14,000 strands, and seen against the lamp. How a view looks is read from `VIEWS` in `kiyi.py` before each picture: no new build for a new exposure. A moving shot of 15 seconds came live out of the browser (WebGPU, the same fog); that trial goes into `src/` next. `hakem` read the falling and measuring code three times; its twelve findings are in.
- 2026-12-27 — The shore, Claude, five corrections of the user in one night: the car stands by reckoned physics (`denge.py`); the headlight by real optics; the dead rebuilt twice, now eight different people whose stances come from recorded people, with light between them and the visitor's own shadow in the empty place, the beam in the fog worked out on a grid (`golge_yap.py`, `sis.py`); the lamp under water, a glow nobody could place, is gone and a hurricane lantern hangs on the trunk instead (`fener.py`); the lake wears slopes measured on a real sea, with leaves cut one by one out of a scan (`su.py`, `su_yap.py`), and lets a lamp down to its bed (`let_in()` in `ayakkabilar.py`: until then no light reached it, and the water's edge looked cut out of black paper). An independent Opus eye gave five frames of the shore 6.5, 5.5, 6, 5, 6.5 before the second figures, the fog's front, the new shoes, the hair, the rills and the water's light; it looks again at the frames made after them. New rules of the user: real physics everywhere, and every scene at the picture quality of an Unreal game, made with Claude, Blender and Three.js. The physics check has begun (`blender/arac/fizik_bak.py`, `blender/kaba/dusur.py`, `blender/kaba/yatik.py` for reed a storm has laid flat): the wish tree, the stone mouth, what lies on the shore and the whole wood are mended (`blender/kaba/otur.py`, step `otur` after the other builders: trees stand in the soil on every side, logs, stones and branches lie where their own weight holds them; a fallen tree has the plate of roots it tore out). Then his rule for light and fog (professional, cinematic, the fog never still): one measure for every lamp of the shore (78 W are one candela), a sick yellow headlight on a dying battery against a cold moon behind the wood, the night air over the warm lake reckoned for twenty-four seconds (`blender/kaba/esinti.py`), the fog carried and curled by it (`sis.py`), the water running on as it was measured, and a lamp that fails for a blink (`moment()` in `kiyi.py`; `shoot()` draws moving pictures too).
- 2026-12-26 — EV3 and EV3S, Claude: the whole shore stands (`blender/kaba/kiyi.py`, step `kiyi` of `cek.py`): lake and mud, the drowned Murat 124 (a wreck's scan laid on a clean body), 330 bunches of reed, the far bank, the channel's mouth with a hand holding on to it, flooded wheel ruts, fog, the dead's shoes in their place. Everything from scans or photographs. Three rounds of independent Opus eyes: from the lake 6.5, 7, 6.5; shoes 6.5, 6.5, 6; mouth 3.5, 5, 5.5; towards the lake 6, 6.5, 5.5; car 5.5, 5, 4.5; from the wood 5.5, 7, 6. Fourth and last look: 6.5, 7, 5.5, 5.5, 5.5, 6.5; closed under the four-round rule. After it, on the user's word and that look's: a real left hand scanned as it grasps, the stones' grain, black water before the mouth, breath only in one place of the windscreen. Open defects stand in `docs/VARLIK-PLANI.md` item 5.
- 2026-12-26 — Decision, user: "chatgpt değil her şeyi sen yapacaksın". Claude takes over the whole Blender building; EV3 goes on as Claude's own line. ChatGPT had not begun it: main folder clean at 93428ca, no branch, no file of the shore.
- 2026-12-25 — Lâl on the chapel path, Claude: she sits up in the fallen seventh coffin by the visitor's own lantern, one hand held out; traces of the fall, new hands, hair, skin and light. Independent Opus eye 5.5, 5.5, 6, 6 of 10, closed under the four-round rule; open defects in `docs/VARLIK-PLANI.md` item 4. Next: the shore.
- 2026-12-26 — Shore, Claude: built the scene that opens the game as a study of its own (`blender/sahne/ayakkabilar.py`, Cycles on the CPU): twenty pairs of real scanned shoes in three rows, the shadows of real scanned people on the fog, his boot prints, the bride's shoe with her hair. Independent Opus eye 5, 5.5, 6, 5.5 in four rounds; the fault named in each of them (shadows cut off from the shoes) was mended afterwards and not scored again. The headlight's place comes from the measured lake bed. Scans of the car, the reed and the channel's mouth are in `kaynak/models`; EV3 is written.
- 2026-12-25 — EV1 and EV2, Claude: audited and finished the forty graves, built the chapel path (57 m hollow way, seven mossy stones, ropes, wax, eight coffins, one of them in the air) from real scans. Both close under the four-round rule: independent Opus eye accepted the window 7, the last grave's head 7 and the path's start 7; first graves 5, later graves 6, grave bottom 4, third stone 5, look back 5, floating coffin 6 stay open for the detail pass (`docs/VARLIK-PLANI.md`, items 3 and 4). Water is no longer a planar probe: `cek.py` renders a mirror picture for `MEZAR_su` and `SAPEL_toprak`. Rebuilding `sapel_yolu` on a built scene leaves names and ground unchanged. The bride (`blender/sahne/lal*.py`) is Claude's own work and is not finished.
- 2026-12-19 — Handover, Claude: ChatGPT via Talvora takes over the Blender building of the forest and the house. Behind the house the forty graves, the dry-stone wall and the rubble walls are built; inspection 6/4/6/5/4, the defects are EV1. Base scenes, libraries and the judged frames lie in `var/kaba/` (outside git).
