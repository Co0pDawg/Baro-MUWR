"""Tests for tools/build.py and tools/verify.py: synthetic fixtures plus the real game."""

from __future__ import annotations

import xml.etree.ElementTree as ET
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


def test_build_fails_on_ambiguous_spawn_rule() -> None:
    """Spawn rule matching 0 PreferredContainers raises BuildError."""
    el = ET.fromstring('<Item identifier="shotgununique" category="Weapon" />')
    with pytest.raises(build.BuildError, match="matched 0"):
        build.apply_spawn_rules(el, "shotgununique")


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
