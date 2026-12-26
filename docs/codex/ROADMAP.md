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

## The forest and the house, region by region

### EV3 — The shore: the car in the lake, the reeds, the mouth of the water channel

**Claude builds it** (user, 2026-12-26), one single thing at a time: ground and water, the car, the reeds, the mouth, the fog; each is rendered, judged and shown to the user before the next.

**Why:** the game begins here. Claude has built the scene that stands on this shore, "ölülerin ayakkabıları" (`blender/sahne/ayakkabilar.py`; look at `var/kaba/gol_kiyisi_ayakkabilar_5.png`): three rows of dead people's shoes whose wearers' shadows the headlight throws on the fog. This card builds everything round it. The shoes, the shadows, the bride's hair and the mud under them stay Claude's (EV3S).

**Read:** `docs/HIKAYE.md` §3 items 2, 9 and 10, `docs/ODALAR.md` row D1, `docs/KONAK.md` lines "Göl (Karasu)" and "Su yolu", BLENDER §13, `docs/KAYNAKLAR.md` section "Ölülerin ayakkabıları" (last list). Code to follow: `blender/kaba/sapel_yolu.py` (order of a region, its mist, its camera properties), `road_curve`, `road_relief` and `sink_soil` in `blender/kaba/yol.py`, `soil` in `blender/kaba/orman.py`, `view`, `hand_lamp` and `yard_mist` in `blender/kaba/arka.py`, `mirror()` and `cull()` in `blender/kaba/cek.py`.

**Files:** new `blender/kaba/kiyi.py` with `build_shore()`; `blender/kaba/cek.py` (`STEPS`: `"kiyi": "build_shore"` at the end; a line for `KIYI_kamis` in the list of `cull()`, reach 45, behind 4; the lake's material in the `pools` of `mirror()`); `blender/kaba/dis.py` only to drop the two car boxes, their two lights and `KAM_gol_kiyisi` from `story()` and the camera list; `docs/VARLIK-PLANI.md` item 5; `docs/KAYNAKLAR.md`, `kaynak/` indexes; STATUS.

**Decisions (fixed):**
- **One frame for everything.** An Empty `KIYI` stands where the old road goes under water: at (−87.3, −100.0, `WATER_Z`), its +y along the road into the wood (0.692, 0.722), its +x to the right (0.722, −0.692). All places below are in this frame, metres, height above the water. Its properties, as JSON: `serit` [−4.2, 4.2, −0.9, 5.8], `far` [−0.55, −10.5, 0.78], `agiz` [9.5, −1.5].
- **The water** (`GOL_karasu`, same name, new mesh): today it ends 4–8 m short of the true shore. It becomes a disc of radius 88 m round `LAKE` that runs under the land (measured: no point below water level lies farther out than 85.2 m), so the ground itself draws the shoreline. Black, still, with the mirror picture of `mirror()`; no hard edge: the mud darkens and shines over the last 40 cm.
- **The ground** falls very slowly here (measured: 0.3 m of water ten metres out, 0.5 m of land six metres in; 0.7–0.8 m of water begins at y −11.5). It is lake mud between the reeds, from the two scans of the shoe scene: `damp_sand` (2.04 m) with clods of `brown_mud_03` (1.30 m); then the leaf litter of the wood from y 8 on. A drowned line lies along the shore at 0.1–0.3 m height: twigs, reed straw, black foam.
- **The strip** `serit` is Claude's: its ground is a plane that rises 5.2 cm per metre from height 0 at y 0, eased into the real ground over the 2 m outside it. Nothing stands or lies in it, no reed leans over it. Road mesh, ruts, grass and soil lie at least 12 cm below it; the road with its ruts and grass comes up again from y 8. Until EV3S a plain plate `KIYI_serit` with the mud material fills it.
- **The car** is the scan `araba_murat124_mrunity`: 3 million faces, in arbitrary units and crooked; bring it to 4.07 m length (body without the hitch), wheels level, at most 250,000 faces, baked normals. It slid in backwards. Front wheels on a sunken trunk (a real scan from `kaynak/models`) lying across at y −11.4, tail in the deep, pitched up 20–26°, rolled 4° to its left; the water reaches the front doors' handles and covers the boot. Its left headlight glass is at `far`, looking along +y. Weed and mud hang on it, water runs off the bonnet. It sank an hour ago and is rotten as if it had lain there for forty years: the scan's rust and peeling paint stay, and that is the story, not a defect.
  - Take away: the roof rack, the writing on the door and wings, the plastic sheet over the windows. The windows get real wet glass, the windscreen stays cracked; behind it black. No readable number plate, no maker's badge.
  - Own objects with their pivot where they turn: `D1_araba` (body), `D1_silecek_sol`, `D1_silecek_sag` (dipping into the water at each sweep), `D1_kapi_sol` (the driver's door, cut along its real gap, hinge pivot).
  - `D1_far_0`: spot at `far`, pale green-white (0.80, 1.0, 0.80), size 4.5 cm, 48°, its light broken by the water on the glass (copy the voronoi pattern in `night()` of `ayakkabilar.py`). `D1_far_1`: the right headlight torn out of its socket, hanging on its cable 0.35 m under water, a dull green glow with the weed before it; pivot at the cable's root.
- **The reeds** (`KIYI_kamis`): dead reed from the scan `kamis_phragmites_ffishasia`. The scan is only the top 20 cm of one small plant (marker cube beside it: delete): take its panicle, leaf and stalk apart, panicle to 22–32 cm, leaves 30–50 cm × 1.5–2.5 cm, stalks 5–8 mm thick, 2.2–3.0 m tall, straw-brown to grey, a third of them snapped or without a head. Six different bunches of 14–20 stems, at most 25,000 faces a bunch, set as linked copies. Two banks: x −16 to −5 and 5 to 16, y −8 to 3, thickest in 0.05–0.3 m of water, 35–60 stems a square metre in the middle, thin and broken at the edges; nothing between the car's headlight and the strip. Every bunch has its pivot at its foot.
- **The mouth of the water channel** at `agiz`: the scan `su_agzi_landofiron` (1 million faces, arbitrary units), scaled so that its opening is 0.80 m wide and 0.75 m high: a man can crawl in. It sits in a hump of the bank 1.5 m high and 5 m wide, grown with roots and reeds, and looks at the lake. The scan's bright waterfall and orange iron mud are painted over or cut away; a thin black trickle runs from the sill, along a groove in the mud into the lake. Behind the opening 2.5 m of stone passage from the scan's own stones, then black. Name `KIYI_agiz`, the trickle `KIYI_agiz_su`.
- **Fog:** its own mist `KIYI_sis` in the manner of `yard_mist()`: knee-high on the water, and a bank across the road from y 4.5 to 17, thick enough to take shadows, with a ragged face; `D1_far_0` must be seen to light it.
- `tag()` texts in Turkish from row D1: wipers, door, the hanging headlight, reeds (they bend without wind, one bunch after another, as if someone walked through them towards the visitor), the mouth.
- **Views**, each with `sis`, eyes in the `KIYI` frame, 1.62 above the ground unless a height is given:
  - `KAM_kiyi_su`: (0.6, −6.5), height 0.28, to (0, 8, 0.9), lens 20: he has just come up; black water, the reeds on both sides, the empty strip in the headlight, the road going into the fog.
  - `KAM_kiyi_araba`: (1.6, 6.5) to (−0.2, −11, 0.5), lens 28: back at the car.
  - `KAM_kiyi_agiz_fener`: (6.6, 0.6) to (9.5, −1.2, 0.45), lens 24, property `fener`: the mouth by lantern light.
  - `KAM_kiyi_geri`: (0.8, 22) to (0, −10.5, 0.6), lens 24: from the wood's edge the one eye of the car at the end of the road.

**Pitfalls:** `soil()` answers with the ground before the road was sunk; read the height you build on after your own changes. The base scene `hafif.blend` has the wood without the road: build with `ADIM="yol kiyi"`. A view without `sis` goes the road's way through `cull()` and sets the dead along it. Trees of `ORMAN` nearer than 2 m to a view or standing in `serit` go, by your own function, not in `orman.py`. The light level is the user's: dark but readable, no moon that works like a lamp.

**Don't:** put shoes, prints, hair, people or shadows of people on the shore; put anything into the car's seats; write on the car; let both headlights stand above the water.

**Acceptance:** the four views at full size, each opened on the user's screen; the independent eye gives at least 7 for each, or four rounds are done and the open defects stand as one Turkish line in `docs/VARLIK-PLANI.md` item 5; `tur.sh` `EXIT:0`; the whole scene builds once from `kaba.blend` with `cek.py -- kur <absolute path of var/kaba/sahne.blend>` (detached, output into `var/kaba/sahne.log`, whose `KUR` lines must reach `KUR kiyi`); full gate `Hepsi geçti.`; CI green.

**Context7:** gerekmiyor.

---

## Phase 1 — The first part (courtyard, taşlık, sofa, başoda, lohusa odası)

### G0 — ⛔ User gate: the user approves the direction

The user has seen the six key frames (D5, Blender) and the one-page story. Their changes are worked in as `R<n>` items. The next card starts only after the user says they approve.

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

### K12 — The night, and the oil lamp

**Goal:** the light carries the fear: one night in which shapes can always be told apart, never moonlit, never black, and the lamp shows the detail (user, 2026-12-19).

**Build:** light baked in Cycles, live in front of the user, for the states you need and blended without a visible step; the carried oil lamp as a real moving light with flame, glass, soot, swing and honest falloff; eyes that get used to the dark; fog, dust and reflections where they earn their cost; film tone from `docs/DESIGN.md` §5. First measure two or three methods on one room for picture and frame time, write the numbers, choose.

**Acceptance:** the same eight camera points with the lamp, with it turned down, and with it out; no light leaks, seams, blotches or flicker; shapes readable in the darkest place on a normal screen; at least 30 frames per second on the measuring machine in every place.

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
