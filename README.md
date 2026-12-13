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
  typo (`holdtigger` -> `holdtrigger`) on Black Pirahna, and fixes the broken `StrikingPowerMultiplier`
  quality stat on Rhino, Antique Revolver, and Black Pirahna to `FirepowerMultiplier`.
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
