**This is not my original work.** This mod combines and updates three Barotrauma Workshop mods:
[More Unique Weapons (v1.1) [ENRU]](https://steamcommunity.com/sharedfiles/filedetails/?id=2900879567)
(Workshop ID `2900879567`) and
[Unique Weapon Spawn Adjustments](https://steamcommunity.com/sharedfiles/filedetails/?id=3166346778)
(Workshop ID `3166346778`) by
[frog](https://steamcommunity.com/profiles/76561198258403481), together with the retool concept from
[Weapons Retooled](https://steamcommunity.com/sharedfiles/filedetails/?id=2650900426)
(Workshop ID `2650900426`) by
[JakobWimsy](https://steamcommunity.com/profiles/76561198044439650) — all original art and design are
theirs; removed on request. See [CREDITS.md](CREDITS.md) for permissions and translator credits.

# More Unique Weapons Retooled - H&H Updated

A maintained rebuild for current Barotrauma (`1.15.38.1`, Home & Harbor compatible) that brings
together More Unique Weapons, Unique Weapon Spawn Adjustments, and Weapons Retooled into one
package.

## What the mod does

- **More Unique Weapons (44 items):** ports all 44 items, referenced art/sound assets, particles,
  and Russian localization, fixes 41 case-only `JobGear` paths for Linux compatibility, fixes a
  typo (`holdtigger` -> `holdtrigger`) on Black Pirahna, fixes the broken `StrikingPowerMultiplier`
  quality stat on Rhino, Antique Revolver, and Black Pirahna to `FirepowerMultiplier`, and applies
  the balance adjustments listed below.
- **Unique Weapon Spawn Adjustments (5 spawn overrides; 6 vanilla overrides total):** generated from
  your installed game's current XML for `shotgununique`, `smgunique`, `divingknifeunique`,
  `spearunique`, and `flamerunique`, applying only the `0.015` wreck/abandoned spawn-probability
  adjustments onto the matching current vanilla `PreferredContainer` entries. The lower chance
  applies to every container in that entry, pirate ones included. `grenadelauncher` has no spawn
  adjustment and is overridden only to add its retool recipe.
- **Retool fabricator recipes (27 unique weapons):** adds a Fabricator recipe (`Weapons` skill 60,
  20s) to the 4 quality-bearing vanilla uniques (`shotgununique`, `smgunique`, `divingknifeunique`,
  `grenadelauncher`) and 23 unique MUW weapons (18 ranged, 5 melee). Each recipe takes the weapon
  itself at any condition (`usecondition="false"`, `mincondition="0.0"`, `maxcondition="1.0"`) plus
  deconstruction-equivalent parts (the Heavy Fissile Accelerator leaves out its lead, to fit the
  fabricator's input slots) so you can retool found
  uniques for quality.
  - **Note on quality:** a retool **re-rolls quality** from scratch based on the crafter's skill
    and talents — it **can come out lower** than the weapon you put in.

## Balance changes

Compared to the original *More Unique Weapons* release, this package tunes the ported MUW items:

- **Spawn rates:** all 35 MUW `0.015` wreck/abandoned spawn probabilities are lowered to `0.01`
  (other probabilities — `0.02`, `0.04`, `0.005`, `1` — and the 5 vanilla `0.015` overrides are
  unchanged).
- **Death Venom (`frogsliquiddeath`):** base price raised to `400`; melee/injection now hits only
  characters, requires `Medical` skill `60` (with skill requirement hint), and deals `4` organ
  damage/s for `10s` on success (`2`/s on failure) while consuming the syringe once per hit; syringe
  gun projectile deals `8` organ damage/s for `4s`. In the original, only the syringe gun poisoned;
  a melee or health-screen use did nothing. Each dose is fixed damage: `40` per successful
  melee hit and `32` per syringe-gun hit, which is that percentage of a normal human's health and a
  smaller share of a bigger creature's.
- **Antique Cannon (`frogsbigscrapcannon`) & Cannonball (`frogscannonball`):** Antique Cannon fires
  `1` projectile per shot (down from `8`) and drops in base price to `900`; Cannonball drops in base
  price to `100` and structure damage to `40`.
- **Paralyzant Sprayer (`frogsparalyzantsprayer`):** stun reduced to `4` and requires `Weapons`
  skill `30`.
- **Shredder (`frogsbuzzsaw`):** lacerations lowered to `25` and bleeding to `8`.
- **Giftgiver (`frogsinfusedhuskstinger`):** husk infection lowered to `10` and paralysis to `3`.
- **Contamination Device (`frogshusksprayer`):** welding and incendium fuel now fire it (the original
  accepted those tanks but would not use them), every tank type now drains on every use
  (`OnUse`, not just failed uses) and husk infection is lowered to `3`.
- **Watchers Eye (`frogswatcherseye`):** range halved to `300`, and it now requires and drains an
  inserted alien power cell (`-5.0` condition per second while used).
- **Military Assault Rifle (`frogsmilitaryassaultrifle`):** reload slowed to `0.15` and adds the
  vanilla assault rifle's `0.9` movement-speed multiplier while held.
- **Viper Subcompact (`frogsviperunique`):** reload slowed to `0.075`.
- **Deadeye Bullpup (`frogsbullpupassaultrifle`):** still semi-automatic, but the shortest time between
  clicked shots rises from `0.12` to `0.24`, the vanilla assault rifle's rate, and spread is raised to
  `1` (`8` unskilled).
- **Thresher (`frogssmallboreunique`):** reload slowed to `0.15` and base price lowered to `1400`.
- **Heavy Fissile Accelerator (`frogsheavynucleargun`):** damage modifier lowered to `2.0` and base
  price to `1800`.
- **Mabuguren (`frogsniperrifle`):** damage modifier lowered to `1.2`.
- **Moloch Knife (`frogslongdivingknife`):** bleeding lowered to `20`.
- **Katana (`frogskatana`):** lacerations lowered to `30` and bleeding to `12`.
- **Choppy (`frogspyschoknife`):** active speed multiplier lowered to `1.15`.
- **Shock Shield (`frogsshockriotshield`):** health lowered to `150`.
- **Prices:** Solid Gold Statuette (`frogsgoldenstatue`) `5000`, Antique Revolver
  (`frogssingleactionrevolver`) `300`, Magnetic-Feed Autoshotgun (`frogscompactautoshotgun`) `1400`,
  and Slapping Glove (`frogsslapglove`) `50`.

## Compatibility

**Don't enable with the originals.** Disable *More Unique Weapons*, *Unique Weapon Spawn
Adjustments*, and *Weapons Retooled* before enabling this package; running them together causes
duplicate definitions and conflicting overrides.

## How to build

This repo does not commit generated vanilla XML. Build the complete package (`build/MUWR/`) from
your own Barotrauma installation:

```sh
python -I tools/build.py "D:/Steam Library/steamapps/common/Barotrauma"
python -I tools/verify.py "D:/Steam Library/steamapps/common/Barotrauma"
python -m pytest -q
```

Copy `build/MUWR/` into your game's `LocalMods/` folder (or pass `--out` pointing to a folder
under `LocalMods/`) and enable **More Unique Weapons Retooled - H&H Updated**. Rebuild and
re-verify after any game update so the 6 vanilla overrides stay current.

- `tools/build.py` stages each build beside `--out` and swaps it in only when complete, keeping
  the previous package intact on failure. It refuses unsafe `--out` targets (files, non-empty
  folders without this mod's `filelist.xml`, repo/game/`src/`/`assets/` roots or their ancestors,
  and paths inside `src/`, `assets/`, `Content/`, or `DLC/`; a `LocalMods/<folder>` target is
  allowed).
- `tools/verify.py` checks XML parsing (items, particles, and `Text` localization files),
  overrides, retool recipes, assets, and the 44 MUW identifiers listed in `tools/upstream_ids.txt`
  (no `upstream` branch is required).
- **After first publishing to Steam Workshop:** record the assigned numeric Workshop ID in
  `src/workshop_id.txt` so rebuilds write `steamworkshopid` into `filelist.xml` and `verify.py`
  checks it. Rebuilding over an existing `filelist.xml` whose `steamworkshopid` would be dropped
  or changed fails until `src/workshop_id.txt` matches. That check only sees the folder you
  build into: a folder you copy over by hand is not checked, so build straight into
  `LocalMods/<folder>` with `--out` if that is where you publish from.

## License

The MIT license in [LICENSE](LICENSE) covers only this repository's build/verification code and
documentation (`tools/`, `tests/`, `README.md`, `CREDITS.md`). It does not cover the original mod
art, sounds, or XML (which belong to their original authors) or Barotrauma's game XML generated by
`tools/build.py`. See [CREDITS.md](CREDITS.md).
