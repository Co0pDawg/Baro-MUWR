"""Tests for tools/build.py and tools/verify.py: synthetic fixtures plus the real game."""

from __future__ import annotations

import os
import shutil
import stat
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import pytest

import build
import verify

GAME_DIR = Path("D:/Steam Library/steamapps/common/Barotrauma")

FIXTURE_VANILLA = """<contentpackage name="Vanilla" gameversion="9.9.9.9">
  <Item file="Content/Items/Weapons/weapons.xml" />
  <Item file="Content/Items/Tools/tools.xml" />
</contentpackage>"""

FIXTURE_WEAPONS = """<Items>
  <Item identifier="shotgununique" category="Weapon" tags="weapon,gun">
    <PreferredContainer primary="secarmcab" secondary="armcab" />
    <PreferredContainer secondary="wrecksecarmcab,abandonedsecarmcab,piratesecarmcab" spawnprobability="0.05" />
    <Price baseprice="931" sold="false" />
    <Deconstruct time="10"><Item identifier="steel" /><Item identifier="titaniumaluminiumalloy" /></Deconstruct>
    <Sprite texture="weapons_new.png" sourcerect="0,0,10,10" />
    <RangedWeapon reload="0.5" />
    <Quality><QualityStat stattype="FirepowerMultiplier" value="0.1" /></Quality>
  </Item>
  <Item identifier="smgunique" category="Weapon" tags="weapon,gun">
    <PreferredContainer secondary="wrecksecarmcab,abandonedsecarmcab,piratesecarmcab" spawnprobability="0.05" />
    <Deconstruct time="10"><Item identifier="steel" /><Item identifier="plastic" /></Deconstruct>
    <Sprite texture="Content/Items/Weapons/weapons_new.png" sourcerect="0,0,10,10" />
    <RangedWeapon reload="0.2" />
    <Quality><QualityStat stattype="FirepowerMultiplier" value="0.1" /></Quality>
  </Item>
  <Item identifier="divingknifeunique" category="Weapon" tags="weapon">
    <PreferredContainer secondary="wrecksecarmcab,abandonedsecarmcab,piratesecarmcab" spawnprobability="0.05" />
    <Deconstruct time="10"><Item identifier="iron" /><Item identifier="morbusine" /></Deconstruct>
    <MeleeWeapon reload="0.5" />
    <Quality><QualityStat stattype="StrikingPowerMultiplier" value="0.1" /></Quality>
  </Item>
  <Item identifier="grenadelauncher" category="Weapon" tags="weapon,gun">
    <PreferredContainer secondary="wrecksecarmcab,abandonedsecarmcab,piratesecarmcab" spawnprobability="0.1" />
    <Deconstruct time="10"><Item identifier="steel" /><Item identifier="titaniumaluminiumalloy" /></Deconstruct>
    <RangedWeapon reload="1.0" />
    <ItemContainer capacity="6"><Containable items="grenade" /></ItemContainer>
    <Quality>
      <QualityStat stattype="ExplosionRadius" value="0.1" />
      <QualityStat stattype="ExplosionDamage" value="0.1" />
    </Quality>
  </Item>
  <Item identifier="spearunique" category="Weapon" tags="harpoonammo">
    <PreferredContainer secondary="wrecksecarmcab,wreckarmcab,abandonedsecarmcab,piratesecarmcab,abandonedarmcab,piratearmcab" amount="6" spawnprobability="0.05" />
    <Deconstruct time="10"><Item identifier="steel" /><Item identifier="iron" /></Deconstruct>
    <Projectile />
  </Item>
  <Item identifier="rifle" category="Weapon" tags="weapon">
    <Deconstruct time="10"><Item identifier="steel" /><Item identifier="plastic" amount="2" /></Deconstruct>
  </Item>
  <Item identifier="divingknife" category="Weapon" tags="weapon">
    <Deconstruct time="10"><Item identifier="iron" /></Deconstruct>
  </Item>
</Items>"""

FIXTURE_TOOLS = """<Items>
  <Item identifier="flamerunique" category="Equipment" tags="weapon">
    <PreferredContainer secondary="wreckstoragecab,abandonedstoragecab,piratestoragecab" spawnprobability="0.02" />
    <PreferredContainer secondary="wreckarmcab" spawnprobability="0.05" />
    <Deconstruct time="10"><Item identifier="steel" /><Item identifier="plastic" /></Deconstruct>
    <RepairTool />
  </Item>
</Items>"""

FIXTURE_MUW_FROGWEPS = """<Items>
  <Item identifier="muw_ranged_own" category="Weapon" tags="weapon,gun">
    <Deconstruct time="10"><Item identifier="steel" amount="2" /><Item identifier="plastic" /></Deconstruct>
    <Sprite texture="%ModDir%/Textures/gun.png" sourcerect="0,0,10,10" />
    <RangedWeapon reload="0.5">
      <Sound file="Content/Items/Jobgear/shot.ogg" type="OnUse" />
    </RangedWeapon>
    <Quality><QualityStat stattype="FirepowerMultiplier" value="0.1" /></Quality>
  </Item>
  <Item identifier="muw_ranged_fallback" category="Weapon" tags="weapon,gun">
    <Sprite texture="%ModDir%/Textures/gun.png" sourcerect="0,0,10,10" />
    <RangedWeapon reload="0.5" />
    <Quality><QualityStat stattype="FirepowerMultiplier" value="0.1" /></Quality>
  </Item>
  <Item identifier="muw_melee_fallback" category="Weapon" tags="weapon">
    <MeleeWeapon reload="0.5" />
    <Quality><QualityStat stattype="StrikingPowerMultiplier" value="0.1" /></Quality>
  </Item>
  <Item identifier="muw_craftable" category="Weapon" tags="weapon">
    <Fabricate suitablefabricators="fabricator" requiredtime="10">
      <RequiredItem identifier="iron" amount="2" />
    </Fabricate>
    <Deconstruct time="10"><Item identifier="iron" /></Deconstruct>
    <MeleeWeapon reload="0.5" />
  </Item>
</Items>"""

FIXTURE_PARTICLES = """<prefabs>
  <p1><sprite texture="%ModDir%/Textures/fx.png" sourcerect="0,0,10,10" /></p1>
</prefabs>"""

FIXTURE_RUSSIAN = """<infotexts language="Russian" nowhitespace="false" translatedname="Русский">
  <entityname.muw_ranged_own>Пушка</entityname.muw_ranged_own>
</infotexts>"""

FIXTURE_RETOOL_TARGETS: dict[str, str | None] = {
    "shotgununique": None,
    "smgunique": None,
    "divingknifeunique": None,
    "grenadelauncher": None,
    "muw_ranged_own": None,
    "muw_ranged_fallback": "rifle",
    "muw_melee_fallback": "divingknife",
}

FIXTURE_UPSTREAM_IDS = {
    "muw_ranged_own",
    "muw_ranged_fallback",
    "muw_melee_fallback",
    "muw_craftable",
}


def write(path: Path, text: str) -> None:
    """Write UTF-8 LF text to `path`, creating parent folders."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.replace("\r\n", "\n").encode("utf-8"))


@pytest.fixture
def env(tmp_path: Path) -> dict[str, Path]:
    """Create a complete synthetic game, src, assets, and built output directory."""
    game = tmp_path / "game"
    write(game / "Content/ContentPackages/Vanilla.xml", FIXTURE_VANILLA)
    write(game / "Content/Items/Weapons/weapons.xml", FIXTURE_WEAPONS)
    write(game / "Content/Items/Tools/tools.xml", FIXTURE_TOOLS)
    write(game / "Content/Items/Weapons/weapons_new.png", "png")
    write(game / "Content/Items/Jobgear/shot.ogg", "ogg")

    src = tmp_path / "src"
    write(src / "frogweps.xml", FIXTURE_MUW_FROGWEPS)
    write(src / "particles.xml", FIXTURE_PARTICLES)
    write(src / "Localization/Russian.xml", FIXTURE_RUSSIAN)

    assets = tmp_path / "assets"
    write(assets / "Textures/gun.png", "png")
    write(assets / "Textures/fx.png", "png")

    out = tmp_path / "out"
    build.build(game, out, src, assets, retool_targets=FIXTURE_RETOOL_TARGETS)
    return {"game": game, "src": src, "assets": assets, "out": out}


def verify_fixture(env: dict[str, Path]) -> list[str]:
    """Run verify.check against the synthetic fixture (without repo staleness rebuild)."""
    failures, _ = verify.check(
        env["game"],
        env["out"],
        staleness=False,
        upstream_ids=FIXTURE_UPSTREAM_IDS,
        retool_targets=FIXTURE_RETOOL_TARGETS,
        allowed_non_retool_fab={"muw_craftable"},
        src_dir=env["src"],
    )
    return failures


def edit_xml(path: Path, mutator) -> None:
    """Parse XML at `path`, run `mutator(root)`, and write back LF UTF-8."""
    root = ET.parse(path).getroot()
    mutator(root)
    build.write_xml(root, path)


def test_fixture_baseline_passes_and_resolves_bare_texture(env: dict[str, Path]) -> None:
    """Baseline fixture passes verify and resolves bare vanilla texture paths."""
    assert verify_fixture(env) == []
    weapons = ET.parse(env["out"] / "Items/Vanilla/Items/Weapons/weapons.xml").getroot()
    shotgun = next(
        el for el in weapons.iter("Item") if el.attrib.get("identifier") == "shotgununique"
    )
    sprite = shotgun.find("Sprite")
    assert sprite is not None
    assert sprite.attrib["texture"] == "Content/Items/Weapons/weapons_new.png"


def test_verify_fails_on_unresolved_bare_vanilla_texture(env: dict[str, Path]) -> None:
    """Leaving a vanilla texture as a bare filename fails verify."""
    path = env["out"] / "Items/Vanilla/Items/Weapons/weapons.xml"

    def break_tex(root: ET.Element) -> None:
        shotgun = next(
            el for el in root.iter("Item") if el.attrib.get("identifier") == "shotgununique"
        )
        shotgun.find("Sprite").attrib["texture"] = "weapons_new.png"  # type: ignore[union-attr]

    edit_xml(path, break_tex)
    failures = verify_fixture(env)
    assert any("bare-path asset" in f for f in failures)


def test_verify_fails_on_override_delta_outside_allowed_two(env: dict[str, Path]) -> None:
    """Any override change beyond spawnprobability and retool recipe fails verify."""
    path = env["out"] / "Items/Vanilla/Items/Weapons/weapons.xml"

    def mutate_price(root: ET.Element) -> None:
        shotgun = next(
            el for el in root.iter("Item") if el.attrib.get("identifier") == "shotgununique"
        )
        shotgun.find("Price").attrib["baseprice"] = "1"  # type: ignore[union-attr]

    edit_xml(path, mutate_price)
    failures = verify_fixture(env)
    assert any("outside allowed spawn/retool deltas" in f for f in failures)


def test_verify_fails_on_dropped_vanilla_container_tag(env: dict[str, Path]) -> None:
    """Dropping current vanilla tags (like piratesecarmcab) on PreferredContainer fails verify."""
    path = env["out"] / "Items/Vanilla/Items/Weapons/weapons.xml"

    def drop_pirate(root: ET.Element) -> None:
        shotgun = next(
            el for el in root.iter("Item") if el.attrib.get("identifier") == "shotgununique"
        )
        for pc in shotgun.findall("PreferredContainer"):
            if "spawnprobability" in pc.attrib:
                pc.attrib["secondary"] = "wrecksecarmcab,abandonedsecarmcab"

    edit_xml(path, drop_pirate)
    failures = verify_fixture(env)
    assert any("outside allowed spawn/retool deltas" in f for f in failures)


def test_verify_fails_on_retool_target_missing_recipe(env: dict[str, Path]) -> None:
    """Removing a retool target's <Fabricate> fails verify."""
    path = env["out"] / "frogweps.xml"

    def remove_fab(root: ET.Element) -> None:
        item = next(
            el for el in root if el.attrib.get("identifier") == "muw_ranged_own"
        )
        item.remove(item.find("Fabricate"))  # type: ignore[arg-type]

    edit_xml(path, remove_fab)
    failures = verify_fixture(env)
    assert any("muw_ranged_own: expected 1 retool <Fabricate>, found 0" in f for f in failures)


@pytest.mark.parametrize("bad_value", ["true", None])
def test_verify_fails_when_usecondition_is_not_false(
    env: dict[str, Path], bad_value: str | None
) -> None:
    """Self RequiredItem with usecondition='true' or omitted fails verify."""
    path = env["out"] / "frogweps.xml"

    def break_usecond(root: ET.Element) -> None:
        item = next(
            el for el in root if el.attrib.get("identifier") == "muw_ranged_own"
        )
        for req in item.findall("Fabricate/RequiredItem"):
            if req.attrib.get("identifier") == "muw_ranged_own":
                if bad_value is None:
                    del req.attrib["usecondition"]
                else:
                    req.attrib["usecondition"] = bad_value

    edit_xml(path, break_usecond)
    failures = verify_fixture(env)
    assert any("usecondition" in f for f in failures)


def test_build_and_verify_fail_on_retool_target_with_no_parts(
    env: dict[str, Path], tmp_path: Path
) -> None:
    """A retool target with no Deconstruct outputs and no fallback parts fails build and verify."""
    # Build failure check:
    no_parts_item = ET.fromstring(
        '<Item identifier="emptygun" category="Weapon">'
        '<RangedWeapon /><Quality><QualityStat stattype="FirepowerMultiplier" value="0.1" /></Quality>'
        "</Item>"
    )
    with pytest.raises(build.BuildError, match="no parts"):
        build.add_retool_recipe(no_parts_item, {}, {"emptygun": None})

    # Verify failure check: strip non-self RequiredItems from built muw_ranged_fallback.
    path = env["out"] / "frogweps.xml"

    def strip_parts(root: ET.Element) -> None:
        item = next(
            el for el in root if el.attrib.get("identifier") == "muw_ranged_fallback"
        )
        fab = item.find("Fabricate")
        assert fab is not None
        for req in list(fab.findall("RequiredItem")):
            if req.attrib.get("identifier") != "muw_ranged_fallback":
                fab.remove(req)

    edit_xml(path, strip_parts)
    failures = verify_fixture(env)
    assert any("muw_ranged_fallback: retool recipe has no parts" in f for f in failures)


def test_verify_fails_on_ignored_quality_stat(env: dict[str, Path]) -> None:
    """A RangedWeapon carrying StrikingPowerMultiplier (ignored by RangedWeapon) fails verify."""
    path = env["out"] / "frogweps.xml"

    def wrong_stat(root: ET.Element) -> None:
        item = next(
            el for el in root if el.attrib.get("identifier") == "muw_ranged_own"
        )
        qs = item.find("Quality/QualityStat")
        assert qs is not None
        qs.attrib["stattype"] = "StrikingPowerMultiplier"

    edit_xml(path, wrong_stat)
    failures = verify_fixture(env)
    assert any("ignored by components" in f for f in failures)


@pytest.mark.parametrize(
    ("stat", "component", "honored"),
    [
        ("FirepowerMultiplier", "RangedWeapon", True),
        ("FirepowerMultiplier", "Turret", False),
        ("FiringRateMultiplier", "RangedWeapon", True),
        ("FiringRateMultiplier", "Turret", False),
        ("RepairSpeed", "Repairable", True),
        ("RepairSpeed", "RepairTool", False),
    ],
)
def test_quality_stat_is_honored_only_by_the_component_that_reads_it(
    stat: str, component: str, honored: bool
) -> None:
    """Turrets ignore the gun stats, and RepairSpeed belongs to the repaired item, not the tool."""
    item = ET.fromstring(
        f'<Item><{component}/><Quality><QualityStat stattype="{stat}" value="0.1"/></Quality></Item>'
    )
    failures = verify.check_retool_target("test_item", item, {}, has_fallback=False)
    assert any("ignored by components" in f for f in failures) is not honored


def test_verify_fails_on_explosion_stat_on_a_bullet_gun(env: dict[str, Path]) -> None:
    """A camera-shake <Explosion> does not make a gun honor explosion quality."""
    path = env["out"] / "frogweps.xml"

    def explosion_stat(root: ET.Element) -> None:
        item = next(
            el for el in root if el.attrib.get("identifier") == "muw_ranged_own"
        )
        qs = item.find("Quality/QualityStat")
        weapon = item.find("RangedWeapon")
        assert qs is not None and weapon is not None
        qs.attrib["stattype"] = "ExplosionDamage"
        effect = ET.SubElement(weapon, "StatusEffect", {"type": "OnUse"})
        ET.SubElement(effect, "Explosion", {"camerashake": "6.0"})

    edit_xml(path, explosion_stat)
    failures = verify_fixture(env)
    assert any("ignored by components" in f for f in failures)


def test_build_and_verify_fail_on_too_many_ingredients(env: dict[str, Path]) -> None:
    """A recipe needing more than the 5 fabricator input slots fails build and verify."""
    parts = "".join(f'<Item identifier="part{n}" />' for n in range(5))
    item = ET.fromstring(
        f'<Item identifier="biggun" category="Weapon"><Deconstruct>{parts}</Deconstruct>'
        "<RangedWeapon /></Item>"
    )
    with pytest.raises(build.BuildError, match="input slots"):
        build.add_retool_recipe(item, {}, {"biggun": None})

    path = env["out"] / "frogweps.xml"

    def add_ingredients(root: ET.Element) -> None:
        fab = next(
            el for el in root if el.attrib.get("identifier") == "muw_ranged_own"
        ).find("Fabricate")
        assert fab is not None
        for n in range(5):
            ET.SubElement(fab, "RequiredItem", {"identifier": f"part{n}"})

    edit_xml(path, add_ingredients)
    failures = verify_fixture(env)
    assert any("input slots" in f for f in failures)


def test_build_and_verify_fail_on_category_material(env: dict[str, Path]) -> None:
    """A retool target with category Material fails both build and verify."""
    mat_item = ET.fromstring(
        '<Item identifier="matgun" category="Weapon,Material">'
        '<Deconstruct time="10"><Item identifier="steel" /></Deconstruct>'
        '<RangedWeapon /><Quality><QualityStat stattype="FirepowerMultiplier" value="0.1" /></Quality>'
        "</Item>"
    )
    with pytest.raises(build.BuildError, match="Material"):
        build.add_retool_recipe(mat_item, {}, {"matgun": None})

    path = env["out"] / "frogweps.xml"

    def set_material(root: ET.Element) -> None:
        item = next(
            el for el in root if el.attrib.get("identifier") == "muw_ranged_own"
        )
        item.attrib["category"] = "Weapon,Material"

    edit_xml(path, set_material)
    failures = verify_fixture(env)
    assert any("category Material" in f for f in failures)


def test_verify_fails_on_lost_upstream_identifier(env: dict[str, Path]) -> None:
    """Dropping an identifier present in upstream fails verify."""
    path = env["out"] / "frogweps.xml"

    def drop_item(root: ET.Element) -> None:
        item = next(
            el for el in root if el.attrib.get("identifier") == "muw_craftable"
        )
        root.remove(item)

    edit_xml(path, drop_item)
    failures = verify_fixture(env)
    assert any("upstream identifiers lost" in f and "muw_craftable" in f for f in failures)


def test_verify_fails_on_missing_or_case_mismatched_asset(env: dict[str, Path]) -> None:
    """Missing assets and case-only mismatches fail verify (for both mod and game paths)."""
    path = env["out"] / "frogweps.xml"

    # Case-only mismatch on game asset (JobGear vs Jobgear)
    def wrong_game_case(root: ET.Element) -> None:
        snd = root.find(".//Sound")
        assert snd is not None
        snd.attrib["file"] = "Content/Items/JobGear/shot.ogg"

    edit_xml(path, wrong_game_case)
    failures = verify_fixture(env)
    assert any("case mismatch on game asset" in f for f in failures)

    # Case-only mismatch on mod asset (GUN.png vs gun.png)
    def wrong_mod_case(root: ET.Element) -> None:
        snd = root.find(".//Sound")
        assert snd is not None
        snd.attrib["file"] = "Content/Items/Jobgear/shot.ogg"
        spr = root.find(".//Sprite")
        assert spr is not None
        spr.attrib["texture"] = "%ModDir%/Textures/GUN.png"

    edit_xml(path, wrong_mod_case)
    failures = verify_fixture(env)
    assert any("case mismatch on mod asset" in f for f in failures)

    # Missing mod asset
    def missing_mod_asset(root: ET.Element) -> None:
        spr = root.find(".//Sprite")
        assert spr is not None
        spr.attrib["texture"] = "%ModDir%/Textures/does_not_exist.png"

    edit_xml(path, missing_mod_asset)
    failures = verify_fixture(env)
    assert any("missing mod asset" in f for f in failures)


def test_verify_fails_on_craft_then_deconstruct_surplus(env: dict[str, Path]) -> None:
    """Craft-then-deconstruct surplus (material gain or weapon duplication) fails verify."""
    path = env["out"] / "frogweps.xml"

    # Material surplus: muw_craftable costs 2 iron, bump Deconstruct to 3 iron.
    def add_mat_surplus(root: ET.Element) -> None:
        item = next(
            el for el in root if el.attrib.get("identifier") == "muw_craftable"
        )
        dec_item = item.find("Deconstruct/Item")
        assert dec_item is not None
        dec_item.attrib["amount"] = "3"

    edit_xml(path, add_mat_surplus)
    failures = verify_fixture(env)
    assert any("craft-then-deconstruct surplus on iron" in f for f in failures)

    # Weapon duplication surplus: fabricate amount="2" on retool recipe.
    def add_dup_surplus(root: ET.Element) -> None:
        item = next(
            el for el in root if el.attrib.get("identifier") == "muw_craftable"
        )
        item.find("Deconstruct/Item").attrib["amount"] = "1"  # type: ignore[union-attr]
        retool_item = next(
            el for el in root if el.attrib.get("identifier") == "muw_ranged_own"
        )
        retool_item.find("Fabricate").attrib["amount"] = "2"  # type: ignore[union-attr]

    edit_xml(path, add_dup_surplus)
    failures = verify_fixture(env)
    assert any("craft surplus" in f for f in failures)


def test_build_fails_on_spawn_rule_matching_zero_containers() -> None:
    """Spawn rule matching 0 PreferredContainers raises BuildError."""
    el = ET.fromstring('<Item identifier="shotgununique" category="Weapon" />')
    with pytest.raises(build.BuildError, match="matched 0"):
        build.apply_spawn_rules(el, "shotgununique")


# --- A. Retool condition attributes (mincondition="0.0" maxcondition="1.0") ---


def test_build_sets_self_ingredient_condition_bounds(env: dict[str, Path]) -> None:
    """Both vanilla and MUW retool self RequiredItems carry mincondition=0.0 and maxcondition=1.0."""
    for rel, ident in (
        ("Items/Vanilla/Items/Weapons/weapons.xml", "shotgununique"),
        ("frogweps.xml", "muw_ranged_own"),
    ):
        root = ET.parse(env["out"] / rel).getroot()
        item = dict(verify.items_under(root))[ident]
        self_reqs = [
            r
            for r in item.findall("Fabricate/RequiredItem")
            if r.attrib.get("identifier") == ident
        ]
        assert len(self_reqs) == 1
        assert self_reqs[0].attrib["usecondition"] == "false"
        assert self_reqs[0].attrib["mincondition"] == "0.0"
        assert self_reqs[0].attrib["maxcondition"] == "1.0"


@pytest.mark.parametrize(
    ("attr_name", "bad_value"),
    [
        ("mincondition", None),
        ("mincondition", "0.5"),
        ("maxcondition", None),
        ("maxcondition", "0.5"),
    ],
)
def test_verify_fails_on_missing_or_wrong_self_condition_bounds(
    env: dict[str, Path], attr_name: str, bad_value: str | None
) -> None:
    """Missing or altered mincondition/maxcondition on the self RequiredItem fails verify."""
    path = env["out"] / "frogweps.xml"

    def mutate(root: ET.Element) -> None:
        item = dict(verify.items_under(root))["muw_ranged_own"]
        for req in item.findall("Fabricate/RequiredItem"):
            if req.attrib.get("identifier") == "muw_ranged_own":
                if bad_value is None:
                    del req.attrib[attr_name]
                else:
                    req.attrib[attr_name] = bad_value

    edit_xml(path, mutate)
    failures = verify_fixture(env)
    assert any(attr_name in f for f in failures)


# --- B. Safe --out ---


def test_build_refuses_unsafe_out_paths_without_deleting(
    env: dict[str, Path], tmp_path: Path
) -> None:
    """build refuses files, non-owned non-empty dirs, and protected roots/subtrees."""
    game, src, assets = env["game"], env["src"], env["assets"]

    # 1. Existing file
    a_file = tmp_path / "regular_file.txt"
    write(a_file, "keep me")
    with pytest.raises(build.BuildError, match="not a directory"):
        build.build(game, a_file, src, assets, retool_targets=FIXTURE_RETOOL_TARGETS)
    assert a_file.read_text(encoding="utf-8") == "keep me"

    # 2. Non-empty dir without filelist.xml
    non_empty = tmp_path / "user_stuff"
    sentinel = non_empty / "important.txt"
    write(sentinel, "precious")
    with pytest.raises(build.BuildError, match="no filelist.xml"):
        build.build(game, non_empty, src, assets, retool_targets=FIXTURE_RETOOL_TARGETS)
    assert sentinel.read_text(encoding="utf-8") == "precious"

    # 3. Non-empty dir with another mod's filelist.xml
    other_mod = tmp_path / "other_mod"
    other_fl = other_mod / "filelist.xml"
    write(other_fl, '<contentpackage name="Some Other Mod" />')
    with pytest.raises(build.BuildError, match="Some Other Mod"):
        build.build(game, other_mod, src, assets, retool_targets=FIXTURE_RETOOL_TARGETS)
    assert other_fl.exists()

    # 4. Non-empty dir with malformed filelist.xml
    bad_fl_dir = tmp_path / "bad_fl"
    bad_fl = bad_fl_dir / "filelist.xml"
    write(bad_fl, "<contentpackage")
    with pytest.raises(build.BuildError, match="cannot parse existing filelist.xml"):
        build.build(game, bad_fl_dir, src, assets, retool_targets=FIXTURE_RETOOL_TARGETS)
    assert bad_fl.exists()


def _own_package(folder: Path) -> Path:
    """Make `folder` look like this mod's own build, so only a path guard can refuse it."""
    write(folder / "filelist.xml", f'<contentpackage name="{build.MOD_NAME}" />')
    return folder


@pytest.fixture
def fake_repo(env: dict[str, Path], tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Point the repo constants at temp folders, so a broken guard cannot touch the real repo."""
    repo = tmp_path / "outer" / "repo"
    repo.mkdir(parents=True)
    monkeypatch.setattr(build, "REPO_DIR", repo)
    monkeypatch.setattr(build, "DEFAULT_SRC", tmp_path / "repo_src")
    monkeypatch.setattr(build, "DEFAULT_ASSETS", tmp_path / "repo_assets")
    return repo


@pytest.mark.parametrize(
    "out_rel, message",
    [
        ("outer/repo", "contain repository root"),
        ("outer", "contain repository root"),
        ("game", "contain game directory"),
    ],
)
def test_build_refuses_protected_root_even_when_it_looks_like_own_package(
    env: dict[str, Path], fake_repo: Path, tmp_path: Path, out_rel: str, message: str
) -> None:
    """Roots and their ancestors are refused even with this mod's filelist.xml in them."""
    target = _own_package(tmp_path / out_rel)
    before = sorted(p.as_posix() for p in target.rglob("*"))
    with pytest.raises(build.BuildError, match=message):
        build.build(
            env["game"], target, env["src"], env["assets"], retool_targets=FIXTURE_RETOOL_TARGETS
        )
    assert sorted(p.as_posix() for p in target.rglob("*")) == before


@pytest.mark.parametrize(
    "out_rel, message",
    [
        ("src", "contain src directory"),
        ("assets", "contain assets directory"),
        ("src/nested", "inside src directory"),
        ("assets/nested", "inside assets directory"),
        ("repo_src/nested", "inside repository src directory"),
        ("repo_assets/nested", "inside repository assets directory"),
        ("game/Content/NewMod", "inside game Content directory"),
        ("game/DLC/NewMod", "inside game DLC directory"),
    ],
)
def test_build_refuses_protected_subtrees(
    env: dict[str, Path], fake_repo: Path, tmp_path: Path, out_rel: str, message: str
) -> None:
    """A not-yet-existing folder inside a protected tree is refused and never created."""
    target = tmp_path / out_rel
    existed = target.exists()
    with pytest.raises(build.BuildError, match=message):
        build.build(
            env["game"], target, env["src"], env["assets"], retool_targets=FIXTURE_RETOOL_TARGETS
        )
    assert target.exists() == existed


@pytest.mark.parametrize(
    "rel, message",
    [("LocalMods", "LocalMods folder"), ("OtherMods", "holds other mod packages")],
)
def test_build_refuses_a_mods_folder(env: dict[str, Path], rel: str, message: str) -> None:
    """--out may name a package folder, never the folder that holds the packages."""
    mods = env["game"] / rel
    mods.mkdir()
    if rel != "LocalMods":
        write(mods / "SomeoneElse" / "filelist.xml", "<contentpackage name='other'/>")
    before = sorted(p.relative_to(mods).as_posix() for p in mods.rglob("*"))
    with pytest.raises(build.BuildError, match=message):
        build.build(
            env["game"], mods, env["src"], env["assets"], retool_targets=FIXTURE_RETOOL_TARGETS
        )
    assert sorted(p.relative_to(mods).as_posix() for p in mods.rglob("*")) == before


@pytest.mark.parametrize("lost", ["", "Textures/fx.png"])
def test_build_with_missing_assets_keeps_the_old_package(
    env: dict[str, Path], tmp_path: Path, lost: str
) -> None:
    """A missing assets folder or file fails the build before the old package is replaced."""
    out = env["out"]
    assets = env["assets"]
    if lost:
        (assets / lost).unlink()
    else:
        assets = tmp_path / "no_assets_here"
    before = {p.relative_to(out).as_posix(): p.read_bytes() for p in out.rglob("*") if p.is_file()}
    with pytest.raises(build.BuildError, match="are missing"):
        build.build(
            env["game"], out, env["src"], assets, retool_targets=FIXTURE_RETOOL_TARGETS
        )
    after = {p.relative_to(out).as_posix(): p.read_bytes() for p in out.rglob("*") if p.is_file()}
    assert after == before
    assert not list(out.parent.glob(f".{out.name}.staging-*"))


def test_verify_fails_on_fixed_quality_retool_recipe(env: dict[str, Path]) -> None:
    """A retool recipe with a fixed Quality never rolls a new one."""

    def fix_quality(root: ET.Element) -> None:
        for item in root.iter("Item"):
            if item.attrib.get("identifier") == "shotgununique":
                item.find("Fabricate").attrib["Quality"] = "0"  # type: ignore[union-attr]

    edit_xml(env["out"] / "Items/Vanilla/Items/Weapons/weapons.xml", fix_quality)
    assert any("fixed Quality" in f for f in verify_fixture(env))


def _muw_source_item(identifier: str) -> ET.Element:
    root = ET.parse(build.DEFAULT_SRC / "frogweps.xml").getroot()
    return next(el for el in root.iter() if el.attrib.get("identifier") == identifier)


def test_death_venom_doses_are_fixed_damage() -> None:
    """The owner chose fixed damage, so big creatures take a smaller share of their health."""
    doses = [
        effect
        for effect in _muw_source_item("frogsliquiddeath").iter("StatusEffect")
        if any(a.attrib.get("identifier") == "organdamage" for a in effect.findall("Affliction"))
    ]
    assert len(doses) == 3
    assert not any("multiplyafflictionsbymaxvitality" in e.attrib for e in doses)


def test_contamination_device_fires_every_tank_it_accepts() -> None:
    """A tank the device lets you load must also satisfy its use check."""
    device = _muw_source_item("frogshusksprayer")
    required = device.find("RepairTool/RequiredItems").attrib["items"].split(",")  # type: ignore[union-attr]
    accepted = device.find("ItemContainer/Containable").attrib["items"].split(",")  # type: ignore[union-attr]
    assert set(accepted) <= set(required)


def test_build_allows_empty_dir_and_localmods_subfolder(
    env: dict[str, Path], tmp_path: Path
) -> None:
    """Empty dir and game/LocalMods/<folder> are accepted by safe --out."""
    empty_dir = tmp_path / "empty_out"
    empty_dir.mkdir()
    build.build(
        env["game"], empty_dir, env["src"], env["assets"], retool_targets=FIXTURE_RETOOL_TARGETS
    )
    assert (empty_dir / "filelist.xml").is_file()

    local_mod = env["game"] / "LocalMods" / "MUWR"
    build.build(
        env["game"], local_mod, env["src"], env["assets"], retool_targets=FIXTURE_RETOOL_TARGETS
    )
    assert (local_mod / "filelist.xml").is_file()


# --- C. Atomic staging rebuild and CLI error handling ---


def test_failed_rebuild_preserves_existing_package_and_cleans_staging(
    env: dict[str, Path],
) -> None:
    """A failure during staging leaves the prior package intact and removes staging dirs."""
    out = env["out"]
    before = {
        p.relative_to(out).as_posix(): p.read_bytes() for p in out.rglob("*") if p.is_file()
    }
    (env["src"] / "particles.xml").unlink()
    with pytest.raises(FileNotFoundError):
        build.build(
            env["game"], out, env["src"], env["assets"], retool_targets=FIXTURE_RETOOL_TARGETS
        )
    after = {
        p.relative_to(out).as_posix(): p.read_bytes() for p in out.rglob("*") if p.is_file()
    }
    assert after == before
    leftovers = [p for p in out.parent.iterdir() if ".staging-" in p.name or ".old-" in p.name]
    assert leftovers == []


def test_failed_swap_restores_existing_package_and_cleans_staging(
    env: dict[str, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """If moving staging into --out fails, the backup is moved back and staging is removed."""
    out = env["out"]
    before = {
        p.relative_to(out).as_posix(): p.read_bytes() for p in out.rglob("*") if p.is_file()
    }
    real_rename = Path.rename
    calls = {"n": 0}

    def flaky_rename(self: Path, target: Path) -> Path:
        calls["n"] += 1
        if calls["n"] == 2:
            raise OSError("simulated swap failure")
        return real_rename(self, target)

    monkeypatch.setattr(Path, "rename", flaky_rename)
    with pytest.raises(OSError, match="simulated swap failure"):
        build.build(
            env["game"], out, env["src"], env["assets"], retool_targets=FIXTURE_RETOOL_TARGETS
        )
    after = {
        p.relative_to(out).as_posix(): p.read_bytes() for p in out.rglob("*") if p.is_file()
    }
    assert after == before
    leftovers = [p for p in out.parent.iterdir() if ".staging-" in p.name or ".old-" in p.name]
    assert leftovers == []


def _leftovers(out: Path) -> list[str]:
    return [p.name for p in out.parent.iterdir() if ".staging-" in p.name or ".old-" in p.name]


@pytest.mark.parametrize("read_only", [False, True])
def test_successful_rebuild_leaves_no_old_or_staging_folders(
    env: dict[str, Path], read_only: bool
) -> None:
    """Rebuilding removes the replaced package, read-only files included."""
    out = env["out"]
    if read_only:
        (out / "Localization" / "Russian.xml").chmod(stat.S_IREAD)
    summary = build.build(
        env["game"], out, env["src"], env["assets"], retool_targets=FIXTURE_RETOOL_TARGETS
    )
    assert _leftovers(out) == []
    assert not any(line.startswith("warning:") for line in summary)


def test_undeletable_old_package_warns_and_keeps_new_build(
    env: dict[str, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """When the old copy cannot be removed, the build still succeeds and names the folder."""
    out = env["out"]
    (out / "stale.txt").write_text("old", encoding="utf-8")
    real_rmtree = shutil.rmtree

    def locked_old(path, *args, **kwargs):
        if ".old-" in Path(path).name:
            raise PermissionError(13, "Access denied", str(path))
        return real_rmtree(path, *args, **kwargs)

    monkeypatch.setattr(shutil, "rmtree", locked_old)
    summary = build.build(
        env["game"], out, env["src"], env["assets"], retool_targets=FIXTURE_RETOOL_TARGETS
    )
    assert (out / "filelist.xml").is_file()
    assert not (out / "stale.txt").exists()
    [leftover] = _leftovers(out)
    assert any(line.startswith("warning:") and leftover in line for line in summary)


@pytest.mark.parametrize(
    "rel, content, message",
    [
        ("particles.xml", b"<prefabs", "particles.xml"),
        ("Localization/Russian.xml", b"\xff\xfe\x00", "not valid UTF-8"),
        ("frogweps.xml", b"<Items", "cannot parse"),
    ],
)
def test_build_errors_name_the_broken_source_file(
    env: dict[str, Path], rel: str, content: bytes, message: str
) -> None:
    """A broken source file is named in the BuildError (particles are copied, not parsed)."""
    path = env["src"] / rel
    path.write_bytes(content)
    if rel == "particles.xml":
        path.write_bytes(b"\xff\xfe\x00")
        message = "particles.xml: not valid UTF-8"
    with pytest.raises(build.BuildError, match=message) as info:
        build.build(
            env["game"], env["out"], env["src"], env["assets"],
            retool_targets=FIXTURE_RETOOL_TARGETS,
        )
    assert Path(rel).name in str(info.value)


@pytest.mark.parametrize(
    "exc",
    [
        OSError("disk full"),
        UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid start byte"),
    ],
)
def test_main_reports_oserror_and_unicode_error_with_exit_1(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    exc: Exception,
) -> None:
    """build.main catches OSError and UnicodeDecodeError, prints error message, exits 1."""

    def boom(*_args, **_kwargs):
        raise exc

    monkeypatch.setattr(build, "build", boom)
    rc = build.main([str(tmp_path / "game"), "--out", str(tmp_path / "out")])
    assert rc == 1
    captured = capsys.readouterr()
    assert captured.err.startswith("error: ")


# --- D. Workshop ID ---


def test_workshop_id_written_and_verified(env: dict[str, Path]) -> None:
    """Present numeric src/workshop_id.txt writes steamworkshopid and verify enforces it."""
    write(env["src"] / "workshop_id.txt", "3456789012\n")
    build.build(
        env["game"], env["out"], env["src"], env["assets"], retool_targets=FIXTURE_RETOOL_TARGETS
    )
    fl = ET.parse(env["out"] / "filelist.xml").getroot()
    assert fl.attrib.get("steamworkshopid") == "3456789012"
    assert verify_fixture(env) == []

    # Wrong value in filelist fails verify
    def wrong_wid(root: ET.Element) -> None:
        root.attrib["steamworkshopid"] = "9999999999"

    edit_xml(env["out"] / "filelist.xml", wrong_wid)
    assert any("filelist root" in f for f in verify_fixture(env))

    # Missing attribute in filelist when workshop_id.txt exists fails verify
    def drop_wid(root: ET.Element) -> None:
        del root.attrib["steamworkshopid"]

    edit_xml(env["out"] / "filelist.xml", drop_wid)
    assert any("filelist root" in f for f in verify_fixture(env))


def test_verify_fails_on_unexpected_steamworkshopid_when_file_absent(
    env: dict[str, Path],
) -> None:
    """When src/workshop_id.txt is absent, steamworkshopid in filelist.xml fails verify."""

    def add_wid(root: ET.Element) -> None:
        root.attrib["steamworkshopid"] = "3456789012"

    edit_xml(env["out"] / "filelist.xml", add_wid)
    assert any("filelist root" in f for f in verify_fixture(env))


@pytest.mark.parametrize("bad_id", ["", "   \n", "123abc", "12 34", "²"])
def test_non_digit_workshop_id_fails_build_and_verify(
    env: dict[str, Path], bad_id: str
) -> None:
    """Non-digit src/workshop_id.txt is both a BuildError and a verify failure."""
    write(env["src"] / "workshop_id.txt", bad_id)
    with pytest.raises(build.BuildError, match="invalid workshop ID"):
        build.build(
            env["game"],
            env["out"],
            env["src"],
            env["assets"],
            retool_targets=FIXTURE_RETOOL_TARGETS,
        )
    assert any("invalid workshop ID" in f for f in verify_fixture(env))


def test_utf16_workshop_id_names_the_file(env: dict[str, Path]) -> None:
    """A src/workshop_id.txt saved as UTF-16 is a BuildError naming the file."""
    (env["src"] / "workshop_id.txt").write_bytes("3456789012\n".encode("utf-16"))
    with pytest.raises(build.BuildError, match=r"workshop_id\.txt: not valid UTF-8"):
        build.build(
            env["game"],
            env["out"],
            env["src"],
            env["assets"],
            retool_targets=FIXTURE_RETOOL_TARGETS,
        )


def test_build_refuses_to_drop_or_change_existing_steamworkshopid(
    env: dict[str, Path],
) -> None:
    """Rebuild fails when --out's filelist.xml has a steamworkshopid that would drop or change."""
    write(env["src"] / "workshop_id.txt", "3456789012\n")
    build.build(
        env["game"], env["out"], env["src"], env["assets"], retool_targets=FIXTURE_RETOOL_TARGETS
    )

    # Would drop it
    (env["src"] / "workshop_id.txt").unlink()
    with pytest.raises(build.BuildError, match="src/workshop_id.txt"):
        build.build(
            env["game"],
            env["out"],
            env["src"],
            env["assets"],
            retool_targets=FIXTURE_RETOOL_TARGETS,
        )
    assert ET.parse(env["out"] / "filelist.xml").getroot().attrib["steamworkshopid"] == "3456789012"

    # Would change it
    write(env["src"] / "workshop_id.txt", "1111111111\n")
    with pytest.raises(build.BuildError, match="src/workshop_id.txt"):
        build.build(
            env["game"],
            env["out"],
            env["src"],
            env["assets"],
            retool_targets=FIXTURE_RETOOL_TARGETS,
        )
    assert ET.parse(env["out"] / "filelist.xml").getroot().attrib["steamworkshopid"] == "3456789012"

    # Matching ID rebuilds cleanly
    write(env["src"] / "workshop_id.txt", "3456789012\n")
    build.build(
        env["game"], env["out"], env["src"], env["assets"], retool_targets=FIXTURE_RETOOL_TARGETS
    )
    assert verify_fixture(env) == []


# --- E. Malformed Text file ---


def test_verify_fails_on_malformed_text_file(env: dict[str, Path]) -> None:
    """A malformed Text file listed in filelist.xml fails verify naming its relative path."""
    write(env["out"] / "Localization/Russian.xml", "<infotexts><broken></infotexts>")
    failures = verify_fixture(env)
    assert any("Localization/Russian.xml: cannot parse" in f for f in failures)


# --- F. Duplicate identifier across vanilla overrides and ported items ---


def test_verify_fails_on_id_in_both_vanilla_override_and_ported_items(
    env: dict[str, Path],
) -> None:
    """An identifier present in both vanilla overrides and ported items fails naming both files."""

    def add_dup(root: ET.Element) -> None:
        ET.SubElement(root, "Item", {"identifier": "shotgununique", "category": "Weapon"})

    edit_xml(env["out"] / "frogweps.xml", add_dup)
    failures = verify_fixture(env)
    assert any(
        "shotgununique" in f
        and "Items/Vanilla/Items/Weapons/weapons.xml" in f
        and "frogweps.xml" in f
        for f in failures
    )


# --- G. Malformed item or particle XML: no traceback, relative path, other failures printed ---


@pytest.mark.parametrize("rel", ["frogweps.xml", "particles.xml"])
def test_verify_reports_malformed_item_or_particle_xml_without_traceback(
    env: dict[str, Path], rel: str
) -> None:
    """Malformed item/particle XML fails with its relative path and still reports other failures."""
    write(env["out"] / rel, "<Items><unclosed>")
    # Introduce a second unrelated failure to confirm verification continues.
    write(env["out"] / "Localization/English.xml", "<infotexts />\n")
    failures = verify_fixture(env)
    assert any(f"{rel}: cannot parse" in f for f in failures)
    assert any("Localization/English.xml" in f for f in failures)


# --- H. check_assets OSError handling and zero-byte assets ---


def test_check_assets_reports_non_missing_oserror_with_path_and_error(
    env: dict[str, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Non-FileNotFoundError/NotADirectoryError OSError is reported with path/error, not missing."""
    real_listdir = os.listdir
    textures_dir = (env["out"] / "Textures").resolve()

    def deny_textures(path):
        if Path(path).resolve() == textures_dir:
            raise PermissionError(13, "Access denied", str(path))
        return real_listdir(path)

    monkeypatch.setattr(os, "listdir", deny_textures)
    failures = verify_fixture(env)
    assert any("cannot read mod asset" in f and "Access denied" in f for f in failures)
    assert not any("missing mod asset" in f for f in failures)


def test_check_assets_treats_not_a_directory_as_missing(env: dict[str, Path]) -> None:
    """When a parent segment is a regular file (NotADirectoryError), verify reports missing."""
    path = env["out"] / "frogweps.xml"

    def point_through_file(root: ET.Element) -> None:
        spr = root.find(".//Sprite")
        assert spr is not None
        spr.attrib["texture"] = "%ModDir%/Textures/gun.png/child.png"

    edit_xml(path, point_through_file)
    failures = verify_fixture(env)
    assert any("missing mod asset" in f for f in failures)


def test_check_assets_fails_on_zero_byte_referenced_assets(env: dict[str, Path]) -> None:
    """Zero-byte referenced mod or game assets fail verify."""
    (env["out"] / "Textures/gun.png").write_bytes(b"")
    failures = verify_fixture(env)
    assert any("zero-byte mod asset" in f and "gun.png" in f for f in failures)

    (env["out"] / "Textures/gun.png").write_bytes(b"png")
    (env["game"] / "Content/Items/Jobgear/shot.ogg").write_bytes(b"")
    failures = verify_fixture(env)
    assert any("zero-byte game asset" in f and "shot.ogg" in f for f in failures)


def test_check_assets_fails_on_zero_byte_bare_path_asset(env: dict[str, Path]) -> None:
    """An empty asset referenced by bare file name fails verify."""

    def use_bare_name(root: ET.Element) -> None:
        spr = root.find(".//Sprite")
        assert spr is not None
        spr.attrib["texture"] = "local.png"

    edit_xml(env["out"] / "frogweps.xml", use_bare_name)
    (env["out"] / "local.png").write_bytes(b"")
    failures = verify_fixture(env)
    assert any("zero-byte bare-path asset" in f for f in failures)


def test_check_assets_fails_on_zero_byte_case_mismatched_game_asset(env: dict[str, Path]) -> None:
    """A game asset with the wrong case is still checked for being empty."""

    def wrong_case(root: ET.Element) -> None:
        snd = root.find(".//Sound[@file='Content/Items/Jobgear/shot.ogg']")
        assert snd is not None
        snd.attrib["file"] = "Content/Items/JobGear/shot.ogg"

    edit_xml(env["out"] / "frogweps.xml", wrong_case)
    (env["game"] / "Content/Items/Jobgear/shot.ogg").write_bytes(b"")
    failures = verify_fixture(env)
    assert any("case mismatch on game asset" in f for f in failures)
    assert any("zero-byte game asset" in f for f in failures)


def test_check_assets_reports_unreadable_game_folder_as_read_error(
    env: dict[str, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """A PermissionError during a game-asset lookup is not reported as a missing asset."""
    real_listdir = os.listdir
    denied = (env["game"] / "Content/Items/Jobgear").resolve()

    def deny(path):
        if Path(path).resolve() == denied:
            raise PermissionError(13, "Access denied", str(path))
        return real_listdir(path)

    monkeypatch.setattr(os, "listdir", deny)
    failures = verify_fixture(env)
    assert any("cannot read game asset" in f and "Access denied" in f for f in failures)
    assert not any("missing game asset" in f for f in failures)


def test_zero_byte_check_reports_stat_errors(tmp_path: Path) -> None:
    """A stat failure is reported, not raised."""
    failures: list[str] = []
    verify._check_asset_non_empty(tmp_path / "gone.png", "x.xml", "mod", "gone.png", failures)
    assert len(failures) == 1 and "cannot stat mod asset" in failures[0]


def test_verify_reports_fallback_item_absent_from_game(env: dict[str, Path]) -> None:
    """A fallback vanilla id that the game does not define is a failure."""
    failures, _ = verify.check(
        env["game"],
        env["out"],
        staleness=False,
        upstream_ids=FIXTURE_UPSTREAM_IDS,
        retool_targets={**FIXTURE_RETOOL_TARGETS, "muw_ranged_fallback": "nosuchitem"},
        allowed_non_retool_fab={"muw_craftable"},
        src_dir=env["src"],
    )
    assert any("fallback vanilla item 'nosuchitem' not in game" in f for f in failures)


# --- I. Quality value must be finite and > 0 ---


@pytest.mark.parametrize("bad_val", ["0", "-0.1", "nan", "NaN", "inf", "+inf", "-inf"])
def test_verify_fails_on_non_positive_or_non_finite_quality_value(
    env: dict[str, Path], bad_val: str
) -> None:
    """Zero, negative, NaN, and infinite QualityStat values fail verify."""
    path = env["out"] / "frogweps.xml"

    def set_val(root: ET.Element) -> None:
        item = dict(verify.items_under(root))["muw_ranged_own"]
        qs = item.find("Quality/QualityStat")
        assert qs is not None
        qs.attrib["value"] = bad_val

    edit_xml(path, set_val)
    failures = verify_fixture(env)
    assert any("must be finite and > 0" in f for f in failures)


def test_verify_fails_on_non_numeric_quality_value(env: dict[str, Path]) -> None:
    """Non-numeric QualityStat value fails verify."""
    path = env["out"] / "frogweps.xml"

    def set_val(root: ET.Element) -> None:
        item = dict(verify.items_under(root))["muw_ranged_own"]
        qs = item.find("Quality/QualityStat")
        assert qs is not None
        qs.attrib["value"] = "abc"

    edit_xml(path, set_val)
    failures = verify_fixture(env)
    assert any("is not a number" in f for f in failures)


# --- J. tools/upstream_ids.txt without git ---


def test_upstream_ids_file_missing_or_empty_fails_verify(
    env: dict[str, Path], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Missing or empty tools/upstream_ids.txt produces a verify failure."""
    missing_path = tmp_path / "no_such_ids.txt"
    monkeypatch.setattr(verify, "DEFAULT_UPSTREAM_IDS", missing_path)
    failures, _ = verify.check(
        env["game"],
        env["out"],
        staleness=False,
        upstream_ids=None,
        retool_targets=FIXTURE_RETOOL_TARGETS,
        allowed_non_retool_fab={"muw_craftable"},
        src_dir=env["src"],
    )
    assert any("could not load upstream identifiers" in f for f in failures)

    empty_path = tmp_path / "empty_ids.txt"
    write(empty_path, "   \n\n")
    monkeypatch.setattr(verify, "DEFAULT_UPSTREAM_IDS", empty_path)
    failures, _ = verify.check(
        env["game"],
        env["out"],
        staleness=False,
        upstream_ids=None,
        retool_targets=FIXTURE_RETOOL_TARGETS,
        allowed_non_retool_fab={"muw_craftable"},
        src_dir=env["src"],
    )
    assert any("could not load upstream identifiers" in f and "empty" in f for f in failures)


# --- K(1). Remaining verify.py retool-recipe checks ---


def test_verify_retool_parts_mismatch(env: dict[str, Path]) -> None:
    """Wrong part quantity in a retool recipe fails verify."""
    path = env["out"] / "frogweps.xml"

    def bump_part(root: ET.Element) -> None:
        item = dict(verify.items_under(root))["muw_ranged_own"]
        for req in item.findall("Fabricate/RequiredItem"):
            if req.attrib.get("identifier") == "steel":
                req.attrib["amount"] = "99"

    edit_xml(path, bump_part)
    assert any("retool parts" in f for f in verify_fixture(env))


def test_verify_retool_quality_stat_missing(env: dict[str, Path]) -> None:
    """Removing <Quality> from a retool target fails verify."""
    path = env["out"] / "frogweps.xml"

    def drop_quality(root: ET.Element) -> None:
        item = dict(verify.items_under(root))["muw_ranged_own"]
        item.remove(item.find("Quality"))  # type: ignore[arg-type]

    edit_xml(path, drop_quality)
    assert any("no <QualityStat>" in f for f in verify_fixture(env))


def test_verify_retool_quality_stat_unknown(env: dict[str, Path]) -> None:
    """An unknown QualityStat stattype fails verify."""
    path = env["out"] / "frogweps.xml"

    def bad_stat(root: ET.Element) -> None:
        item = dict(verify.items_under(root))["muw_ranged_own"]
        item.find("Quality/QualityStat").attrib["stattype"] = "UnknownStat"  # type: ignore[union-attr]

    edit_xml(path, bad_stat)
    assert any("unknown QualityStat" in f for f in verify_fixture(env))


def test_verify_retool_deconstruct_on_fallback_target(env: dict[str, Path]) -> None:
    """Adding <Deconstruct> to a fallback retool target fails verify."""
    path = env["out"] / "frogweps.xml"

    def add_dec(root: ET.Element) -> None:
        item = dict(verify.items_under(root))["muw_ranged_fallback"]
        dec = ET.SubElement(item, "Deconstruct", {"time": "10"})
        ET.SubElement(dec, "Item", {"identifier": "iron"})

    edit_xml(path, add_dec)
    assert any("unexpected <Deconstruct> added to fallback target" in f for f in verify_fixture(env))


@pytest.mark.parametrize(
    ("attr_name", "attr_val", "expected_msg"),
    [
        ("suitablefabricators", "medicalfabricator", "suitablefabricators"),
        ("requiredtime", "15", "requiredtime"),
        ("requiresrecipe", "true", "requiresrecipe"),
        ("amount", "0", "retool recipe amount"),
    ],
)
def test_verify_retool_fabricate_attributes(
    env: dict[str, Path], attr_name: str, attr_val: str, expected_msg: str
) -> None:
    """Wrong suitablefabricators, requiredtime, requiresrecipe, or amount fails verify."""
    path = env["out"] / "frogweps.xml"

    def mutate_fab(root: ET.Element) -> None:
        item = dict(verify.items_under(root))["muw_ranged_own"]
        fab = item.find("Fabricate")
        assert fab is not None
        fab.attrib[attr_name] = attr_val

    edit_xml(path, mutate_fab)
    assert any(expected_msg in f for f in verify_fixture(env))


@pytest.mark.parametrize(("attr_name", "bad_val"), [("level", "50"), ("identifier", "mechanical")])
def test_verify_retool_wrong_skill(
    env: dict[str, Path], attr_name: str, bad_val: str
) -> None:
    """Changing RequiredSkill identifier or level fails verify."""
    path = env["out"] / "frogweps.xml"

    def mutate_skill(root: ET.Element) -> None:
        item = dict(verify.items_under(root))["muw_ranged_own"]
        sk = item.find("Fabricate/RequiredSkill")
        assert sk is not None
        sk.attrib[attr_name] = bad_val

    edit_xml(path, mutate_skill)
    assert any("required skills" in f for f in verify_fixture(env))


@pytest.mark.parametrize("count_mode", ["zero", "two"])
def test_verify_retool_self_ingredient_count(env: dict[str, Path], count_mode: str) -> None:
    """0 or 2 self RequiredItems fail verify."""
    path = env["out"] / "frogweps.xml"

    def mutate_self(root: ET.Element) -> None:
        item = dict(verify.items_under(root))["muw_ranged_own"]
        fab = item.find("Fabricate")
        assert fab is not None
        self_req = next(
            r for r in fab.findall("RequiredItem") if r.attrib.get("identifier") == "muw_ranged_own"
        )
        if count_mode == "zero":
            fab.remove(self_req)
        else:
            ET.SubElement(
                fab,
                "RequiredItem",
                {
                    "identifier": "muw_ranged_own",
                    "usecondition": "false",
                    "mincondition": "0.0",
                    "maxcondition": "1.0",
                },
            )

    edit_xml(path, mutate_self)
    assert any("expected 1 self RequiredItem" in f for f in verify_fixture(env))


def test_verify_retool_self_ingredient_amount(env: dict[str, Path]) -> None:
    """Self RequiredItem with amount != 1 fails verify."""
    path = env["out"] / "frogweps.xml"

    def bump_self_amt(root: ET.Element) -> None:
        item = dict(verify.items_under(root))["muw_ranged_own"]
        for req in item.findall("Fabricate/RequiredItem"):
            if req.attrib.get("identifier") == "muw_ranged_own":
                req.attrib["amount"] = "2"

    edit_xml(path, bump_self_amt)
    assert any("self RequiredItem amount must be 1" in f for f in verify_fixture(env))


# --- K(2). Package checks ---


@pytest.mark.parametrize(
    ("mutator_kind", "expected_msg"),
    [
        ("root_tag", "filelist root"),
        ("name", "filelist root"),
        ("modversion", "filelist root"),
        ("corepackage", "filelist root"),
        ("gameversion", "filelist root"),
        ("altnames", "filelist root"),
        ("non_moddir", "not %ModDir%-relative"),
        ("duplicate_entry", "duplicate filelist entries"),
    ],
)
def test_verify_filelist_metadata_and_entries(
    env: dict[str, Path], mutator_kind: str, expected_msg: str
) -> None:
    """Bad filelist root/metadata, non-%ModDir% path, or duplicate entry fails verify."""
    fl_path = env["out"] / "filelist.xml"

    def mutate(root: ET.Element) -> None:
        if mutator_kind == "root_tag":
            root.tag = "package"
        elif mutator_kind == "name":
            root.attrib["name"] = "Wrong Name"
        elif mutator_kind == "modversion":
            root.attrib["modversion"] = "2.0.0"
        elif mutator_kind == "corepackage":
            root.attrib["corepackage"] = "true"
        elif mutator_kind == "altnames":
            del root.attrib["altnames"]
        elif mutator_kind == "gameversion":
            root.attrib["gameversion"] = "0.0.0.0"
        elif mutator_kind == "non_moddir":
            ET.SubElement(root, "Item", {"file": "frogweps.xml"})
        elif mutator_kind == "duplicate_entry":
            ET.SubElement(root, "Item", {"file": "%ModDir%/frogweps.xml"})

    edit_xml(fl_path, mutate)
    assert any(expected_msg in f for f in verify_fixture(env))


def test_verify_unlisted_xml_on_disk(env: dict[str, Path]) -> None:
    """An unlisted XML file on disk fails the XML-on-disk vs filelist check."""
    write(env["out"] / "extra.xml", "<Items />\n")
    assert any("filelist XMLs" in f for f in verify_fixture(env))


@pytest.mark.parametrize("rel", ["frogweps.xml", "particles.xml", "Localization/Russian.xml"])
def test_verify_missing_listed_file(env: dict[str, Path], rel: str) -> None:
    """Deleting a listed item, particles, or text XML fails verify."""
    (env["out"] / rel).unlink()
    failures = verify_fixture(env)
    assert any(f"missing listed file: {rel}" in f for f in failures)


def test_verify_unparsable_filelist(env: dict[str, Path]) -> None:
    """Malformed filelist.xml returns a parse failure without traceback."""
    write(env["out"] / "filelist.xml", "<contentpackage><broken>")
    assert any("filelist.xml: cannot parse" in f for f in verify_fixture(env))


def test_verify_cr_line_endings(env: dict[str, Path]) -> None:
    """CR line endings in a shipped XML fail verify."""
    p = env["out"] / "particles.xml"
    p.write_bytes(p.read_bytes().replace(b"\n", b"\r\n"))
    assert any("particles.xml: CR line endings" in f for f in verify_fixture(env))


def test_verify_utf8_bom(env: dict[str, Path]) -> None:
    """UTF-8 BOM in a shipped XML fails verify."""
    p = env["out"] / "particles.xml"
    p.write_bytes(b"\xef\xbb\xbf" + p.read_bytes())
    assert any("particles.xml: UTF-8 BOM present" in f for f in verify_fixture(env))


def test_verify_overridden_twice(env: dict[str, Path]) -> None:
    """Defining the same vanilla override twice fails verify."""
    ov_path = env["out"] / "Items/Vanilla/Items/Weapons/weapons.xml"

    def dup_override(root: ET.Element) -> None:
        ov = root.find("Override")
        assert ov is not None
        ov.append(ET.fromstring('<Item identifier="spearunique" />'))

    edit_xml(ov_path, dup_override)
    assert any("spearunique: overridden twice" in f for f in verify_fixture(env))


def test_verify_defined_twice_in_muw(env: dict[str, Path]) -> None:
    """Defining the same MUW item twice fails verify."""
    muw_path = env["out"] / "frogweps.xml"

    def dup_muw(root: ET.Element) -> None:
        root.append(ET.fromstring('<Item identifier="muw_craftable" />'))

    edit_xml(muw_path, dup_muw)
    assert any("muw_craftable: defined twice in MUW" in f for f in verify_fixture(env))


def test_verify_extra_vanilla_override(env: dict[str, Path]) -> None:
    """Adding an unexpected vanilla override fails verify."""
    ov_path = env["out"] / "Items/Vanilla/Items/Weapons/weapons.xml"

    def add_extra(root: ET.Element) -> None:
        ov = root.find("Override")
        assert ov is not None
        ET.SubElement(ov, "Item", {"identifier": "rifle"})

    edit_xml(ov_path, add_extra)
    assert any("vanilla override set differs" in f and "rifle" in f for f in verify_fixture(env))


def test_verify_missing_vanilla_override(env: dict[str, Path]) -> None:
    """Removing a required vanilla override fails verify."""
    ov_path = env["out"] / "Items/Vanilla/Items/Weapons/weapons.xml"

    def remove_one(root: ET.Element) -> None:
        ov = root.find("Override")
        assert ov is not None
        for child in list(ov):
            if child.attrib.get("identifier") == "spearunique":
                ov.remove(child)

    edit_xml(ov_path, remove_one)
    assert any(
        "vanilla override set differs" in f and "spearunique" in f for f in verify_fixture(env)
    )


@pytest.mark.parametrize(
    ("xml_body", "expected_msg"),
    [
        ("<Other><Override><Item identifier='a' /></Override></Other>", "not bare <Items>"),
        ("<Items>junk<Override><Item identifier='a' /></Override></Items>", "not bare <Items>"),
        (
            "<Items><Override><Item identifier='a' /></Override><Override /></Items>",
            "not one <Override>",
        ),
        (
            "<Items><Override>junk<Item identifier='a' /></Override></Items>",
            "text around or inside <Override>",
        ),
        (
            "<Items><Override><Item identifier='a' /></Override>junk</Items>",
            "text around or inside <Override>",
        ),
        (
            "<Items><Override><Item /></Override></Items>",
            "without an identifier in <Override>",
        ),
        (
            "<Items><Override><Override /></Override></Items>",
            "without an identifier in <Override>",
        ),
        (
            "<Items><Override><Item identifier='a' />junk</Override></Items>",
            "text after <Item> in <Override>",
        ),
    ],
)
def test_check_override_structure_all_problems(xml_body: str, expected_msg: str) -> None:
    """Every structural violation in check_override_structure is reported."""
    _, problems = verify.check_override_structure(ET.fromstring(xml_body))
    assert any(expected_msg in p for p in problems)


def test_verify_reports_override_structure_problem_end_to_end(env: dict[str, Path]) -> None:
    """Override structural violations are surfaced by verify.check()."""
    ov_path = env["out"] / "Items/Vanilla/Items/Weapons/weapons.xml"

    def add_second_override(root: ET.Element) -> None:
        ET.SubElement(root, "Override")

    edit_xml(ov_path, add_second_override)
    assert any("not one <Override>" in f for f in verify_fixture(env))


def test_verify_unexpected_fabricate(env: dict[str, Path]) -> None:
    """Unexpected <Fabricate> on a non-retool item fails verify."""
    ov_path = env["out"] / "Items/Vanilla/Items/Weapons/weapons.xml"

    def add_fab_to_spear(root: ET.Element) -> None:
        spear = dict(verify.items_under(root))["spearunique"]
        ET.SubElement(spear, "Fabricate", {"suitablefabricators": "fabricator"})

    edit_xml(ov_path, add_fab_to_spear)
    assert any("spearunique: unexpected <Fabricate>" in f for f in verify_fixture(env))


def test_verify_missing_retool_target(env: dict[str, Path]) -> None:
    """Removing a retool target from the built package fails verify."""
    muw_path = env["out"] / "frogweps.xml"

    def drop_target(root: ET.Element) -> None:
        item = dict(verify.items_under(root))["muw_ranged_own"]
        root.remove(item)

    edit_xml(muw_path, drop_target)
    assert any(
        "muw_ranged_own: retool target missing from built package" in f
        for f in verify_fixture(env)
    )


@pytest.mark.parametrize("rel", ["Textures/unused.png", "Sounds/unused.ogg"])
def test_verify_unreferenced_asset(env: dict[str, Path], rel: str) -> None:
    """Unreferenced files under Textures/ or Sounds/ fail verify."""
    write(env["out"] / rel, "data")
    assert any(f"unreferenced asset shipped: {rel}" in f for f in verify_fixture(env))


def test_verify_english_xml_shipped(env: dict[str, Path]) -> None:
    """Shipping Localization/English.xml fails verify."""
    write(env["out"] / "Localization/English.xml", "<infotexts />\n")
    assert any("dead file Localization/English.xml" in f for f in verify_fixture(env))


def test_verify_missing_game_asset(env: dict[str, Path]) -> None:
    """Referencing a nonexistent game asset fails verify."""
    muw_path = env["out"] / "frogweps.xml"

    def break_game_snd(root: ET.Element) -> None:
        snd = root.find(".//Sound")
        assert snd is not None
        snd.attrib["file"] = "Content/Items/Jobgear/does_not_exist.ogg"

    edit_xml(muw_path, break_game_snd)
    assert any("missing game asset" in f for f in verify_fixture(env))


# --- K(3). compare_trees ---


def test_compare_trees_detects_missing_extra_and_changed_files(tmp_path: Path) -> None:
    """compare_trees catches missing files, extra files, and changed bytes."""
    built = tmp_path / "built"
    fresh = tmp_path / "fresh"
    write(built / "same.txt", "ok")
    write(fresh / "same.txt", "ok")
    assert verify.compare_trees(built, fresh) == []

    write(fresh / "only_fresh.txt", "new")
    write(built / "only_built.txt", "old")
    write(built / "diff.txt", "a")
    write(fresh / "diff.txt", "b")

    diffs = verify.compare_trees(built, fresh)
    assert any("only_fresh.txt" in d and "missing from" in d for d in diffs)
    assert any("only_built.txt" in d and "not made by a fresh build" in d for d in diffs)
    assert any("diff.txt" in d and "differs from a fresh build" in d for d in diffs)


# --- K(4). DROPPED_PARTS and exact 5-slot boundary ---


def test_dropped_parts_removal_and_exact_five_slot_boundary() -> None:
    """DROPPED_PARTS drops listed scrap so 5 slots fit; 5 ingredients succeed while 6 fail."""
    four_parts = "".join(f'<Item identifier="part{n}" />' for n in range(4))
    five_slot_item = ET.fromstring(
        f'<Item identifier="fivegun" category="Weapon"><Deconstruct>{four_parts}</Deconstruct>'
        "<RangedWeapon /></Item>"
    )
    parts = build.add_retool_recipe(five_slot_item, {}, {"fivegun": None})
    assert len(parts) == 4
    assert len(five_slot_item.findall("Fabricate/RequiredItem")) == 5

    # Heavy nuclear gun has 4 parts + lead (5 parts -> 6 slots without DROPPED_PARTS).
    nuke_item = ET.fromstring(
        f'<Item identifier="frogsheavynucleargun" category="Weapon">'
        f'<Deconstruct>{four_parts}<Item identifier="lead" /></Deconstruct>'
        "<RangedWeapon /></Item>"
    )
    nuke_parts = build.add_retool_recipe(nuke_item, {}, {"frogsheavynucleargun": None})
    assert [p[0] for p in nuke_parts] == ["part0", "part1", "part2", "part3"]
    req_ids = [r.attrib["identifier"] for r in nuke_item.findall("Fabricate/RequiredItem")]
    assert "lead" not in req_ids
    assert len(req_ids) == 5

    # Same 5 parts on an item NOT in DROPPED_PARTS exceeds 5 slots and fails.
    six_slot_item = ET.fromstring(
        f'<Item identifier="sixgun" category="Weapon">'
        f'<Deconstruct>{four_parts}<Item identifier="lead" /></Deconstruct>'
        "<RangedWeapon /></Item>"
    )
    with pytest.raises(build.BuildError, match="input slots"):
        build.add_retool_recipe(six_slot_item, {}, {"sixgun": None})


# --- K(5). DLC path rewriting ---


def test_dlc_override_rewrites_bare_and_moddir_textures(
    env: dict[str, Path], tmp_path: Path
) -> None:
    """A DLC redefining an override target rewrites bare and %ModDir% textures and passes verify."""
    game = env["game"]
    dlc_dir = game / "DLC" / "TestDLC"
    write(
        dlc_dir / "filelist.xml",
        '<contentpackage name="Test DLC">'
        '<Item file="%ModDir%/Items/Weapons/dlc_weapons.xml" />'
        "</contentpackage>",
    )
    write(
        dlc_dir / "Items/Weapons/dlc_weapons.xml",
        """<Items>
  <Item identifier="shotgununique" category="Weapon" tags="weapon,gun">
    <PreferredContainer secondary="wrecksecarmcab,abandonedsecarmcab,piratesecarmcab" spawnprobability="0.05" />
    <Deconstruct time="10"><Item identifier="steel" /><Item identifier="titaniumaluminiumalloy" /></Deconstruct>
    <Sprite texture="dlc_gun.png" sourcerect="0,0,10,10" />
    <InventoryIcon texture="%ModDir%/Textures/dlc_icon.png" sourcerect="0,0,10,10" />
    <RangedWeapon reload="0.5" />
    <Quality><QualityStat stattype="FirepowerMultiplier" value="0.1" /></Quality>
  </Item>
</Items>""",
    )
    write(dlc_dir / "Items/Weapons/dlc_gun.png", "png")
    write(dlc_dir / "Textures/dlc_icon.png", "png")

    dlc_out = tmp_path / "dlc_out"
    build.build(
        game, dlc_out, env["src"], env["assets"], retool_targets=FIXTURE_RETOOL_TARGETS
    )
    out_xml = dlc_out / "Items/TestDLC/Items/Weapons/dlc_weapons.xml"
    assert out_xml.is_file()
    shotgun = dict(verify.items_under(ET.parse(out_xml).getroot()))["shotgununique"]
    assert shotgun.find("Sprite").attrib["texture"] == "%ModDir:Test DLC%/Items/Weapons/dlc_gun.png"  # type: ignore[union-attr]
    assert (
        shotgun.find("InventoryIcon").attrib["texture"]  # type: ignore[union-attr]
        == "%ModDir:Test DLC%/Textures/dlc_icon.png"
    )
    failures, _ = verify.check(
        game,
        dlc_out,
        staleness=False,
        upstream_ids=FIXTURE_UPSTREAM_IDS,
        retool_targets=FIXTURE_RETOOL_TARGETS,
        allowed_non_retool_fab={"muw_craftable"},
        src_dir=env["src"],
    )
    assert failures == []

    # Zero-byte DLC asset fails verify
    (dlc_dir / "Textures/dlc_icon.png").write_bytes(b"")
    failures, _ = verify.check(
        game,
        dlc_out,
        staleness=False,
        upstream_ids=FIXTURE_UPSTREAM_IDS,
        retool_targets=FIXTURE_RETOOL_TARGETS,
        allowed_non_retool_fab={"muw_craftable"},
        src_dir=env["src"],
    )
    assert any("zero-byte DLC asset" in f for f in failures)


# --- K(6). Build guards ---


def test_build_spawn_rule_matching_two_containers_raises() -> None:
    """Spawn rule matching 2 PreferredContainers raises BuildError."""
    el = ET.fromstring(
        '<Item identifier="shotgununique">'
        '<PreferredContainer secondary="wrecksecarmcab,abandonedsecarmcab" spawnprobability="0.05" />'
        '<PreferredContainer secondary="wrecksecarmcab,abandonedsecarmcab" spawnprobability="0.02" />'
        "</Item>"
    )
    with pytest.raises(build.BuildError, match="matched 2"):
        build.apply_spawn_rules(el, "shotgununique")


def test_build_two_spawn_rules_matching_one_container_raises() -> None:
    """Two spawn rules matching the same PreferredContainer raise BuildError."""
    el = ET.fromstring(
        '<Item identifier="flamerunique">'
        '<PreferredContainer secondary="wreckstoragecab,abandonedstoragecab,wreckarmcab" spawnprobability="0.05" />'
        "</Item>"
    )
    with pytest.raises(build.BuildError, match="duplicate spawn rule match"):
        build.apply_spawn_rules(el, "flamerunique")


def test_build_add_retool_guards_existing_fabricate_and_fallback_deconstruct() -> None:
    """Item with existing <Fabricate> or fallback item with own <Deconstruct> raises BuildError."""
    has_fab = ET.fromstring(
        '<Item identifier="g1" category="Weapon">'
        '<Deconstruct><Item identifier="steel" /></Deconstruct>'
        '<Fabricate suitablefabricators="fabricator" />'
        "</Item>"
    )
    with pytest.raises(build.BuildError, match="already has a <Fabricate>"):
        build.add_retool_recipe(has_fab, {}, {"g1": None})

    has_dec = ET.fromstring(
        '<Item identifier="g2" category="Weapon">'
        '<Deconstruct><Item identifier="steel" /></Deconstruct>'
        "</Item>"
    )
    with pytest.raises(build.BuildError, match="has its own <Deconstruct>"):
        build.add_retool_recipe(has_dec, {"rifle": [("steel", 1)]}, {"g2": "rifle"})


def test_build_guards_missing_fallback_override_and_retool_targets(
    env: dict[str, Path], tmp_path: Path
) -> None:
    """Missing fallback, partless fallback, missing override, and missing retool target raise."""
    game, src, assets = env["game"], env["src"], env["assets"]

    # Missing fallback vanilla item
    bad_fb = {**FIXTURE_RETOOL_TARGETS, "muw_ranged_fallback": "nonexistent_vanilla"}
    with pytest.raises(build.BuildError, match="fallback vanilla item 'nonexistent_vanilla' not found"):
        build.build(game, tmp_path / "o1", src, assets, retool_targets=bad_fb)

    # Missing retool target
    extra_target = {**FIXTURE_RETOOL_TARGETS, "ghost_weapon": None}
    with pytest.raises(build.BuildError, match="retool targets not found"):
        build.build(game, tmp_path / "o2", src, assets, retool_targets=extra_target)

    # Fallback item with no Deconstruct outputs
    weapons_path = game / "Content/Items/Weapons/weapons.xml"
    orig_weapons = weapons_path.read_bytes()
    edit_xml(
        weapons_path,
        lambda root: dict(verify.items_under(root))["rifle"].remove(
            dict(verify.items_under(root))["rifle"].find("Deconstruct")  # type: ignore[arg-type]
        ),
    )
    with pytest.raises(build.BuildError, match="has no Deconstruct outputs"):
        build.build(game, tmp_path / "o3", src, assets, retool_targets=FIXTURE_RETOOL_TARGETS)
    weapons_path.write_bytes(orig_weapons)

    # Missing vanilla override target
    edit_xml(
        weapons_path,
        lambda root: root.remove(dict(verify.items_under(root))["spearunique"]),
    )
    with pytest.raises(build.BuildError, match="vanilla override target 'spearunique' not found"):
        build.build(game, tmp_path / "o4", src, assets, retool_targets=FIXTURE_RETOOL_TARGETS)


# --- K(7). deconstruct_parts ---


def test_deconstruct_parts_sums_skips_non_positive_and_rejects_invalid() -> None:
    """Repeated identifiers sum, amount<=0 is skipped, and invalid amount raises BuildError."""
    el = ET.fromstring(
        '<Item identifier="x"><Deconstruct>'
        '<Item identifier="Steel" />'
        '<Item identifier="steel" amount="2" />'
        '<Item identifier="iron" amount="0" />'
        '<Item identifier="lead" amount="-3" />'
        '<Item identifier="plastic" amount="1" />'
        "</Deconstruct></Item>"
    )
    assert build.deconstruct_parts(el) == [("Steel", 3), ("plastic", 1)]

    bad = ET.fromstring(
        '<Item identifier="x"><Deconstruct><Item identifier="steel" amount="many" /></Deconstruct></Item>'
    )
    with pytest.raises(build.BuildError, match="invalid Deconstruct amount"):
        build.deconstruct_parts(bad)


@pytest.mark.skipif(
    not (GAME_DIR / "Content/ContentPackages/Vanilla.xml").is_file(),
    reason="Barotrauma install not available",
)
def test_real_game_build_and_verify(tmp_path: Path) -> None:
    """Full build and verification pass against the installed Barotrauma game."""
    out = tmp_path / "MUWR"
    build.build(GAME_DIR, out)
    failures, count = verify.check(GAME_DIR, out, staleness=True)
    assert failures == []
    assert count == 50  # 6 vanilla overrides + 44 MUW items

    # Confirm the 3 fixed MUW quality stats and the holdtrigger typo fix.
    frog = ET.parse(out / "frogweps.xml").getroot()
    by_id = {ident: el for ident, el in verify.items_under(frog)}
    for ident in ("frogsrhinounique", "frogssingleactionrevolver", "frogspirahna"):
        stats = [
            verify.low(qs).get("stattype")
            for qs in by_id[ident].findall("Quality/QualityStat")
        ]
        assert stats == ["FirepowerMultiplier"]

    pirahna_rw = by_id["frogspirahna"].find("RangedWeapon")
    assert pirahna_rw is not None
    assert pirahna_rw.attrib.get("holdtrigger") == "false"
    assert "holdtigger" not in pirahna_rw.attrib

    # Confirm excluded items have no retool recipe and dead files are not shipped.
    assert by_id["frogsbuzzsaw"].find("Fabricate") is None
    assert by_id["frogswatcherseye"].find("Fabricate") is None
    assert not (out / "Textures/Crosshairs.png").exists()
    assert not (out / "Localization/English.xml").exists()

    # Confirm all 27 retool recipes carry mincondition="0.0" and maxcondition="1.0",
    # and upstream_ids.txt equals the built MUW item set (44 ids).
    weapons = ET.parse(out / "Items/Vanilla/Items/Weapons/weapons.xml").getroot()
    all_built = {**dict(verify.items_under(weapons)), **by_id}
    for ident in build.RETOOL_TARGETS:
        self_reqs = [
            r
            for r in all_built[ident].findall("Fabricate/RequiredItem")
            if r.attrib.get("identifier", "").lower() == ident
        ]
        assert len(self_reqs) == 1
        assert self_reqs[0].attrib.get("usecondition") == "false"
        assert self_reqs[0].attrib.get("mincondition") == "0.0"
        assert self_reqs[0].attrib.get("maxcondition") == "1.0"
    assert verify.load_upstream_identifiers() == set(by_id)
    assert len(by_id) == 44


# --- Balance changes ---


def _frogweps_by_id() -> dict[str, ET.Element]:
    root = ET.parse(build.DEFAULT_SRC / "frogweps.xml").getroot()
    return {ident: el for ident, el in verify.items_under(root)}


def _check_frogsliquiddeath(item: ET.Element) -> None:
    price = item.find("Price")
    assert price is not None and price.attrib.get("baseprice") == "400"

    melee = item.find("MeleeWeapon")
    assert melee is not None
    assert melee.attrib.get("HitOnlyCharacters") == "true"
    req_skill = melee.find("RequiredSkill")
    assert req_skill is not None
    assert req_skill.attrib.get("identifier") == "medical"
    assert req_skill.attrib.get("level") == "60"

    # Consumed once per hit (cyanide OnSuccess/OnFailure pattern, no extra OnUse drain).
    consume_effects = [
        se
        for se in melee.findall("StatusEffect")
        if se.attrib.get("target") == "This" and "Condition" in se.attrib
    ]
    assert {(se.attrib.get("type"), se.attrib.get("Condition"), se.attrib.get("setvalue")) for se in consume_effects} == {
        ("OnSuccess", "-100.0", "true"),
        ("OnFailure", "-100.0", "true"),
    }

    # Melee organdamage uses OnSuccess (4/s) and OnFailure (2/s), no OnImpact.
    assert [se for se in melee.findall("StatusEffect") if se.attrib.get("type") == "OnImpact"] == []
    poison_effects = [
        se for se in melee.findall("StatusEffect") if se.attrib.get("tags") == "poison"
    ]
    assert len(poison_effects) == 2
    by_type = {se.attrib.get("type"): se for se in poison_effects}
    for action_type, expected_amount in (("OnSuccess", "4"), ("OnFailure", "2")):
        se = by_type[action_type]
        assert se.attrib.get("target") == "UseTarget"
        assert se.attrib.get("duration") == "10"
        assert se.attrib.get("delay") == "1.0"
        aff = se.find("Affliction[@identifier='organdamage']")
        assert aff is not None and aff.attrib.get("amount") == expected_amount

    hint = item.find("SkillRequirementHint")
    assert hint is not None
    assert hint.attrib.get("identifier") == "medical"
    assert hint.attrib.get("level") == "60"

    proj = item.find("Projectile")
    assert proj is not None
    assert "inheritstatuseffectsfrom" not in {k.lower() for k in proj.attrib}
    proj_poison = proj.find("StatusEffect[@tags='poison']")
    assert proj_poison is not None
    assert proj_poison.attrib.get("type") == "OnImpact"
    assert proj_poison.attrib.get("duration") == "4.0"
    proj_aff = proj_poison.find("Affliction[@identifier='organdamage']")
    assert proj_aff is not None and proj_aff.attrib.get("amount") == "8"


def _check_frogsbigscrapcannon(item: ET.Element) -> None:
    rw = item.find("RangedWeapon")
    price = item.find("Price")
    assert rw is not None and rw.attrib.get("projectilecount") == "1"
    assert price is not None and price.attrib.get("baseprice") == "900"


def _check_frogsparalyzantsprayer(item: ET.Element) -> None:
    rt = item.find("RepairTool")
    assert rt is not None
    stun = rt.find("StatusEffect[@type='OnUse'][@target='Limb']/Affliction[@identifier='stun']")
    assert stun is not None and stun.attrib.get("amount") == "4"
    req_skill = rt.find("RequiredSkill")
    assert req_skill is not None
    assert req_skill.attrib.get("identifier") == "weapons"
    assert req_skill.attrib.get("level") == "30"


def _check_frogsbuzzsaw(item: ET.Element) -> None:
    se = item.find("RepairTool/StatusEffect[@type='OnSuccess'][@target='Limb']")
    assert se is not None
    lac = se.find("Affliction[@identifier='lacerations']")
    bld = se.find("Affliction[@identifier='bleeding']")
    assert lac is not None and lac.attrib.get("strength") == "25"
    assert bld is not None and bld.attrib.get("amount") == "8"


def _check_frogsinfusedhuskstinger(item: ET.Element) -> None:
    atk = item.find("MeleeWeapon/Attack")
    assert atk is not None
    husk = atk.find("Affliction[@identifier='huskinfection']")
    para = atk.find("Affliction[@identifier='paralysis']")
    assert husk is not None and husk.attrib.get("strength") == "10"
    assert para is not None and para.attrib.get("strength") == "3"


def _check_frogshusksprayer(item: ET.Element) -> None:
    rt = item.find("RepairTool")
    assert rt is not None
    drain_effects = [
        se
        for se in rt.findall("StatusEffect")
        if se.attrib.get("targettype") == "Contained" and "Condition" in se.attrib
    ]
    assert len(drain_effects) == 3
    assert {
        (se.attrib.get("type"), se.attrib.get("targets"), se.attrib.get("Condition"))
        for se in drain_effects
    } == {
        ("OnUse", "oxygentank", "-4.0"),
        ("OnUse", "oxygenitetank", "-2.0"),
        ("OnUse", "weldingfueltank,incendiumfueltank", "-9.0"),
    }
    husk = rt.find(
        "StatusEffect[@type='OnUse'][@target='UseTarget']/Affliction[@identifier='huskinfection']"
    )
    assert husk is not None and husk.attrib.get("amount") == "3"


def _check_frogswatcherseye(item: ET.Element) -> None:
    rt = item.find("RepairTool")
    assert rt is not None
    assert rt.attrib.get("range") == "300"
    req = rt.find("RequiredItems")
    assert req is not None
    assert req.attrib.get("items") == "alienpowercell"
    assert req.attrib.get("type") == "Contained"
    assert req.attrib.get("msg") == "ItemMsgAmmoRequired"
    drain = rt.find("StatusEffect[@type='OnUse'][@targettype='Contained']")
    assert drain is not None and drain.attrib.get("Condition") == "-5.0"

    ic = item.find("ItemContainer")
    assert ic is not None
    assert ic.attrib.get("capacity") == "1"
    assert ic.attrib.get("maxstacksize") == "1"
    assert ic.attrib.get("hideitems") == "true"
    assert ic.attrib.get("containedstateindicatorstyle") == "battery"
    containable = ic.find("Containable")
    assert containable is not None and containable.attrib.get("items") == "alienpowercell"
    assert "alien power cell" in item.attrib.get("description", "").lower()


def _check_frogsmilitaryassaultrifle(item: ET.Element) -> None:
    rw = item.find("RangedWeapon")
    assert rw is not None and rw.attrib.get("reload") == "0.15"
    se = item.find("Holdable/StatusEffect[@type='OnActive'][@target='Character']")
    assert se is not None
    assert se.attrib.get("SpeedMultiplier") == "0.9"
    assert se.attrib.get("setvalue") == "true"


def _check_frogsviperunique(item: ET.Element) -> None:
    rw = item.find("RangedWeapon")
    assert rw is not None and rw.attrib.get("reload") == "0.075"


def _check_frogsbullpupassaultrifle(item: ET.Element) -> None:
    rw = item.find("RangedWeapon")
    price = item.find("Price")
    assert rw is not None
    assert rw.attrib.get("spread") == "1"
    assert rw.attrib.get("unskilledspread") == "8"
    assert rw.attrib.get("reload") == "0.24"
    # The gun is semi-automatic: aiming cuts the reload to this timer, so it caps the click rate.
    caps = [
        value
        for el in rw.iter()
        for key, value in el.attrib.items()
        if key == "ReloadTimer"
    ]
    assert caps == ["lte 0.24", "0.24", "gt 0.24"]
    assert price is not None and price.attrib.get("baseprice") == "1600"
    assert item.find("Holdable/StatusEffect[@ReloadTimer]") is not None
    assert rw.find("StatusEffect[@ReloadTimer]") is not None


def _check_frogssmallboreunique(item: ET.Element) -> None:
    rw = item.find("RangedWeapon")
    price = item.find("Price")
    assert rw is not None and rw.attrib.get("reload") == "0.15"
    assert price is not None and price.attrib.get("baseprice") == "1400"


def _check_frogsheavynucleargun(item: ET.Element) -> None:
    rw = item.find("RangedWeapon")
    price = item.find("Price")
    assert rw is not None and rw.attrib.get("weapondamagemodifier") == "2.0"
    assert price is not None and price.attrib.get("baseprice") == "1800"


def _check_frogsniperrifle(item: ET.Element) -> None:
    rw = item.find("RangedWeapon")
    assert rw is not None and rw.attrib.get("weapondamagemodifier") == "1.2"


def _check_frogslongdivingknife(item: ET.Element) -> None:
    bld = item.find("MeleeWeapon/Attack/Affliction[@identifier='bleeding']")
    assert bld is not None and bld.attrib.get("strength") == "20"


def _check_frogskatana(item: ET.Element) -> None:
    atk = item.find("MeleeWeapon/Attack")
    assert atk is not None
    lac = atk.find("Affliction[@identifier='lacerations']")
    bld = atk.find("Affliction[@identifier='bleeding']")
    assert lac is not None and lac.attrib.get("strength") == "30"
    assert bld is not None and bld.attrib.get("strength") == "12"


def _check_frogspyschoknife(item: ET.Element) -> None:
    se = item.find("MeleeWeapon/StatusEffect[@type='OnActive'][@target='Character']")
    assert se is not None and se.attrib.get("SpeedMultiplier") == "1.15"


def _check_frogsshockriotshield(item: ET.Element) -> None:
    assert item.attrib.get("health") == "150"


def _check_frogsgoldenstatue(item: ET.Element) -> None:
    price = item.find("Price")
    assert price is not None and price.attrib.get("baseprice") == "5000"


def _check_frogssingleactionrevolver(item: ET.Element) -> None:
    price = item.find("Price")
    assert price is not None and price.attrib.get("baseprice") == "300"


def _check_frogscompactautoshotgun(item: ET.Element) -> None:
    price = item.find("Price")
    assert price is not None and price.attrib.get("baseprice") == "1400"


def _check_frogsslapglove(item: ET.Element) -> None:
    price = item.find("Price")
    assert price is not None and price.attrib.get("baseprice") == "50"


def _check_frogscannonball(item: ET.Element) -> None:
    price = item.find("Price")
    atk = item.find("Projectile/Attack")
    assert price is not None and price.attrib.get("baseprice") == "100"
    assert atk is not None and atk.attrib.get("structuredamage") == "40"


BALANCE_CHECKS = [
    ("frogsliquiddeath", _check_frogsliquiddeath),
    ("frogsbigscrapcannon", _check_frogsbigscrapcannon),
    ("frogsparalyzantsprayer", _check_frogsparalyzantsprayer),
    ("frogsbuzzsaw", _check_frogsbuzzsaw),
    ("frogsinfusedhuskstinger", _check_frogsinfusedhuskstinger),
    ("frogshusksprayer", _check_frogshusksprayer),
    ("frogswatcherseye", _check_frogswatcherseye),
    ("frogsmilitaryassaultrifle", _check_frogsmilitaryassaultrifle),
    ("frogsviperunique", _check_frogsviperunique),
    ("frogsbullpupassaultrifle", _check_frogsbullpupassaultrifle),
    ("frogssmallboreunique", _check_frogssmallboreunique),
    ("frogsheavynucleargun", _check_frogsheavynucleargun),
    ("frogsniperrifle", _check_frogsniperrifle),
    ("frogslongdivingknife", _check_frogslongdivingknife),
    ("frogskatana", _check_frogskatana),
    ("frogspyschoknife", _check_frogspyschoknife),
    ("frogsshockriotshield", _check_frogsshockriotshield),
    ("frogsgoldenstatue", _check_frogsgoldenstatue),
    ("frogssingleactionrevolver", _check_frogssingleactionrevolver),
    ("frogscompactautoshotgun", _check_frogscompactautoshotgun),
    ("frogsslapglove", _check_frogsslapglove),
    ("frogscannonball", _check_frogscannonball),
]


@pytest.mark.parametrize(("ident", "checker"), BALANCE_CHECKS, ids=[c[0] for c in BALANCE_CHECKS])
def test_frogweps_balance_changes(ident: str, checker) -> None:
    """Every owner-approved MUW balance change is pinned in src/frogweps.xml."""
    items = _frogweps_by_id()
    assert ident in items
    checker(items[ident])


def test_frogweps_spawn_probability_counts() -> None:
    """All 35 MUW 0.015 spawn probabilities became 0.01; other probabilities are unchanged."""
    root = ET.parse(build.DEFAULT_SRC / "frogweps.xml").getroot()
    counts = Counter(
        pc.attrib["spawnprobability"]
        for pc in root.findall(".//PreferredContainer")
        if "spawnprobability" in pc.attrib
    )
    assert counts == {
        "0.01": 35,
        "0.02": 12,
        "0.04": 1,
        "0.005": 1,
        "1": 1,
    }
