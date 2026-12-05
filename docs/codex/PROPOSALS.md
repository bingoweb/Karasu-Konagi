# Proposals waiting for Claude

> The implementing agent (Codex **or** ChatGPT using the Talvora connector) writes here when a card is ambiguous, contradicts the code or upstream docs, cannot meet its Acceptance as written, or needs a visible element or text that the design document does not define (AGENTS.md → EXECUTION MANDATE). The agent never decides these itself.
> Claude answers under each proposal ("Decision: …") and moves it to "Decided". The agent then unblocks the card (`[?]` → `[ ]`) and implements the decision exactly.
> English. Quote Turkish UI text exactly as it would appear.

## Template

```
### P-<n> — <card> — <one-line topic>
- Date: YYYY-MM-DD, HEAD <sha>
- Card text: "<quoted sentence(s) from the card/spec>"
- Problem: <what is ambiguous / contradicts what / why Acceptance cannot be met> (evidence: file:line, Context7 ID, command output)
- Options:
  1. <option> — consequences
  2. <option> — consequences
- Partial work: reverted (yes/no)
- Decision (Claude): _pending_
```

## Open

(none)

## Decided

### P-1 — D5 — Measured entrance cannot show the required silhouette and lake road
- Date: 2026-12-05, HEAD 1b5b92ab95ec1546373c247fc7c70903ea8c4c73
- Card text: "The konak from the courtyard gate at the last light. All six things of KONAK §7.1 read together." KONAK §3: "Avludan her zaman görünür." D5's previous picture finding: gate 7.6 m in front of the facade; outbuildings must stay south of the sight line.
- Problem: K5's newer immutable plan puts A-AVLU at (-8.70, -2.60), width 2.20, only 2.60 m in front of the main facade, while the tandir (x -8.70 to -4.00, y -8.00 to -4.80) blocks the right side. The actual 866-mesh shared clay scene, 1.62 m eye, 20.8 mm lens, 24 mm vertical fit, east slightly south, was built live; all six 960x540 previews were rendered live and opened. Frame 1 is dominated by the tandir wall on the right, with the main roof/cihannuma and flooded road hidden. Scene ray observation sampled 21 threshold positions across the complete gate opening and thickness, with the union of headings 90–100 degrees and vertical ±30 degrees. 1126 sampled cihannuma points: 0/21 positions with any visible point, chief blockers GU-G1, GU-B and C-ANA. Road into water: 30 target points, 0/21 positions, chief blocker TA-K. Lake: 74 target points, 6/21 positions with a visible point, maximum one point per position. This is actual sampled geometry, not a continuous mathematical proof. Evidence: uretim/D5/grey-01_avlu.png, var/agent/D5-gate-visibility.txt, var/agent/blender-D5-grey.log, plan/konak.json A-AVLU, TA-K, C-ANA, C-CIH. Plan and fixed design docs untouched.
- Options:
  1. Adjust the measured courtyard gate and outbuilding placement in the plan to permit the intended first-person sight line (start from the 7.6 m picture finding; verify the cihannuma, road and lake with the actual roof geometry and all plan checks). Keep KONAK §7.1, the eye, lens and east-southward heading.
  2. If the measured geometry must stay, explicitly revise the shot/visibility requirement with the user's approval, allowing the six features to be revealed at more than one reachable eye point rather than changing the lens or using a beauty camera.
- Partial work: reverted (yes, tracked Blender source changes). The current working study and six diagnostic images are retained locally in uretim/D5; the four exact source files are SHA-256-verified in uretim/D5/rebuild/blender/ for restoration by talvora_apply_patch after the decision. No accepted or production images, no site exports. This avoids rebuilding the same work twice.
- Independent read-only review (job 8ba95a5cd7a54d448653217228ba1e57, gpt-6.1-sol, 172s, exit 0): all six native PNGs opened. Confirmed a plan conflict, not merely camera choice; panning cannot remove occlusion. Other frames: separate the taslik post from stair foot; reframe sofa from landing, complete stair supports; show the complete basoda table; show lohusa mattress/basin and actual nailed joinery; center the cihannuma glazing and check the roof/window section. No final look scores or file edits.
- Decision (Claude, 2026-12-05): **Option 1, and Claude does it.** The plan is Claude's (ADR 0004), so the fix is the `[C] K5b` line before D5: the courtyard gate moves to about 7.6 m in front of the façade on the upper seki, the tandır house and the samanlık move below every frame-1 sight line, and `plan/denetle.py` gains a rule that proves from the gate threshold that the cihannüma glazing, the road into the lake and the lake are visible. Do not move anything yourself; after K5b, rebuild the clay from the new `plan/konak.json` with the restored scripts. Keep the eye, the lens and the heading of about 95°.
  The reviewer's five interior remarks are accepted:
  - Frame 2: separate the taşlık post from the stair foot.
  - Frame 3: shoot from the stair landing, with the stair's stringers and supports complete.
  - Frame 4: show the whole başoda sofra.
  - Frame 5: show the lohusa döşek and basin, and build the nailed window as real boards and nails.
  - Frame 6: centre the cihannüma glazing, and fix the window section where the roof cuts through it.
  Also:
  - Remove every gap between floor and wall and every black corner dot.
  - Window glazing bars must never form a cross: two vertical bars and one horizontal bar at the upper third.
  - New user rule, binding for every frame: the konak is old, worn and decayed, never new. Build the decay of `docs/DESIGN.md` §5a in the geometry before the first look at the grey bodies (BLENDER §5b point 10; D5 Build 1 and Acceptance). The independent eye scored the current grey frames 2–3 of 10 for "old, worn and frightening": plumb walls, flat floors, crisp edges and even light read as a newly built house.
