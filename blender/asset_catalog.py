"""Partition source records exactly once and resolve only local assets."""
from pathlib import Path


GROUPS = ("surfaces", "furniture", "objects", "plants")


def group_for(asset_id: str) -> str:
    if asset_id.startswith(("dead_tree_", "dead_shrubs_", "dead_branches_")):
        return "plants"
    furniture_terms = ("furniture_", "sofa_", "table_", "chair_", "couch_", "mattress_", "wardrobe_", "chest_", "painted_wooden_door_", "dusty_old_piano")
    if any(term in asset_id for term in furniture_terms):
        return "furniture"
    return "objects"


def inventory(materials, models):
    groups = {key: [] for key in GROUPS}
    seen = set()
    for rows, surface in ((materials, True), (models, False)):
        for row in rows:
            asset_id = row["id"]
            if not isinstance(asset_id, str) or not asset_id:
                raise ValueError("Missing asset ID")
            if asset_id in seen:
                raise ValueError(f"Duplicate asset: {asset_id}")
            seen.add(asset_id)
            groups["surfaces" if surface else group_for(asset_id)].append(row)
    return groups


def local_source(root: Path, relative: str) -> Path:
    relative_path = Path(relative)
    if relative_path.is_absolute() or ".." in relative_path.parts:
        raise ValueError("Invalid asset path")
    source_root = (root / "kaynak").resolve()
    path = (root / relative_path).resolve()
    if not path.is_relative_to(source_root) or not path.is_file():
        raise ValueError(f"Missing or external asset path: {relative}")
    return path
