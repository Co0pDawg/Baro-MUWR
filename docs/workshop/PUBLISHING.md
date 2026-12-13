# Publishing to the Steam Workshop

The in-game steps for Barotrauma 1.15.38.1. One package:

| Package (filelist `name` = Workshop title) | LocalMods folder | Page | Preview |
|---|---|---|---|
| `More Unique Weapons Retooled - H&H Updated` | `MUWR` | `description.bbcode` | `previews/preview.png` (drawn by `tools/make_preview.py`) |

`modversion` is 1.0.0.

## Before you start

- [ ] The in-game checks pass. Don't upload before they do.
  - Retool a damaged unique shotgun: the recipe shows the weapon as available.
  - Death Venom: melee, syringe gun and the health interface.
  - The Watchers Eye fires only with a charged alien power cell.
  - The Contamination Device fires and drains oxygen, welding and incendium tanks.
  - Deadeye Bullpup: holding fire gives one shot, and fast clicking is capped near the vanilla
    assault rifle's rate.
  - Military Assault Rifle and Viper fire rates feel right.
  - The Antique Cannon fires one round per shot.
  - A save holding a Shock Shield loads cleanly.
  - Multiplayer: retool results and the new items sync.
- [ ] From the repo root, rebuild into LocalMods and verify (0 failures):

  ```
  python tools/build.py "<Barotrauma install>" --out "<Barotrauma install>/LocalMods/MUWR"
  python tools/verify.py "<Barotrauma install>" --out "<Barotrauma install>/LocalMods/MUWR"
  ```

## 1. Publish as Hidden

1. Main menu: "Mods".
2. The "Publish" tab.
3. Under "Not published", select **More Unique Weapons Retooled - H&H Updated**.

## 2. Fill in the form

| Field | Value |
|---|---|
| "Preview Image", "Browse..." | `docs/workshop/previews/preview.png` |
| "Title" | Leave it: `More Unique Weapons Retooled - H&H Updated` |
| "Description" | Paste all of `docs/workshop/description.bbcode` |
| "Mod version" | Check it reads `1.0.0` |
| "Change note" | The text below |
| "Tags" | "Item", "Weapons" |
| "Visibility" | "Hidden" |

Change note:

```
First release for Barotrauma 1.15.38.1. More Unique Weapons and its spawn adjustments, rebuilt and
rebalanced, with retool recipes that re-roll a unique weapon's quality. Replaces all three original
mods; don't enable them together.
```

Press "Publish item". If Steam asks for the Workshop legal agreement, accept it.

## 3. Record the Workshop id

Publishing writes `steamworkshopid="..."` into `LocalMods/MUWR/filelist.xml`. Put that number alone
in `src/workshop_id.txt` and commit it. Until you do, `tools/build.py` refuses to rebuild over that
folder, so the id can't be lost by accident.

Then rebuild into LocalMods and verify: publishing rewrites that filelist in the game's own format.

## 4. Subscribe test

1. "Mods", then "Installed mods". Disable the LocalMods copy first.
2. Enable the Workshop copy (the game installs it after publishing; subscribe on Steam only if it
   is missing).
3. Start a round: no red errors in the console (F3), the new items exist, and a retool recipe
   works.
4. Switch back to the LocalMods copy for development.

## 5. Switch to Public

Set the visibility to Public on the item's Steam page.

## 6. After it is public

- Send the notes in `notify-authors.md`, the same day.
- Give Mod Support Bot the Workshop link.

## 7. Updating later

1. Bump `MOD_VERSION` in `tools/build.py` and `EXPECTED_VERSION` in `tools/verify.py`, and add a
   `CHANGELOG.md` entry.
2. Rebuild into LocalMods and verify.
3. "Mods", "Publish" tab, select the item under "Published", write a change note and press
   "Update".

## Workshop id

| Package | `steamworkshopid` |
|---|---|
| More Unique Weapons Retooled - H&H Updated | (not published yet) |
