# Karasu Konağı — Codex Roadmap (task cards)

> **Only open cards live here.** Claude removes finished cards at every audit; git keeps them.
> One card = one commit. Order = `docs/codex/STATUS.md` → "Agent queue". A long card may take several messages (AGENTS.md → EXECUTION MANDATE 4).
> A card gives the goal, the limits and how it is judged. The Blender method is yours; the design and the site's code are Claude's (ADR 0004).

## Product goal

Ziyaretçi, gün batarken avlusuna girdiği terk edilmiş Karasu Konağı'nda gaz lambasıyla dolaşır, ailenin sırrını çözer ve gördüğü her kareye gerçek bir film sahnesi gibi inanır.

## General rules for every card

- AGENTS.md applies in full. Visible cards run **LOOK, JUDGE, IMPROVE** and end with scores ≥ 8 from both eyes, or with the honest scores after four rounds. People need ≥ 9 and never enter the site below it (LOOK, JUDGE, IMPROVE 5).
- **Done means:** the card's Acceptance; the full gate's last line is `Hepsi geçti.` and CI is green; `docs/KAYNAKLAR.md`, `docs/DESIGN.md` and the other documents tell the truth; everything can be rebuilt by script; STATUS has the tick and one Log entry; one commit with `Card: <ID>`.
- **Context7:** only for an exact API you are not sure of (map: `docs/codex/CONTEXT7.md`); otherwise `noLookup` with the reason, as the CONTEXT7 PROTOCOL says. This line counts for every card below.
- **Horror:** `docs/codex/BLENDER.md` §5b is part of every card with story, picture, figure, sound or event (K4, K8–K17).
- **Blender cards:** read `docs/codex/BLENDER.md` first (AGENTS.md → VISUAL AND SOUND TOOLS 1). The user watches building, rendering and baking live.
- **Leave the machine clean:** stop your dev server and headless browsers when the message ends; the one live Blender window may stay open.
- Everything the visitor reads or hears is correct, plain Turkish. The product never names an AI or a tool.

---

## Phase 1 — The first part (courtyard, taşlık, sofa, başoda, lohusa odası)

### K1 — Foundation: web skeleton, gate, CI, tool wrappers

**Goal:** an empty but real site runs, one command proves the project is healthy, and GitHub runs the same command.

**Build:**
1. `pnpm` project, TypeScript strict, Vite, Vitest, `three`; newest stable versions pinned exactly (STATUS → Fixed facts). `packageManager` and Node engine set. The page opens on a black screen with the title "Karasu Konağı" and a working three.js canvas.
2. `pnpm run kapi:hizli`: types (`tsc` 7, no emit), lint with `oxlint` (typescript-eslint cannot run on TypeScript 7 yet), unit tests. `pnpm run kapi`: the fast gate, production build, `scripts/modern-gate.ps1` (when `CI` is set: skipped with a printed line, because `modern.yml` runs the same scan there), a check that every file in `varlik-listesi.json` exists with its size and SHA-256 (skipped with a printed line when the environment variable `CI` is set), a check that no tracked file is larger than 1 MB (400 KB under `kanit/`, 3 MB for the scanned figure meshes `blender/sahne/varlik/*.npz`), and a check that every row of `varlik-listesi.json` names a source in `docs/KAYNAKLAR.md`. Last line `Hepsi geçti.` only when everything passed; any failure exits non-zero and names itself.
3. `.github/workflows/ci.yml`: push to `main` and manual start; pnpm and Node cached; the step that runs the full gate is named exactly `Tam kapı`. `.github/workflows/modern.yml` exists; add the Node and pnpm setup it needs.
4. `scripts/gorsel.ps1`: passes its arguments to `C:\Users\tayla\Kalem\.venv-manim\Scripts\python.exe C:\Users\tayla\Kalem\tasarim\gorsel.py` with `PYTHONUTF8=1` and returns its exit code. `araclar/kare.ts` (or `.mjs`): opens the running site in the installed Chrome without a visible window, goes to a named camera point, waits until the scene says it is ready, writes a PNG.
5. `.gitignore`: `kaynak/`, `uretim/`, `public/varlik/`, `var/`, `dist/`, `node_modules/`, `__pycache__/`. `.gitattributes`: text files LF.

**Limits:** no other runtime package; no framework.

**Acceptance:** `pnpm run kapi` ends with `Hepsi geçti.`; a deliberately broken type, test and manifest row each turn it red (try them, write the three results in the Log, restore); CI green; a PNG of the opening page taken with `araclar/kare` and opened, and the title read from the page: exactly `Karasu Konağı`.
- **Evidence:** `kanit/K1/opening.jpg`, `var/agent/k1-opening.png` (opened 1920×1080), `var/agent/K1-gate-2.log` (Hepsi geçti.; EXIT:0), three intentional-failure logs, eight tests, 0 modern findings; independent visual review `var/agent/k1-goz-1.json`.

### K2 — Bring over the trial's sources, tools and approved exterior

**Why:** the trial `orman-evi-chatgpt` already downloaded and checked 32 scanned materials and 43 model archives and built a first Ağın exterior the user liked in direction. None of that is done twice (user, 2026-12-04: "Yeni projeye taşı").

**Before you start:** the trial must be at rest. If its Blender (window of `orman-evi-chatgpt`, port 9877) is still open, or a file outside `mcp/` there changed in the last 30 minutes, do not wait: mark this card `[?] waiting for the user: trial chat`, tell the user in the report, and take K3 in the same message (it does not need this card). When the user says that the trial has ended, turn the card back to `[ ]` yourself and do it first. Then save the trial's open scene into its own folder (the one write allowed there), close that one Blender window and take over port 9877.

**Build:**
1. **Copy**, never move: from the trial `kaynak/materials`, `kaynak/models`, `kaynak/blood`, `kaynak/kultur`, the index files and `kanit/mimari/agin-01.*`, `osmanli-giris-02.*`; from the shared library only what a card later needs. Target `kaynak/` (about 5.5 GB; leave `kaynak/archives` where it is and note its path).
2. `kaynak/referans/agin-onayli.json` from `plan-tools/agin-reference-v1.json`, next to it the best existing frame of that exterior. The original approved picture exists only in the trial chat: if you can reach it here, save it too and check its SHA-256 against that file; if not, add a User queue line asking the user to drop the picture into this chat once.
3. Bring the useful tools into `blender/` and clean them: the MCP client (`uv run --with mcp`, no copied `uv-cache`, no fixed `uvx` path), the isolated live launch as `blender/canli.py`, the visible render, the mesh and UV repair helpers, the stone and tile geometry of the Ağın study. Write this project's live viewer, live render and material helpers after the examples named in `docs/codex/BLENDER.md` §2–§4 and §7 (the cloth, bake, figure and packing examples wait for the cards that need them). Drop the 105-room plan, the proof-window and test-of-test scripts and the forest story.
4. `docs/KAYNAKLAR.md`: one row per material and model with licence; mark what suits a konak, what suits the outbuildings, what does not fit this culture (pianos, Victorian dress, clawfoot furniture and similar stay unused).
5. Prove the live routes of `docs/codex/BLENDER.md` §4 on one copied model: a still, a five-frame sequence and a bake, all growing in the visible window, each file checked; write times and corrections into its §12.
6. One contact sheet per group (surfaces, furniture, objects, plants) rendered live in neutral light; open each and write one honest word per item: use, distance only, or no.

**Acceptance:** the live Blender of this project opens from one command on 9877 and shows a copied model; copied file counts and total size match the source; contact sheets in `kanit/K2/`; a list "what is missing for a konak" at the end of `docs/KAYNAKLAR.md`, grouped by place, with people on top (scanned heads, skin, eyes, hair, hands, wet cloth, motion capture), each with the best free source found; the sources that need an account stand as **one** User queue line with exact links.
- **Evidence:** user decision in KONAK.md supersedes the old exterior; no previous house picture, model or plan transferred. 730 files / 5,217,124,982 bytes, 81 source licence rows, 75 classified assets; `kanit/K2/iron-still.jpg` and four `catalog-*.jpg`; live render/sequence/HDR bake and parts logs; independent eye `var/agent/K2-goz-1.json` and `K2-goz-4.json`. Single-command saved model launch: `pwsh -NoProfile -File scripts/blender-canli.ps1 -K2Model`. Below-threshold source assets excluded or conditional; no final production scene accepted.

### K3 — Architecture and folklore evidence from real sources

**Goal:** every wall, opening, stair and object later built has a reason that can be checked.

**Build:** download and read the sources in `docs/MIMARI.md` (PDF drawings included: render the plan pages to images and look at them), find more where they are thin, and write into `docs/MIMARI.md`:
1. Plans of at least four real houses of the region, redrawn as simple measured sketches: room sizes, wall thickness, storey heights, stair position and slope, window and door sizes, sofa type, what lies where.
2. How it is built: stone, hatıl, kerpiç, karkas, plaster, floor, ceiling, eaves, roof, cumba support, door and lock; what each looks like after fifty years empty.
3. Room by room: what stood there between 1890 and 1974, with sources; clothes of the women, men and old people of the region in 1898, 1932, 1961 and 1974.
4. Landscape: the hillside above the reservoir, trees and plants in November, birds that are really there, what the shore of a dam lake looks like when the water falls and rises; what an evacuated village looked like in 1974.
5. Folklore: a source for each line of `docs/HIKAYE.md` §2, regional variants, words and charms; music: one or two regional melody types or modes the story's own melody can grow from (the melody itself will be new; no existing recording or lyric is used).
6. A picture folder `uretim/referans/` with at least 80 sorted real photographs (reference only, never shipped) and their links.

**Acceptance:** each statement carries a source, "tahmin" or "bulunamadı"; a closing table lists the 20 numbers the plan will use and where each comes from.
- **Evidence:** `docs/MIMARI.md` (M1–M17, five houses, four scale-labelled relationship sketches, 20 design dimensions), `docs/k3-olculu-krokiler.svg` (opened and corrected), `docs/k3-foto-secim.json`, `uretim/referans/fotograflar/index.json` (97 unique photos, 4,866,230 bytes), `uv run --with pymupdf==2.2 python scripts/k3-references.py --verify`. Rebuild produced identical SHA-256 values. Unavailable period-specific evidence and historic dimensions marked unknown or estimate; not a full cadastral survey. Full gate green.

### K4 — Story bible and design book

**Goal:** the film exists on paper, and the user can see where it is going before anything large is built.

**Build:**
1. Fill `docs/HIKAYE.md` §6–§9 inside the fixed spine: people, the place table (22–25 places: courtyard, taşlık, stable, hayloft, cellar, tandır house, well or cistern, servant's room, sofa, başoda, coffee hearth, guest room, harem sofa, lohusa odası, bride's room, grandmother's room, weaving room, summer kitchen, washing room, toilet, cihannüma, attic and what you add), 12–18 clues with full texts, at least 24 events, both endings. Every event grows from the rule in §4; the visitor must be able to understand the truth without being told it.
2. Fill `docs/DESIGN.md` §5–§9.
3. *(Withdrawn 2026-12-05 by the user's decision: the six key frames are card D5, built by you in Blender. No picture generation in K4.)*
4. `kanit/K4/ozet.md`: the story and the look in one page of plain Turkish for the user, spoilers marked.

**Limits:** no picture generation.

**Acceptance:** `docs/HIKAYE.md` and `docs/DESIGN.md` agree with `docs/KONAK.md`; a check against `docs/MIMARI.md` lists every element that does not belong and none is left; `kanit/K4/ozet.md` is ready for the user and says the frames come from D5. The colours of DESIGN §5 are measured later from D5's frames.

- **Evidence:** `docs/HIKAYE.md` §6–§9, `docs/DESIGN.md` §5–§9, `kanit/K4/ozet.md`; 24 places, 17 clues, 32 events; final independent text review 8/8, full gate `Hepsi geçti.`; six frames and measured palette deferred to D5 as decided.

### G0 — ⛔ User gate: the user approves the direction

The user has seen the six key frames (D5, Blender) and the one-page story. Their changes are worked in as `R<n>` items. The next card starts only after the user says they approve.

### K5 — Measured plan of the whole konak and its checker

**Goal:** the complete house, 22–25 places on all floors with outbuildings, courtyard and hillside, exists as numbers that a script proves and drawings that a person can read. Nothing is modelled before.

**Build:** `plan/konak.json` (walls, openings, stairs, levels, roofs, places, furniture reserves, light openings, water levels 0–5, walking routes, event points), `plan/denetle.py` (through `uv`) and drawings of every floor, two sections and four elevations in `plan/cizim/`.

**The checker refuses:** less than 1.50 m free floor before the first and after the last step of the main stair, 1.20 m at the others; steps narrower than 0.26 m or higher than 0.185 m (service stair 0.24 and 0.20); head clearance under 2.05 m on a stair or under a beam on a route (attic way excepted, below); a passage under 0.90 m; a door leaf whose swing meets furniture, a wall or another leaf; a window inside that is not at the same place outside; an upper wall without a wall or beam below; a place that cannot be reached; a dead-end chain of more than two rooms; a height below 1.40 m on the attic way to the cihannüma (stooping is allowed only there, and the room itself has 2.05 m); the şahnişin without its supports; a water level that closes the only way on.

**Limits:** numbers come from the K3 table. Exterior, massing and layout follow `docs/KONAK.md` §2–§5. Rooms are as large as real ones (about 3–6 m), not halls.

**Acceptance:** the checker passes and each of its rules has a test that makes it fail; the drawings have been opened and corrected; every place of the story table is on the plan; the checker is part of the gate.

### K6 — Walking engine on the grey plan, desktop and touch

**Goal:** the visitor can already walk the whole grey konak, and walking feels like a person, not a camera.

**Build:** geometry generated from `plan/konak.json` in the browser; walking with WASD or arrows and mouse, on touch left thumb walks and right thumb looks; eye height 1.62 m, weight, slope and stair handling, crouch where the plan needs it, doors with mass, interaction key `E`, click or tap; Esc pauses; settings for sound, view speed and reduced motion. Visibility by place (only places seen through open doors and windows are drawn) and the base for loading places one after another. A development overlay for frame time, triangles and calls, absent in the production build.

**Acceptance:** an automatic walk passes every door and stair of the plan in both directions, at 30, 60 and 120 steps per second, without getting stuck, falling or passing a wall; a random walk of ten simulated minutes finds no hole; the same walk is part of the full gate (short form) and runs complete on demand; touch tested at phone size.

### K7 — Blender pipeline: shell from the plan, live, packed for the site

**Goal:** one command turns the plan into the real shell of the house in the visible Blender window, and one command packs it for the site.

**Build:** `blender/` modules that read `plan/konak.json` and build foundations, stone and kerpiç walls with real thickness and hatıl, floors on beams, ceilings, openings with frames, stairs, roof timbers and roof for the five places of the first part fully, for the rest as plain shell; collision shapes and visibility cells from the same data. Packing: meshopt GLB per place, WebP textures, or KTX2 where measured memory asks for it (`toktx` is not on this machine: the official KTX-Software release goes into `kaynak/araclar/`), `varlik-listesi.json` updated.

**Limits:** the user watches: work step by step, as `docs/codex/BLENDER.md` §1 and §3 say. The grey plan of K6 and the packed shell must agree to 5 mm.

**Acceptance:** from an empty Blender, one command rebuilds the shell; the packed shell agrees with `plan/konak.json` within 5 mm and its packed files are listed in the asset list (the walk on the packed shell is Claude's K7S); frames of the bare structure from inside and outside look like a house under construction, with no gap, floating part or double surface.

### K8 — Courtyard, façade, hillside and the lake

**Goal:** the first minute: the visitor stands at the gate in the last light, sees the konak and the water below, and does not want to go in.

**Build:** surfaces, weathering, joinery, roof, şahnişin, gate, paving, well and çamaşır taşı, trees, ground, path, shore, the lake with the drowned road going into it, distant hills and sky for the sunset hour. Ageing has causes: rain runs from the eaves, lime rises with the wet, hands polished the gate.

**Limits:** real scans for every surface; at 1 m from the eye at least 512 pixels per metre on walls and floor, 1024 on things at hand. Within the scene budget of `docs/PRODUCT.md` §7.

**Acceptance:** LOOK, JUDGE, IMPROVE on at least eight frames: from the gate, the well, the entrance under the şahnişin, the corner of the sunk wing, the shore, back from the entrance to the lake, two at 1 m. Beside the references they hold as photographs. The frame from the gate is worth a film poster.

### K9 — Taşlık, main stair and sofa

**Goal:** the heart of the house: from the cold stone hall with its water line up the worn stair into the wooden sofa with its windows to the lake.

**Build:** as K8, inside: floor, plaster, beams, carved ceiling, cupboards and niches, doors to closed rooms, the stair with its worn steps, railing and creaks marked for sound, the things the family left; dust, cobweb, lime line.

**Acceptance:** frames from both ends of each place, the stair from below and above, two at 1 m, the view through an open door into the next place; every thing standing there appears in the place table or in `docs/MIMARI.md`; walk test still passes.

### K10 — Başoda

**Goal:** the room where the family received the world: sedir on three sides, hearth, carved ceiling, carpets, the three family photographs on the wall, the winter kürsübaşı table still laid.

**Build:** everything in it as film props. The photographs of 1898, 1932 and 1961 are made through the picture bridge, aged like real prints; the same woman stands at the edge of all three, the glint at her collar just visible. Textiles hang and sink under their own weight.

**Acceptance:** frames from the door, from the sedir, the laid table, the photographs at reading distance, the ceiling; a person who does not know the story finds the woman only on the second look; regional check against `docs/MIMARI.md`.

### K11 — Lohusa odası

**Goal:** the room nobody opened since the fortieth night. Tender and unbearable.

**Build:** bed, empty cradle, red ribbons, iron, salt, the lamp that was never to go out, the tally of forty days, the window nailed from the inside, the basin, the wet trace that begins where no water can come from. Nothing shows harm to a child.

**Acceptance:** frames as in K10; each charm has its source in `docs/MIMARI.md`; the room tells its story with no text at all (write the story a stranger would read from it, then compare).

### K12 — Light from sunset to night, and the oil lamp

**Goal:** the light carries the fear: one continuous evening from the last red outside to lamp and moon inside.

**Build:** light baked in Cycles, live in front of the user, for the states you need and blended without a visible step; the carried oil lamp as a real moving light with flame, glass, soot, swing and honest falloff; eyes that get used to the dark; fog, dust and reflections where they earn their cost; film tone from `docs/DESIGN.md` §5. First measure two or three methods on one room for picture and frame time, write the numbers, choose.

**Acceptance:** the same eight camera points in the four states of the evening; no light leaks, seams, blotches or flicker; shapes readable in the darkest place on a normal screen; at least 30 frames per second on the measuring machine in every place.

### K13 — Living world: wind, water, birds, things to touch

**Goal:** nothing is dead except the people.

**Build:** one wind that moves trees, grass, curtains, webs, chains and the lamp flame; the lake and the water line; birds that notice the visitor first with the head, crouch, spring and flee each at its own moment, then settle far off or vanish in the dusk; doors, shutters, drawers, chest, coffee mill, cradle, wall clock, radio, mirror, well rope with weight and damping: at least twelve things to touch in the first part, some of which answer later. A quiet sign shows what can be touched.

**Acceptance:** short frame sequences (every 0.2 s) of wind, birds and five interactions opened and judged: no sliding, no equal rhythm, no flock moving as one; works with keyboard, mouse and touch; reduced motion respected; frame rate kept.

### K14 — Sound of the first part

**Goal:** with closed eyes the visitor still knows where they are, and is more afraid.

**Build:** directional sound through the Web Audio API, rooms that sound like their size and material, steps by floor, the house settling, wind, water, night birds, distant dogs, the far-off beating of laundry with a wooden paddle; the story's own melody (new, grown from the modes of K3) hummed, on an instrument, broken; whispers and a lament in Turkish with regional colour; silence used on purpose before every great moment. Free recordings first; generated sound inside the credit limit, always estimated first.

**Acceptance:** levels measured: no clipping, dialogue and whispers understandable on laptop speakers and headphones, loudness of the whole walk within a narrow film-like range, the loudest moment no more than about 12 LU above the calm; every file in `docs/KAYNAKLAR.md`; spent credits listed; sound starts only after the visitor's first action and mutes at once.

### K15 — The woman with the needle: one shot that holds up

**Goal:** one person, six to ten seconds, that the user takes for a filmed human being.

**Build:** face, skin, eyes, hair, hands and wet cloth at film level; real human motion (CMU archive or another free capture) reworked into her reversed way of moving, with breath, weight and late blinks. Choose how she reaches the site after comparing at least two ways on the same shot: a real-time model, and frames rendered in Cycles with the scene's own light and shown as colour with alpha. Write down from which distance and angle she holds up and design her appearance around that truth.

**Limits:** start with the head alone in neutral light and go on only when it passes; a doll, a mask or a game character is a failed result, and then the shot becomes shadow, hands and sound.

**Acceptance:** the shot seen in the running site, frame by frame and at speed, in the place where it will be used; both eyes answer ≥ 9 to "a filmed person?"; feet do not slide; the sequence costs no visible hitch.

### K16 — First clues, the first rise of the water, the first great scare

**Goal:** the first part becomes an experience with a beginning, a rise and a moment nobody forgets.

**Build:** the event system (trigger, condition, what is seen and heard, what happens when the visitor behaves differently, once or many times, saved place) and the events, 3–4 clues and reading view of the first part from `docs/HIKAYE.md`; the first rise of the water with all its traces; one great scare that uses something the visitor did earlier, two smaller shocks of different kinds before it, and one sight that is hard to look at (`docs/codex/BLENDER.md` §5b). Things move only unseen; the great scare may break that rule once.

**Acceptance:** every event runs automatically on its normal and its "behaves differently" path, also in another order, after a pause and after a reload; nobody can get locked in or miss the way on; a timed map of the walk shows the calm before each scare; frames of the great scare judged like a film shot, dread ≥ 8 from the independent eye.

### K17 — First part as one piece: speed, phone, full walk, evidence

**Goal:** the user can open a link on their own machine and walk from the gate to the end of the first part as if it were finished.

**Build:** opening screen with a real view of the scene, short warning and "Başla"; loading order so that the visitor walks early and never sees a place pop in; quality levels for computer and phone; fallback without WebGL; the "Kaynaklar" page; one command that builds and opens the local site, and the address for the phone on the same network.

**Acceptance:** limits of `docs/PRODUCT.md` §7 measured on the production build (average, slowest 5 percent, longest hitch, first walkable moment, bytes) and met; a complete walk played twice from start to end with a frame every few seconds, all opened; the ten weakest frames improved; thirty frames in `kanit/K17/`; Turkish texts read once more. Then **stop at G1** and tell the user exactly how to open it.

### G1 — ⛔ User gate: the user walks the first part and approves it

On the computer with headphones and on the phone: does it look real, is it frightening, is walking pleasant, is everything understood? Changes come as `R<n>` items. After approval Claude audits, details phase 2 and, with the user's permission, sets up publishing.

---

## Audit fixes

### EV1 — The forty graves: water that is water, and the last grave

**Why (independent inspection 2026-12-19):** the region behind the house stands, but none of its five views passed: `KAM_mezar_ust` 6, `KAM_mezar_bas` 4, `KAM_mezar_kose` 6, `KAM_mezar_son` 5, `KAM_mezar_dip_fener` 4 out of 10. Accepted is 7.

**Read:** `docs/codex/BLENDER.md` §13; `docs/HIKAYE.md` §3 item 8; `docs/ODALAR.md` row D6; `blender/kaba/arka.py` (all of it, every function named below is there) and `cull()` in `blender/kaba/cek.py`.

**Files:** `blender/kaba/arka.py`; `blender/kaba/cek.py` only where a step asks for it; `docs/VARLIK-PLANI.md` (the line "Göz denetimi" under item 3), `docs/KAYNAKLAR.md` and the `kaynak/` indexes for new downloads, STATUS.

**Before step 1:** run the two cheap looks `bas` and `dip` unchanged (`--olcek=50 --ornek=8`) and compare them with `var/kaba/son_tur/mezar_6_*.png`, the five frames that were judged. They must show the same thing; then you know the chain works.

**Build, in this order, worst first:**
1. **Old graves' water** (`water()`, `pit()`): it reads as grey stone slabs level with the soil. Lower it so that 10–25 cm of dark wet wall and a slumped, broken rim stand above it, different in every grave; a thin wet dark band on the clay at the waterline; the surface itself almost black and smooth, with the pale fog, the trunks and the head board mirrored in it, and only here and there a ripple ring, a leaf or a twig. What makes it a slab today is the diffuse pale fog colour painted into the water (`FOG_IN_WATER`) and the even bump: the mirror has to come from the scene. EEVEE sees only what is on the screen; try one planar light probe (`bpy.data.lightprobes`, type `PLANE`) at the level of the nearest pools (not tried yet: first the cheap look of `bas`, then the next step), and keep the painted fog only for the far ones. See the change work in a cheap look before any full-size frame.
2. **The graves as holes** in `bas` and `kose`: no two alike in angle, length and collapse; in `bas` the first three must show a wall and depth from standing height.
3. **The body print in the last grave** (`lain_in()` presses the body, `bed_material()` is its clay): today a flat black cut-out like a pair of trousers. A person lay on the back in wet clay: round pressed heels, calves, seat, shoulder blades, back of the head, the fingers of both hands; the clay pushed up round the edges with a soft lip; the water lies only in the deepest parts and mirrors the lantern. Measure the body from the visitor's height in `TALL`. No body is shown.
4. **The last grave's heap** (`son`): soft even lumps. Real spoil has sharp clods with flat spade-cut faces, loose crumbs, stones and torn roots, and it has rolled down one side. Use a scan of dug earth or a real rubble scan recoloured to this clay, not noise.
5. **The spade** stands so deep that only a pole shows and it reads as a lamp post: pull it out until the upper third of the blade is seen, lean it, hang the lantern from the grip by its own wire.
6. **The candle in the fourth cell window** is a flat tan square: a flame, its glow on the window's stone sides and a fall-off. Build the flame in `arka.py` next to its `candle(…)` call; `candle()` itself is in `ev.py` and serves the whole house, leave it.
7. **Head boards:** different widths, leans, rot and broken tops; the notches cut deep enough to be seen in `bas`; a weak moon edge on them.
8. **The red string:** spun wool of uneven thickness, sagging, wet and dark where it touches the ground; at its end a knotted slip loop for a wrist lying on the clay, no perfect circle, nothing floating.
9. **Salt** (`thrown()`, `strew()`): the grains themselves were accepted. Break the same band on every edge: handfuls that missed, bare gaps, wet grey half-melted patches; angular translucent grains of mixed size in `dip`.
10. **The house corner in `kose`** (x 1075–1350 of the frame) is a flat black mass: let the fog's light reach the stone.

**Don't:** touch the number, order, place or size of the graves (`ROW`, `TALL`; the game reads them from `MEZAR_40`), the story, people, the house's windows and roof (they come with the house), the darkness of the whole frame.

**Acceptance:** the five views at full size into `var/kaba/tam`, each opened on the user's screen; the independent eye gives at least 7 for each, or four rounds are done and the open defects stand as one Turkish line in `docs/VARLIK-PLANI.md`; `tur.sh` ends with `EXIT:0`; full gate `Hepsi geçti.`; CI green.

**Context7:** Blender Python API, only for the light probe's property names; otherwise `noLookup`.

### EV2 — The path to the chapel: seven rests for seven coffins

**Why:** the next region of the rough game. The user chose "Tabut dinlenme taşları" on 2026-12-19: mossy stones with rotten coffin ropes and dead candles, and at every turning round a new coffin on one of them.

**Read:** `docs/HIKAYE.md` §3 items 1 and 7 (the rests, the seven coffins), `docs/ODALAR.md` row D7, `docs/KONAK.md` §2, BLENDER §13. Code to follow: `blender/kaba/arka.py` (helpers and order of a region), `press_feet` in `blender/kaba/yol.py` (the real footprint scan and how it is pressed; it is written for the road's mesh, write your own for the path), `dist_line`, `soil` in `blender/kaba/orman.py`, `wood_behind` in `arka.py` (it already sets the trees and ferns this path goes through), `pit` for pressing things into the ground.

**Files:** new `blender/kaba/sapel_yolu.py` with `build_chapel_path()`; `blender/kaba/cek.py` (`STEPS`: `"sapel_yolu": "build_chapel_path"` after `duvar`; a line in the list of `cull()` for its grass; the camera properties `tabutlar` and `gizle` below); `docs/VARLIK-PLANI.md` item 4; `docs/KAYNAKLAR.md`, `kaynak/` indexes; STATUS.

**Decisions (fixed):**
- In `sapel_yolu.py`: `CHAPEL_PATH = [(20.0, 20.0), (24.0, 27.0), (29.0, 33.0), (36.0, 36.0), (41.0, 41.0), (45.0, 48.0), (52.0, 51.5), (58.0, 50.5), (62.0, 52.6)]`, rounded like `ROW`; a footpath 0.8 m wide, trodden into the forest floor, wet, roots across it. It is 57 m long (measured), its first 9 m on the terrace; at y 28 it meets the terrace's bank, 1 m high and 47° steep: four worn, crooked stone steps sunk into the bank. After that the ground never rises more than 10°. Height: `yard_at()` on the terrace (the forest mesh is sunk there, so `soil()` is wrong), `soil()` outside. It ends at the south door of the rough chapel (`D3_sapel`, `CHAPEL` in `dis.py`). `build_chapel_path()` itself clears its line: trunks (collection `ORMAN`, the names `agac_*`) and rough gravestones (`D3_tas_*`) nearer than 1.2 m, ferns and grass nearer than 0.6 m; nothing in `orman.py` changes. The chapel itself stays rough: it is a later card.
- **Seven rests**, 12, 18, 24, 30, 36, 42 and 48 m along the path, alternately left and right, 0.9 m from its middle: two rough uprights and one flat slab 2.05 × 0.62 m, 14–20 cm thick, top 55–75 cm above the ground; no two alike in lean, stone and moss; the fourth slab is cracked through and sags. The top is worn smooth where coffins slid. From real stone and moss scans. No rope or wax scan is in `kaynak/` yet: look for a real hemp rope and a real fibre scan first; wax is modelled, with a photographed roughness.
- On and round each rest: three to six burnt-down candle stubs, the wax run over the edge and into the moss; two to four hemp ropes, rotten, knotted the way a coffin is carried, hanging over the edge or lying in the mud. Every loose rope end is its own object with its pivot at the knot.
- **Seven coffins**, one for each rest, each its own object with the lid as a child: a plain village coffin of rough spruce planks, 2.0 m long, narrower at the foot, a low pitched lid nailed down, two carrying poles along the sides. Wet, dark, lake weed in the joints, black water dripping from the bottom. Different ages and repairs. No name on any of them (the named one is in the attic).
- Beside each rest eight bare feet pressed into the mud (four bearers), fresh, pointing to the chapel; hidden until that coffin is there. Same scan and method as `press_feet`.
- Names the game reads: `SAPEL_tas_1…7`, `SAPEL_tabut_1…7`, `SAPEL_kapak_1…7`, `SAPEL_ip_<rest>_<n>`, `SAPEL_iz_1…7`, and an Empty `SAPEL_YOLU` with the path's points and the rests' places as JSON, like `MEZAR_40` (its properties `yol` and `taslar`). `tag()` texts in Turkish, taken from row D7.
- The shock is the same seventh coffin in a second place: one more set of objects, `SAPEL_havada_tabut`, `SAPEL_havada_kapak`, `SAPEL_havada_ip_1…4`, hidden in every view but `KAM_sapel_son`, where the seventh rest is empty.
- A view says which coffins are there: a camera property `tabutlar` (list of numbers, 8 = the one in the air). Right at the start of `cull()`, before the early return for views with `sis`, set `hide_render` of every coffin, its lid and its footprints both ways; without the property none is there. A second property `gizle` (collection names) hides whole regions for that view and shows them again in the next: the forty graves (`D6_kirk_mezar`) cost about 20 million faces and are seen in none of these views except perhaps the first.
- Fog: `MEZAR_sis` ends like a wall at y 42. The path gets its own mist in the manner of `yard_mist()`, reaching past the chapel, and hides `MEZAR_sis` in its views.
- Views, `sis` set as in `arka.py`:
  - `KAM_sapel_bas`: from the terrace edge down the path; three empty rests going into the fog.
  - `KAM_sapel_tas_fener`: the third rest, empty, close by lantern light (camera property `fener` as in `KAM_mezar_dip_fener`); moss, wax, rope.
  - `KAM_sapel_geri`: from 26 m back towards the house; the second rest, passed a moment ago, now carries a wet coffin, the footprints beside it.
  - `KAM_sapel_son`: from the chapel's door back; the seventh coffin hangs over the middle of the path at shoulder height (underside 1.45 m), tilted as if the front bearers were shorter, its four ropes taut towards hands that are not there.

**Pitfalls:** build with `ADIM="arka duvar sapel_yolu"`: `arka` sets the trees again, so a clearing made earlier is lost when `arka` runs alone. No trunk stands within two metres in front of a view. The hanging coffin must read as carried, not as a mistake: taut ropes, its shadow on the path, mud falling from the poles' ends.

**Don't:** show a bearer, a hand or a dead body; put a light in the coffin; write on the stones; change the graves of EV1.

**Acceptance:** the four views at full size, each opened on the user's screen; the independent eye gives at least 7 for each, or four rounds are done and the open defects stand as one Turkish line in `docs/VARLIK-PLANI.md` item 4; `tur.sh` `EXIT:0`; the whole scene builds once from `kaba.blend` with `cek.py -- kur <absolute path of var/kaba/sahne.blend>` (about seven minutes, detached, output into `var/kaba/sahne.log`, whose `KUR` lines must reach `KUR sapel_yolu`); full gate `Hepsi geçti.`; CI green.

**Context7:** gerekmiyor.

### D1 — The gate catches what it claims to catch

**Why (audit 2026-12-05, K1 and K2):** `oxlint` without `--deny-warnings` never fails, so an unused variable or `debugger` ends in `Hepsi geçti.`; the Python tests run in no gate; a file in `public/varlik/` without a manifest row ships unseen; the size and hash checks have never met an asset or a test; the frame tool hides page errors behind a timeout.

**Build:**
1. `package.json`: `"lint": "oxlint --deny-warnings"`.
2. `test:py` in `package.json`: `uv run --no-project python -m unittest discover -s blender -p "test_*.py"`, on Python 3.15; today's tests need only the standard library, later packages come through `--with`, pinned. It runs in `kapi:hizli` after Vitest. `ci.yml` gets the official uv setup action, pinned to its newest release, with the uv version of STATUS. K5 adds `plan/` to the same script.
3. `scripts/kapi.ts`: move the asset check and the file size check into exported functions in `scripts/manifest.ts`. New rule, skipped when `CI` is set: every file below `public/varlik/` has a manifest row; a missing folder is fine. New rule, always: files in `kanit/` are at most 400 KB (400,000 bytes), other tracked files at most 1 MB.
4. Tests in a temporary folder for: missing file, wrong size, wrong hash, file without a row, 1,000,001 bytes, 400,001 bytes in `kanit/`.
5. `kanit/K2/catalog-surfaces.jpg` is 596,300 bytes: recompress it below the limit (`uv run --with pillow`).
6. `araclar/kare.ts`: collect page errors, failed requests and answers with status 400 or higher, and put them into the error when the page is not ready in time; a picture with collected errors exits non-zero. `src/main.ts` reads the camera name from the address, accepts `opening` and rejects an unknown name with a clear error; K6 adds the real points.

**Limits:** no new runtime package. No tests for pictures.

**Acceptance:** one red proof each for lint (a `debugger` line), a broken Python test and an unlisted file in `public/varlik/`, written in the Log and restored; full gate `Hepsi geçti.`; CI green with the Python tests visible in its log.

- **Evidence:** 17/17 Vitest + 12/12 Python tests, three deliberate red proofs and restoration in STATUS Log; catalog 374,922 bytes, full gate `Hepsi geçti.`; no new runtime package or picture tests.

**Context7:** gerekmiyor (`oxlint --help` and the red proof settle the flag).

### D2 — Research and source list corrected before the plan

**Why (audit 2026-12-05, K3 and K2):** K5 builds on these numbers. The sample check found most of them honest, and these wrong or unsupported.

**Build in `docs/MIMARI.md`:**
1. M6 and the starting table: the two pages about the registered konak in Ağın do not support "12 oda, 2 salon" as written; keep only what the opened pages say, "1890'lar" as inferred from "125 yıllık".
2. Dimension 20 is right (0.17647 / 0.26 = 34.2°); add that 4.16 m is the run of 16 treads and the top riser ends at the floor, so nobody mixes it with the full 3.00 m.
3. Dimension 7 (outer wall 0.70 m) and 9: name the page that shows this kind of wall or mark the value as estimate without a supporting measure. A hatıl section is no support for a partition.
4. "yaklaşık 1,5 m" stone base ("İlk okumadan" paragraph): the page elazig.ktb.gov.tr/TR-245760 prints "1-150 m"; say that 1.5 m is a reading of a printing error.
5. Roof: `docs/KONAK.md` §4 tells the history of this house (it stays unchanged). Put its sources into MIMARI.md: flat earth roofs in the 1890s, pitched roofs spreading later (start with İ. Aytaç on the Ömer Bey Konağı, 2010, https://dergipark.org.tr/tr/download/article-file/186802; open it, do not quote from a search result). Add how a flat earth roof looks and is built below a later tiled one.
6. Cihannüma: one honest search in Harput, Elazığ, Eğin and Arapgir; without a source it stays "tahmin" as KONAK.md §7.3 says.
7. Lake and house heights: the house stands just above the water; leave out the heights of the town of Ağın for it.
8. M3 is listed as "ayrıca incelenecek": read its plans or say that it only gave photographs.

**Build in the archive:** `docs/k3-foto-secim.json` gets the source address and SHA-256 of each PDF; `scripts/k3-references.py` downloads a missing PDF, checks the hash before use, and fails on files in the photograph folders that the selection does not name. A source that cannot be downloaded is named with its local path. M3-p002-i01 to i03, M3-p005-i01 and i02 and M3-p012-i08 (Kemaliye landscape and plant) are marked as another region; add open pictures from around Ağın where they exist.

**Build in `docs/KAYNAKLAR.md`, verdicts of the K2 catalogue:** to "Hayır": surfaces 01 bark, 21 painted planks, 25 rough wood, 32 leather; furniture 01 chair; object 06 cauldron. To "Uzak": surfaces 19 oak, 20 old wood. A new mark "Yeniden bak" (not used before a new look): surface 26 rust decal, object 22 sewing machine (a grey background card seems to be part of the scan). Update the totals line. Match by the number on the contact sheet and write the asset id into the Log.

**Acceptance:** every changed statement carries its source or its mark; the archive script runs twice, the second time without a change; a wrong hash makes it fail (try it, Log, restore).

**Context7:** gerekmiyor.
- **Evidence:** `docs/MIMARI.md`, `docs/KAYNAKLAR.md`, `docs/k3-foto-secim.json`, `scripts/k3-references.py`; 7 PDFs / 99 photos verified, zero changes on second rebuild, wrong hash and unlisted file rejected; full gate `Hepsi geçti.` (D2 Log).

### D3 — One set of live Blender tools instead of five trials

**Why (audit 2026-12-05, K2):** K7 and every later card render through these files. `blender/live_render.py` accepts sizes above 2048 although that is the measured failure; its block check leaves the right and upper rest of the picture unread and knows only black blocks; an existing picture counts as a new success, so a corrected scene can end with the old picture; labels and folders say K2 for ever; the launcher opens only the K2 model. The only working live bake sits inside a trial script that runs once.

**Build:**
1. `live_render.py`: card id, output folder, purpose in Turkish and expected minutes are parameters and stand in the label before the render starts, and the window comes to the front (`docs/codex/BLENDER.md` §1.3–§1.4). A side above 2048 is refused. An existing file is an error, except with an explicit `resume` for sequences. The picture check follows BLENDER.md §4.4 completely: last blocks aligned to the edges, single-coloured blocks, blocks much noisier than their neighbours. Choose the limits from the good and bad pictures you have and write them down.
2. The block check is a function on an array without `bpy`, with tests for a black, a flat and a noisy block in a corner of a 1920×1080 picture. This is the one test of picture files the project keeps; it decides about damage, not about looks.
3. `live_bake.py`: the bake route of `k2_bake_probe.py` as a reusable tool that restores the editor area it changes. Shared start, log, failure and clean-up code lives once; fold D5's `blender/d5/ortak.py` into it.
4. `scripts/blender-canli.ps1`: `-Scene <path>` instead of `-K2Model`; `blender/canli.py` names its log after the card too.
5. Delete `k2_bake_probe.py`, `k2_contact_sheets.py`, `k2_model_probe.py`, `k2_parts_probe.py`, `k2_render_probe.py` after moving what later cards need (contact sheets as a small general tool if it stays under 150 lines, otherwise delete). Git keeps them. Update the names in BLENDER.md §12.

**Acceptance:** in the visible window, through the new tools only: one still, three frames of a sequence stopped and resumed, one bake, each checked; 2049 pixels and an existing file are refused; Python tests green in the gate; fewer lines in `blender/` than before.

**Context7:** `/blender/blender`, only for a call the old scripts did not already use.

### D5 — Six key frames in Blender

**Why (user decisions 2026-12-05):** 25+ rounds of generated pictures were rejected. The user first gave the frames to Claude (C1) and on the same day took that back: "blender ile tasarımı tamamen chatgpt ye yaptırmak istiyorum, sen sadece ona ne yapacağını söyleyeceksin blender kullanmayacaksın". You build and render the six frames in the visible Blender; G0 waits for them. They decide what the whole konak looks like, so they are worth the care.

**Read first:** `docs/KONAK.md` (it wins on exterior, massing, light and orientation), `docs/MIMARI.md`, the K4 story in `docs/HIKAYE.md` (E25 for frame 5, E30 for frame 6), `docs/codex/BLENDER.md` §1–§8 and §11–§12, `docs/MALZEME-AVI.md`.

**The six frames** (render 1920×1080, eye height 1.62 m, one lens for all six: 20.8 mm on sensor height 24 mm, the site's vertical field of view of 60° from `src/main.ts`, BLENDER §8.6; each frame one dominant shape, one motivated light, one wrong thing, BLENDER §5.10, and one frightening thing found only on the second look, BLENDER §5b point 9; frames 1, 3 and 4 frighten by their pictures as much as 2, 5 and 6. The second-look things are the surprises of `docs/HIKAYE.md` §7a, each with its natural cause visible: frame 1, an old felt shepherd's cloak hanging from the dry mulberry branch, which reads as a man standing under the tree facing the house; frame 3, the stopped wall clock on the sofa above one loose floorboard; frame 4, under the lifted corner of the kürsü quilt, the last meal of 1974: grey soup set hard in the bowl with a spoon standing upright in it, black mouldy bread, places for three; frames 2, 5 and 6 carry theirs in the description below):
1. **The konak from the courtyard gate at the last light.** All six things of KONAK §7.1 read together. Sun at 240°, 2–4° above the horizon, behind and right of the visitor; its last red only on the upper floor; the shadows of the courtyard wall, the gate and the visitor fall on the courtyard and the lower floor; the lake on the right and the sky ahead are cold. No window is lit.
2. **The taşlık with the water line.** Cold, half dark; light only from the main door, ajar a hand's width, and one mazgal. The one lime line at one world height crosses stone wall, the foot of the stair, the door and the doors of the side rooms; silt in the corners below it. The mother's gas lamp stands unlit where HIKAYE puts it. On the second look: pale roots of the hillside's shrubs hanging from the stones of the buried back wall and from the ceiling boards above the foot of the stair, low enough to touch a face.
3. **The sofa in blue hour.** From the head of the stair toward the şahnişin and the lake; the two shutters opened outward; doors to the selamlık in the west and the harem in the east; cold sky through the şahnişin; the room doors along the sofa about two stops under the şahnişin window.
4. **The başoda by lamplight.** South-west corner room; one oil lamp is the only light, with the hand-shadow rule of BLENDER §8.4. Sedir, ocak with its takas, musandara, a mangal gone cold, the low sofra still laid as it was left (E16); the three photographs on the wall under their tied cloth (the state before B3); night in the south and west windows.
5. **The lohusa odası.** The lake end of the harem wing; the visitor's lamp from the door is the only light. The döşek with adult birth blood on the linen, the scissors under the döşek with one blade showing at its edge (M8: under the lohusa bed), the copper basin by the bed, wet bare adult footprints that come from the door to the bed with their toes pointing back at the door (E25); the nailed west window seen from inside, nails and boards. On the döşek lies Zehra's body (HIKAYE E27), turned to the wall, her hair over her face; a human body needs ≥ 9, otherwise heavy wet linen lies in its place. Hard image per BLENDER §5b.
6. **The woman with the needle.** The cihannüma; she stands with her back to the visitor in front of the low windows, in the visitor's lamp; long wet black hair, wet entari with the patches of three periods, the small glint of the needle at the collar. The figure must reach ≥ 9 (user rule for people). If it has not reached 9 after round 3, round 4 builds E30's equivalent in the same place and light instead, judged like the other frames: the wet entari on a real hanger at back height, the needle in the same collar, the shadow and breath of a living adult on the wall.

**What Claude measured before the work moved to you** (use it, do not find it again):
1. **The gate and the cihannüma.** In a grey massing with eave 6.4 m, pitch 21°, eave overhang 1.45 m and the cihannüma 6.2 × 3.6 m on the south slope, 0.8–7.0 m east of the centre: from a gate 3–5 m in front of the façade the eave hid the cihannüma and the façade read only at a grazing angle. From a gate 7.6 m in front of the façade line (KONAK §2 "birkaç metre"), eye 1.62 m and about 87° horizontal view, the cihannüma cleared the eave and façade, şahnişin, wing and lake fitted one frame. Claude's test looked at 84°, a little north of east; KONAK §2 wants east a little south: look about 95° and keep the cihannüma, the şahnişin and the door inside the left third. The upper seki must reach at least 1.4 m south of the gate, and the ahır block must stay south of the sight line or it closes the right third. The 7 m wing covers the east third of the façade; the şahnişin then stands right of the visible façade's middle, which KONAK allows. Since K5b (P-1) the plan carries this: take the gate and the outbuildings only from `plan/konak.json`; frame 1's eye is the centre of `A-AVLU`'s inner threshold, 1.62 m above its `esik`, looking 95° (east, 5° south), the same point and heading the plan checker uses, whose checker proves the cihannüma glazing, the road into the lake and the lake visible from the threshold; the numbers in this item are history.
2. **Skies** (brightest pixel of the 4K files; Blender's equirectangular azimuth = 270° + (u − 0.5) × 360°, clockwise from north): `kiara_9_dusk` glow at 309.6°, 2.6° high → rotate the world mapping −69.6° about Z to put it at 240°; this is frame 1's sky, with a sun lamp at 240°/3° for the direct light. `rogland_sunset` has its sun 12.7° high, too high for frame 1. `aarfontein_dawn` is brightest 31° high: not a blue-hour sky. For frame 3 search Poly Haven for a real sky after sunset (sun below the horizon; tags twilight, dusk, blue hour), check its brightest pixel the same way and download it with its index row; if none is below 0°, use `kiara_9_dusk` at strength 0.35 with no sun lamp. `qwantani_moonrise` is brightest 13.8° high: night for frame 4's windows.
3. **Reuse the K2 tools, write no new ones for the same job:** `live_view.LiveView` (Turkish label), `live_render.LiveRender` (visible render and file check), `scan_material.scanned_material` (metre box mapping), `geometry_parts.rubble_stone` and `curved_tile` (alaturka tiles: concave channel rows and convex cover rows, real geometry row by row), `construction_mesh.link_part`, `mcp_client.py run-project-script`. What a tool lacks (the water-line group, a tone variation against repeats) is added on top of it, in one place.
4. **Already downloaded, marked `indirildi (C1)` in `docs/MALZEME-AVI.md`:** 22 rows appended to `kaynak/material-index.json` (surfaces plaster_stone_wall_02, medieval_blocks_06, damaged_plaster, yellow_plaster_02, roof_07, roof_26_st (removed 2026-12-06, licence), dry_mud_field_001, monastery_stone_floor, paving_stones_149, wood_shutter, weathered_brown_planks, raw_wooden_floor_01, mud_cracked_dry_riverbed_002, river_small_rocks, ground_110, metal_047b, fabric_085, carpet_016; skies rogland_sunset, kiara_9_dusk, aarfontein_dawn, qwantani_moonrise) and 12 rows to `kaynak/model-index.json` (dead_tree_trunk_02, namaqualand_boulder_05, dry_branches_medium_01, vintage_oil_lamp, brass_pot_01, brass_pot_02, brass_pan_01, wooden_bucket_01, wooden_stool_02, ceramic_pot, planter_pot_clay, wooden_spoon). Size and SHA-256 per file are in the rows. Do not download them again. `meters` of paving_stones_149, metal_047b, roof_26_st and wood_shutter is 1.0 and may be a placeholder: measure it from the texture before use.

**Build:**
0. **Restore the P-1 study first:** copy the four files in `uretim/D5/rebuild/blender/` (`d5_clay.py`, `d5_gate_review.py`, `d5_grey_render.py`, `live_render.py`) over `blender/` with `talvora_apply_patch`; overwriting the tracked `blender/live_render.py` (its new `output_dir` and `label_prefix`) is allowed, `blender/` tools are yours. Rebuild the clay from the K5b plan with `blender/d5_clay.py`, render with `blender/d5_grey_render.py` under new file names.
1. Follow BLENDER §5 in order, except that for this card the decay comes right after the grey bodies: grey bodies at true size from the six eye points first, then the decay of `docs/DESIGN.md` §5a in the geometry (sagging ridge and eaves, bellied walls, dished floors, deflected beams, leaning posts, dropped doors, missing tiles, boards, panes and balusters, each with its cause; BLENDER §5b point 10), one look per frame at the aged bodies, which must already read old in grey, then construction (real wall thickness, hatıl at their heights, plaster as its own 15–40 mm layer with losses that have a cause, shutters as separate objects with the pivot at the hinge, real tiles), surfaces, age, life, light.
2. One house: the exterior once, the five interiors inside the same model at their KONAK §5 places, so that every window looks out on the right side and the same lake. One working file `uretim/D5/konak-kareler.blend` (outside git), saved after each place.
3. The water line is one world height in one shader group used by every stone, plaster, wood and ground material (BLENDER §7.5); below it the courtyard, the lower seki and the washing stone are limed and pale.
4. Missing real sources (mulberry, gas lamp, Ottoman chest and door, Turkish runner, copper ware): pick from `docs/MALZEME-AVI.md`, check the licence on the source page, download by hand into `kaynak/materials/<id>/` or `kaynak/models/<id>/`, add the index row in the existing format (size and SHA-256 per file), a `docs/KAYNAKLAR.md` row and `indirildi (D5)` in the MALZEME-AVI "Durum" column (D4's download script does not exist yet). A Sketchfab or Fab file needs the user's account → one User queue line with the exact links (AGENTS.md → VISUAL AND SOUND TOOLS 2), and go on with the free sources meanwhile.

**Fourth audit (2026-12-11, user: "Senin önerinle devam edelim"; binds first, wins over the 2026-12-06 entry and the rest of this card where they differ):** no frame was accepted since 2026-12-06. An independent full-size look at `uretim/D5/materials-13-taslik.png`, `materials-06-avlu.png` and `materials-09-temel-detay.png` against references in `uretim/referans/D5/` scored realism 2–3 and age 1.5–2: flat walls under one tiled texture, a perfectly straight stair, post and beams, no sag, no fallen matter visible from the camera, a water line that reads as a seam. The fault is the modelling; better textures alone cannot reach 8. 13 material renders followed the four independent rounds, the §5c.7 grey gate over six frames never happened, frames 3–6 were not started, and five days of work sit uncommitted.
1. **Checkpoint commit first** (one-time exception to AGENTS.md CONTINUE rule 4). Before any other D5 work: run the fast gate, commit the current D5 state as one commit, push, and wait for CI as AGENTS 10b says. Include every tracked change and the untracked files the 2026-12-06 entry keeps: `blender/d5_kur.py`, `blender/d5/*.py`, `blender/d5_clay.py`, `blender/d5_gate_review.py`, `blender/d5_grey_render.py`, `blender/d5_material_review.py`, `blender/d5_user_scan_intake.py`, `blender/eskime_defteri.json`, `blender/test_eskime_defteri.py`, `kanit/D5/` and the four `scripts/d5-*.ps1`; never `__pycache__`, `uretim/` or `kaynak/`. Subject exactly `D5 ara kayıt: tek kurulum zinciri ve avlu, taşlık çalışmaları`, body one line `Card: D5`. D5 stays `[ ]` and "In progress" stays. If a hook or the gate refuses a commit for an open card, do not bypass it: stop and write one line under "Findings for Claude".
2. **Materials stop.** No texture, material, colour, HDRI or light-polish work on any frame until the §5c.7 grey gate has been held over all six frames. Assigned materials stay in the `.blend`; grey renders use one neutral clay material through `view_layer.material_override`, so nothing is removed.
3. **Mass first, all six frames.** Build frames 3–6 to grey from `blender/eskime_defteri.json`, then take frames 1–2 back to grey and add what the look above missed. Decay is built in the geometry, large to small: sagging roof planes and eaves, walls out of plumb, missing wall mass with the real layer behind it (kerpiç, hatıl, lath), broken or sagging stair and beams, collapsed ceiling parts, and the fallen matter on the floor below each loss, real scans placed and settled as the 2026-12-06 entry says. Every ESKIME item of a frame must be visible from that frame's camera; an item the camera cannot see is not built for D5.
4. **Every render is a round.** The round counter starts again at 0 for all six frames. At most four rounds per frame; the grey gate uses rounds 1–2. Every render is written as `uretim/D5/r<round>-<frame>.png` with the ids `01-avlu`, `02-taslik`, `03-sofa`, `04-basoda`, `05-lohusa`, `06-cihannuma`; a render under any other name breaks this card. After round 4 of a frame, write its honest scores in the Log and go on to the next frame.
5. **Log:** one line per round (frame, round, what changed in the geometry, the eye's age score); STATUS lines stay under 400 characters.

**Interim answer (Claude, 2026-12-11 evening; answers the "Interim review requested by user" line under "Findings for Claude": remove that line when you read this).** The checkpoint commit 093b9e5 and CI were right, and frame 3's ceiling joists, sag, opening and settled debris are the right kind of work. Two things go wrong. First, with `watch:false` nothing is looked at, so no one knows whether a change shows from the frame camera; a correct mesh that the camera does not see is wasted work. Second, sub-centimetre work (64 fine deposits, 14 straw fibres, dust weights on 200 boards) came before the visible mass of the frame; at 1920 px from the head of the stair it cannot show in grey. The most consequential correction: **look through the frame camera after every item, and build large to small.** Do this, in this order:
1. **A camera check after every ESKIME item.** `watch:false` (the user's own request while away) stays for overlays, refocusing and live viewing, but after each item save one viewport capture through that frame's own camera, 1920×1080, Solid shading in one flat grey, to `var/agent/D5-<frame>-<item>.png`, and open it yourself. It is a file, not live viewing, and not a round. If the item cannot be told apart in that capture, give it no more work for D5 and say so in one Log line.
2. **Frame 3 to grey, mass only.** In this order: K3-3 the 5 cm fall of the floor toward the şahnişin, the raised board under the clock and the missing board beside the wall; K3-4 the dropped doors, two ajar at different angles; K3-5 the 70 cm diagonal crack and the stepped plaster loss as real cuts; the stopped clock on the wall (the second-look thing); K3-6 the half-broken nest, as separate measured pieces over the photographs; K3-7 the broken glass and dry leaves only as pieces larger than 2 cm. Finish frame 3 in at most two more working messages.
3. **Fines, straw and dust wait.** No more fines, fibres, dust or surface attributes on any frame until the grey gate has passed. Keep what exists.
4. **Frames 4, 5 and 6 to grey, the same way:** read the frame's ESKIME list, sort it by how much of the frame each item fills, and build from the largest down, with a camera check after each. At most three working messages per frame.
5. **Frames 1 and 2 back to grey, and fix what the 2026-12-11 independent look found:** in frame 1, eaves and roof planes that sag, walls out of plumb, missing wall mass with the kerpiç and hatıl behind it visible from the gate, the fallen matter below it in view, and the black slot left of the door; in frame 2, a stair, post and beams that sag, lean and break (a missing baluster, a split tread), and roots and silt that show from the camera. The water line is checked only for being one continuous height here; its look belongs to the material stage.
6. **Grey gate, round 1:** render all six as `uretim/D5/r1-<frame>.png` (1920×1080, clay override, neutral light), JPG copies `kanit/D5/gri-<nn>-<frame>.jpg` ≤ 400 KB. The independent eye scores only "old, worn and frightening" and names which ESKIME ids it can see; write that under "Gri kapı" in `kanit/D5/ozet.md`.
7. **Round 2 only for frames below 8:** fix the eye's three biggest faults in each, render `r2-<frame>.png`, score again.
7b. **Claude's parts and the geometry guide (2026-12-11, user).** From now on every mesh follows `docs/codex/GEOMETRY.md`; read §1–§2 once and the §3 row before each new kind of object. For frame 2 use Claude's parts in step 5 instead of modelling them again: `from parca import kokler` → `kokler.build(collection, seed=…)` for the roots between the sagging ceiling boards above the stair foot (one cluster, its z = 0 at the board gap) and one with `wall_axis` set to the buried back wall's outward normal for the roots between its stones; `from parca import kirik_korkuluk` → `kirik_korkuluk.build(collection, seed=…)` for the four fallen balusters (two half in the silt), the split tread and the hanging tread fragment (ESKIME K2-3, K2-4). Add one `d5_kur.py` mode for them; place, rotate and settle them yourself; change them only through their parameters.
7c. **Frame 4 parts (2026-12-11, second audit).** Your Findings named three small pieces that stay coarse: the bread proxy, the exposed wool and the crude knot. Claude built them (`docs/codex/GEOMETRY.md` §5) and tried them through the immutable `D5_04_basoda` camera: torn bread reads on the sini, the wool reads as a spill, the knot reads on the photo cover. In frame 4's next message replace `D5_K4_6_DryBreadMass` with `ekmek.build(collection, seed=…, wedges=3, radius=0.16, crumbs=0)` on the sini under the quilt fold, add `ekmek.build(..., wedges=0, crumbs=40, crumb_spread=0.25)` on the floor beside the kürsü for the gnawed crumbs, replace the three `D5_K4_1_ExposedWool_*` with one `yun.build(collection, seed=…, length=0.18, drop=0.07)` at the torn seam, and replace `D5_K4_6_ClothKnot` with `dugum.build(collection, seed=…, size=0.05, reach=0.12)`. One `d5_kur.py` mode; one camera check; no render. Leave the uneven pressure cushions for the grey gate.
7d. **Horror in the six frames (2026-12-11, user: regional, very frightening, uncensored).** The frames are decayed but not yet frightening. `docs/KORKU-KARELER.md` (Claude's design, Turkish, binding like ESKIME) lists two or three horror elements per frame, each from the region and the story: the graves the water opened with their şahide stones and a dragged shroud (K1), a body-shaped hollow in the silt with fingernails torn into the stair (K2), a drowned hand gripping the loose board and lime handprints round the başoda door (K3), the quilt still shaped by three sitters with an adult foot turned backwards, a face pressing through the wet photo cloth and hair in the soup (K4), the liver's blood trail to the nailed window and the broken iron sickle (K5), wet hair pouring through the boarded windows (K6). Read it once now and §1 before each frame. Build its elements as masses inside the same mass step as that frame's ESKIME entries: frames 5, 6, 1 and 2 in their own messages; frame 4 together with step 7c; frame 3 in one extra message after frame 4. Any human body or body part is a grey proxy at true size and pose until the ≥ 9 figure gate (BLENDER §9); hair is a hair-curves object or quad strands per GEOMETRY.md §3. Same camera-check and round rules as the rest of the card; no render before the grey gate. An element that a camera cannot see goes to "Findings for Claude" with its projected bounds, never enlarged or moved past its written place. The independent eye at the grey gate also scores dread (≥ 8, BLENDER §5b.6).
7e. **Fifth audit (2026-12-11, user's acceptance bar).** The user, verbatim: "tüm öğelerin ve özellikle insan öğelerinin gerçekçi dokusa olması çok önemli. Amaç eski bir konakta korkmak olmalı. yapay görünen sinematik olmayan, acemice tasarlanmış uyduruk yapay zeka üretimi gibi duran hiç bir şeyi kabul etmiyorum." This is now the acceptance bar of every gate. Independent Opus scores (realism / decay / dread, texture): K3 grey 3/2/1; K4 grey 4/3/2; K2 materials-13 3/3/3, texture 2; K1 materials-06 3/2/0, texture 3. They read as early-2000s game levels. Before the grey gate, in each frame's next message:
   1. **No clones.** Cushions, treads, window units, beams and boards each differ in size, sag, wear and breakage (ESKIME §1.4); a seeded variation per piece, never one object copied. The six K4 cushions and the K3 window units are the first to fix.
   2. **Damage is geometry, not drawing.** Cracks open with depth and broken edges, plaster loses layers and shows lath, ceiling losses hang lath and boards with debris below (ESKIME §1.2–1.5). No drawn line, no rectangle hole, no floating board.
   3. **Debris drifts.** Rubble gathers along wall bases, in corners and under its source, with a dust gradient (ESKIME §1.3); never evenly scattered over open floor.
   4. **K3 stair** is the frame's largest object: closed stringers, a balustrade with missing and broken balusters, cupped and worn treads, one snapped step, sag (Claude's `kirik_korkuluk` part may be used here as in frame 2). It carries the new hard horror element `docs/KORKU-KARELER.md` Kare 3.1 (the drag trail down the treads), which replaces the hand as the hard element.
   5. **K4 kürsü** is a real kürsü: a 1.05 m table with the heavy quilt (yorgan) draped to the floor on all sides, not a tablecloth over a small table; then KORKU-KARELER Kare 4.1 (three sitter forms, the foot) on it. The face on the photo cloth is a Cloth simulation over a life-size face, never blocky relief.
   6. **Measure before building** (KORKU-KARELER §1.5 and §1.7): hard horror ≥ 120 px, fine detail ≥ 40 px, projected with `camera_check.py` before the mass is built; a miss goes to Findings with its bounds.
   7. **For the material stage later** (do not start it now): no visible tiling (triplanar or UV with a macro variation layer and two or three real scans blended by the stored attributes); the water line is a soft brown band with drip runs, salt bloom and darker wet stone below, never a sharp seam; silt is a cracked crust with real thickness; motivated light only. People and body parts stay grey proxies until the ≥ 9 figure gate with real skin (BLENDER §9).
   The grey gate is passed only when the independent eye gives realism ≥ 8 and dread ≥ 8 for every frame.
7f. **Critical scenes are Claude's (2026-12-11, project rule; AGENTS rule 10a).** Do not model any element marked "sert" in `docs/KORKU-KARELER.md`, any human figure or body part (the K3 hand, the K4 foot and the face under the photo cloth, Zehra, the two villagers) or the K2 body hollow and fingernails. At each one's written place put an Empty named `CRIT_<frame>_<element>` (for example `CRIT_K3_suruklenme`, `CRIT_K4_ayak`) with its size in a custom property, and remove any proxy you built for it. Claude delivers each as a builder in `blender/sahne/` with how to call it in this card; until then the grey gate is judged without them. Everything else in KORKU-KARELER (hair, iron on the gate, the photo cloth itself, the quilt as cloth, the blood trail's floor, the broken sickle, the graves and shroud) stays yours.
   **Delivered builders** (call each once the frame's mass is final, in the same `d5_kur.py` mode that builds the frame; they raycast onto your finished geometry, so rebuild them when that geometry moves; `blender/sahne/dene.py` is their headless smoke test):
   - **K3 `CRIT_K3_suruklenme`** (`blender/sahne/suruklenme.py`, 2026-12-12): `sys.path.insert(0, "<repo>/blender"); from sahne import suruklenme; suruklenme.build(coll, seed=3, path=[(11.62,4.35,5.5),(11.60,1.5,3.1),(11.45,1.05,3.0),(10.95,1.6,3.0),(10.6,2.7,3.0),(10.85,3.8,3.0),(11.45,4.7,3.0)], targets=<every M-CATI_tread_*, Floor_12_2_0 and every D5_K3_3_Plank_*>, width=0.42, hands=4, marks=[(0.5,-1,"tirnak"),(0.6,1,"el"),(0.7,-1,"tirnak"),(0.78,1,"tirnak"),(0.86,-1,"el"),(0.93,1,"tirnak")])`. The path is in world metres for the layout of 2026-12-11; if the attic stair or the sofa floor moved, keep its shape (down the attic stair, a pool at its foot, a curve on the floor towards the camera and back under the stair) and say so under Findings. It makes two objects with their own material (`Sahne_Kurumus_Kan_Camur`, `Sahne_Kan_El_Izi`, alpha-edged, reading the mesh attributes `kaplama` and `incelik`): keep those materials in the grey pass and every later pass, do not override, bake or recolour them. Measured from `D5_03_sofa`: the band is about 100 px wide and 900 px long; the stair part is hidden by the near stringer by design.
7g. **Real scans for the material stage (2026-12-12; use only when the material stage opens).** Twelve free Quixel Megascans are on disk, listed with their use and licence in `docs/FAB-KONAK.md`: rubble stone wall, kerpiç, three plasters, two cracked silts, two roof tiles, rotten wood (`kaynak/materials/<name>/`, 4K maps) and two rubble pile models (`kaynak/models/<name>/`, glTF). Prefer them over procedural or older Western scans for walls, floors, roof, beams and debris; blend two or three per surface as rule 7e.7 says. Fab Standard License: they leave the project only baked into renders.
8. **Then stop for Claude.** Write one line under "Findings for Claude" ("D5 grey gate done: scores …") and stop: no materials or light until Claude has looked at the six grey frames. Claude answers in this card.

**Limits:** no generated picture and no AI-generated model. Everything is built and rendered live in the visible window (BLENDER §1). The method of the 2026-12-06 audit entry in `docs/codex/QUEUE-ADDITIONS.md` ("Third audit: D5 changes method", under "Applied" once read) binds this card for good and wins where this card differs: real photoscanned decay assets, all six frames to grey first, one rebuild chain, no ShareTextures. The look loop has at most four rounds per frame; every Cycles or EEVEE render of a frame or of any part of it counts as one round, whether or not anyone else looks at it, and only viewport captures are free (audit 2026-12-11, replacing the 2026-12-06 wording "shown to the independent eye"); each round renders to a new file name (`uretim/D5/r<round>-<frame>.png`), because LiveRender counts an existing file as done until D3; no tests of looks. For this card the six frames take the place of the extra frames of LOOK, JUDGE, IMPROVE 2. Horror is not softened (§5b); the only limits are no child shown harmed, no sexual content, no real person. The `.blend` is a picture study, never a source of measures: K5 measures the plan from `docs/KONAK.md` and K3. Copy no D5 frame into the site.

**Acceptance:** six JPG files, each ≤ 400 KB, in `kanit/D5/` (`01-avlu.jpg`, `02-taslik.jpg`, `03-sofa.jpg`, `04-basoda.jpg`, `05-lohusa.jpg`, `06-igneli-kadin.jpg`) and one sheet of all six, `kanit/D5/levha.jpg` ≤ 400 KB; each frame judged at full size by the independent eye (LOOK, JUDGE, IMPROVE) with ≥ 8 for photo realism, region and light, ≥ 8 for dread on every frame, ≥ 8 for "old, worn and frightening" with at least six different signs of age per frame (DESIGN §5a; give the eye that table); after the decay frame 1 still shows all six things of KONAK §7.1 and frame 6 the open middle glazing, and ≥ 9 for the figure in frame 6 unless its E30 equivalent was built; the six side by side read as one film and one house (same grade, same lens family, same materials); KONAK §7.1–7.2 checked against frame 1 in the Log; the palette measured from the six frames (ten colours with their share) written into DESIGN §5; the frames shown to the user in the chat and the G0 line pointing at them.

**Context7:** `/blender/blender`, only for a call the K2 tools do not already use.

### D4 — Every real material of the first part, downloaded before modelling

**Why (user decision 2026-12-05):** the Blender scenes are built from real downloaded materials, not only from what the trial left: the internet is searched thoroughly and everything needed is downloaded before K7 models anything. Claude's sourced starting list is `docs/MALZEME-AVI.md`.

**Build:**
1. For every surface, plant, object and sky the first part needs (`docs/KONAK.md`, the place table and clues of `docs/HIKAYE.md` for courtyard, façade, hillside, lake, taşlık, sofa, başoda, lohusa odası, and the lamp), choose from `docs/MALZEME-AVI.md`, then search further where a need has fewer than two good candidates: Poly Haven, ambientCG, Fab (free Quixel Megascans), cgbookcase, Sketchfab (CC0 and CC BY only), Smithsonian Open Access 3D, museum scan accounts. Open each page and check its licence against the rules at the top of `docs/KAYNAKLAR.md`.
2. Download in the highest resolution that exists into `kaynak/materials/<id>/` or `kaynak/models/<id>/`, add the row to `kaynak/material-index.json` or `kaynak/model-index.json` in the existing format (size and SHA-256 per file), and the row to `docs/KAYNAKLAR.md`. Skip what is already there or marked `indirildi (C1)`: nothing is downloaded twice.
3. A site that needs an account (Fab: Epic; Sketchfab): AGENTS.md → VISUAL AND SOUND TOOLS 2, one User queue line with the exact links; go on with the rest. Those needs stay `[~] (user)` in the Log until the user's files are in the Downloads folder, then they are taken from there.
4. A need with no real free source after that search: write in `docs/MALZEME-AVI.md` under "Bulunamayanlar" where you searched and which real photographs the modelling will follow.
5. Contact sheets in neutral light (one per kind, under 400 KB each) into `kanit/D4/`, each candidate marked "Evet", "Uzak" or "Hayır" for an Anatolian konak; Western, tropical or modern-looking items are "Hayır".

6. Fold D5's downloaders `scripts/d5-*.ps1` into this one tool and delete them. Never download from ShareTextures (licence, 2026-12-06). `scripts/malzeme-indir.py` (Python through `uv`, standard library): reads a list of downloads (URL, target path, expected size and SHA-256 once known), downloads only what is missing, and with `--check` checks every file of both indexes (`material-index.json`: `maps.*.{path,bytes,sha256}`; `model-index.json`: `archive_file` and `files[]`). Contact sheets come from D3's contact-sheet tool, or a new one under 150 lines if D3 removed it.

**Limits:** free only; the licence rules at the top of `docs/MALZEME-AVI.md` are binding (they add the CC BY-SA and NoDerivatives exclusions; copy them to the top of `docs/KAYNAKLAR.md`). Nothing paid, NonCommercial or Editorial. Large files stay out of git as the existing `kaynak/` rules say. In `docs/MALZEME-AVI.md` the agent fills only the "Durum" column and the "Bulunamayanlar" section.

**Acceptance:** every need in step 1 has at least one "Evet", a `[~] (user)` account line or a "Bulunamayanlar" entry; `uv run scripts/malzeme-indir.py --check` exits 0 and its last line is in the Log; contact sheets opened at full size.

**Context7:** gerekmiyor.

---

## Later phases (outline; detailed at the gates)

- **Phase 2 — The whole konak:** the other places, outbuildings, garden, hillside and shore at the quality of the first part.
- **Phase 3 — The secret:** all clues and events, water levels 2–5, the cihannüma, both endings.
- **Phase 4 — The people:** the woman in all her appearances, the ones who stayed below, voices, lament and music complete.
- **Phase 5 — Finish and publish:** weak phones, complete walk with strangers, last polish, public address.
