# Changelog

## 1.0.0

First release, for Barotrauma 1.15.38.1. It replaces More Unique Weapons 1.1.50, Unique Weapon
Spawn Adjustments 1.0.1 and Weapons Retooled 1.0.4. The values below are compared with those
originals.

### Added

- Retool recipes for 27 weapons: the Boom Stick, Deadeye Carbine, Europan Handshake, Grenade
  Launcher and 23 of the new weapons. A retool takes the weapon (in any condition) plus its scrap
  parts, needs Weapons 60 and rolls a new quality, which can be lower than before.

### Removed

- The retool recipes Weapons Retooled had for the Revolver, SMG and Riot Shotgun. Vanilla can
  craft those new.

### Balance

| Item | Change |
|---|---|
| Military Assault Rifle | reload 0.12 → 0.15; 10% slower movement while held |
| Viper Subcompact | reload 0.06 → 0.075 |
| Thresher | reload 0.14 → 0.15; price 2220 → 1400 |
| Deadeye Bullpup | still semi-automatic; shortest time between clicked shots 0.12 → 0.24 s; spread 0 → 1, unskilled 0 → 8 |
| Magnetic-Feed Autoshotgun | price 2400 → 1400 |
| Heavy Fissile Accelerator | damage modifier 3.0 → 2.0; price 2450 → 1800 |
| Mabuguren | damage modifier 1.4 → 1.2 |
| Antique Revolver | price 3340 → 300 |
| Antique Cannon | projectiles per shot 8 → 1; price 4350 → 900 |
| Cannonball | hull damage 80 → 40; price 860 → 100 |
| Shredder | lacerations 80 → 25; bleeding 25 → 8 |
| Katana | lacerations 42 → 30; bleeding 18 → 12 |
| Moloch Knife | bleeding 40 → 20 |
| Choppy | movement speed 1.3× → 1.15× |
| Death Venom, melee and health screen | no poison (see Fixes) → 40 organ damage (20 on a failed use); needs Medical 60; hits characters only |
| Death Venom, syringe gun | 320 organ damage → 32 |
| Death Venom | price 70 → 400 |
| Paralyzant Sprayer | stun 24 → 4 per second; needs Weapons 30 |
| Watchers Eye | range 600 → 300; needs and drains an alien power cell |
| Contamination Device | tank drains on every use, not only failed ones; husk infection 8 → 3 |
| Giftgiver | husk infection 40 → 10; paralysis 8 → 3 |
| Shock Shield | health 800 → 150 |
| Solid Gold Statuette | price 20000 → 5000 |
| Slapping Glove | price 800 → 50 |

### Spawns

- The new weapons' 1.5% wreck and abandoned-outpost chances are now 1%.
- Boom Stick, Deadeye Carbine, Europan Handshake, Ahab's Spear and Prototype Steam Cannon spawn at
  1.5% in every cabinet where vanilla used 5% (the Steam Cannon's storage cabinet: 2%), pirate
  cabinets included.

### Fixes

- Death Venom now poisons on a melee hit or from the health screen. Before, either one used up the
  syringe and did nothing.
- The Contamination Device now fires welding and incendium fuel. It accepted those tanks before but
  would not use them.
- Quality now improves damage on the Rhino, Antique Revolver and Black Pirahna. Their old quality
  stat did nothing.
- Fixed a misspelled `holdtrigger` on the Black Pirahna.
- Fixed 41 asset paths with the wrong letter case, which broke on Linux.
