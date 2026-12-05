# Audit procedure — Karasu Konağı

Trigger: the user says "Karasu Konağı'nı denetle", "kontrol et" or "ChatGPT ne yaptı bak". The auditor is Claude. Every finding becomes a `D<n>` card; Claude designs and writes the site's code itself and never opens Blender (ADR 0004); a code or design finding Claude fixes as a `[C]` item, a Blender finding becomes a `D<n>` card. The report to the user is in Turkish.

## 0. Starting point
- After every audit an annotated tag `audit/YYYY-MM-DD-NN` is placed on the last audited commit and pushed to both remotes. The next audit reviews `<newest audit/* tag>..HEAD`.
- When no `audit/*` tag exists yet, the first audit's range starts at the first commit and ends at HEAD.
- The agent never touches `audit/*` tags.

## 1. Preparation
1. `git fetch origin && git fetch github`; are the two `main` branches identical?
2. Is the working tree clean? If not, the agent is mid-card: do not touch STATUS, use `docs/codex/QUEUE-ADDITIONS.md`.
3. Read the agent's gate logs and the CI result of every commit in the range; the gate is not rerun (no work twice).

## 2. Rule audit (every commit in the range)
- One card = one commit; the card was the first `[ ]` in the queue; the last line is exactly one `Card: <ID>`; STATUS changed in the same commit; the message is Turkish and reads as written by the developer (no tool or AI names, no `Co-Authored-By`).
- The card's goal, limits and Acceptance are met; **Sabit** sections are untouched; the product, story spine, scope and order did not change.
- `.context7/verification.json` matches the card's Context7 line (`noLookup` where the card says "gerekmiyor"); every recorded question was really asked.
- Did the agent edit governance text, ADRs, card text or a `Decision (Claude)` line, or close its own proposal?
- Are evidence files real (invented evidence is CRITICAL)? Are `[x]` ticks real, and are field or visual checks `[~]`?
- Log entries are at most 8 lines and carry the honest scores of both eyes; open at least the weakest and the best evidence frame of each card and judge them with the same scale.

## 3. Defect audit
Security, data loss, concurrency, error handling, edge cases (Turkish characters included), platform differences, performance. Does the code do its job correctly and efficiently? Every finding is confirmed by tracing the code path or by a test outside the repository; what cannot be confirmed is written as "POSSIBLE".

## 4. Cosmetics and usability
Walk the running site yourself, at eye height, with sound levels read from the mix. Judge like a film and like a house: does it read as a photograph, does it belong to the region (`docs/MIMARI.md`), does light, sound and story frighten, are stairs, doors and windows right, is walking pleasant, is the Turkish flawless. Anything generic, Western or off-document is a finding.

## 5. Decisions and hand-over
- Critical decisions (product behaviour, architecture, security, cost, data, public text, anything hard to undo, a choice between real alternatives) are put to the user with the recommended option first. Routine fixes need no question.
- Every open proposal gets `Decision (Claude, <date>): …`; the card text is corrected and `[?]` becomes `[ ]`.
- Every finding becomes a D card at the top of the queue.
- Public pages and release notes are updated (in the developer's voice, no infrastructure detail).

## 6. Closing
- Cleanup: remove finished queue lines, finished cards, decided proposals no open card names, answered findings and Log entries older than the previous audit (git keeps them).
- The documents are pushed to both remotes in a Turkish, human commit; the `audit/*` tag is set and pushed.
- The user gets a short Turkish summary: "ChatGPT'de «Karasu Konağı'na devam et» demeniz yeterli."
