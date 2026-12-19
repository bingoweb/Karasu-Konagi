# Queue additions (Claude → agent)

> Claude adds cards here while the agent may be editing `docs/codex/STATUS.md`. The agent applies them per AGENTS.md → QUEUE ADDITIONS before selecting the next item, then moves the entry to "Applied". Insert the queue lines verbatim, at the position the entry names.

## Pending

(none)

## On hold (never apply; Claude decides)

### 2026-12-12 — D5: nine critical scenes are delivered (applies to D5 step 7f, no new queue line)

**On hold (2026-12-19): do not apply it.** D5 waits for the new house; the builders below stay valid and get their new places from `docs/HIKAYE.md` §7.

**Why:** the user's rule is that critical scenes use real scans only. Claude rebuilt them; each passed an independent image inspection. This entry wins over the builder lines of ROADMAP D5 step 7f.

- Every builder reads scans from `kaynak/` (`docs/FAB-KONAK.md`; set `KARASU_KAYNAK` if the folder is elsewhere), packs its own images and brings its own materials: never override, bake or recolour them, in the grey pass either. Call each once the frame's mass is final (`sys.path.insert(0, "<repo>/blender")` first), one at a time, and again when the geometry under it moves. `blender/sahne/dene.py` is their headless check.
- Delete your own proxies of these elements. K2 is no longer a hollow in the floor's silt: `docs/KORKU-KARELER.md` Kare 2.1 and Kare 4.1 changed.
- **K1 `CRIT_K1_mezarlik`** (`blender/sahne/mezarlik.py`, 2026-12-12, passed the image inspection): `from sahne import mezarlik; mezarlik.build(coll, seed=3, targets=<every mesh whose name starts with Floor_01, C-AHIR, C-SAMAN, C-TANDIR or AH-K>)`. The drowned village's gravestones have walked over the earth roofs and the yard to the depot's door; somebody crawls among them in a shroud. It replaces the opened graves of the lower yard, which this camera cannot see: delete your own graves, coffin boards and shroud of frame 1 (`docs/KORKU-KARELER.md` Kare 1.1 changed). It brings the yard's silt and the mud on the roofs: put no other silt, weeds or objects on its furrows, and keep the visitor's route (-7.6, -9) to (9, -2.5) clear. Keep the earth roofs whole under it. It simulates the shroud in a scene of its own: about three minutes; run it alone. In the final light put the moon over the lake, behind the stones: the wet furrows then shine and the shadows fall to the visitor.
- **K2 `CRIT_K2_beden`** (`blender/sahne/beden_izi.py`, 2026-12-12, passed the image inspection): `from sahne import beden_izi; beden_izi.build(coll, seed=2, targets=[GZ-I4_0_top])`. Somebody stands in the flood's dried mud on the ground-floor wall, one arm reaching into the room. It returns the crust and the body; the body's shape is frozen, do not add a rig. Light it from the side, from about (13.9, 5.6, 1.95): light from the camera flattens it.
- **K3 `CRIT_K3_suruklenme`** (`blender/sahne/suruklenme.py`, 2026-12-12, passed the image inspection): `suruklenme.build(coll, seed=3, path=[(11.62,4.35,5.5),(11.60,1.5,3.1),(11.45,1.05,3.0),(10.95,1.6,3.0),(10.6,2.7,3.0),(10.85,3.8,3.0),(11.5,4.75,3.0),(12.05,5.6,3.0)], targets=<every M-CATI_tread_*, Floor_12_2_0 and every D5_K3_3_Plank_*>, width=0.42, marks=[(0.475,1,"el"),(0.56,-1,"tirnak"),(0.585,-1,"el"),(0.655,1,"tirnak"),(0.70,1,"uzun"),(0.745,-1,"el"),(0.80,1,"tirnak"),(0.83,-1,"uzun"),(0.91,1,"tirnak")])`. The path is in world metres for the layout of 2026-12-11; if the attic stair or the sofa floor moved, keep its shape (down the attic stair, a pool at its foot, a curve on the floor towards the camera and back under the stair) and say so under Findings. The stair part is hidden by the near stringer by design.
- **K4 `CRIT_K4_kursu` and `CRIT_K4_ayak`** (`blender/sahne/kursu.py`, 2026-12-12, passed the image inspection): delete `D5_K4_6_HeavyQuilt` and `D5_K4_H1_FootGreyProxy`, then `from sahne import kursu; kursu.build(coll, seed=5, top_centre=(2.6,2.8,3.494), top_size=(1.05,1.05), floor_z=2.955, watched=D5_04_basoda.location, obstacles=[Reserve_S-SEDIR-BG, Reserve_S-SEDIR-BB, Reserve_S-OCAK-B])`; take the first three from `D5_K4_6_KursuTop` and the floor if they moved. It simulates one quilt over the table and three posed people, applies it and deletes the stand-ins: about two minutes; run it alone, two at once crash Blender. Then lift the sini and everything on it by about 0.035 m so that it rests on the quilt. Camera: tilt `D5_04_basoda` 12 degrees down (rotation X from 90 to 78, nothing else changes); level, it cuts the kürsü at the frame's edge. Note the tilt under Findings so the site's frame 4 follows it.
- **K5 `CRIT_K5_ciger`** (`blender/sahne/cigerin_yolu.py`, 2026-12-12, passed the image inspection): `from sahne import cigerin_yolu; cigerin_yolu.build(coll, seed=5, floor=<every Floor_17*>, wall=[GU-KB_1_0], boards=<every P-LOH-B_shutter_board_* and P-LOH-B_nailed_batten_*>, sill=[P-LOH-B_sill], sill_top=3.825, sill_x=13.2)`. Tilt `D5_05_lohusa` 12 degrees down (rotation X 78). It reads the scans in `kaynak/` (`docs/FAB-KONAK.md`; set `KARASU_KAYNAK` if the folder is elsewhere), takes about a minute and packs its own images. Keep the liver's shine low in the final light: it must look wet, not like plastic.
- **K6 `CRIT_K6_sac`** (`blender/sahne/sac.py`, 2026-12-12, passed the image inspection): `from sahne import sac; sac.build(coll, seed=3, targets=[P-CIH-G6_sill, D5_Cih_ContinuousScannedSillNose, P-CIH-G7_sill, P-CIH-G1_sill, GT-CG_11_0, <every Reserve_S-SEDIR-C* or the sedir mesh that replaces it>, <every Floor_24*>])`. Hair fills the window that lost its glass (x 16.5-16.9) and creeps over the sedir to the visitor; keep that window open and unglazed. About 20 seconds, 1.6 million faces: build it last. Tilt `D5_06_cihannuma` 12 degrees down (its rotation X is -90: make it -102) and note it under Findings.
- **K4 second look, `CRIT_K4_yuz`** (`blender/sahne/yuz.py`, 2026-12-12, passed the image inspection): delete `D5_K4_6_TiedPhotoCover` and its knot, then `from sahne import yuz; yuz.build(coll, seed=3)`. Its defaults are the three frames as they hang now (frame edges x 1.63-1.89, 1.94-2.20, 2.25-2.51, z 5.34-5.68, front y 0.45); pass `frames`, `frame_z`, `wall` and `cover` when they move. It brings its own knot. The lamp must reach it from the side, never from the front. About two minutes.
- **K5 `CRIT_K5_zehra`** (`blender/sahne/zehra.py`, 2026-12-12, passed the image inspection): delete `Reserve_S-DOSEK-L` and every proxy of the bed and of Zehra, then `from sahne import zehra; zehra.build(coll, seed=3)`. The bed, pillow, sheet and quilt come with her (plan x 16-17.6, y -9..-7.2, top 0.35 over floor 3.0). Put nothing else on the bed; the broken sickle's two halves may lie on the floor beside it. Her face looks at the wall: never turn her. Several minutes.
- **K6 `CRIT_K6_koyluler`** (`blender/sahne/koyluler.py`, 2026-12-12, passed the image inspection): delete the proxies of the two villagers, then `from sahne import koyluler; koyluler.build(coll, seed=3)`. They sit on the south sedir (seat (14.45, 2.40, 7.60), front edge y 2.70, wall y 2.08) and look at the visitor; keep the sedir's top at z 7.60 there, with no cushion under or on them. Call it before `sac`. About four minutes.

Copy these lines into D5 step 7f in place of the old builder lines when you apply this entry.

## Applied

### 2026-12-06 — Third audit: D5 changes method, ShareTextures is out (applies at once, no new queue line)

**Why (audit 2026-12-06, user: "önerdiğin gibi"):** in two days D5 produced 51 `blender/d5_*.py` scripts (14,602 lines) and 31 review rounds, and no frame was accepted. An independent full-size look at the newest render of every region scored realism and age 2–4/10. The reason is the method: decay was generated procedurally on the clean plan mesh (noise masks, Voronoi paving, boolean cuts on whole walls), so damage is even, symmetric and spread like noise, which `docs/ESKIME.md` §1 item 4 forbids, while everything next to it stays new. Part studies were counted as "diagnostics", so frame 3 alone had about 25 renders against the card's four-round cap, and BLENDER §5c.7's grey gate over all six frames never happened. ShareTextures' own licence page (https://www.sharetextures.com/p/license) bans automated downloads, redistribution and use "in hateful, violent, or illegal content".

**What changes in D5.** The D5 card, `docs/ESKIME.md` and BLENDER §5c stay valid; where they differ, this entry wins.

1. **Stop at once.** No further procedural decay passes, part studies or refinements on the current scripts. Keep `uretim/D5/konak-kareler.blend` as the starting file.
2. **Real decay assets, not procedural decay.** Every ESKIME entry that shows matter that broke, fell or grew (plaster chunks and flakes, bağdadi laths and straw-mud, roof tiles and shards, rubble, rotten and broken timber, silt and mud, the swallow nest, leaves and twigs) is built from real photoscanned 3D assets. Start from what is already in `uretim/D5/source-library/` (pared_interior_adobe, roof_rubble_pile_debris, broken_spruce_beam, rotted_wood, rotting_wooden_post); find the rest in the free sources of `docs/MALZEME-AVI.md` (Poly Haven, ambientCG, Fab free Quixel Megascans, Sketchfab CC0 or CC BY with the author in `docs/KAYNAKLAR.md`). A site that needs an account becomes one User queue line with exact links, as AGENTS says; you go on with the free ones meanwhile. ShareTextures in D4's site list is void.
   - **Scale:** Poly Haven and Megascans assets are metric; keep them at 1.0. Any other scan is scaled to the real size of the object it stands for: ESKIME's `olcu_cm` for that entry, else the size the source page gives. Write the scale used in the asset's row of `kaynak/model-index.json` (`"olcek"`).
   - A surface that lost matter shows the real layer behind it (kerpiç, hatıl, lath) from scanned material, and the lost matter lies below it.
   - Falls are settled as BLENDER §5c.5 says (≤ 150 rigid bodies per room, 60 frames, detached, Apply Transformation). Nothing that fell is deleted to hide a bad landing: rerun with more substeps or move the drop point. Breakage follows §5c.3 (Manifold Boolean with jagged cutters, or Cell Fracture only if already in Extensions).
   - Noise masks, Voronoi patterns and boolean cuts may only decide where a real asset sits or where a real break is cut; they never stand for the damage themselves.
   - **No free scan of the thing exists** (likely the swallow nest K3-6, the broken laths K3-1, the slipper and pot rim K2-2): model it yourself as separate measured pieces over the real photographs (AGENTS VISUAL AND SOUND TOOLS 2(c)), never as a procedural pattern; if it is still below 8 after the frame's rounds, AGENTS 10d applies: the moment is played with shadow and distance, and one line under "Findings for Claude" names what was searched.
   - **References:** the decay photographs in `uretim/referans/D5/` and the Ağın photographs in `uretim/referans/fotograflar/07-agin/` (with their `index.json` files, their KAYNAKLAR rows, and their mapping to ESKIME ids in `kanit/D5/ozet.md`) are the references. A photograph without an `index.json` row and a KAYNAKLAR row with its licence (today the two swallow-nest photographs and the clock in `uretim/referans/D5/`) gets both before it is used. Each frame is built to match at least two of them; `ozet.md` names which (BLENDER §5c.8), the Log points to it in one line.
3. **Order: all six frames to grey first.** Build every ESKIME entry of all six frames (real assets placed and settled, breaks cut, no material polish), then hold the grey gate of BLENDER §5c.7 over the six frames together. Only after that, light and finish them.
4. **What is scored, and when.** On grey renders the independent eye scores only "old, worn and frightening" (≥ 8, six signs of age with a visible cause) and checks form, cause and scale; it records no score for photographic realism, light or dread. Those three are scored only on renders from the frame's own lit final camera.
5. **The round cap counts everything.** A round is any Cycles or EEVEE render of a frame or any part of it that is shown to the independent eye. One shared counter per frame, at most four rounds per frame, counting again from 0 with this entry because the method changes; the §5c.7 grey gate uses rounds 1–2 of those four. Between rounds, check placement, contact and settling numerically in the build log (gaps, penetration depth, rest height, piece counts) and with viewport views for yourself; viewport views are not shown to the eye and are not rounds. After round 4 of a frame, write its honest scores in the Log and move on, as the card's Limits say. Name renders `uretim/D5/r<round>-<frame>.png` with the frame ids of §5c.7 (`r1-01-avlu.png` … `r1-06-cihannuma.png`).
6. **One rebuild chain instead of 51 scripts.** Write the chain first, then build the frames through it:
   - `blender/d5/ortak.py`: the one shared helper module: logging per BLENDER §2.7 (`EXIT:0`/`EXIT:1`, traceback on any failure, including failures before `LiveRender` exists); `start`/`tick`/`rollback`; a preview harness as a `contextlib.contextmanager` that saves every render and world setting it changes and restores it on exit; object lookup by a custom property `obj["d5_id"]` inside one collection per frame (`D5_01_avlu` …), with the `.001`-suffix lookup of `blender/d5_grey_render.py:75-80` only as a fallback that refuses duplicates.
   - `blender/d5/kare1.py` … `blender/d5/kare6.py`: one module per frame, each a generator of build steps (BLENDER §3.1) that takes the scene and the log as arguments; no module ever assigns another module's globals (§2.5).
   - `blender/d5_kur.py`: the one entry script (no arguments, settings from `var/agent/blender-is.json`, `sys.path.insert` of the repository's `blender/` as `d5_clay.py:16` does, `sys.modules` cleared for `d5.*` before import). It only registers a timer and returns at once (§2.4); the timer rebuilds `konak-kareler.blend` from `d5_clay.py`'s output in a fixed order, frame 1 to 6, in the visible window, saving after each frame. Start it as a detached job and wait on its log with `talvora_tail_text` (`waitForPattern: "^EXIT:"`, `waitSeconds: 100`), repeating the wait until `EXIT:`. One command rebuilds the whole scene (§3.5).
   - Targets come only from `blender/eskime_defteri.json` (§5c.1): no plan id or wall id in code. Face areas, if needed, come from `MeshPolygon.area`; never `exec` third-party code.
   - `blender/d5_grey_render.py` stays the gate's render script (ROADMAP D5 step 0) with three edits: 1920×1080, the round number read from `var/agent/blender-is.json` (`"tur"`), output names `uretim/D5/r<tur>-<frame>.png`; its check that refuses to run while `d5_finish_stage` or `d5_age_stage` is "in-progress" is removed.
   - Keep, unchanged in role: `blender/d5_clay.py`, `blender/d5_gate_review.py`, `blender/d5_user_scan_intake.py`, `blender/eskime_defteri.json`, `blender/test_eskime_defteri.py`, `blender/live_render.py`, `blender/live_view.py` (D3 consolidates the live tools later).
   - The four untracked downloaders `scripts/d5-addon-sources.ps1`, `scripts/d5-decay-extra-sources.ps1`, `scripts/d5-decay-references.ps1` and `scripts/d5-decay-sources.ps1` are committed with D5 as they are; D4 folds them into its one downloader.
   - Move every other untracked `blender/d5_*.py` (all `d5_decay.py`, `d5_decay_*.py`, `d5_show_*.py` files) into `uretim/D5/eski-betikler/` (ignored, kept for reference only); do not commit them and do not import from them.
7. **ShareTextures is out of the project.** In `uretim/D5/konak-kareler.blend`, opened in the visible window, replace every image whose path contains `roof_26` with Poly Haven's CC0 `clay_roof_tiles_02` (already in `kaynak/materials/clay_roof_tiles_02/`): basecolor → `_diff_2k.jpg`, normal → `_nor_gl_2k.jpg` (OpenGL, what Blender's Normal Map node expects; no flip), roughness → `_rough_2k.jpg`, height → `_disp_2k.png`; remove the AO and metallic image nodes and leave those inputs unconnected (Metallic 0); run `bpy.data.orphans_purge(do_recursive=True)` and save; the alaturka tile shape is modelled geometry, the maps only colour it. Do not open the other `.blend` files for this, and never append from them a material that uses `roof_26`. Then delete the folders `kaynak/materials/roof_26_st/` (the maps) and `kaynak/archives/sharetextures/` (`roof_26-kLz-4K.zip`), remove the entry with id `roof_26_st` from `kaynak/material-index.json`, write exactly `kullanılmaz: lisans (2026-12-06)` in the Durum cell of the "Roof 26" row of `docs/MALZEME-AVI.md`, and replace the ShareTextures note in `docs/KAYNAKLAR.md` (the line that starts with "[ShareTextures lisansı]") with: `- ShareTextures: özel CC0 lisansı otomatik indirmeyi, yeniden dağıtımı ve şiddet içeren içerikte kullanımı yasaklıyor; Roof 26 kullanılmaz: lisans (2026-12-06), yerine Poly Haven clay_roof_tiles_02.` Never download from sharetextures.com again.
8. **Housekeeping in STATUS.** Replace the whole "## In progress" section, now one 47,000-character line, with at most 10 short lines: card, step, next action. Keep each new Log entry to at most three lines, and no line of STATUS longer than 400 characters. Remove the "Findings for Claude" lines about ShareTextures licensing and about the D5 hall stair, debris and courtyard diagnostics: this entry answers them.

Move this entry to "Applied" when read.

Applied: 2026-12-08.

Applied: 2026-12-05.

### 2026-12-05 — Decay audit: the D5 decay is rebuilt by Claude's ledger and method

The user: the decay is not enough. Claude's independent look scored the six grey `geometry-age-1` frames 1–3 for age. The method in `blender/d5_age.py` and `blender/d5_historic_finish.py` bends whole surfaces with smooth sine fields at the low end of DESIGN §5a: nothing breaks, separates or falls, the cameras are levelled to cancel the sag, the same ceiling gap repeats in three rooms, and debris is not tied to any loss. Claude wrote `docs/ESKIME.md` (per frame: what is broken, where, why, how big, and the real free sources) and `docs/codex/BLENDER.md` §5c (how to build it). Both bind D5 now.

In D5, which you are working on (read `docs/ESKIME.md` and BLENDER §5c in full before your next step; AGENTS rule 10d on real people stays in force; you never edit ESKIME.md):
1. Stop the sine-field decay. Keep the grey bodies from K5b. Delete `blender/d5_age.py` and `blender/d5_historic_finish.py` (they are not in git), including the camera levelling; write the new decay in `blender/d5_decay.py` by BLENDER §5c steps 1–7 from `docs/ESKIME.md` §2.
2. Download the sources of ESKIME §4 that are not yet in `kaynak/` one by one at 2K, as D5 step 4 says (index row, `docs/KAYNAKLAR.md` row, `indirildi (D5)` in MALZEME-AVI); put the Sketchfab items into one User queue line with full `https://sketchfab.com/3d-models/<id>` links, and go on with Poly Haven and ambientCG meanwhile.
3. The grey gate of BLENDER §5c step 7 comes before any material, with its evidence names and its two-round limit.
4. The house has been empty since 1974 (DESIGN, HIKAYE).

Move this entry to "Applied" when read.

Applied: 2026-12-05.

### 2026-12-05 — Wholly real people, regional clothes, every free tool (applies at once, no queue line)

User, 2026-12-05: "özellikle insan figürler tamamen gerçek olacak, bunun için gereken tüm kütüphaneler ya da eklentiler kullanılacak ya da indirilecek, giysiler tamamen yöresel olacak, kesinlikle kalite standartı ve dokular için gereken ne ise yapılacak, aynı şey tüm görsel öğeler için geçerli"; on paid sources: "Yalnız ücretsiz". New rule AGENTS.md 10d, `docs/codex/BLENDER.md` §9 point 7 and CODEX-PROMPT.md: read them again before your next Blender step. It binds D5 (frame 6 and the body in frame 5), D4 (add the free human, hair, cloth and regional textile sources you find to its downloads and to "Bulunamayanlar" where none exists) and every later card with people, clothes or textures. Nothing in the queue moves. Move this entry to "Applied" when read.

Applied: 2026-12-05.

### 2026-12-05 — K5 shipped by Claude (apply after the division-of-work entry below)

Claude shipped `[C] K5` in the commit with the trailer `Card: K5`: `plan/konak.json` (the measured konak), `plan/SEMA.md` (its schema and rules), `plan/denetle.py` (the checker), `plan/ciz.py` and the ten drawings in `plan/cizim/`; `pnpm run kapi` now also runs `test:plan` and `plan`. In `docs/codex/STATUS.md` change the line `- [ ] [C] K5 — Measured plan of the whole konak and its checker (Claude)` to `- [x] [C] K5 — …` and add one Log line: "- 2026-12-05 — K5 shipped by Claude: plan/konak.json and its checker in the gate." From now on every Blender card takes its measures from `plan/konak.json` and its drawings; never edit `plan/`. Nothing else changes; finish D2 first.

### 2026-12-05 — D5: new second-look details and the body in frame 5

Claude took over K4 and rewrote `docs/HIKAYE.md` §6–§9 and `docs/DESIGN.md` §1, §2 and §5 (user rule: fear is seen in every place, each place has its own surprise, the story stays plain). Read both again before D5. In `docs/codex/ROADMAP.md`, card D5, apply exactly this; leave the rest of the card as it is:

1. In "The six frames", replace the sentence that starts "The second-look things:" up to the closing parenthesis with: "The second-look things are the surprises of `docs/HIKAYE.md` §7a, each with its natural cause visible: frame 1, an old felt shepherd's cloak hanging from the dry mulberry branch, which reads as a man standing under the tree facing the house; frame 3, the stopped wall clock on the sofa above one loose floorboard; frame 4, under the lifted corner of the kürsü quilt, the last meal of 1974: grey soup set hard in the bowl with a spoon standing upright in it, black mouldy bread, places for three; frames 2, 5 and 6 carry theirs in the description below)".
2. In frame 2, replace "On the second look: in the silt of the darkest corner, the hollow of a body that sat there, knees drawn up, for a long time." with "On the second look: pale roots of the hillside's shrubs hanging from the stones of the buried back wall and from the ceiling boards above the foot of the stair, low enough to touch a face."
3. In frame 5, after "nails and boards." add: "On the döşek lies Zehra's body (HIKAYE E27), turned to the wall, her hair over her face; a human body needs ≥ 9, otherwise heavy wet linen lies in its place."
4. Nothing else in the queue changes. Finish D2 first.

### 2026-12-05 — New division of work: Claude designs and codes, you work only in Blender

User, 2026-12-05: "konağın mimari yapısı, korku unsurları ve tasarım senin tarafından yapılacak sadece blender kullanımı chatgpt tarafından"; chosen: "Kodu da Claude yazsın", "Ben devralıp düzelteyim". ADR 0004 replaces ADR 0003. Claude has changed AGENTS.md (rules 1, 2, 3, 6, 8, 10a, the EXECUTION MANDATE heading and first paragraph, the language table, tooling, LOOK step 2, sources and sound, CONTINUE steps 4 and 5, Definition of done, decision table row 3), CODEX-PROMPT.md, BLENDER.md §10 point 7, the ROADMAP header and K7's Acceptance: read them again before your next card.

1. Finish D2 as written; it is already started.
2. D5 stays yours. Write the measured palette and the frame list into `kanit/D5/ozet.md`, not into `docs/DESIGN.md`; Claude carries them into the documents.
3. In `docs/codex/STATUS.md`:
   - in the queue legend after "`[ ]` todo" add "· `[C]` Claude's item, you stop there";
   - in "## Agent queue" rewrite the lines from K5 down to K17 in exactly this order (lines between them that are not named here keep their place relative to the line above them):

- [ ] D3 — One set of live Blender tools instead of five trials
- [ ] D4 — Every real material of the first part, downloaded before modelling
- [ ] [C] K5 — Measured plan of the whole konak and its checker (Claude)
- [ ] [C] K6 — Walking engine on the grey plan, desktop and touch (Claude)
- [ ] K7 — Blender pipeline: shell from the plan, live, packed for the site
- [ ] K8 — Courtyard, façade, hillside and the lake
- [ ] K9 — Taşlık, main stair and sofa
- [ ] K10 — Başoda
- [ ] K11 — Lohusa odası
- [ ] K12 — Light from sunset to night, and the oil lamp
- [ ] K13 — Living world: wind, water, birds, things to touch
- [ ] K15 — The woman with the needle: one shot that holds up
- [ ] K16 — First clues, the first rise of the water, the first great scare
- [ ] [C] K7S — Site side of K7 to K11: loading and walking the packed places (Claude)
- [ ] [C] K12S — Site side of K12: live light and frame rate (Claude)
- [ ] [C] K13S — Site side of K13: wind, water, birds, touch, input (Claude)
- [ ] [C] K14 — Sound of the first part (Claude)
- [ ] [C] K15S — Site side of K15: the shot in the running site (Claude)
- [ ] [C] K16S — Site side of K16: events, clues, reading view, timed map (Claude)
- [ ] [C] K17 — First part as one piece: speed, phone, full walk, evidence (Claude)

4. In D3, D4, K7, K8, K9, K10, K11, K12, K13, K15 and K16 do only the Blender part: modelling, materials, light and bakes, figures and motion, renders and frames, the export into the files the card names, the Blender tools and download scripts. Never change `src/`, the site's tests, `package.json` or the gate. An Acceptance line that needs the running site, input, frame rate, events or the walk test belongs to Claude's `<ID>S` line (K8 to K11: K7S); tick the card `[x]` when its Blender acceptance is met. K16's Blender part is the traces of the water's rise and the set pieces of the great scare; the rest of K16 is K16S. Where a card asks you to write or change `docs/KONAK.md`, `docs/HIKAYE.md`, `docs/DESIGN.md` or `docs/MIMARI.md`, write the result into `kanit/<card>/ozet.md` instead.
5. A design is missing when what you must build is stated neither in KONAK, HIKAYE, DESIGN or MIMARI nor in `plan/konak.json`: then revert the card's partial work, mark it `[?] waiting for Claude: design of <what>` and take the next item.
6. Claude rewrites the cards from K7 on as it writes the design of each place. Take a card only when it is the first open item and not `[?]`; its text as it stands then is the card.

Applied: 2026-12-05.

### 2026-12-05 — Fear is seen, everywhere; the story stays plain (applies at once, no queue line)

User, 2026-12-05: "Bu arada projedeki korku unsurları sadece hikayeden ibaaret kalmayacak görseller de oldukça ürkütücü ve korkutucu olacak, her yer sürprizlerle dolu olacak, hikaye çok abartılmayacak". New rule in AGENTS.md (LOOK rule 7), `docs/codex/BLENDER.md` §5b point 9 and CODEX-PROMPT.md; card D5 now asks dread ≥ 8 on all six frames. Read them again.

In K4, which you are writing now:
1. `docs/HIKAYE.md` §7 place table, places 01, 02, 03, 07, 12, 13, 14, 16 and 17 (the first part's walk in §9): give each at least one surprise of its own, written in its "Tek öykü ayrıntısı" cell as a concrete thing the visitor sees or hears (what, where, at which water level it shows). Where an existing E-event already is that surprise, name its E-id; otherwise add no new E-event, the surprise is part of the place. Before the first rise it has a natural cause (§7 line "E01 dışında doğaüstü olay yoktur" stays true); after B3 it may not. Each of the nine places uses a different kind from this list, one kind once: (a) remains of an animal or a person, (b) a shape that could be a person, (c) a change found on the second look, (d) a sound whose source is then seen, (e) movement at the edge of the light, (f) a trace of a hand, foot or hair, (g) a living animal, (h) a wrong reflection, (i) a thing left where the visitor will find it. The wet footprints stay at 17 only; give 01 another kind. Drowned faces appear at most at one place of the nine.
2. Keep the spine and the clues; cut what only explains. Add no new characters, periods, beliefs or lore beyond what part B2 of the "Second audit" entry and the I10 reason already require. Spoken and written lines stay short: each clue text in HIKAYE and `src/metin/tr.ts` at most three plain sentences, except the Sabit texts (I01 back and I13, word for word) and the ending evidence I10 and I15 must keep (Nine's reason, Rıza's note); no melodrama.
3. `kanit/K4/ozet.md` says in one sentence that the fear comes from what is seen and from surprises in every place, and that the story stays plain.

Later cards (K8–K16) judge each place against this rule in LOOK, JUDGE, IMPROVE: the independent eye scores dread for every place, not only the great scenes.

### 2026-12-05 — C1 withdrawn: the six key frames are your card D5

**Apply this entry first, before the "Second audit" entry below; where they differ, this one wins.** The user took back the same day's exception: "blender ile tasarımı tamamen chatgpt ye yaptırmak istiyorum, sen sadece ona ne yapacağını söyleyeceksin blender kullanmayacaksın". Claude never uses Blender here; the frames are yours. Claude has already changed `docs/codex/ROADMAP.md` (card D5 replaces C1; K4 point 3 and G0 name D5), AGENTS.md rules 1, 3 and 10a and CODEX-PROMPT.md: read AGENTS.md and the D5 card again before your next card.

In the "Second audit" entry below:
1. Part A: wherever it says C1 or "made by Claude in Blender", read D5 and "made in Blender (D5)". The G0 User queue line becomes: "look at the six key frames (D5, Blender) and the story summary; say "onaylıyorum" or what to change."
2. Part C: instead of the `[C] C1` line insert, directly above the G0 line:

- [ ] D5 — Six key frames in Blender

3. Part C, last sentence: AGENTS.md and CODEX-PROMPT.md now carry D5, not C1.
4. Part A point 3: in DESIGN §5 and `kanit/K4/ozet.md` replace your own list of six frames with the six frames of card D5, word for word in Turkish, and say they come from D5.

Claude downloaded 22 material and sky rows and 12 model rows for the frames before the change; they are marked `indirildi (C1)` in `docs/MALZEME-AVI.md` and listed in the D5 card. Use them, do not download them again.

### 2026-12-05 — Second audit: K4 without pictures, text fixes, C1 and D4

**Apply this entry before the older K4 entry below. It overrides that entry's picture points 1–6 and 18 and its round limits:** those points are void. Its story points 7–17 stay, refined by part B here.

**A. Pictures stop (user decision 2026-12-05, "Kareleri Claude yapsın").** Generate no more frames, in any round. The six key frames are Claude's item C1, built in Blender. Claude has already changed the K4 and G0 cards in `docs/codex/ROADMAP.md` (K4 is now "Story bible and design book"): read them again. You change:
1. The STATUS queue line to `- [ ] K4 — Story bible and design book`, and the User queue line "G0" to: "look at the six key frames (C1, made by Claude in Blender) and the story summary; say "onaylıyorum" or what to change."
2. Delete `docs/k4-frames.json` and everything under `uretim/gorsel/K4/`; keep the review reports in `var/agent/`. Remove the K4 picture section of `docs/KAYNAKLAR.md` that describes `docs/k4-frames.json` and the crops made only for it; keep real sources K3 or later cards use.
3. In `kanit/K4/ozet.md` and DESIGN §5 write that the frames and the measured palette come from C1; no promise of frames from K4.
4. STATUS: replace the long picture paragraph under "In progress" and the five picture lines under "Findings for Claude" (A1–A4 and "K4 audit: earlier generated candidates rejected…") with one line: "K4 pictures: 25+ generated candidates over A1–A4, none accepted; withdrawn by the user's decision, frames move to C1."

**B. Text fixes in `docs/HIKAYE.md`, `docs/DESIGN.md`, `src/metin/tr.ts`, `kanit/K4/ozet.md`** (independent review of the uncommitted draft):
1. Water and events: the first rise reaches the courtyard only (lower seki, washing stone, shore road), as HIKAYE §4 orders ("önce avlu, sonra taşlık"); the taşlık takes water at the next rise. Give every event condition a concrete water level (dry / courtyard / taşlık / ground floor). E02–E06 are each reachable in every discovery order; E03 is a belief event and a hard scene and may not depend on order (rewrite its trigger "alt seki hâlâ ulaşılırsa").
2. The "don't pull" side gets a seen cost: show what the woman takes when she is free, e.g. an earlier lohusa of this family whose liver went the same way (a place, a clue and an event in the first part). In §6 add a short family line: who Salih, Zehra, Hatun Nine, Emine and Mahmut are to each other and to the visitor; the visitor's stake as heir must be readable from a clue.
3. Causes: E03 shows through what the visitor sees whose liver it is. Emine dies at the washing stone, so her broken fingers cannot be in the loom upstairs (E22): change one of them, your choice. Row 71 "Mahmut'un yulara sıkışmış eli" and E04 "Kimse yoktur" contradict: choose one.
4. Harder horror in the first part, which is all G1 judges: at least one clearly lit body or wound the visitor cannot avoid. Remove the promises of stillness: E05 "yüz sabittir", E21 "ziyaretçiye yönelmez", E25 "figür takip etmez", E29 "ziyaretçiye yaklaşmazlar". At least two more shocks where the visitor has felt safe for a while. Use what the visitor avoids: in E25 delete the sentence "Dokunmaktan kaçındığı nesnenin değil… sesi seçilir" and let the sound come from the object they avoided touching. One of each repeated trick only: heavy breathing, hand or nail prints, "sıcak ekmek", one object moving with a bang. Places 07, 12, 14, 16, 18, 21 and 23 each get one thing a visitor would tell others about. Delete HIKAYE "Bir şoktan sonra uzun boşluk korunur" (the rhythm is DESIGN §9 "Sessizlik kuralı"). After the event changes, update the event ids cited in DESIGN §9 and the counts in HIKAYE "Korku dağılımı".
5. The lamp: a 1998 kerosene lamp cannot still burn. Say what fuel is there and how the visitor lights it, and rebuild E14 so the reversal is the visitor's own act coming back (e.g. the visitor turns the wick down and it rises), not a lamp that dies.
6. Voices: "davraza" and "taka" belong to Emine only (line 45); Rıza and Zehra get their own words. Zehra's sentences break off as her profile says. The two E21 lines may not both rest on "elini çek". Hatun Nine (born 1898, village woman) does not write: I12 becomes something she said that someone else wrote down, or an object.
7. Turkish: drop "yetişkin/erişkin" wherever it does not change the meaning (71 times in HIKAYE; keep it only where age is the point; never edit the Sabit sections §1–5), also in ozet.md. I01 back: "bir çivi çaktım" instead of "çaktığım çivi hâlâ orada". I04: "Kasım 1974" with a day, and "boşaltılmadı" instead of "teslim alınmadı". I15: "tek kişinin ayak izleri". HIKAYE line 167 "kovalama" starts its sentence: capital K. Line 128 becomes a full sentence.
8. KONAK: DESIGN "güneydoğuya … kanat" → the wing at the east end, running south. HIKAYE line 88 "kayalık yamaç" → "taşlı, kuru yamaç". E26 names the lohusa window that faces the lake, not the nailed west one. The sofa light (HIKAYE line 79) comes also through the şahnişin from the lake. The smell column of the HIKAYE place table holds smells only (lines 85, 90, 91). Delete `interaction.back` from `src/metin/tr.ts` (no use, and it must not bring back a "do not touch" button at the cihannüma).

**Acceptance on top of K4:** the Log names what changed for B1–B8; the separate text engine (read only, at most two rounds) answers the three questions of the older entry once more, and its answers go into "Findings for Claude". Then commit K4 (Claude's own files are already committed), push, follow CI, and go on with the queue.

**C. Queue lines.** Insert directly above the G0 line:

- [C] C1 — Six key frames in Blender (Claude)

Insert directly above the K7 line (below D3):

- [ ] D4 — Every real material of the first part, downloaded before modelling

Claude has already changed AGENTS.md (rules 1, 3, 10a, 10c) and CODEX-PROMPT.md for C1 and the real-materials rule: read AGENTS.md again before the next card.

### 2026-12-05 — Audit corrections to K4 in progress (no queue line; applies at once)

Claude's audit of the uncommitted K4 draft. K4 stays the current item and is not committed before these points are met. It may take several messages. They replace older card text and prompts where they differ. The user has not approved any frame yet. Texts inside **Sabit** sections stay word for word (I01, "Bebeği suya ver").

**Pictures**
1. `docs/KONAK.md` changed today (roof history, wing date, sun, lime line): read it again. The 1898 photograph shows the house with a flat earth roof. KONAK.md also refines `docs/DESIGN.md` §1: at the beginning the lime line is on the ground floor and outside only, so K9's "lime line" belongs to the taşlık.
2. Stop chaining edits. Every edit of an edited picture has added a fish-scale and worm texture to plaster and stone; A1 v4 and A2 b-v2/b-v3 show it clearly at 2× zoom, their v1 files do not. Every round is now a **new** entry (a new `ad`) in `istemler.json`, generated from the prompt and real photographs, or one single `--duzelt` on a v1. A generated picture is a reference for another frame only after it has passed point 6 completely.
3. A1, A2 and A3 (made with A1 v4 as reference) are redone. A1–A5 get four new rounds each, A6 eight (people, AGENTS.md LOOK 5). Delete `kanit/K4/a1-avlu.jpg` and `a2-taslik.jpg` (`talvora_apply_patch`, Delete File) and every mention of them: `docs/KAYNAKLAR.md`, `docs/k4-frames.json`, `kanit/K4/ozet.md`, `docs/DESIGN.md` §5, STATUS. Measure the palette again from accepted frames; the present "son kızıllık" was measured in an eastern sky.
4. The K3 photographs may be used as local image input; that they are never shipped stays. Correct that sentence in `docs/MIMARI.md` and the matching one in `docs/KAYNAKLAR.md`. Leave out M3-p002-i01 to i03, M3-p005-i01 and i02 and M3-p012-i08: Kemaliye landscape, wrong for this lake.
5. Contents that were wrong or too soft:
   - **A1:** camera at the high north end of the west wall, about 4 m in front of the façade line; sheds behind the viewer, out of frame; light exactly as KONAK.md §4; wing roof flat rolled earth, its lakeward corner visibly sunk, upper floor level with the main house; the old road outside the broken south wall, going into the water; barred slit windows below, kerpiç where plaster fell; dark cihannüma. One sign that makes a viewer not want to enter (for example wet bare footprints from the washing stone to the half-open door, none coming back).
   - **A2:** the north wall is buried in the hillside: no window and no daylight there; the only light is the open door behind the camera. One flight along that wall through a framed ceiling opening to a landing; dark plastered sofa above. Plain square posts; no finial, no curved brace, no carpet. The lime is a broken crust that crosses stone, door and stair timber at one level.
   - **A3, A4, A5:** no lime line upstairs.
   - **A4:** the winter kürsübaşı table is still laid, for people who never came back.
   - **A5:** what K11 names: birth-stained old linen, the tally of forty days, red ribbons, salt, iron, the nailed shutter with marks of hands on the inside, the wet trace that begins where no water can come from. Delete "no violence" and similar softeners; only harm to a child, sexual content and real persons stay out.
   - **A6:** her way of turning is the horror: the feet already stand toward the visitor, the body half, the head still away. Delete the ban on distorted joints. A tired, real human face and hands.
6. Both eyes also answer, for every frame: where is the sun and does every shadow agree; does the camera stand where KONAK.md says; are level lines level in perspective; is the surface still real in 2× crops; is this round better than the v1; and the dread question of `docs/codex/BLENDER.md` §5b.6 exactly as written. A frame that answers no to one of them has no 8. Write the crops with `uv run --with pillow` into `var/agent/`; at most six pictures per look.

**Story (`docs/HIKAYE.md` §6–§9, `src/metin/tr.ts`)**
7. The secret is given away, and nothing lets the visitor find it alone. I03 ("Sözü ters söyle, işi görür"), I10 ("İşitirse tersini yapar") and I06 with E11 ("Kapıyı kapat dedim, açtı" and a door that then does it) state the rule of §4. Nobody in the house says, writes or demonstrates it, also not in titles or captions. Instead the visitor's **own** acts come back reversed at least three times before I13, in three places, unexplained: the door they closed stands open, the lamp they put out burns. They read it as threat and can understand it with Zehra's last words.
8. The horror is far below HIKAYE §4 and BLENDER.md §5b. The 32 events are mostly creaks, drops and breaths; none shows a drowned body clearly, a wound, old blood or a joint that turns wrong. Rewrite them so that:
   - every place has one moment a visitor would tell others about, written as what is seen and heard, second by second where it matters;
   - at least ten events show something from §5b.2 clearly, lit and near enough to hurt. Every body or wound belongs to a person of §6 or to the villagers and has a cause. A corpse that fits any horror house does not count;
   - at least three grow from the belief in HIKAYE §2, which no event uses now: the liver carried to the water, and what she beats on the washing stone;
   - at least four scenes are hard to look at, and one of them cannot be avoided on the way to the ending;
   - at least six shocks of different kinds come without a warning, two of them where the visitor felt safe;
   - the house uses what the visitor did and avoids;
   - no event repeats another one's trick (now: one creak, one knock, one sound that stops, many times);
   - each event with a figure names an equally frightening version without the figure, because people below 9 never enter the site.
   These are minimums, not a rhythm. Before the first rise of the water there is one sign only; long stretches show nothing and are feared most. No chase, no harm to a child.
9. The ending needs evidence. Now nothing shows that the saved baby is the visitor's mother, who set the needle, or what the family gained, so nobody hesitates at the end.
   - The mother came back once as a grown woman. I01 proves it; she left her own trace, and she brought Rıza's note into the attic chest.
   - The key opens only Zehra's chest. Rıza's note also says that a chest key was tied into the baby's swaddling.
   - I10 becomes Hatun Nine's reason: her husband's father set the needle, since then the house never lacked bread, nobody touches it. In your words and her voice.
   - The voices of E21 are Zehra reaching for the needle and Nine stopping her.
10. Walking is free, the truth has an order. As written the ending can be reached in minutes, and E32 fires for a visitor who turns round at the gate. The lohusa odası opens only after the three photographs (B3), the attic only after Zehra's last words (B4); no message, but write what is seen and heard at the closed door. E32 needs E30 first. Night advances with the discoveries and never runs back, in whatever order places are entered.
11. The water must fit the house. The sofa lies about 3 m above the taşlık, so water in the sofa drowns courtyard, taşlık and their clues. The water does not pass the taşlık before B1 and B2 are found. In Son B it sinks before the visitor only as far as they walk and closes behind them: the house lets its new servant out. The full retreat belongs to Son A. Correct "Avlu eşiğine erişim korunur" and the matching sentences.
12. The lamp is the visitor's light for the whole night and is missing. Say where it waits, why it is there and who lit it. It can be put out and lit ("Söndür", "Yak" in `tr.ts`). Every other burning lamp has a cause or goes.
13. The first part is all that G1 judges. The three photographs hang in the başoda (K10 wins). Of the three exceptions for things that move in view, one belongs to K16's great scare instead of E32 (a shadow is not a thing) and one to its place in the first part. §9 marks for places 01–03, 07, 12, 13 and 17 which events are the great scare, the two smaller shocks, the hard sight and the one discovery that raises the water.
14. The people: each written or spoken text sounds like its owner. Now Emine, Hatun Nine, Zehra and Rıza share one voice. Give each a rhythm, words of the region that MIMARI.md or a named source supports, and something they avoid saying. The separate engine gets the texts without names and must tell the owners apart.
15. Texts that describe a thing to the visitor are not clues: I02 and I14 are seen, not read; remove their texts from `tr.ts`. I05 holds only what stands in the ledger: the column for wages is there and empty, the visitor sees it. `interaction.leave` ("Dokunma") goes, also in the I16 row: not touching has no button.
16. §7: the kürsübaşı table, the forty-day tally, ribbons, salt and iron of K10 and K11 are missing in the place table; the column "Koku çağrışımı" holds surfaces instead of smells; a stopped clock has no stroke.

**Design book (`docs/DESIGN.md` §5–§9)**
17. It announces its shocks and offers a refuge.
   - §9: no fixed drop of sound before E11, E21, E24 and E26. Silence often ends in nothing, and a blow sometimes comes in the middle of everyday sound.
   - §7: the world goes on while the visitor reads; only pause stops it.
   - §8: the dead are not limited to changes out of sight. "anatomik eklemler" in §6 and "eklem sınırı anatomik" in §8 go: the motion is real human motion, the order and some joints are wrong (HIKAYE §4).
18. `kanit/K4/ozet.md`: rewrite after the changes. It is for the user: what they will feel, see and hear, plain Turkish, no identifiers, spoilers marked.

**Acceptance on top of K4:** the Log names in one short paragraph what changed for points 7–17. The separate engine (read only, no network; this entry allows it for texts in K4, at most three rounds) gets only what a visitor sees, hears and reads, in the order of point 10, without design notes, and answers: which moments would stop an adult who has seen many horror films; when did the secret become clear; why would one pull the needle and why not. The secret must not be clear before I13, and both sides of the last choice must have reasons. After three rounds write its honest answers into "Findings for Claude" and go on.

### 2026-12-05 — Audit cards D1–D3

Cards: `docs/codex/ROADMAP.md` → "Audit fixes". Insert these two lines directly below the K4 line:

- [ ] D1 — The gate catches what it claims to catch
- [ ] D2 — Research and source list corrected before the plan

Insert this line directly above the K7 line:

- [ ] D3 — One set of live Blender tools instead of five trials

Applied: 2026-12-05.

### 2026-12-05 — Direction: the konak is new, the trial's exterior is dropped (no queue line)

User decision, 2026-12-05: the konak is designed from scratch in this project. The trial's house and the picture once approved for it are **not** its reference. `docs/KONAK.md` (Sabit) describes the konak and wins over `docs/DESIGN.md` §2, the cards and every file in `kaynak/referans/` for exterior, massing and layout.

Applies at once, also to K2 in progress. Where a card or DESIGN.md §2 still says otherwise, this entry is the decision; no proposal is needed. Claude aligns those texts after K2 is committed:

1. Insert this row verbatim into STATUS → "Fixed facts", below "Local folder":
   `| Konak design | docs/KONAK.md (user, 2026-12-05) wins over DESIGN.md §2 and over "approved exterior" / "approved direction" in K2 and K5. The agent never edits it. K4 frame 1 = the konak from the courtyard gate (KONAK §7.1). In K5 and K8 "cumba" = the straight central şahnişin, "under the cumba" = the entrance, "fountain" = the well and the çamaşır taşı. The trial's house, picture and measures are never a reference or an image input. |`
2. K2 step 2 is cancelled. Stop searching for, asking for, rebuilding or generating the old exterior picture; remove the sentences in STATUS → "User queue" that ask the user for it.
3. In K2 step 1 the files `agin-01.*` and `osmanli-giris-02.*` are cancelled. Delete this project's copy folder `kaynak/referans` whole (14 files, all from the trial; `Remove-Item -LiteralPath` on exactly that folder is allowed for this step), remove the `$references` lines from `scripts/aktar-k2.ps1`, and correct the index and reference file count in STATUS. The trial's own folder stays untouched.
4. The rest of K2 stays as written: materials, models, licences, tools, live routes, contact sheets. From the Ağın study only the general tile and stone technique may be used, no shape, size or layout.
5. K2 makes no picture or model of the konak. Its first pictures are the six key frames of K4, made from `docs/KONAK.md` and the real photographs of K3; no trial image goes in as input. First frame: the view from the courtyard gate, as `docs/KONAK.md` §7.1 says.
6. K5: "approved direction: several volumes, the corner cumba, the roofed entrance" is replaced by `docs/KONAK.md` §2–§5. "Cumba" in K5 and K8 means the straight central şahnişin.

(Applied entries leave this file at the next audit; git keeps them.)
