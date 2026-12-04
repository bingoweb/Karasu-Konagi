# Karasu Konağı — Codex Roadmap (task cards)

> **Only open cards live here.** Claude removes finished cards at every audit; git keeps them (`git show audit/<tag>^:docs/codex/ROADMAP.md`).
> Every card is **one agent task and one commit**. Order = `docs/codex/STATUS.md` → "Agent queue".
> Card template: **Why** (finding + evidence) · **Files** (+ **Tests that read these files**) · **Do** · **Don't** · **Context7** · **Acceptance**.
> Language: this file is English. Everything Karasu Konağı shows to people (src/metin/tr.ts and every other user-facing text) is **ordinary Turkish**. The agent reports to the user in **Turkish**.
> Product and design sources (Turkish): `docs/PRODUCT.md`, `docs/DESIGN.md`, `docs/adr/`.

## Product goal

Ziyaretçi, gün batarken avlusuna girdiği terk edilmiş Karasu Konağı'nda gaz lambasıyla dolaşır, ailenin sırrını çözer ve gördüğü her kareye gerçek bir film sahnesi gibi inanır.

---

## General rules for every card

- AGENTS.md applies in full (Context7 gate, delivery gates, execution mandate, quality craft).
- **Test first** (red), then code (green). Prefer **behavioural** tests; no new regex-over-source assertions unless the card prescribes one.
- **Definition of done** (every card):
  1. Dependencies restore from the lock file without overrides.
  2. Build: 0 warnings, 0 errors.
  3. Targeted tests for the card plus the always-on set; the full gate's last line is `Hepsi geçti.`.
  4. Cards that change runtime, packaging or shared infrastructure also run the deploy/smoke steps the card names; record the installed commit.
  5. `.context7/verification.json` holds this change only (AGENTS.md → CONTEXT7 PROTOCOL).
  6. `docs/codex/STATUS.md` updated (queue tick + one Log entry, English); one commit with trailer `Card: <ID>`; CI green for that commit.
- User-facing strings: ordinary Turkish, copied character for character from the card into `src/metin/tr.ts`; no tool names, exit codes, stack traces or internal jargon. Errors say what went wrong, what is protected and what happens next.
- Never print, copy or commit secrets.
- Everything visible (layout, colours, type, motion, wording) comes only from the card and `docs/DESIGN.md`; never invent it.
- Push as STATUS → Fixed facts → "Push" says.

Card skeleton (copy for every new card; the id is `<letters><digits>` such as `A1`, or dotted such as `1.4`):

```
### <ID> — <short title>

**Why:** <finding or product need, with evidence: file:line, test name, document section>

**Files:** `path/one`, `path/two`. **Tests that read these files:** `tests/<name>` (keep green or update in the same commit)

**Do:**
1. Red first: <the failing test and what it asserts>.
2. <behaviour to build, in method terms: what, where, in which order>.

**Don't:** <what must stay untouched; guards never to weaken; scope fences>

**Context7:** `<libraryId from docs/codex/CONTEXT7.md>`, one precise query: <symbol, version, question>. Or: gerekmiyor (<reason>).

**Acceptance:** <observable results, commands and their expected last lines; visual check; CI>
```

---

## Phase 1 — İlk bölüm

### F0 — Claude: project foundation

**Claude's item (`[C]`).** The agent never takes it, never edits its files while it is open, and stops with "Sıra Claude'da: F0" when it is first in the queue.

**Why:** the agent needs a working gate, CI, the agent kit and a running empty app before any card can be verified. Claude lays the foundation itself, tested, so no agent card has to guess it.

**Files (Claude's):** see ROADMAP, `.github/workflows/ci.yml`, `scripts/Get-CodexContext.ps1`, `.talvora/work-contract.json`, `.context7/verification.json`, `AGENTS.md`, `docs/codex/*`, the design system skeleton (tokens, base components, fonts) and the empty app that starts and renders.

**Done when:** the full gate ends with `Hepsi geçti.` and runs `scripts/modern-gate.ps1`; CI, `.github/workflows/modern.yml` (the `modern-tara` action, the stack's setup steps added) included, is green on the F0 commit; `pwsh -NoProfile -File scripts/Get-CodexContext.ps1` prints the next card; the empty app runs; Claude ticks `[x]` and the first agent card follows.

see ROADMAP

### Gate 1 — İlk bölümü gez

see ROADMAP

The next phase does not start without the user's approval.
