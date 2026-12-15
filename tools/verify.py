"""Verify a built More Unique Weapons Retooled package against the installed game.

The game side is re-derived independently here without importing tools/build.py so a
bug in the build cannot also pass verification.

Usage: python -I tools/verify.py "<Barotrauma install dir>" [--out DIR]
       [--no-staleness]
"""

from __future__ import annotations

import argparse
import math
import os
import re
import stat
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections.abc import Iterator, Mapping, Set as AbstractSet
from pathlib import Path

REPO_DIR = Path(__file__).resolve().parent.parent
BUILD_SCRIPT = REPO_DIR / "tools" / "build.py"
DEFAULT_OUT = REPO_DIR / "build" / "MUWR"
DEFAULT_SRC = REPO_DIR / "src"
DEFAULT_UPSTREAM_IDS = REPO_DIR / "tools" / "upstream_ids.txt"

EXPECTED_NAME = "More Unique Weapons Retooled - H&H Updated"
EXPECTED_VERSION = "1.0.0"
EXPECTED_ALT_NAMES = "Weapons Retooled,More Unique Weapons (v1.1) [ENRU],Unique Weapon Spawn Adjustments"

VANILLA_OVERRIDES: tuple[str, ...] = (
    "shotgununique",
    "smgunique",
    "divingknifeunique",
    "grenadelauncher",
    "spearunique",
    "flamerunique",
)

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
    "frogsniperrifle": "rifle",
    "frogsbullpupassaultrifle": None,
    "frogscompactautoshotgun": None,
    "frogspirahna": None,
    "frogssmallboreunique": None,
    "frogshadessmg": "smg",
    "frogsheavynucleargun": None,
    "frogssteadyhmg": "hmg",
    "frogsbigscrapcannon": "scrapcannon",
    "frogshornrevolver": "revolver",
    "frogshandheldgrenadelauncher": "grenadelauncher",
    "frogssnubnosehandcannon": None,
    "frogstasershotgun": "stungun",
    # MUW melee (5)
    "frogslongdivingknife": None,
    "frogskatana": None,
    "frogsstabbingknife": "divingknife",
    "frogsacidicdivingknife": "divingknife",
    "frogspyschoknife": None,
}

# Quality.StatType (lowercased) -> set of item component tags that honor it.
# None means Item.cs honors it on any item (Condition).
QUALITY_STAT_COMPONENTS: dict[str, frozenset[str] | None] = {
    "condition": None,
    # Turrets ignore both: only RangedWeapon.cs reads them.
    "firepowermultiplier": frozenset({"rangedweapon"}),
    "firingratemultiplier": frozenset({"rangedweapon"}),
    # A RangedWeapon also honors these when it launches explosive ammo (checked separately).
    "explosionradius": frozenset({"projectile", "throwable"}),
    "explosiondamage": frozenset({"projectile", "throwable"}),
    "strikingpowermultiplier": frozenset({"meleeweapon"}),
    "strikingspeedmultiplier": frozenset({"meleeweapon"}),
    # Read from the item being repaired (Repairable.cs), not from the tool.
    "repairspeed": frozenset({"repairable"}),
    "repairtoolstructurerepairmultiplier": frozenset({"repairtool"}),
    "repairtoolstructuredamagemultiplier": frozenset({"repairtool"}),
    "repairtooldeattachtimemultiplier": frozenset({"repairtool"}),
}

# Ammo whose explosion is scaled by the launcher's quality.
EXPLOSIVE_AMMO: frozenset[str] = frozenset({"grenade"})

# A fabricator has 5 input slots.
FABRICATOR_INPUT_SLOTS = 5

# Scrap outputs deliberately left out of a retool recipe so that it fits the slots.
DROPPED_PARTS: dict[str, frozenset[str]] = {
    "frogsheavynucleargun": frozenset({"lead"}),
}

ALLOWED_NON_RETOOL_FABRICATE: frozenset[str] = frozenset(
    {"frogsshockriotshield", "frogsslapglove"}
)

MODDIR_RE = re.compile(r"%moddir%", re.IGNORECASE)
WORKSHOP_ID_RE = re.compile(r"^[0-9]+$")
Canon = tuple[str, tuple[tuple[str, str], ...], str, str, tuple["Canon", ...]]


def low(el: ET.Element) -> dict[str, str]:
    """Return lowercased attribute names with trimmed values."""
    return {k.lower(): v.strip() for k, v in el.attrib.items()}


def split_csv(value: str | None) -> list[str]:
    """Split a comma-separated attribute into lowercased, trimmed non-empty tokens."""
    return [t.strip().lower() for t in (value or "").split(",") if t.strip()]


def canonical(el: ET.Element, with_tail: bool = False) -> Canon:
    """Return a comparable canonical form: lowercased names, trimmed values and text."""
    attrs = tuple(sorted(low(el).items()))
    text = (el.text or "").strip()
    tail = (el.tail or "").strip() if with_tail else ""
    kids = tuple(canonical(c, True) for c in el if isinstance(c.tag, str))
    return (el.tag.lower(), attrs, text, tail, kids)


def listed_entries(root: ET.Element) -> list[tuple[str, str]]:
    """Return (lowercased_tag, file_attr) for every package entry in filelist.xml."""
    out = []
    for e in root:
        if isinstance(e.tag, str):
            f = low(e).get("file", "")
            if f:
                out.append((e.tag.lower(), f))
    return out


def game_files(game_dir: Path) -> list[tuple[Path, str, str | None]]:
    """Return (path, rel_dir, dlc_name) for every item file in game load order."""
    vanilla = ET.parse(game_dir / "Content" / "ContentPackages" / "Vanilla.xml").getroot()
    files: list[tuple[Path, str, str | None]] = []
    for tag, f in listed_entries(vanilla):
        if tag == "item":
            files.append((game_dir / f, Path(f).parent.as_posix(), None))
    dlc_root = game_dir / "DLC"
    if dlc_root.is_dir():
        for filelist in sorted(dlc_root.glob("*/filelist.xml")):
            dlc_dir = filelist.parent
            root = ET.parse(filelist).getroot()
            name = low(root).get("name", "")
            for tag, f in listed_entries(root):
                if tag != "item":
                    continue
                match = MODDIR_RE.match(f)
                if match:
                    rel = f[match.end() :].lstrip("/")
                    path = dlc_dir / rel
                    rel_dir = Path(rel).parent.as_posix()
                else:
                    path = game_dir / f
                    rel_dir = Path(f).parent.as_posix()
                files.append((path, rel_dir, name))
    return files


def items_under(root: ET.Element) -> Iterator[tuple[str, ET.Element]]:
    """Yield (lowercased_identifier, element) for items under root or <Override>."""
    for child in root:
        if not isinstance(child.tag, str):
            continue
        if child.tag.lower() == "override":
            yield from items_under(child)
        elif "identifier" in low(child):
            ident = low(child)["identifier"]
            if ident:
                yield ident.lower(), child


def load_game_items(game_dir: Path) -> dict[str, tuple[ET.Element, str, str | None]]:
    """Return effective game items: ident -> (element, rel_dir, dlc_name)."""
    found: dict[str, tuple[ET.Element, str, str | None]] = {}
    for path, rel_dir, dlc in game_files(game_dir):
        for ident, el in items_under(ET.parse(path).getroot()):
            found[ident] = (el, rel_dir, dlc)
    return found


def deconstruct_map(el: ET.Element) -> dict[str, int]:
    """Return {lowercased_identifier: total_amount} of <Deconstruct> outputs."""
    out: dict[str, int] = {}
    for child in el:
        if not isinstance(child.tag, str) or child.tag.lower() != "deconstruct":
            continue
        for sub in child:
            if not isinstance(sub.tag, str):
                continue
            attrs = low(sub)
            ident = attrs.get("identifier", "").lower()
            if not ident:
                continue
            amt = int(attrs.get("amount", "1"))
            if amt > 0:
                out[ident] = out.get(ident, 0) + amt
    return out


def expected_override_canon(
    ident: str,
    source_el: ET.Element,
    rel_dir: str,
    dlc_name: str | None,
) -> tuple[Canon, list[str]]:
    """Return (canonical game item with allowed delta (a) and bare texture fix, errors)."""
    errors: list[str] = []
    bare_base = (
        (f"%ModDir:{dlc_name}%/{rel_dir}" if rel_dir != "." else f"%ModDir:{dlc_name}%")
        if dlc_name is not None
        else rel_dir
    )

    def rewrite_node(node: Canon) -> Canon:
        tag, attrs, text, tail, kids = node
        new_attrs = []
        for k, v in attrs:
            if dlc_name is not None:
                v = MODDIR_RE.sub(lambda _: f"%ModDir:{dlc_name}%", v)
            if k == "texture" and v and "/" not in v and "\\" not in v and not v.lower().startswith("%moddir"):
                v = f"{bare_base}/{v}" if bare_base and bare_base != "." else v
            new_attrs.append((k, v))
        return (tag, tuple(new_attrs), text, tail, tuple(rewrite_node(k) for k in kids))

    root_canon = rewrite_node(canonical(source_el))
    rules = SPAWN_RULES.get(ident, ())
    if not rules:
        return root_canon, errors

    tag, attrs, text, tail, kids = root_canon
    kids_list = list(kids)
    for req_secondary, new_prob in rules:
        matches = []
        for idx, kid in enumerate(kids_list):
            if kid[0] != "preferredcontainer":
                continue
            ka = dict(kid[1])
            if "spawnprobability" not in ka:
                continue
            sec = set(split_csv(ka.get("secondary")))
            if req_secondary.issubset(sec):
                matches.append(idx)
        if len(matches) != 1:
            errors.append(
                f"{ident}: spawn rule {sorted(req_secondary)} matched {len(matches)} "
                f"game PreferredContainers (expected 1)"
            )
            continue
        idx = matches[0]
        kt, ka_tuple, ktxt, ktail, kkids = kids_list[idx]
        ka_dict = dict(ka_tuple)
        ka_dict["spawnprobability"] = new_prob
        kids_list[idx] = (kt, tuple(sorted(ka_dict.items())), ktxt, ktail, kkids)
    return (tag, attrs, text, tail, tuple(kids_list)), errors


def check_override_structure(root: ET.Element) -> tuple[list[tuple[str, ET.Element]], list[str]]:
    """Verify an override file is <Items><Override>items...</Override></Items>."""
    problems: list[str] = []
    kids = [c for c in root if isinstance(c.tag, str)]
    if root.tag.lower() != "items" or (root.text or "").strip():
        problems.append(f"root is <{root.tag}> with text {root.text!r}, not bare <Items>")
    if len(kids) != 1 or kids[0].tag.lower() != "override":
        problems.append(f"root holds {[c.tag for c in kids]}, not one <Override>")
    items: list[tuple[str, ET.Element]] = []
    for ov in kids:
        if (ov.text or "").strip() or (ov.tail or "").strip():
            problems.append(f"text around or inside <{ov.tag}>")
        if ov.tag.lower() != "override":
            continue
        for child in ov:
            if not isinstance(child.tag, str):
                continue
            ident = low(child).get("identifier", "")
            if child.tag.lower() == "override" or not ident:
                problems.append(f"<{child.tag}> without an identifier in <Override>")
            else:
                items.append((ident.lower(), child))
            if (child.tail or "").strip():
                problems.append(f"text after <{child.tag}> in <Override>")
    return items, problems


def check_retool_target(
    ident: str,
    el: ET.Element,
    expected_parts: Mapping[str, int],
    has_fallback: bool,
) -> list[str]:
    """Validate retool recipe, category, and quality stats for one retool target."""
    failures: list[str] = []

    # 1. Category Material check (Mechanic talent could refund the weapon itself).
    cats = set(split_csv(low(el).get("category")))
    if "material" in cats:
        failures.append(f"{ident}: retool target has category Material")

    # 2. Quality stats must exist and be honored by the item's components.
    comps = {c.tag.lower() for c in el if isinstance(c.tag, str)}
    launches_explosives = "rangedweapon" in comps and any(
        isinstance(n.tag, str)
        and n.tag.lower() == "containable"
        and EXPLOSIVE_AMMO & set(split_csv(low(n).get("items")))
        for n in el.iter()
    )
    quality_stats: list[tuple[str, str]] = []
    for q in el:
        if isinstance(q.tag, str) and q.tag.lower() == "quality":
            for qs in q:
                if isinstance(qs.tag, str) and qs.tag.lower() in ("qualitystat", "stattype", "statvalue"):
                    qsa = low(qs)
                    quality_stats.append((qsa.get("stattype", "").lower(), qsa.get("value", "")))
    if not quality_stats:
        failures.append(f"{ident}: retool target has no <QualityStat>")
    for st, raw_val in quality_stats:
        try:
            val = float(raw_val)
        except ValueError:
            failures.append(f"{ident}: QualityStat {st!r} value {raw_val!r} is not a number")
        else:
            if not math.isfinite(val) or val <= 0:
                failures.append(
                    f"{ident}: QualityStat {st!r} value {raw_val!r} must be finite and > 0"
                )
        if st not in QUALITY_STAT_COMPONENTS:
            failures.append(f"{ident}: unknown QualityStat {st!r}")
            continue
        allowed_comps = QUALITY_STAT_COMPONENTS[st]
        if allowed_comps is None:
            continue
        if st in ("explosionradius", "explosiondamage") and launches_explosives:
            continue
        if not (comps & allowed_comps):
            failures.append(
                f"{ident}: QualityStat {st!r} is ignored by components {sorted(comps)}"
            )

    # 3. Fallback items must NOT have a Deconstruct element added.
    if has_fallback and any(
        isinstance(c.tag, str) and c.tag.lower() == "deconstruct" for c in el
    ):
        failures.append(f"{ident}: unexpected <Deconstruct> added to fallback target")

    # 4. Retool <Fabricate> recipe check.
    fabs = [c for c in el if isinstance(c.tag, str) and c.tag.lower() == "fabricate"]
    if len(fabs) != 1:
        failures.append(f"{ident}: expected 1 retool <Fabricate>, found {len(fabs)}")
        return failures

    fab = fabs[0]
    fa = low(fab)
    if fa.get("suitablefabricators", "").lower() != "fabricator":
        failures.append(f"{ident}: suitablefabricators is {fa.get('suitablefabricators')!r}, not 'fabricator'")
    if fa.get("requiredtime") != "20":
        failures.append(f"{ident}: requiredtime is {fa.get('requiredtime')!r}, not '20'")
    if "requiresrecipe" in fa:
        failures.append(f"{ident}: retool recipe must not set requiresrecipe")
    if fa.get("amount", "1") != "1":
        failures.append(f"{ident}: retool recipe amount is {fa.get('amount')!r}, not 1")
    if "quality" in fa:
        failures.append(
            f"{ident}: retool recipe must not set a fixed Quality (it skips the quality roll)"
        )

    skills = [
        low(c) for c in fab if isinstance(c.tag, str) and c.tag.lower() == "requiredskill"
    ]
    if skills != [{"identifier": "weapons", "level": "60"}]:
        failures.append(f"{ident}: required skills {skills} != weapons 60")

    req_items = [
        low(c)
        for c in fab
        if isinstance(c.tag, str) and c.tag.lower() in ("requireditem", "item")
    ]
    self_reqs = [r for r in req_items if r.get("identifier", "").lower() == ident]
    if len(self_reqs) != 1:
        failures.append(f"{ident}: expected 1 self RequiredItem, found {len(self_reqs)}")
    else:
        if self_reqs[0].get("usecondition", "").lower() != "false":
            failures.append(
                f"{ident}: self RequiredItem usecondition is "
                f"{self_reqs[0].get('usecondition')!r}, must be 'false'"
            )
        if self_reqs[0].get("mincondition") != "0.0":
            failures.append(
                f"{ident}: self RequiredItem mincondition is "
                f"{self_reqs[0].get('mincondition')!r}, must be '0.0'"
            )
        if self_reqs[0].get("maxcondition") != "1.0":
            failures.append(
                f"{ident}: self RequiredItem maxcondition is "
                f"{self_reqs[0].get('maxcondition')!r}, must be '1.0'"
            )
        if self_reqs[0].get("amount", "1") != "1":
            failures.append(f"{ident}: self RequiredItem amount must be 1")

    part_counts: dict[str, int] = {}
    for r in req_items:
        rid = r.get("identifier", "").lower()
        if not rid or rid == ident:
            continue
        amt = int(r.get("amount", r.get("count", "1")))
        part_counts[rid] = part_counts.get(rid, 0) + amt

    if len(req_items) > FABRICATOR_INPUT_SLOTS:
        failures.append(
            f"{ident}: {len(req_items)} ingredients do not fit "
            f"{FABRICATOR_INPUT_SLOTS} fabricator input slots"
        )

    if not part_counts:
        failures.append(f"{ident}: retool recipe has no parts")
    elif part_counts != dict(expected_parts):
        failures.append(
            f"{ident}: retool parts {part_counts} != expected {dict(expected_parts)}"
        )

    return failures


def check_craft_deconstruct_surplus(ident: str, el: ET.Element) -> list[str]:
    """Fail if any <Fabricate> on `el` yields a craft-then-deconstruct surplus."""
    failures: list[str] = []
    dec = deconstruct_map(el)
    for fab in el:
        if not isinstance(fab.tag, str) or fab.tag.lower() != "fabricate":
            continue
        fa = low(fab)
        fab_amt = int(fa.get("amount", "1"))
        q_self = 0
        req_parts: dict[str, int] = {}
        for sub in fab:
            if not isinstance(sub.tag, str) or sub.tag.lower() not in ("requireditem", "item"):
                continue
            sa = low(sub)
            rid = sa.get("identifier", "").lower()
            amt = int(sa.get("amount", sa.get("count", "1")))
            if rid == ident:
                q_self += amt
            elif rid:
                req_parts[rid] = req_parts.get(rid, 0) + amt
        if q_self > 0 and fab_amt > q_self:
            failures.append(
                f"{ident}: craft surplus (fabricate amount {fab_amt} > self input {q_self})"
            )
        for mat, dec_qty in sorted(dec.items()):
            out_qty = fab_amt * dec_qty
            # A retool destroys the weapon it takes in, so that weapon's own scrap is
            # part of what the recipe spends.
            in_qty = req_parts.get(mat, 0) + q_self * dec_qty
            if out_qty > in_qty:
                failures.append(
                    f"{ident}: craft-then-deconstruct surplus on {mat} "
                    f"(deconstruct yields {out_qty}, recipe spends {in_qty})"
                )
    return failures


def find_ci_exact(base: Path, rel: str) -> tuple[Path | None, bool]:
    """Walk `rel` under `base` checking every segment's exact case on disk."""
    cur = base
    exact = True
    for part in rel.replace("\\", "/").split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            cur = cur.parent
            continue
        try:
            names = os.listdir(cur)
        except (FileNotFoundError, NotADirectoryError):
            return None, False
        if part in names:
            cur = cur / part
            continue
        ci = [n for n in names if n.lower() == part.lower()]
        if not ci:
            return None, False
        cur = cur / ci[0]
        exact = False
    try:
        st = cur.stat()
    except (FileNotFoundError, NotADirectoryError):
        return None, False
    return (cur, exact) if stat.S_ISREG(st.st_mode) else (None, False)


def _check_asset_non_empty(
    path: Path, rel_xml: str, kind: str, val: str, failures: list[str]
) -> None:
    try:
        if path.stat().st_size == 0:
            failures.append(f"{rel_xml}: zero-byte {kind} asset {val!r}")
    except OSError as err:
        failures.append(f"{rel_xml}: cannot stat {kind} asset {val!r} ({path}): {err}")


def check_assets(
    out_dir: Path,
    game_dir: Path,
    xml_paths: list[Path],
) -> list[str]:
    """Check every referenced texture/file exists with exact case, and no unused assets."""
    failures: list[str] = []
    dlc_dirs: dict[str, Path] = {}
    dlc_root = game_dir / "DLC"
    if dlc_root.is_dir():
        for fl in sorted(dlc_root.glob("*/filelist.xml")):
            name = low(ET.parse(fl).getroot()).get("name", "")
            if name:
                dlc_dirs[name.lower()] = fl.parent

    referenced_mod_files: set[str] = set()

    for xml_path in xml_paths:
        rel_xml = xml_path.relative_to(out_dir).as_posix()
        try:
            root = ET.parse(xml_path).getroot()
        except (OSError, ET.ParseError) as err:
            failures.append(f"{rel_xml}: cannot parse: {err}")
            continue
        for el in root.iter():
            if not isinstance(el.tag, str):
                continue
            for k, raw in el.attrib.items():
                if k.lower() not in ("texture", "file"):
                    continue
                val = raw.strip().replace("\\", "/")
                if not val:
                    continue
                low_val = val.lower()
                if low_val.startswith("%moddir:"):
                    end = val.find("%", len("%moddir:"))
                    if end == -1:
                        failures.append(f"{rel_xml}: malformed package prefix in {val!r}")
                        continue
                    pkg_name = val[len("%moddir:") : end].strip().lower()
                    sub_rel = val[end + 1 :].lstrip("/")
                    pkg_dir = dlc_dirs.get(pkg_name)
                    if pkg_dir is None:
                        failures.append(f"{rel_xml}: unknown package in {val!r}")
                        continue
                    try:
                        found, exact = find_ci_exact(pkg_dir, sub_rel)
                    except OSError as err:
                        failures.append(
                            f"{rel_xml}: cannot read DLC asset {val!r} ({pkg_dir / sub_rel}): {err}"
                        )
                        continue
                    if found is None:
                        failures.append(f"{rel_xml}: missing DLC asset {val!r}")
                    else:
                        if not exact:
                            failures.append(f"{rel_xml}: case mismatch on DLC asset {val!r}")
                        _check_asset_non_empty(found, rel_xml, "DLC", val, failures)
                elif low_val.startswith("%moddir%"):
                    sub_rel = val[len("%moddir%") :].lstrip("/")
                    try:
                        found, exact = find_ci_exact(out_dir, sub_rel)
                    except OSError as err:
                        failures.append(
                            f"{rel_xml}: cannot read mod asset {val!r} ({out_dir / sub_rel}): {err}"
                        )
                        continue
                    if found is None:
                        failures.append(f"{rel_xml}: missing mod asset {val!r}")
                    else:
                        if not exact:
                            actual = found.relative_to(out_dir).as_posix()
                            failures.append(
                                f"{rel_xml}: case mismatch on mod asset {val!r} (on disk: {actual!r})"
                            )
                        else:
                            referenced_mod_files.add(found.relative_to(out_dir).as_posix())
                        _check_asset_non_empty(found, rel_xml, "mod", val, failures)
                elif "/" not in val:
                    try:
                        found, exact = find_ci_exact(xml_path.parent, val)
                    except OSError as err:
                        failures.append(
                            f"{rel_xml}: cannot read bare-path asset {val!r} "
                            f"({xml_path.parent / val}): {err}"
                        )
                        continue
                    if found is None:
                        failures.append(
                            f"{rel_xml}: missing bare-path asset {val!r} in {xml_path.parent}"
                        )
                    else:
                        if not exact:
                            failures.append(f"{rel_xml}: case mismatch on bare-path asset {val!r}")
                        _check_asset_non_empty(found, rel_xml, "bare-path", val, failures)
                else:
                    candidates = [game_dir] + list(dlc_dirs.values())
                    matched_exact_path: Path | None = None
                    matched_ci_path: Path | None = None
                    matched_ci: str | None = None
                    read_err: tuple[Path, OSError] | None = None
                    for base in candidates:
                        try:
                            found, exact = find_ci_exact(base, val)
                        except OSError as err:
                            read_err = (base / val, err)
                            continue
                        if found is not None:
                            if exact:
                                matched_exact_path = found
                                break
                            matched_ci_path = found
                            matched_ci = found.relative_to(base).as_posix()
                    if matched_exact_path is not None:
                        _check_asset_non_empty(matched_exact_path, rel_xml, "game", val, failures)
                    elif read_err is not None and matched_ci is None:
                        err_path, err = read_err
                        failures.append(
                            f"{rel_xml}: cannot read game asset {val!r} ({err_path}): {err}"
                        )
                    elif matched_ci is not None:
                        failures.append(
                            f"{rel_xml}: case mismatch on game asset {val!r} "
                            f"(on disk: {matched_ci!r})"
                        )
                        if matched_ci_path is not None:
                            _check_asset_non_empty(matched_ci_path, rel_xml, "game", val, failures)
                    else:
                        failures.append(f"{rel_xml}: missing game asset {val!r}")

    for folder in ("Textures", "Sounds"):
        sub = out_dir / folder
        try:
            st = sub.stat()
        except (FileNotFoundError, NotADirectoryError):
            continue
        except OSError as err:
            failures.append(f"cannot read asset folder {sub}: {err}")
            continue
        if not stat.S_ISDIR(st.st_mode):
            continue

        def _on_walk_err(err: OSError, folder_path: Path = sub) -> None:
            failures.append(f"cannot read asset folder {err.filename or folder_path}: {err}")

        for dirpath, dirnames, filenames in os.walk(sub, onerror=_on_walk_err):
            dirnames.sort()
            for fname in sorted(filenames):
                f = Path(dirpath) / fname
                rel = f.relative_to(out_dir).as_posix()
                if rel not in referenced_mod_files:
                    failures.append(f"unreferenced asset shipped: {rel}")

    if (out_dir / "Localization" / "English.xml").exists():
        failures.append("dead file Localization/English.xml must not be shipped")

    return failures


def load_upstream_identifiers(path: Path | None = None) -> set[str]:
    """Return lowercased upstream MUW identifiers from tools/upstream_ids.txt."""
    target = DEFAULT_UPSTREAM_IDS if path is None else path
    text = target.read_text(encoding="utf-8-sig")
    ids = {line.strip().lower() for line in text.splitlines() if line.strip()}
    if not ids:
        raise ValueError(f"{target} is empty")
    return ids


def compare_trees(built: Path, fresh: Path) -> list[str]:
    """Compare two directories byte-for-byte."""
    a = {p.relative_to(built).as_posix(): p for p in built.rglob("*") if p.is_file()}
    b = {p.relative_to(fresh).as_posix(): p for p in fresh.rglob("*") if p.is_file()}
    out = [f"stale: {r} missing from {built}" for r in sorted(set(b) - set(a))]
    out += [f"stale: {r} not made by a fresh build" for r in sorted(set(a) - set(b))]
    out += [
        f"stale: {r} differs from a fresh build"
        for r in sorted(set(a) & set(b))
        if a[r].read_bytes() != b[r].read_bytes()
    ]
    return out


def check_staleness(game_dir: Path, out_dir: Path) -> list[str]:
    """Rebuild into a temp directory and fail if it differs byte-for-byte from out_dir."""
    with tempfile.TemporaryDirectory() as tmp:
        fresh = Path(tmp) / "MUWR"
        cmd = [sys.executable, "-I", str(BUILD_SCRIPT), str(game_dir), "--out", str(fresh)]
        try:
            subprocess.run(cmd, check=True, timeout=300, capture_output=True)
        except subprocess.CalledProcessError as err:
            stderr = (err.stderr or b"").decode("utf-8", "replace").strip()
            return [f"staleness rebuild failed: {stderr}"]
        except subprocess.TimeoutExpired:
            return ["staleness rebuild timed out"]
        return compare_trees(out_dir, fresh)


def check(
    game_dir: Path,
    out_dir: Path = DEFAULT_OUT,
    staleness: bool = True,
    upstream_ids: AbstractSet[str] | None = None,
    retool_targets: Mapping[str, str | None] = RETOOL_TARGETS,
    allowed_non_retool_fab: AbstractSet[str] = ALLOWED_NON_RETOOL_FABRICATE,
    src_dir: Path = DEFAULT_SRC,
) -> tuple[list[str], int]:
    """Run every verification check on `out_dir`; return (failures, items_checked)."""
    failures: list[str] = []
    game = load_game_items(game_dir)

    # 1. Filelist metadata and listed files.
    vanilla_root = ET.parse(game_dir / "Content" / "ContentPackages" / "Vanilla.xml").getroot()
    wanted_meta = {
        "name": EXPECTED_NAME,
        "modversion": EXPECTED_VERSION,
        "corepackage": "false",
        "gameversion": low(vanilla_root).get("gameversion", ""),
        "altnames": EXPECTED_ALT_NAMES,
    }
    wid_path = src_dir / "workshop_id.txt"
    if wid_path.exists():
        if not wid_path.is_file():
            failures.append(f"{wid_path}: not a file")
        else:
            try:
                raw_wid = wid_path.read_text(encoding="utf-8-sig").strip()
            except (OSError, UnicodeDecodeError) as err:
                failures.append(f"{wid_path}: cannot read: {err}")
            else:
                if not WORKSHOP_ID_RE.fullmatch(raw_wid):
                    failures.append(
                        f"{wid_path}: invalid workshop ID {raw_wid!r} (expected digits only)"
                    )
                else:
                    wanted_meta["steamworkshopid"] = raw_wid

    filelist_path = out_dir / "filelist.xml"
    try:
        filelist = ET.parse(filelist_path).getroot()
    except (OSError, ET.ParseError) as err:
        return [f"filelist.xml: cannot parse: {err}"], 0

    meta = low(filelist)
    if filelist.tag.lower() != "contentpackage" or meta != wanted_meta:
        failures.append(f"filelist root {filelist.tag} {meta} != {wanted_meta}")

    entries = listed_entries(filelist)
    rels: list[str] = []
    item_xml_rels: list[str] = []
    particle_xml_rels: list[str] = []
    text_xml_rels: list[str] = []
    for tag, f in entries:
        if not f.startswith("%ModDir%/"):
            failures.append(f"filelist entry not %ModDir%-relative: {f!r}")
            continue
        rel = f.removeprefix("%ModDir%/")
        rels.append(rel)
        if tag == "item":
            item_xml_rels.append(rel)
        elif tag == "particles":
            particle_xml_rels.append(rel)
        elif tag == "text":
            text_xml_rels.append(rel)
    if len(set(rels)) != len(rels):
        failures.append(f"duplicate filelist entries: {rels}")

    xml_on_disk = {
        p.relative_to(out_dir).as_posix()
        for p in out_dir.rglob("*.xml")
        if p.is_file() and p.name != "filelist.xml"
    }
    if set(rels) != xml_on_disk:
        failures.append(f"filelist XMLs {sorted(rels)} != XMLs on disk {sorted(xml_on_disk)}")

    for p in sorted(out_dir.rglob("*.xml")):
        raw = p.read_bytes()
        rel = p.relative_to(out_dir).as_posix()
        if b"\r" in raw:
            failures.append(f"{rel}: CR line endings")
        if raw.startswith(b"\xef\xbb\xbf"):
            failures.append(f"{rel}: UTF-8 BOM present")

    # 2. Parse item and text files, separating vanilla overrides from MUW items.
    overrides: dict[str, ET.Element] = {}
    override_files: dict[str, str] = {}
    muw_items: dict[str, ET.Element] = {}
    muw_files: dict[str, str] = {}
    parsed_item_paths: list[Path] = []
    for rel in item_xml_rels:
        path = out_dir / rel
        if not path.is_file():
            failures.append(f"missing listed file: {rel}")
            continue
        try:
            root = ET.parse(path).getroot()
        except (OSError, ET.ParseError) as err:
            failures.append(f"{rel}: cannot parse: {err}")
            continue
        parsed_item_paths.append(path)
        is_override_file = any(
            isinstance(c.tag, str) and c.tag.lower() == "override" for c in root
        )
        if is_override_file:
            items, probs = check_override_structure(root)
            failures += [f"{rel}: {p}" for p in probs]
            for ident, el in items:
                if ident in overrides:
                    failures.append(f"{ident}: overridden twice")
                overrides[ident] = el
                override_files[ident] = rel
        else:
            for ident, el in items_under(root):
                if ident in muw_items:
                    failures.append(f"{ident}: defined twice in MUW")
                muw_items[ident] = el
                muw_files[ident] = rel

    for rel in text_xml_rels:
        path = out_dir / rel
        if not path.is_file():
            failures.append(f"missing listed file: {rel}")
            continue
        try:
            ET.parse(path)
        except (OSError, ET.ParseError) as err:
            failures.append(f"{rel}: cannot parse: {err}")

    for ident in sorted(set(overrides) & set(muw_items)):
        failures.append(
            f"{ident}: defined in both vanilla override ({override_files[ident]}) "
            f"and ported items ({muw_files[ident]})"
        )

    # 3. Verify vanilla overrides exact set and allowed deltas.
    want_overrides = set(VANILLA_OVERRIDES)
    if set(overrides) != want_overrides:
        failures.append(
            f"vanilla override set differs: extra {sorted(set(overrides) - want_overrides)}, "
            f"missing {sorted(want_overrides - set(overrides))}"
        )

    for ident in sorted(set(overrides) & want_overrides):
        if ident not in game:
            failures.append(f"{ident}: not found in installed game")
            continue
        game_el, rel_dir, dlc_name = game[ident]
        built_el = overrides[ident]
        gen = canonical(built_el)
        if ident in retool_targets:
            # Strip ONLY the appended <Fabricate> child before comparing against vanilla + spawn delta.
            non_fab_kids = gen[4][:-1] if gen[4] and gen[4][-1][0] == "fabricate" else gen[4]
            got = (*gen[:4], non_fab_kids)
        else:
            got = gen
        want, spawn_errs = expected_override_canon(ident, game_el, rel_dir, dlc_name)
        failures += spawn_errs
        if got != want:
            failures.append(
                f"{ident}: vanilla override differs outside allowed spawn/retool deltas"
            )

    # 4. Verify all 27 retool targets (vanilla + MUW), and no unexpected Fabricate on others.
    all_items: dict[str, ET.Element] = {**overrides, **muw_items}
    for ident, el in sorted(all_items.items()):
        if ident in retool_targets or ident in allowed_non_retool_fab:
            continue
        if any(isinstance(c.tag, str) and c.tag.lower() == "fabricate" for c in el):
            failures.append(f"{ident}: unexpected <Fabricate> on non-retool item")

    for ident, fallback_id in retool_targets.items():
        if ident not in all_items:
            failures.append(f"{ident}: retool target missing from built package")
            continue
        el = all_items[ident]
        if fallback_id is None:
            expected_parts = deconstruct_map(el)
        else:
            if fallback_id.lower() not in game:
                failures.append(f"{ident}: fallback vanilla item {fallback_id!r} not in game")
                continue
            expected_parts = deconstruct_map(game[fallback_id.lower()][0])
        dropped = DROPPED_PARTS.get(ident, frozenset())
        expected_parts = {k: v for k, v in expected_parts.items() if k not in dropped}
        failures += check_retool_target(ident, el, expected_parts, fallback_id is not None)

    # 5. Verify craft-then-deconstruct surplus on EVERY item in the package.
    for ident, el in sorted(all_items.items()):
        failures += check_craft_deconstruct_surplus(ident, el)

    # 6. Verify no upstream MUW identifier was lost.
    if upstream_ids is None:
        try:
            upstream_ids = load_upstream_identifiers()
        except (OSError, ValueError, UnicodeDecodeError) as err:
            failures.append(f"could not load upstream identifiers: {err}")
            upstream_ids = set()
    elif not upstream_ids:
        failures.append("upstream identifiers list is empty")
    lost = sorted(set(upstream_ids) - set(muw_items))
    if lost:
        failures.append(f"upstream identifiers lost: {lost}")

    # 7. Verify all referenced assets exist with exact case and no unused assets.
    particle_paths: list[Path] = []
    for rel in particle_xml_rels:
        path = out_dir / rel
        if not path.is_file():
            failures.append(f"missing listed file: {rel}")
        else:
            particle_paths.append(path)
    failures += check_assets(out_dir, game_dir, parsed_item_paths + particle_paths)

    # 8. Staleness / determinism check.
    if staleness:
        failures += check_staleness(game_dir, out_dir)

    return failures, len(all_items)


def main(argv: list[str] | None = None) -> int:
    """Run verification from CLI; exit 1 on any failure."""
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("game_dir", type=Path, help="Barotrauma install directory")
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_OUT,
        help=f"built package directory (default: {DEFAULT_OUT})",
    )
    parser.add_argument(
        "--no-staleness",
        action="store_true",
        help="skip rebuilding into a temp dir for byte-for-byte comparison",
    )
    args = parser.parse_args(argv)
    failures, count = check(args.game_dir, args.out, staleness=not args.no_staleness)
    for f in failures:
        print("FAIL", f)
    print(f"{count} items checked, {len(failures)} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
