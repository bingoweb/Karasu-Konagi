# Geometry guide: which mesh for which object

Claude's guide for every model in Karasu Konağı (user, 2026-12-11: "chatgpt nin hangi objeyi tasarlarken hangi geometriyi kullanacağını iyi bilmesini istiyorum"). It binds every card that models anything. Read §1 and §2 before you build a new kind of object, and the row of §3 for the object you are building. `docs/codex/BLENDER.md` says how to work in Blender; this file says what the mesh must look like.

## 1. The rule: the mesh follows what the object does

Ask what happens to the object, then pick its mesh:

| The object… | Mesh | Why |
|---|---|---|
| **bends, moves or is simulated as a soft body** (a person, an arm, cloth, a rope, a hanging root, a sagging board or beam) | **Quads in even rows, with edge loops across the direction it bends** | A quad grid bends smoothly along its loops. Triangles have no direction: they bend unevenly and crease on skinned joints and in cloth. |
| **is subdivided or smoothed** (Subdivision Surface, Multires, sculpt base) | **All quads**, supporting loops or bevels where an edge must stay hard | Catmull-Clark smooths quads cleanly; triangles and n-gons make pinches and wobbles that show in grey light. |
| **is rigid and never deforms** (a stone, a fallen plaster piece, a glass shard, a tile, a broken end after a Boolean) | **Whatever describes the shape with the fewest faces; triangles are fine** | Nothing moves, so flow does not matter. Renderers and glTF triangulate anyway. |
| **is a photoscan** | **Keep its triangles.** Decimate (Collapse) to the budget of §4; never subdivide or quad-remesh it | The scan's detail lives in its triangles and UVs; remeshing loses both. |
| **is flat and never deforms** (a hidden back face, a floor slab under silt) | Quads; an n-gon only on a planar face that is never subdivided or bent | An n-gon on a curved or deforming face shades badly and triangulates unpredictably at export. |

The user's own example: **an arm that moves is built from quads (square or rectangular faces), not triangles.** The same holds for everything that bends.

## 2. Rules for every mesh

1. **Real size, applied scale.** Model in metres at true size, Apply Scale and Rotation before any modifier, simulation or export. A scaled object gives wrong bevels, wrong physics and wrong texel density.
2. **No perfectly sharp edges.** Nothing old is razor-edged. Bevel every visible hard edge (timber 3–8 mm, stone 5–20 mm, plaster edges 2–4 mm, 2 or 3 segments) and use the Weighted Normal modifier, or Smooth by Angle with 30–40°. A clean CG edge is the first thing the independent eye calls fake.
3. **Density where it bends or where the camera is close.** A beam, board, eave, ridge or rail that sags needs edge loops along its length every 5–10 cm, or Simple Deform and lattices bend it only at its two ends and pieces on top sink into it. A flat wall far from the camera needs few faces.
4. **The camera decides what is worth faces.** With the site's lens (20.8 mm on a 24 mm sensor, 1080 px high), one pixel at distance *d* is about **d × 1.07 mm**: 2 mm at 2 m, 5 mm at 5 m, 1 cm at 10 m. Detail smaller than 2–3 px from the frame camera cannot be seen: do not model it for that frame (it belongs to the normal or displacement map, or to nothing).
5. **Closed, clean, right-facing.** Rigid bodies, Booleans and settled debris must be manifold (no holes, no loose vertices, no zero-area faces), normals outward (Recalculate Outside). Check with `get_scene_info` topology or bmesh before a physics run.
6. **Poles away from joints.** A vertex where 3 or 5+ edges meet goes in a flat or hidden area, never at an elbow, knee, shoulder, the corner of a mouth or eye, or at the middle of a sagging span.
7. **One object, one job.** The plaster coat, the kerpiç behind it and the hatıl are separate objects, so a loss can show the layer behind it (BLENDER §5c).
8. **Modifiers before applying.** Keep Bevel, Solidify, Subdivision, Displace and Simple Deform live while you judge; apply only what physics or export needs.

## 3. Object by object (this konak)

| Object | Mesh to build | Notes |
|---|---|---|
| **People** (Zehra, the woman with the needle, villagers) | MPFB 2 base mesh: all quads, rigged, with loops around eyes, mouth, shoulders, elbows, wrists, knees. Never remesh, decimate or triangulate it; never build a person from primitives or metaballs | Elbow, knee and shoulder each need 3 loops so the joint keeps its volume when bent. Fingers: 3 loops per joint. Use MPFB's own skin and its eye and hair assets. |
| **Faces** | MPFB face; extra detail as sculpt on Multires or as displacement maps, never as a new mesh | Loops run around the eyes and the mouth in rings. |
| **Hair** | Hair Curves (the Curves object), not mesh strands. Wet hair: clumped curves, a few hundred guides, interpolated children | Long wet hair hanging over a face: guides follow gravity; no triangles. |
| **Clothes** (entari, şalvar, yazma, the shepherd's felt cloak) | MPFB clothing or garments cut from flat quad pattern pieces, even quad grid (edge 1–2 cm for a body garment, 2–4 cm for a large cloak), sewn and simulated with Cloth, then baked to one frame and applied | Cloth needs an even grid: long thin quads or mixed sizes wrinkle wrongly. Add Solidify (2–6 mm for felt) after the simulation. Pin group where it hangs. |
| **Bedding, döşek, minder, sedir cushions** | Quad box with even subdivisions, Cloth or pressure Cloth, settled, baked to one frame, applied | A body-shaped dent is a cloth weight, never a sculpted dimple. |
| **Hanging roots, ropes, straw, cords** | A curve with Bevel (6–8 sides), converted to mesh, or Claude's part `kokler` (§5): quad rings along the length | Taper toward the tip; branch by a new curve starting inside the parent. Never a single long cylinder with 2 rings. |
| **Timber members** (beams, joists, posts, rails, balusters, stair stringers and treads, door leaves, boards) | Quad box, loops along the length every 5–10 cm (every 2–3 cm near a break), bevel 3–8 mm, deformed with Simple Deform or lattice | Hand-hewn faces: scan relief or displacement, never noise. A break: split at a loop, then a Boolean with a jagged cutter; the broken end may be triangles. |
| **Sagging roof, eaves, ridge, ceiling** | Deform the supporting members (rafters, ridge beam, joists) and let the tiles or boards follow them; the deck has loops every 10 cm | Never bend whole tile rows as one object with a wave. |
| **Roof tiles (alaturka)** | One curved tile modelled once (quads, real thickness), placed as Geometry Nodes instances with per-instance rotation, slip and drop | Missing and broken tiles are realised instances, then rigid bodies. |
| **Stone masonry** | Scanned stones (triangles, decimated) or quad stones with bevel and displacement; mortar as its own recessed object | No two neighbouring stones the same; irregular courses. |
| **Kerpiç and plaster walls** | Core: quad slab at true thickness. Plaster: separate coat 15–40 mm, Boolean losses with jagged cutters; relief from scans or displacement, geometry dense enough for the camera (§2.4) | The loss edge is triangles after the Boolean: fine, it does not move. |
| **Floors and floorboards** | Each board a quad box with length loops; settlement by deforming joists | Missing boards really missing; the gap shows the joist and darkness. |
| **Fallen debris** (plaster chunks, laths, tiles, glass, stones) | Rigid, triangles fine: Cell Fracture or Boolean pieces, or cropped scans; manifold, applied transforms, ≤ 150 rigid bodies per room | Settle with physics (BLENDER §5c.5), apply the result. |
| **Silt, mud, ground** | Closed solid on an even quad grid (5–10 cm near the camera), displaced by a real scan, then cracked by Boolean | Its edge rises against the wall; it has a bottom, never a floating sheet. |
| **Water** | One closed body, real depth, quads; ripples by displacement, not geometry | A plane with no bottom reads as glass. |
| **Glass panes** | Thin solid 2.5 mm; shards are triangles | Broken edge irregular, never straight cuts. |
| **Trees and the dry mulberry** | Scan or curve-built trunk and branches (quad rings), leaves as cards only far from the camera | Bark from scans, not noise. |
| **Small objects** (lamp, pot, slipper, clock, copper basin) | Lathe (Screw) or Subdivision quads for round things, then bevel; scans as they are | Hero objects close to the camera get real wear in the mesh (dents, chips), not only in the texture. |
| **Everything going to the site (glTF)** | Triangulated at export; no n-gons left on curved faces; one LOD per place at least | Budgets in BLENDER §11. |

## 4. Budgets and checks

- A rigid scan used as debris: 2–20 k triangles a piece near the camera, 500–2 k far.
- A hero timber member: enough length loops for its bend (§2.3), no more.
- Before a frame's render, check every new object with `get_scene_info` (`topology`): count of n-gons on curved faces 0, non-manifold edges 0 on rigid bodies, loose vertices 0.
- When the camera check (ROADMAP D5, interim answer step 1) cannot show an item, the item gets no more faces.

## 5. Claude's parts

Where you failed a part again and again, Claude builds that small part and you continue the work (user, 2026-12-11; AGENTS rule 10a). Each part is one builder script in `blender/parca/` with a function `build(parent_collection, seed=…, **params) -> list[bpy.types.Object]` that builds the part at the world origin, in metres, with the mesh this guide asks for and no material (you assign materials at the material stage; the last two parts of the table bring their own, made of real scans: never override, bake or recolour them; calling them again replaces their earlier result and any copy of it, so a copy you keep first loses its `claude_name` property). Use it from your own chain the way `blender/d5_kur.py` loads its modules (with `blender/` on `sys.path`): `from parca import kokler` then `kokler.build(collection, seed=3)`, as one new mode of `d5_kur.py`; then you place, rotate, settle and light the objects it returns. Each script also runs on its own in an empty Blender (`blender --python blender/parca/<name>.py`) and builds a demonstration set, so you can look at it before you use it. Change a part only through its parameters; if a parameter is missing, write one line under "Findings for Claude" instead of rewriting it.

| Part | Script | Builds | For |
|---|---|---|---|
| Hanging roots | `blender/parca/kokler.py` | A cluster of tapering, branching roots as quad-ring meshes, hanging from a 0.3 × 0.3 m origin plane downward | Frame 2 (ESKIME K2-6): between the sagging ceiling boards above the stair foot and from the buried back wall |
| Broken balusters and split tread | `blender/parca/kirik_korkuluk.py` | Square timber balusters with bevels and length loops, some snapped with a splintered end; one tread split along its length; one tread fragment hanging | Frame 2 (ESKIME K2-3, K2-4): the four fallen balusters, the split tread and the hanging fragment beside the stair |
| Stale bread and crumbs | `blender/parca/ekmek.py` | Thin tandır bread (2–4 mm thick, curled rim, blisters, gnawed bites): torn wedges as separate objects, optionally one whole round, and one object of small dry crumbs | Frame 4 (ESKIME K4-6): the mouldy bread on the sini under the quilt (wedges, z = 0 on the sini) and the gnawed crumbs on the floor beside the kürsü (`wedges=0`) |
| Cloth knot | `blender/parca/dugum.py` | A twisted knot roll, the fabric gathered into it from both sides and two folded hanging tails, all thin closed quad sheets | Frame 4 (ESKIME K4-6): the knot of the cloth tied over the covered photographs; replaces `ClothKnot`; -Z down along the cloth |
| Broken plaster walls | `blender/parca/duvar.py` | One continuous hand-plastered wall per room side: lime coat, straw-and-mud plaster and kerpiç courses as one relief with lifted rims, cracks, worn arrises, the openings' cheeks and roof leaks; a quad grid of 12 mm (the one exception to §2.7: its layers are 1-4 cm of relief on one sheet) | Frames 3, 4 and 5: `duvar.walls("sofa" \| "basoda" \| "lohusa", collection)` builds the room's walls in place and sinks the old `GU-` cells 8.5 cm behind them |
| Collapsed attic stair | `blender/parca/merdiven.py` | Two sagged strings, worn treads without risers, one snapped and hanging, a dropped rail, missing, snapped and hanging balusters, and what fell on the floor | Frame 3 (ROADMAP D5 7e.4): `merdiven.sofa(collection)` in place of every `M-CATI_*` |
