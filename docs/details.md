# More Unique Weapons Retooled: details

The full list of what the mod includes and every balance change. The README has the short version.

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

