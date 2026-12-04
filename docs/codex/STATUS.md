# Karasu Konağı — Codex status

> Single live status for agent work (Codex or ChatGPT via Talvora). English. Newest Log entry on top.
> Cards: every open card is in `docs/codex/ROADMAP.md`. Product, design and decisions (Turkish): `docs/PRODUCT.md`, `docs/DESIGN.md`, `docs/adr/`.
> Protocol: AGENTS.md → **CONTINUE PROTOCOL**. Shortcut for the user: "Karasu Konağı'na devam et".

## Fixed facts

| | |
|---|---|
| Local folder | `C:\Users\tayla\Repos\Karasu-Konagi` |
| Remotes | `origin` = local Gitea `ssh://git@127.0.0.1:2222/taylan/Karasu-Konagi.git` (primary tracker) · `github` = `https://github.com/bingoweb/Karasu-Konagi.git` (**private** — never commit secrets, machine-specific credentials or personal data) |
| Branch | `main` only. Do not create branches. |
| Commit identity | `Taylan Soylu <6751394+bingoweb@users.noreply.github.com>` (do not change) |
| Push | **Authorized** (user decision 2026-12-04): after each card `git push origin main` and `git push github main`; never force. |
| Audit baseline | None yet. The first audit's range starts at the F0 commit; afterwards the newest Claude audit tag `audit/YYYY-MM-DD-NN` is the baseline. Claude creates and moves `audit/*` tags; the agent never does. |
| Executors | Codex **or** ChatGPT with the Talvora connector — identical rules (AGENTS.md → WHO MUST FOLLOW THESE RULES). Log entries name the executor. |
| Gate | Full: `pnpm run kapi` · fast (inner loop): `pnpm run kapi:hizli` · success line: `Hepsi geçti.`. Run as the signed-in user. |
| Release pipeline | Set up by Claude with the user's approval. Trigger: none yet: the site is published only after the user has approved Gate 1, by Claude, with the user's permission for the server change. Rollback: none yet (nothing is published). The agent never tags, publishes or changes the pipeline. |
| Secrets | Never read, print, copy, move or commit keys, tokens, passwords or `.env` content. Listing names is allowed. Context7 keys stay where the user keeps them. |

## In progress

In progress: (none)

## Agent queue

Legend: `[ ]` todo · `[x]` done · `[~]` done but waiting for evidence (`[~] visual check pending (Claude)`, `[~] live pending (Claude): <what>`, `[~] … (user)`; the agent's own `[~] live pending: <what>` and `[~] CI pending` it finishes first in the next message) · `[?]` blocked on an open question · `[-]` won't do · `[C]` = Claude's item: the agent stops there and reports "Sıra Claude'da: <item>".

> **Only open work lives in these documents.** At every audit Claude removes finished queue lines, Log entries older than the previous audit, answered findings, finished cards and decided proposals that no open card names. Git keeps all of it: `git show audit/<tag>^:<path>` is a file as it was before that audit's cleanup. The agent may tick a line `[x]` and leave it there.

- [ ] [C] F0 — Claude: project foundation (gate and CI with `modern-tara`, agent kit, design system skeleton, running empty app)
- see file

## User queue

- see file

## Open questions

(none)

## Findings for Claude

(none)

## Log

- 2026-12-04 — Claude, project bootstrap: repository, rule files, product and design documents and the first card queue created. F0 is Claude's; the agent takes the first `[ ]` card after it is ticked.
