# Cow Game Field Guide

A player wiki for the Roblox game *POV You Are A Cow Simulator* ("Cow Game"): grazing, upgrades, rebirths, auras,
Field Raids, animals, every obtainable coat and accessory as a 3D model, crate odds, quests, unlocks and a world map.

Live site: https://satorutsukino.github.io/cowgame-wiki/

## How it's made

All numbers, unlock rules, coat models, icons and the map come from the live game client, read with the
read-only scripts in `build/probes/` and rebuilt by the Python scripts in `build/`.

- `index.html` – the site (pages are switched by the URL hash, e.g. `#skins`).
- `models.js` + `coats.json` + `meshes.txt` + `atlas.webp` – 3D coat/accessory models (three.js), rebuilt from captured parts, meshes and textures.
- `icons.json` – the game's own closet pixel icons.
- `pity.js` – crate odds, ported from the game's luck and collection-pity rules and checked against the live game.
- `extras.js` – site search, crate odds calculator and the layered world map (`map-data` inside `index.html`).

Items that can't currently be obtained (ended events, developer gifts, coats out of auction rotation) are kept out of
the pages and re-checked on each rebuild.

Unofficial fan project, not affiliated with the game's developers.
