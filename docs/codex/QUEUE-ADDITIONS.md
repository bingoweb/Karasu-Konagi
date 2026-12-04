# Queue additions (Claude → agent)

> Claude adds cards here while the agent may be editing `docs/codex/STATUS.md`. The agent applies them per AGENTS.md → QUEUE ADDITIONS before selecting the next item, then moves the entry to "Applied". Insert the queue lines verbatim, at the position the entry names.

## Pending

(none)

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
