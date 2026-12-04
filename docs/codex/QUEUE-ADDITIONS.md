# Queue additions (Claude → agent)

> Claude adds cards here while the agent may be editing `docs/codex/STATUS.md`. The agent applies them per AGENTS.md → QUEUE ADDITIONS before selecting the next item, then moves the entry to "Applied". Insert the queue lines verbatim, at the position the entry names.

## Pending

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

## Applied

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
