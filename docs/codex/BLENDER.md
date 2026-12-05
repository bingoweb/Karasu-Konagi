# Blender and design guide — Karasu Konağı

> How the work is done. Written by Claude from two earlier houses on this same machine; the agent reads it, keeps §12 up to date and changes nothing else.
> **Read before every card that opens Blender:** §1–§5b and §11 always, plus the sections of your subject (§6 building, §7 surfaces, §8 light and camera, §9 people, §10 packing).
> Marks: **[measured]** on this machine · **[works]** used successfully in a script named here · **[untested]** a reasoned route: try it on something small first and write the result into §12.
> `OE` = `C:\Users\tayla\Kalem\tasarim\isler\orman-evi` · `GZ` = `C:\Users\tayla\Kalem\projeler\orman-evi-gezinti` · `TR` = `C:\Users\tayla\Kalem\projeler\orman-evi-chatgpt`. All three are read-only. **They are examples, not parts:** each is tied to its own house (paths, scene names, data files). Take the mechanism that is named here, write it cleanly for this project, keep no path or name of the other houses.

## 1. The user watches everything (fixed)

User, 2026-12-04: "blenderdaki her çalışmayı ve render işlemlerini canlı izlemek istiyorum".

1. One visible Blender belongs to this project. Modelling, materials, placing, light, cloth, figures, **every render, every frame sequence, every bake** happen in it, in front of the user. `blender -b` is not used for any of these. It is allowed only for work without a picture: reading a file, checking geometry, exporting a GLB.
2. Never build a scene in the background and open the finished file. Never hide, minimise or close the window to be faster.
3. The user can follow without asking: each step shows a short Turkish line in the view ("Cumbanın payandaları yerleşiyor · 7/24"), the camera stands where the work is, and before a render the view says for about three seconds what it is for and how many minutes it should take (a `SpaceView3D` label does not appear in the render view; a label there needs a `SpaceImageEditor` draw handler **[untested]**).
4. The window is maximised and brought to the front **once**, when a session of work starts and when a render starts. Do not steal the focus again and again; the user also works on this computer.
5. If the user turns the view with the mouse, the automatic camera stops and building goes on; your code switches it on again when the next place begins (the example stays off until told).
6. The report at the end of a message names the renders that come next and their expected time. A render or bake that is longer than the message reasonably allows goes on in the window: end at that clean step with the state under "In progress", and verify the file first in the next message. When nothing happens for a while, leave the best finished view on the screen, never an empty grey scene.

## 2. Starting the window and talking to it

1. Start in the user's desktop session (`talvora_user_process_start`, `visible: true`) **[works]**: `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe` with `-M --python blender/canli.py`, or with the project `.blend` in front of `--python`. Wait until `127.0.0.1:9877` listens (`Get-NetTCPConnection -State Listen`, up to 100 s). `-M` opens the main window maximised; a window that is not gets `ShowWindow(handle, 3)` and once `SetForegroundWindow` from a small PowerShell script. One window only: if the port already listens, ask that Blender for `bpy.data.filepath` and the process for its command line; use it only when it belongs to this repository. If it is the trial's, card K2 says what to do.
2. `canli.py` (source: `TR\blender-tools\launch_live.py`) enables the MCP add-on for this run only (`persistent=False`), sets port **9877**, telemetry off, starts the server. A new scene falls back to port 9876: set 9877 on every scene you create. Add-on and server must be a matching pair: copy `TR\mcp\addons\blender_mcp.py` (add-on 2.2) to `blender/mcp/` and start the server as `uvx --from mcp-for-blender==2.5.0 mcp-for-blender` with telemetry off; if the handshake reports another pair, take the versions it names and record them in §12. The example's start script also deletes all objects and renames the scene: leave that out.
3. Send work as **"run this project file"**, never as long code in a command line: `TR\blender-tools\mcp_client.py` shows how (`run-project-script '{"file":"blender/…py"}'`) **[works]**. No quoting or size trouble, and the step exists as a script from the start. The file runs with fresh globals and gets no arguments: write its settings into `var/agent/blender-is.json` first and read them there.
4. Code from a call runs on Blender's main thread and **freezes the window until it returns**; the server stops waiting after 180 s while the code goes on. So: a call only registers a timer and returns at once. Anything longer than about a second belongs into steps.
5. Only printed text comes back. Each call has a fresh namespace; keep shared state in `bpy.app.driver_namespace`, remove changed modules from `sys.modules` before importing them again, and never overwrite another script's globals (that killed the live label once).
6. The first call after a restart may answer "Connection lost": send it again. Use `read_homefile(use_empty=True)`, not `read_factory_settings`. Do not set `BLENDER_MCP_SAFE_MODE` (it blocks timers). Never touch `bpy` from a Python thread.
7. Every live job appends plain UTF-8 lines to its own log `var/agent/blender-<card>-<job>.log` (`12/40 Cumba payandası`), opens and closes the file for each line, ignores a lock error and tries again at the next step, writes a traceback when it fails, and ends with `EXIT:0` or `EXIT:1`. You wait on it with the usual `talvora_tail_text` call (`waitForPattern: "^EXIT:"`, `waitSeconds: 100`), not on the MCP call.

## 3. Building step by step

Example: `OE\gezinti\dis\izle_dis.py` **[works]**; general in it are the class `Gosterim` and the functions `yaz_ciz`, `bak_hesap`, `gorunum` and `ac_gorunum`, the rest builds the other house.

1. The build is a generator: `yield (text, view)` after each visible piece; a timer calls it every **0.15–0.5 s**, and waits about 1 s when the camera moves to a new place. A wall appears course by course, a roof rafter by rafter and tile row by tile row, a room object by object. Nine whole volumes in five seconds is not watching; neither is one screw every second: a room takes about 2–6 minutes.
2. Order the steps as a builder would: ground, foundation, stone, hatıl, posts, floor beams, boards, walls, openings, joinery, stair, ceiling, roof, plaster, then age, then things.
3. Label: `blf` text in a `POST_PIXEL` draw handler; remove the old handler before adding a new one. Clean view: hidden panels, overlays off, material shading; the final look in rendered shading only for small areas.
4. Save after every finished part and before every render. Keep two files apart: the live working file and the packed export scene. `use_fake_user = True` on every material; never delete and recreate a material under the same name (the old meshes turn white), reuse it.
5. Every live step comes from a script, and the whole scene is rebuilt from nothing by one command. What was changed by hand in the window and is not in a script does not exist.
6. `bpy.context.view_layer.update()` before you read a `matrix_world` you have just changed (a whole set of props was baked black because of this).

## 4. Rendering in front of the user

Examples: `TR\blender-tools\live_render.py` (job check, own handlers, verification) and `OE\blender\cekim.py` (the short form, but it clears other handlers) **[works]**.

1. `preferences.view.render_display_type = 'WINDOW'` (Blender's own render window; the examples did not maximise it, do it as in §2.1). `'SCREEN'` would show the render large inside the main window, which is better for the user **[untested]**: try it once in K2 and keep the better one. Then from a timer, under `temp_override(window=…)`: `bpy.ops.render.render('INVOKE_DEFAULT', write_still=True)`. It runs as a job: the picture grows on the screen and timers and the MCP answer.
2. Never start a second job: check `bpy.app.is_job_running('RENDER')` and `('OBJECT_BAKE')` first. While one runs, change nothing in the scene; use the time for work outside Blender that is light on the processor.
3. Handlers `render_complete` and `render_cancel` write to the job's log. Remove only your own handler, never `clear()` the list.
4. **"Complete" is not proof.** A 3840×2560 trial render reported success and was partly black and noisy, exactly along 2048-pixel tiles **[measured]**. Keep both sides ≤ 2048 pixels, then check the file: full size, no black or single-coloured 256-pixel block, no block much noisier than its neighbours. Then have it looked at (AGENTS.md → LOOK, JUDGE, IMPROVE 2).
5. **Cheap first:** viewport picture → crop at 48 samples → half size at 64 → final. Never a full final before the crops are right (finals took up to 50 minutes, and five of them were thrown away).
6. Expected times on this machine, Cycles on the processor with OpenImageDenoise **[measured]**: object or material board 1920×1280, 16 samples: 25–40 s · room with lamp and glass, 32: 85–115 s · exterior 1080p with thin fog, 24: 80–110 s · fog and many plants, 60 % size, 64: 5–7 min · the same 1080p, 110–150: 24–50 min · face 720×900, 96: about 5 min · head with hair strands 512×640, 160: about 80 s a frame. The graphics chip does not help: Cycles supports only Intel Arc.
7. Settings to start from **[works]** (mostly `OE\blender\isik.py`): adaptive threshold 0.012 final and 0.02 preview, denoise with albedo and normal and accurate prefilter, bounces 8 (diffuse 3, glossy 3, transmission 4, volume 1, transparent 32), light tree on, caustics off, indirect clamp 4 outside and 6 inside. Close other heavy programs of yours before a final.
8. **Frame sequences** **[untested]**: start the next still only after the last one is verified, name the files by frame, skip existing good ones. The user sees each frame grow, and a stop costs one frame. Before a long sequence render every tenth frame small and judge the motion.
9. **Bakes** **[untested live]**: `bpy.ops.object.bake('INVOKE_DEFAULT', …)` runs as a visible job with a progress bar; `is_job_running('OBJECT_BAKE')` tells when it is done. Show the target image in an image editor next to the view and go object by object or room by room, so that the user sees the light arrive. Needed: second UV set, an active image node in every material, the image saved by your own code afterwards. The example `pisirme.py` bakes with a blocking call: keep its materials and passes, not its call. Try it on one wall first; if it cannot be shown, say so to the user and write it into §12, do not move silently to the background.

## 5. How you design: the order that works

The earlier failures were not missing detail. Detail was put on a wrong body. Go down this list, and go back up when a step fails.

1. **Reference board.** 3–8 real photographs of this very thing, and one measured drawing where there is one. Write down, in words and numbers, what the pictures show and memory would get wrong: proportion, thickness, rhythm, what is crooked, where dirt sits and why.
2. **Body.** Plain grey volumes at true size, from the visitor's real eye points (1.62 m, 25–37 mm lens), not from above. Judge silhouette, proportion, the size of openings, how light will enter. A wrong cumba, roof or room size is fixed now; nothing later repairs it.
3. **Construction.** Real thickness, real joints: what carries what, what is nailed to what. Anything that could not stand or be built by a village master in 1890 is wrong.
4. **Surface** (§7). 5. **Age with a cause**: water, sun, hands, smoke, insects, gravity, fifty years of nobody. Each trace answers "what did this?". 6. **Life**: what the family touched last; things lie as people leave them, never in a row, never at right angles by default. 7. **Light** (§8). 8. **Look, judge, improve.**
9. **One place finished before the next one is begun.** The trial planned 105 rooms and furnished none.
10. **Composition of fear.** In every place decide where the eye goes first, what it misses, and what it finds on the second look. One dominant shape, one light, one wrong thing. Leave dark, quiet areas. A door that is open a hand's width frightens more than blood; blood and decay come when the story has earned them.
11. **Irregular on purpose.** Nothing straight is quite straight: walls lean 0.5–2 cm, boards differ in width, tone and gap, steps are worn where feet go. Irregularity follows a cause and stays inside what the plan allows (5 mm at openings and stairs).
12. **When a score stays low,** compare the frame side by side with the photograph and name the first difference a stranger would point at. Work on that, not on what you like to do.

## 5b. Horror without censorship (fixed)

User, 2026-12-04: "korku unsurlarına sansür uygulanmayacak, dibine kadar korku olacak. Amaç bu zaten."

1. **Do not soften.** When two versions of a frame, sound or scene are equally good, the more frightening one is built. Never fade to black, blur, hide or turn away because something is disturbing; only because not seeing it frightens more.
2. **Allowed and wanted:** corpses and drowned bodies with true decay (swelling, skin that slips, lime, weed, missing nails), wounds and blood old and new, broken fingers and joints that bend wrongly, a face too near, a mouth that opens too far, hair in the drain, insects, teeth, things that breathe in the wall, suffocation, birth blood on the linen, graves that the water opened, madness, ritual, curse, the dead who sit at table.
3. **Both kinds of fear.** Dread that grows for minutes, and shocks that hit without mercy: sudden, loud against silence, near the face, sometimes where the visitor felt safe. At least one scene in each place that people will tell others about; at least three in the whole house that are hard to look at.
4. **It must be real.** Anatomy, decay and blood follow real references (forensic and medical illustration, film make-up); red paint and rubber are laughable, and laughter kills fear. Blood browns, runs by gravity, soaks into wood along the grain.
5. **It escalates.** The house learns what the visitor avoids. After each great scene comes a silence that is worse. Nothing is repeated the same way.
6. **Test for every horror beat:** would an adult who has seen many horror films stop walking here? If the honest answer is no, it is not finished. The independent eye is asked exactly that, with a score ≥ 8 for dread.
7. The only limits: no violence shown against a child, no sexual content, no real person. They are not a reason to soften anything else. Before entering, the visitor reads one plain sentence that this is for adults and shows disturbing pictures and sudden sounds; after that the house is not polite.
8. If a tool refuses a picture or a sound, do not weaken the scene: reach it by another route (real scans and references, own sculpting and shading, the words of the request, sound made from raw recordings).
9. **Fear is seen, everywhere; the story stays plain** (user, 2026-12-05: "Bu arada projedeki korku unsurları sadece hikayeden ibaaret kalmayacak görseller de oldukça ürkütücü ve korkutucu olacak, her yer sürprizlerle dolu olacak, hikaye çok abartılmayacak"). Every place frightens through what the visitor sees before any text explains anything: decay with a cause, a wrong detail, a shape that could be a person, something that was not there on the second look. Every place has at least one surprise of its own, seen or heard, never told and never the same twice. The story is not overdone: no added lore, characters or periods, short spoken and written lines, no melodrama; a visitor who reads nothing is still afraid.
10. **Old, worn and decayed, never new** (user, 2026-12-05: "konak yeni yapılmış gibi gıcır gıcır değil eski, yıpranmış, korkutucu, ürkütücü olacak"). Age is built in the geometry first and in the textures second, so that even a grey clay frame does not read as new. No line is ruler-straight: ridges and eaves sag, walls belly, floors dish, beams deflect, posts lean, doors drop on their hinges, tiles, boards, panes and balusters are missing. Every fault has a visible cause (water, eave drip, settling, load, wind, abandonment). The exact values per part are in `docs/DESIGN.md` §5a. The plan (`plan/konak.json`) is the house as built and its measures never change. Decay is a separate layer on the bodies built from the plan: parts bend, sag, slip, break or go missing, up to the values in DESIGN §5a. Only two limits apply: a door passage never narrows or lowers by more than 3 cm, and the rise of a stair along its walking line never changes by more than 3 cm. §5.11's 5 mm applies to the plan geometry before decay. Each frame shows at least six signs of age, never the same one twice, and the independent eye gives "old, worn and frightening" its own score, ≥ 8.

## 6. Building parts

- Stone walls are single stones of different size with mortar that lies back 5–20 mm, larger ones at corners and openings, not a brick pattern; behind 8 m a scanned surface with real relief is enough. Hatıl beams run through at their true heights, with visible ends.
- Plaster is its own layer, 15–40 mm thick, with broken edges that show lath, mud brick or stone behind. Plaster as a flat picture on a box looked flat every time.
- Roof: single curved tiles in rows, each slightly turned, some slipped, moss on the weather side (`TR\blender-tools\agin_physical_details.py`: the tiles are good, its stones are not). Eaves have boards, rafter ends and a drip edge.
- Windows: casing, frame, sash, glazing bars, putty, glass 2–3 mm set back; the room behind is dark but real. Never a glowing orange rectangle.
- Doors and shutters are separate objects with the pivot at the hinge. Floors are single boards on beams.
- The house meets the ground: splash zone, weeds, fallen plaster, worn path. No gap, no knife edge.
- Scanned objects: check scale with a real measure, close small holes and repair stretched UV (`TR\blender-tools\repair_small_holes.py`, `repair_local_uv.py`). A part that repeats gets at least three shapes.
- Cloth (curtain, quilt, sedir cover) is simulated or draped with weight, with hem, folds and thickness (`OE\gezinti\ic\kumas.py`). Cobwebs: no good free source was found so far; threads as thin geometry plus a soft dusty sheet with alpha, few, where air stands still.

## 7. Surfaces

1. **Metres, not "scale 5".** UV in metres divided by the real width of the scan; for uneven masonry box projection with blend 0.25 on position (then use height for bump and leave the tangent normal map out). Wood grain follows the board.
2. **Break the repeat:** per board or stone a random offset and tone (about 0.6–1.2); a second, much larger variation over the wall; local stains. A stain that returns every 1.6 m destroys the picture.
3. Bump distance in metres **[works]**: wood 0.002–0.006, plaster 0.006–0.008, stone 0.012–0.035. Real geometry for what is deeper than 2 cm or seen at the edge.
4. **Recipes that held up in a final frame** (`OE\blender\ortak.py`): peeling paint = scan colour + random per board + noise; rain streaks = noise stretched along Z (factor 0.07); rising damp = height from 0.6 to 3.2 m × noise; moss = faces that look up (normal 0.1→0.6) × noise; rust = metallic 0.85→0.1 and roughness 0.38→0.85. Dust = upward faces × noise, roughness towards 1 (`GZ\src\ic-malzeme.js`).
5. **The water line** of this house: one world height for all materials, a lime edge of 2–4 cm, below it paler wood, dull metal, lifted veneer, silt in corners; its height is one value, because it rises in the story.
6. Old glass: transparent plus glossy by Fresnel 1.5, slightly wavy, dirt in the corners; full transmission panes looked like dark plastic sheets. Still water: IOR 1.33, roughness 0.01 clear to 0.3 under film. Wet ground = darker **and** smoother near the water.
7. Roughness does more for "real" than colour: touched places polished, dust dull, soot black and matt. No pure black, no pure white: base colours between about 0.03 and 0.8.
8. Find nodes by `type`, never by name (names are translated).

## 8. Light and camera

1. **Motivated light only:** sky, sun, moon, lamp, fire. Ask for each frame where the light comes from and where it dies. Start with the one main light; add others only against it.
2. Interiors: daylight enters through the openings (portal area lights in windows and doors, or area lights in the opening as in `OE\gezinti\ic\pisirme.py`); the far corner lies about two stops under the window. Contact shadows under everything. Even light over clean surfaces was the reason for the worst score so far.
3. Dusk: cool sky, last warm light from the west low along the wall, thin fog with depth (0.0026 near the house, denser behind it), AgX. The flat twilight of the trial had no direction: one side of the house must lose the light.
4. Oil lamp: starting values from a lantern that worked, 16 W point light, colour (1, 0.46, 0.15), radius 0.02 m, flame emission 60; the glass has soot, the light falls off fast and the hand throws a shadow. Moonlight and the carried lamp have no proven recipe yet: find them in K12 on one room and write them into §12.
5. Darkness is readable. Numbers catch only gross errors: in a normal frame the 10th percentile of brightness 0.02–0.20, the median 0.12–0.40, the 90th ≥ 0.36; night frames lie lower but never with more than a third of the picture at pure black. Good numbers do not make a good picture.
6. Camera as in the site: eye height 1.62 m, the site's field of view (`lens = 12 / tan(vertical fov / 2)` with sensor height 24), level horizon. Beauty frames from places the visitor cannot reach prove nothing.
7. Fireflies: small bright emitters get a light object of real size instead, clamp indirect, caustics off.

## 9. People

1. Known failures **[measured]**: ready game characters look like a game; MPFB with a free painted skin looks like a wax doll; a figure built from simple shapes is a joke. Do not repeat them.
2. Order: the best free **scanned** head, hands and body you can download (AGENTS.md → VISUAL AND SOUND TOOLS 2) with its real skin textures; only then the route that came closest, an MPFB body whose head is fitted to a photographic face under flat light and textured from it (`OE\gezinti\insan\betik`, fit error 0.37 mm, but too bright eyes, an ear seam, stretching beyond 60° from the front).
3. Skin: subsurface random walk, radius about (1, 0.32, 0.16) at scale 0.004 m, roughness around 0.45 broken by pores, oil and wet, colour zones (nose, ears, knuckles, eyelids). Eyes: separate cornea, wet lower lid, sclera grey-pink and **darker than you think**, gaze on a point. Hair: strands with clumps, wet where the story says so, hairline with single hairs. Asymmetry everywhere.
4. Movement comes from motion capture (CMU: take frame 0 as the reference pose, not the file's rest pose, or the head drops 30°; `OE\gezinti\insan\betik\4_hareket.py` shows the maths; it opens a file and loops without a pause, so write it again as live steps). Check foot sliding by numbers, then weight, breath, blink, delay of cloth and hair.
5. In the site: pre-rendered frames with the scene's own light (27 frames of a figure took 633 KB) held up nearer than real-time figures, which only worked beyond 6 m. Distance, angle and light in which a figure appears follow from what it can bear.
6. Build in this order and stop at each gate: head in neutral light from front, side and three-quarter → head in lamp light → hands → clothed body → movement. Below 9 nothing goes on to the next gate.
7. Clothes (AGENTS.md 10d): each garment is cut as its real regional pattern from `docs/MIMARI.md` M14 for its period (üçetek, cepken, entari, şalvar, yelek, başörtüsü, basma etek, hırka, kuşak), simulated in Blender cloth with the real weight of its fabric (hand-woven wool, cotton, basma, silk edging), and textured from photographed or scanned real textiles of the region; seams, hems, patches, darns, sweat and water lines where use and the story put them. Wet cloth clings, darkens and hangs heavy. Before building a figure, list the free tools and sources you tried for head, skin, hair, cloth, fabric and motion in the Log; one you did not try is tried first.

## 10. From Blender to the site

1. Packing example: `GZ\araclar\paketle.mjs` with `paket.mjs` (`@gltf-transform/*`, `meshoptimizer` through pnpm). `butce.mjs` and `gecis.mjs` there show the idea of a budget and a walk test but hang on that site's code. Weld, prune, meshopt; position 16 bit, normal 8–10, UV 14–16. Put hinged parts into a child node **before** quantising or the hinges move.
2. Textures as separate WebP files, half size for phones; 2048 pixels gave about 1100 pixels per metre on the boards **[measured]**.
3. Baked light (`OE\gezinti\ic\pisirme.py`): materials with plain albedo, diffuse direct and indirect **without** colour, second UV set, denoise, stored as the square root in WebP. Small objects take light per corner, sampled 6 mm off the surface. A whole interior at 56 samples and 3072 pixels took about 13 minutes.
4. Colour: the site renders linear HDR and applies **one** AgX and film pass at the end (`GZ\src\son.js`). Pictures that are placed into the site as surfaces or figures are rendered with the view transform Standard, or they get the film look twice.
5. Iris Xe at 1080p **[measured]**: 4× MSAA cost 56 ms a frame, none 25 ms; 13–24 ms after tuning. Worst view 1.5 million triangles and 276 calls. Measure early on the first room.
6. Close seams: matching vertices where walls meet, wall ends hidden under casings, no lines thinner than a pixel.
7. The frame from the site and the Blender frame from the same camera are put side by side. The visitor sees the site, so the site's frame is the one that is judged; you judge the Blender frame, Claude judges the site frame under the card's `<ID>S` line.

## 11. Blender 5.3: what differs from older examples

- `use_nodes` no longer needs setting. `scene.node_tree` is gone: the compositor is a `CompositorNodeTree` group in `scene.compositing_node_group`. File Output uses `file_output_items`.
- The engine name is `BLENDER_EEVEE` (not `…_NEXT`) or `CYCLES`. Mix node with colours: inputs 6 and 7, output 2.
- Actions have slots and channel bags; `action.fcurves` no longer exists.
- Adaptive subdivision is no longer experimental; Cycles has light linking and portals.
- The glTF exporter knows meshopt, WebP and KTX2. Hair curves and other non-mesh data are not exported: convert them to meshes first.
- Timers disappear when a file is opened unless they are registered with `persistent=True`; an exception removes the timer, so catch it and write it to the status file.
- For anything else ask Context7 (`/blender/blender`) or read the property in the running Blender; never write from memory.

## 12. What this project has learnt (kept by the agent)

> One line per finding: date, card, what was measured, the value or script. Correct or remove a line above only through "Findings for Claude".

- 2026-12-05, D5: live clay from plan/konak.json (866 meshes, six cameras, VERTICAL 24mm sensor/20.8mm focal length, 1.62m eye), six neutral 960x540 previews at 12 CPU Cycles samples, 6.99–8.76s, all visibly rendered and opened. P-1: measured gate occludes cihannuma/road at every one of 21 sampled threshold positions; no final visual acceptance. Exact local rebuild sources preserved. Qwantani Dusk 2 Pure Sky 4K peak +15.86° (not the required below-horizon blue-hour candidate).
- 2026-12-05, K2: the ordinary startup loaded no verified local addon; isolated `--factory-startup -M --python blender/canli.py` and explicit import of the SHA256-checked project addon worked. Runtime handshake: Blender 5.3.0, addon 2.2, protocol 18, MCP server 2.5.0, SDK 1.30.0, 127.0.0.1:9877. The unrelated installed addon on disk is outdated; it was not changed.
- 2026-12-05, K2: `blender/k2_model_probe.py` queued a three-step main-thread job (FBX import, scanned base/roughness/bump, save), completed EXIT:0: one mesh, 4,765 vertices, `uretim/k2/model-probe.blend`. No architectural scene, render, bake or visual acceptance yet.
- 2026-12-05, K2: `live_render.py` / `k2_render_probe.py`: Cycles CPU 16 samples, 1920×1080 still 29.66s; five 640×480 frames at 12 samples 3.82–3.92s each. SCREEN visible during all six modal jobs; all outputs opened. Neutral scanned iron is plausible but fine relief is soft and end views occlude handle supports; use normal-distance views. Independent review `var/agent/K2-goz-1.json`.
- 2026-12-05, K2: consecutive SCREEN invocations nested temporary screens. Generic screen.back_to_previous failed; render.view_cancel plus Modeling workspace recovery restored one visible viewport. `live_render.py` now restores before every next frame with a 12-attempt limit; verify this on the next render series.
- 2026-12-05, K2: visible bake 512×512, 24 samples, 2.14s; initial 8-bit PNG clipped highlights and stale UV layer RNA pointers after edit mode lost active UV. Repaired by storing names, reacquiring layers and setting active_index/active_render. `k2_bake_probe.py` 96 samples: 7.07s, linear EXR max 3.5897, bounded preview opened; modal job and visible image both confirmed, source uv restored, second K2_Lightmap retained, original scan material preserved. Scene `uretim/k2/studio-baked-hdr.blend`; this is a route proof, not a production lightmap.
- 2026-12-05, K2: `k2_contact_sheets.py` and `scan_material.py` produced four visible CPU Cycles 2048×1536 catalogues at 16 samples: surfaces 32 (42.66s), furniture 15 (48.34s), objects 24 (49.95s), plants 4 (41.55s). Each final PNG opened; all four visible_during=True and EXIT:0; ASSET_ERRORS:0. Initial furniture/object/plant orientations were rejected; evaluated static mesh snapshots, corrected rotation and true vertex bounds fixed placement. Faint alpha shrub rejected; Western furnishings rejected rather than modified into pseudo-local props. Preview texture size 1024; source data unchanged. K2 evidence `kanit/K2/catalog-*.jpg`.
- 2026-12-05, K2: final catalogue round improved contrast, grazing light and piano angle; 2048×1536, 16 samples, 41.92/48.26/49.89/41.35 s, all visible and EXIT:0. Independent final review `var/agent/K2-goz-4.json`: surfaces 8/7/8/8/8, furniture 8/5/8/8/8, objects 7/6/8/8/7, plants 7/8/7/7/5 (photo/region/material/light/craft; dread N/A). Rejected the faint shrub, modern strip flooring and incompatible furniture; remaining scans are only candidates, not accepted production frames.
- 2026-12-05, K2: `geometry_parts.py`, `construction_mesh.py`, `mesh_repair.py` and metre-based box mapping in `scan_material.py` verified in the visible window: three stone forms, three 0.40 m tiles with 12 mm thickness; closed 8 mm hole with one triangle and preserved vertices; collapsed UV repaired by 0.324 texel with unchanged geometry hash. `blender-K2-parts.log` EXIT:0.
- 2026-12-05, K2: `scripts/blender-canli.ps1 -K2Model` opened the saved scan from a fresh project window, PID 1564, 127.0.0.1:9877, one source mesh with original UV and material. Old project process was closed normally; unrelated Blender windows and port 9876 untouched. MCP client now writes UTF-8 even on connection errors.
