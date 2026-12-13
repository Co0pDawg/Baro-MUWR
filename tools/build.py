"""Generate the More Unique Weapons Retooled - H&H Updated content package.

Combines the ported More Unique Weapons XML/assets with generated vanilla overrides
for the six base-game unique weapons (applying only the spawn-probability adjustments
and retool recipes), and adds retool fabricator recipes to all 27 target weapons
through a single table and code path.

Usage: python -I tools/build.py "<Barotrauma install dir>" [--out DIR]
"""

from __future__ import annotations

import argparse
import copy
import os
import re
import shutil
import stat
import sys
import tempfile
import uuid
import xml.etree.ElementTree as ET
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path

MOD_NAME = "More Unique Weapons Retooled - H&H Updated"
MOD_VERSION = "1.0.0"
# The packages this one replaces. A Workshop install drops altnames; local copies keep them.
ALT_NAMES = "Weapons Retooled,More Unique Weapons (v1.1) [ENRU],Unique Weapon Spawn Adjustments"
REPO_DIR = Path(__file__).resolve().parent.parent
DEFAULT_OUT = REPO_DIR / "build" / "MUWR"
DEFAULT_SRC = REPO_DIR / "src"
DEFAULT_ASSETS = REPO_DIR / "assets"

RETOOL_TIME = "20"
RETOOL_SKILL = "weapons"
RETOOL_SKILL_LEVEL = "60"

VANILLA_OVERRIDES: tuple[str, ...] = (
    "shotgununique",
    "smgunique",
    "divingknifeunique",
    "grenadelauncher",
    "spearunique",
    "flamerunique",
)

# Spawn-probability overrides from UniqueWeaponSpawns/override.xml.
# Each entry maps an item identifier to a tuple of (secondary_tags_subset, spawnprobability).
# Each rule must match exactly one current vanilla <PreferredContainer> that defines
# spawnprobability; all other attributes/containers stay at current vanilla values.
SPAWN_RULES: dict[str, tuple[tuple[frozenset[str], str], ...]] = {
    "shotgununique": (
        (frozenset({"wrecksecarmcab", "abandonedsecarmcab"}), "0.015"),
    ),
    "smgunique": (
        (frozenset({"wrecksecarmcab", "abandonedsecarmcab"}), "0.015"),
    ),
    "divingknifeunique": (
        (frozenset({"wrecksecarmcab", "abandonedsecarmcab"}), "0.015"),
    ),
    "spearunique": (
        (
            frozenset(
                {
                    "wrecksecarmcab",
                    "wreckarmcab",
                    "abandonedsecarmcab",
                    "abandonedarmcab",
                }
            ),
            "0.015",
        ),
    ),
    "flamerunique": (
        (frozenset({"wreckstoragecab", "abandonedstoragecab"}), "0.015"),
        (frozenset({"wreckarmcab"}), "0.015"),
    ),
}

# Single retool table for both vanilla (4) and MUW (23) targets (27 total).
# Value is None when the item's own <Deconstruct> supplies the parts, or the
# closest vanilla item identifier when the target has no <Deconstruct> element.
RETOOL_TARGETS: dict[str, str | None] = {
    # Vanilla (4)
    "shotgununique": None,
    "smgunique": None,
    "divingknifeunique": None,
    "grenadelauncher": None,
    # MUW ranged (18)
    "frogsderringer": None,
    "frogsrhinounique": None,
    "frogsviperunique": None,
    "frogsmilitaryassaultrifle": None,
    "frogssingleactionrevolver": None,
    "frogsniperrifle": "rifle",  # Mabuguren
    "frogsbullpupassaultrifle": None,
    "frogscompactautoshotgun": None,
    "frogspirahna": None,
    "frogssmallboreunique": None,
    "frogshadessmg": "smg",  # Hades Lens
    "frogsheavynucleargun": None,
    "frogssteadyhmg": "hmg",  # Hammerhead
    "frogsbigscrapcannon": "scrapcannon",  # Antique Cannon
    "frogshornrevolver": "revolver",  # Hornvolver
    "frogshandheldgrenadelauncher": "grenadelauncher",  # Happy Tube
    "frogssnubnosehandcannon": None,
    "frogstasershotgun": "stungun",  # Model 7
    # MUW melee (5)
    "frogslongdivingknife": None,
    "frogskatana": None,
    "frogsstabbingknife": "divingknife",  # Fang of the Tiger
    "frogsacidicdivingknife": "divingknife",  # Chemical Diving Knife
    "frogspyschoknife": None,
}

# A fabricator has 5 input slots and the weapon itself takes one of them.
FABRICATOR_INPUT_SLOTS = 5

# Scrap outputs left out of a retool recipe so that it fits the input slots.
DROPPED_PARTS: dict[str, frozenset[str]] = {
    "frogsheavynucleargun": frozenset({"lead"}),
}

MODDIR_RE = re.compile(re.escape("%ModDir%"), re.IGNORECASE)
WORKSHOP_ID_RE = re.compile(r"^[0-9]+$")


class BuildError(Exception):
    """Raised when source or game data does not fit what the build expects."""


@dataclass(frozen=True)
class SourceFile:
    """One item XML file from a game content package list."""

    path: Path
    rel_dir: str
    rel_out: str
    dlc_name: str | None


def parse_xml(path: Path) -> ET.Element:
    """Parse the XML file at `path`, naming the file when it is malformed."""
    try:
        return ET.parse(path).getroot()
    except ET.ParseError as err:
        raise BuildError(f"{path}: cannot parse: {err}") from err


def literal(text: str) -> Callable[[re.Match[str]], str]:
    """Return a re.sub replacement inserting `text` verbatim."""
    return lambda _: text


def attr_key(el: ET.Element, name: str) -> str | None:
    """Return the element's own spelling of attribute `name` (case-insensitive)."""
    lowered = name.lower()
    return next((k for k in el.attrib if k.lower() == lowered), None)


def attr(el: ET.Element, name: str) -> str | None:
    """Return the value of attribute `name` (case-insensitive), or None."""
    key = attr_key(el, name)
    return None if key is None else el.attrib[key]


def split_csv(value: str | None) -> list[str]:
    """Split a comma-separated attribute into lowercased, trimmed non-empty tokens."""
    return [t.strip().lower() for t in (value or "").split(",") if t.strip()]


def item_files(root: ET.Element) -> list[str]:
    """Return the `file` of every <Item> entry in a content package list."""
    files = []
    for entry in root:
        if isinstance(entry.tag, str) and entry.tag.lower() == "item":
            file = attr(entry, "file")
            if file:
                files.append(file)
    return files


def _rel_out(prefix: str, package_dir: Path, path: Path) -> str:
    try:
        rel = path.relative_to(package_dir).as_posix()
    except ValueError as err:
        raise BuildError(f"{path} is outside its package folder {package_dir}") from err
    if rel.lower().startswith("content/"):
        rel = rel[len("content/") :]
    return f"Items/{prefix}/{rel}"


def package_files(game_dir: Path) -> list[SourceFile]:
    """List item XML files in load order: vanilla first, then each DLC by folder name."""
    vanilla_path = game_dir / "Content" / "ContentPackages" / "Vanilla.xml"
    if not vanilla_path.is_file():
        raise BuildError(f"Vanilla.xml not found at {vanilla_path}")
    vanilla = parse_xml(vanilla_path)
    sources: list[SourceFile] = []
    for f in item_files(vanilla):
        path = game_dir / f
        rel_dir = Path(f).parent.as_posix()
        sources.append(SourceFile(path, rel_dir, _rel_out("Vanilla", game_dir, path), None))

    dlc_root = game_dir / "DLC"
    if dlc_root.is_dir():
        for filelist in sorted(dlc_root.glob("*/filelist.xml")):
            dlc_dir = filelist.parent
            root = parse_xml(filelist)
            name = (attr(root, "name") or "").strip()
            if not name:
                raise BuildError(f"{filelist} has no package name")
            prefix = re.sub(r"[^A-Za-z0-9]+", "", dlc_dir.name) or "DLC"
            for f in item_files(root):
                resolved = Path(MODDIR_RE.sub(literal(dlc_dir.as_posix()), f))
                if not resolved.is_absolute():
                    resolved = game_dir / resolved
                try:
                    rel_dir = resolved.parent.relative_to(dlc_dir).as_posix()
                except ValueError:
                    rel_dir = resolved.parent.relative_to(game_dir).as_posix()
                sources.append(
                    SourceFile(resolved, rel_dir, _rel_out(prefix, dlc_dir, resolved), name)
                )
    return sources


def top_level_items(root: ET.Element) -> Iterator[tuple[str, ET.Element]]:
    """Yield (lowercased_identifier, element) for items under root or <Override>."""
    for child in root:
        if not isinstance(child.tag, str):
            continue
        if child.tag.lower() == "override":
            yield from top_level_items(child)
            continue
        ident = attr(child, "identifier")
        if ident and ident.strip():
            yield ident.strip().lower(), child


def load_game_items(game_dir: Path) -> dict[str, tuple[SourceFile, ET.Element]]:
    """Load effective item definitions from the game in load order (later wins)."""
    found: dict[str, tuple[SourceFile, ET.Element]] = {}
    for source in package_files(game_dir):
        root = parse_xml(source.path)
        for ident, el in top_level_items(root):
            found[ident] = (source, el)
    return found


def game_version(game_dir: Path) -> str:
    """Return the gameversion of the installed Vanilla package."""
    vanilla = parse_xml(game_dir / "Content" / "ContentPackages" / "Vanilla.xml")
    version = attr(vanilla, "gameversion") or ""
    if not version:
        raise BuildError("Vanilla.xml has no gameversion")
    return version


def deconstruct_parts(el: ET.Element) -> list[tuple[str, int]]:
    """Extract ordered, aggregated (identifier, amount) pairs from <Deconstruct>."""
    totals: dict[str, int] = {}
    order: list[str] = []
    for child in el:
        if not isinstance(child.tag, str) or child.tag.lower() != "deconstruct":
            continue
        for item_el in child:
            if not isinstance(item_el.tag, str):
                continue
            ident = (attr(item_el, "identifier") or "").strip()
            if not ident:
                continue
            raw_amt = attr(item_el, "amount")
            try:
                amount = int(raw_amt) if raw_amt is not None else 1
            except ValueError as err:
                raise BuildError(f"invalid Deconstruct amount {raw_amt!r} on {ident}") from err
            if amount <= 0:
                continue
            key = ident.lower()
            if key not in totals:
                order.append(ident)
                totals[key] = 0
            totals[key] += amount
    return [(orig, totals[orig.lower()]) for orig in order]


def rewrite_bare_textures(el: ET.Element, source: SourceFile) -> int:
    """Resolve bare texture filenames and DLC %ModDir% references on a copied item.

    Barotrauma resolves bare filenames (e.g. texture="weapons_new.png") relative to the
    XML file's folder. When a vanilla item is overridden from a mod folder, prefix its
    original directory so the texture still resolves from the mod folder.
    """
    rewrites = 0
    if source.dlc_name is not None:
        dlc_prefix = f"%ModDir:{source.dlc_name}%"
        for node in el.iter():
            for key, value in list(node.attrib.items()):
                new, count = MODDIR_RE.subn(literal(dlc_prefix), value)
                if count:
                    node.attrib[key] = new
                    rewrites += count
        bare_base = f"{dlc_prefix}/{source.rel_dir}" if source.rel_dir != "." else dlc_prefix
    else:
        bare_base = source.rel_dir

    for node in el.iter():
        for key, value in list(node.attrib.items()):
            if key.lower() != "texture":
                continue
            stripped = value.strip()
            if not stripped:
                continue
            if "/" in stripped or "\\" in stripped or stripped.lower().startswith("%moddir"):
                continue
            node.attrib[key] = f"{bare_base}/{stripped}" if bare_base and bare_base != "." else stripped
            rewrites += 1
    return rewrites


def apply_spawn_rules(el: ET.Element, ident: str) -> int:
    """Apply SPAWN_RULES for `ident` onto matching current vanilla PreferredContainers."""
    rules = SPAWN_RULES.get(ident.lower(), ())
    if not rules:
        return 0
    containers = [
        c
        for c in el
        if isinstance(c.tag, str)
        and c.tag.lower() == "preferredcontainer"
        and attr_key(c, "spawnprobability") is not None
    ]
    used: set[int] = set()
    changed = 0
    for req_secondary, new_prob in rules:
        matches = [
            (idx, pc)
            for idx, pc in enumerate(containers)
            if req_secondary.issubset(set(split_csv(attr(pc, "secondary"))))
        ]
        if len(matches) != 1:
            raise BuildError(
                f"{ident}: spawn rule for {sorted(req_secondary)} matched "
                f"{len(matches)} PreferredContainer entries (expected 1)"
            )
        idx, pc = matches[0]
        if idx in used:
            raise BuildError(f"{ident}: duplicate spawn rule match on PreferredContainer #{idx}")
        used.add(idx)
        prob_key = attr_key(pc, "spawnprobability")
        assert prob_key is not None
        pc.attrib[prob_key] = new_prob
        changed += 1
    return changed


def add_retool_recipe(
    el: ET.Element,
    fallback_parts: Mapping[str, list[tuple[str, int]]],
    retool_targets: Mapping[str, str | None] = RETOOL_TARGETS,
) -> list[tuple[str, int]]:
    """Append the retool <Fabricate> recipe to `el` in place and return its parts.

    Used by both vanilla overrides and MUW items (one table, one code path).
    Raises BuildError if the item has category Material, already has a Fabricate
    recipe, or resolves to no parts.
    """
    raw_ident = (attr(el, "identifier") or "").strip()
    ident = raw_ident.lower()
    if ident not in retool_targets:
        raise BuildError(f"{raw_ident or '<unnamed>'}: not in retool targets")

    categories = set(split_csv(attr(el, "category")))
    if "material" in categories:
        raise BuildError(
            f"{raw_ident}: retool target has category Material "
            "(Mechanic talent could refund the weapon)"
        )

    if any(isinstance(c.tag, str) and c.tag.lower() == "fabricate" for c in el):
        raise BuildError(f"{raw_ident}: already has a <Fabricate> recipe")

    fallback_id = retool_targets[ident]
    own_parts = deconstruct_parts(el)
    if fallback_id is None:
        parts = own_parts
    else:
        if own_parts:
            raise BuildError(
                f"{raw_ident}: has its own <Deconstruct> despite fallback {fallback_id!r}"
            )
        parts = list(fallback_parts.get(fallback_id.lower(), ()))

    dropped = DROPPED_PARTS.get(ident, frozenset())
    parts = [(part_id, amount) for part_id, amount in parts if part_id.lower() not in dropped]

    if not parts:
        raise BuildError(f"{raw_ident}: retool target has no parts")
    if len(parts) + 1 > FABRICATOR_INPUT_SLOTS:
        raise BuildError(
            f"{raw_ident}: {len(parts) + 1} ingredients do not fit "
            f"{FABRICATOR_INPUT_SLOTS} fabricator input slots"
        )

    fab = ET.SubElement(
        el,
        "Fabricate",
        {"suitablefabricators": "fabricator", "requiredtime": RETOOL_TIME},
    )
    ET.SubElement(
        fab,
        "RequiredSkill",
        {"identifier": RETOOL_SKILL, "level": RETOOL_SKILL_LEVEL},
    )
    ET.SubElement(
        fab,
        "RequiredItem",
        {
            "identifier": raw_ident,
            "usecondition": "false",
            "mincondition": "0.0",
            "maxcondition": "1.0",
        },
    )
    for part_id, amount in parts:
        attrib = {"identifier": part_id}
        if amount != 1:
            attrib["amount"] = str(amount)
        ET.SubElement(fab, "RequiredItem", attrib)
    return parts


def write_xml(root: ET.Element, path: Path) -> None:
    """Write `root` as indented UTF-8 XML (no BOM) with LF line endings."""
    ET.indent(root, space="  ")
    path.parent.mkdir(parents=True, exist_ok=True)
    data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    path.write_bytes(data.replace(b"\r\n", b"\n") + b"\n")


def copy_lf_text(src: Path, dest: Path) -> None:
    """Copy a UTF-8 text/XML file to `dest`, ensuring no BOM and LF endings."""
    try:
        text = src.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    except UnicodeDecodeError as err:
        raise BuildError(f"{src}: not valid UTF-8: {err}") from err
    if not text.endswith("\n"):
        text += "\n"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(text.encode("utf-8"))


def check_packaged_files(package_dir: Path) -> None:
    """Fail when packaged XML names a `%ModDir%/` file the package does not hold."""
    missing: set[str] = set()
    for xml_path in package_dir.rglob("*.xml"):
        for el in parse_xml(xml_path).iter():
            for value in el.attrib.values():
                match = MODDIR_RE.match(value)
                if match and value[match.end() :].startswith("/"):
                    rel = value[match.end() + 1 :]
                    if not (package_dir / rel).is_file():
                        missing.add(rel)
    if missing:
        raise BuildError(
            f"{len(missing)} file(s) named by the package are missing "
            f"(check the assets folder): {', '.join(sorted(missing)[:5])}"
        )


def read_workshop_id(src_dir: Path) -> str | None:
    """Return the numeric Steam Workshop ID from optional src/workshop_id.txt."""
    path = src_dir / "workshop_id.txt"
    if not path.exists():
        return None
    if not path.is_file():
        raise BuildError(f"{path} is not a file")
    try:
        raw = path.read_text(encoding="utf-8-sig").strip()
    except UnicodeDecodeError as err:
        raise BuildError(f"{path}: not valid UTF-8: {err}") from err
    if not WORKSHOP_ID_RE.fullmatch(raw):
        raise BuildError(
            f"invalid workshop ID in {path}: {raw!r} (expected digits only)"
        )
    return raw


def _retry_writable(func: Callable[[str], object], path: str, _exc: BaseException) -> None:
    """rmtree error handler: clear the read-only bit, then retry once."""
    os.chmod(path, stat.S_IWRITE)
    func(path)


def remove_old_package(old_dir: Path) -> str | None:
    """Delete the replaced package; return a warning when it cannot be removed."""
    try:
        shutil.rmtree(old_dir, onexc=_retry_writable)
    except OSError as err:
        return (
            "warning: the new package is installed, but the old copy could not be removed. "
            f"Delete {old_dir} yourself ({err})"
        )
    return None


def validate_out_dir(
    out_dir: Path,
    game_dir: Path,
    src_dir: Path,
    assets_dir: Path,
) -> tuple[Path, str | None]:
    """Validate --out is safe to write/replace; return (resolved_out, existing_workshop_id)."""
    if (out_dir.is_symlink() or out_dir.exists()) and not out_dir.is_dir():
        raise BuildError(f"refusing --out {out_dir}: target is not a directory")
    out = out_dir.resolve()
    if out.exists() and not out.is_dir():
        raise BuildError(f"refusing --out {out_dir}: target is not a directory")

    repo = REPO_DIR.resolve()
    game = game_dir.resolve()
    src = src_dir.resolve()
    assets = assets_dir.resolve()
    repo_src = DEFAULT_SRC.resolve()
    repo_assets = DEFAULT_ASSETS.resolve()

    for label, target in (
        ("repository root", repo),
        ("game directory", game),
        ("src directory", src),
        ("assets directory", assets),
        ("repository src directory", repo_src),
        ("repository assets directory", repo_assets),
    ):
        if target.is_relative_to(out):
            raise BuildError(
                f"refusing --out {out_dir}: cannot target or contain {label} ({target})"
            )

    for label, forbidden in (
        ("src directory", src),
        ("assets directory", assets),
        ("repository src directory", repo_src),
        ("repository assets directory", repo_assets),
        ("game Content directory", game / "Content"),
        ("game DLC directory", game / "DLC"),
    ):
        if out.is_relative_to(forbidden):
            raise BuildError(
                f"refusing --out {out_dir}: cannot write inside {label} ({forbidden})"
            )

    if out == (game / "LocalMods").resolve():
        raise BuildError(
            f"refusing --out {out_dir}: cannot replace the LocalMods folder; "
            "name a package folder inside it"
        )
    if out.is_dir() and any((child / "filelist.xml").is_file() for child in out.iterdir()):
        raise BuildError(f"refusing --out {out_dir}: it holds other mod packages")

    existing_wid: str | None = None
    if out.exists() and any(out.iterdir()):
        filelist_path = out / "filelist.xml"
        if not filelist_path.is_file():
            raise BuildError(
                f"refusing --out {out_dir}: non-empty directory has no filelist.xml"
            )
        try:
            existing_root = ET.parse(filelist_path).getroot()
        except (OSError, ET.ParseError) as err:
            raise BuildError(
                f"refusing --out {out_dir}: cannot parse existing filelist.xml: {err}"
            ) from err
        existing_name = attr(existing_root, "name")
        if existing_root.tag.lower() != "contentpackage" or existing_name != MOD_NAME:
            raise BuildError(
                f"refusing --out {out_dir}: existing filelist.xml is for "
                f"{existing_name!r}, not {MOD_NAME!r}"
            )
        raw_wid = (attr(existing_root, "steamworkshopid") or "").strip()
        if raw_wid:
            existing_wid = raw_wid
    return out, existing_wid


def build(
    game_dir: Path,
    out_dir: Path = DEFAULT_OUT,
    src_dir: Path = DEFAULT_SRC,
    assets_dir: Path = DEFAULT_ASSETS,
    retool_targets: Mapping[str, str | None] = RETOOL_TARGETS,
) -> list[str]:
    """Build the full content package into `out_dir` and return summary lines."""
    out_resolved, existing_wid = validate_out_dir(out_dir, game_dir, src_dir, assets_dir)
    workshop_id = read_workshop_id(src_dir)
    if existing_wid is not None and existing_wid != workshop_id:
        if workshop_id is None:
            raise BuildError(
                f"{out_resolved / 'filelist.xml'} has steamworkshopid={existing_wid!r}, "
                f"which this build would drop; record {existing_wid} in src/workshop_id.txt"
            )
        raise BuildError(
            f"{out_resolved / 'filelist.xml'} has steamworkshopid={existing_wid!r}, "
            f"which this build would change to {workshop_id!r}; update src/workshop_id.txt"
        )

    game = load_game_items(game_dir)
    version = game_version(game_dir)

    # Gather current vanilla Deconstruct outputs for every fallback reference item.
    fallback_ids = {v.lower() for v in retool_targets.values() if v is not None}
    fallback_parts: dict[str, list[tuple[str, int]]] = {}
    for ref_id in sorted(fallback_ids):
        if ref_id not in game:
            raise BuildError(f"fallback vanilla item {ref_id!r} not found in game")
        parts = deconstruct_parts(game[ref_id][1])
        if not parts:
            raise BuildError(f"fallback vanilla item {ref_id!r} has no Deconstruct outputs")
        fallback_parts[ref_id] = parts

    summary: list[str] = []
    retooled: set[str] = set()

    # 1. Generate vanilla overrides from current game definitions.
    by_file: dict[str, list[ET.Element]] = {}
    for ident in VANILLA_OVERRIDES:
        if ident not in game:
            raise BuildError(f"vanilla override target {ident!r} not found in game")
        source, orig = game[ident]
        el = copy.deepcopy(orig)
        notes: list[str] = []
        tex_rewrites = rewrite_bare_textures(el, source)
        if tex_rewrites:
            notes.append(f"textures x{tex_rewrites}")
        spawn_changes = apply_spawn_rules(el, ident)
        if spawn_changes:
            notes.append(f"spawn x{spawn_changes}")
        if ident in retool_targets:
            parts = add_retool_recipe(el, fallback_parts, retool_targets)
            retooled.add(ident)
            notes.append(f"retool ({len(parts)} parts)")
        by_file.setdefault(source.rel_out, []).append(el)
        summary.append(f"vanilla {ident} -> {source.rel_out} [{', '.join(notes)}]")

    # 2. Load ported MUW items and apply the same retool recipe code path.
    frogweps_src = src_dir / "frogweps.xml"
    if not frogweps_src.is_file():
        raise BuildError(f"missing {frogweps_src}")
    muw_root = parse_xml(frogweps_src)
    muw_count = 0
    for ident, el in top_level_items(muw_root):
        muw_count += 1
        if ident in retool_targets:
            parts = add_retool_recipe(el, fallback_parts, retool_targets)
            retooled.add(ident)
            summary.append(f"muw     {ident} [retool ({len(parts)} parts)]")

    missing_targets = sorted(set(retool_targets) - retooled)
    if missing_targets:
        raise BuildError(f"retool targets not found in vanilla or MUW: {missing_targets}")

    # 3. Write complete package into a staging folder next to --out, then swap.
    out_resolved.parent.mkdir(parents=True, exist_ok=True)
    staging_dir = Path(
        tempfile.mkdtemp(prefix=f".{out_resolved.name}.staging-", dir=out_resolved.parent)
    )
    try:
        override_rels: list[str] = []
        for rel_out, elements in by_file.items():
            root = ET.Element("Items")
            ET.SubElement(root, "Override").extend(elements)
            write_xml(root, staging_dir / rel_out)
            override_rels.append(rel_out)

        write_xml(muw_root, staging_dir / "frogweps.xml")
        copy_lf_text(src_dir / "particles.xml", staging_dir / "particles.xml")
        copy_lf_text(
            src_dir / "Localization" / "Russian.xml",
            staging_dir / "Localization" / "Russian.xml",
        )

        asset_count = 0
        if assets_dir.is_dir():
            for asset in sorted(assets_dir.rglob("*")):
                if not asset.is_file():
                    continue
                rel = asset.relative_to(assets_dir)
                dest = staging_dir / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(asset, dest)
                asset_count += 1

        # 4. Write filelist.xml.
        package_attrs = {
            "name": MOD_NAME,
            "modversion": MOD_VERSION,
            "corepackage": "false",
            "gameversion": version,
            "altnames": ALT_NAMES,
        }
        if workshop_id is not None:
            package_attrs["steamworkshopid"] = workshop_id
        package = ET.Element("contentpackage", package_attrs)
        for rel_out in override_rels:
            ET.SubElement(package, "Item", {"file": f"%ModDir%/{rel_out}"})
        ET.SubElement(package, "Item", {"file": "%ModDir%/frogweps.xml"})
        ET.SubElement(package, "Particles", {"file": "%ModDir%/particles.xml"})
        ET.SubElement(package, "Text", {"file": "%ModDir%/Localization/Russian.xml"})
        write_xml(package, staging_dir / "filelist.xml")
        check_packaged_files(staging_dir)
    except BaseException:
        shutil.rmtree(staging_dir, ignore_errors=True)
        raise

    backup_dir: Path | None = None
    moved_old = False
    try:
        if out_resolved.exists():
            backup_dir = out_resolved.parent / f".{out_resolved.name}.old-{uuid.uuid4().hex}"
            out_resolved.rename(backup_dir)
            moved_old = True
        staging_dir.rename(out_resolved)
    except BaseException:
        if moved_old and backup_dir is not None and not out_resolved.exists() and backup_dir.exists():
            try:
                backup_dir.rename(out_resolved)
            except OSError:
                pass
        if staging_dir.exists():
            shutil.rmtree(staging_dir, ignore_errors=True)
        raise

    if backup_dir is not None:
        warning = remove_old_package(backup_dir)
        if warning is not None:
            summary.append(warning)

    summary.append(
        f"Wrote {len(VANILLA_OVERRIDES)} vanilla overrides, {muw_count} MUW items "
        f"({len(retooled)} retool recipes), and {asset_count} assets to {out_dir} "
        f"(gameversion {version})"
    )
    return summary


def main(argv: list[str] | None = None) -> int:
    """Parse CLI arguments, build the package, and return exit code."""
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("game_dir", type=Path, help="Barotrauma install directory")
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_OUT,
        help=f"output package folder (default: {DEFAULT_OUT})",
    )
    args = parser.parse_args(argv)
    try:
        lines = build(args.game_dir, args.out)
    except (BuildError, OSError, UnicodeDecodeError, ET.ParseError) as err:
        print(f"error: {err}", file=sys.stderr)
        return 1
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
