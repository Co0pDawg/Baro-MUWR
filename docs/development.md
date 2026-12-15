# More Unique Weapons Retooled: development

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

