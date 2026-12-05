# terraria-khemet

Ancient Egypt for **Terraria** (tModLoader 1.4.4): the **Grand Pyramid of Khemet** in the desert, three pharaoh bosses, a tomb bestiary, relics and golden stone.
The Terraria sibling of [minecraft-khemet](https://github.com/SolutionsAsService/minecraft-khemet), and the first mod on the SHADW stack's Terraria adapter
(`terraria-tmodloader` in [shadw-modding](https://github.com/SolutionsAsService/shadw-modding)).

![The Grand Pyramid of Khemet, as the world generator will build it](preview/grand-pyramid.png)

## What is in it (v0.2.0)

| | |
|---|---|
| **World** | The **Grand Pyramid of Khemet** (121 wide, 60 tall above the sand, 34 deep below): golden courses and a capstone, the Hall of Gates, the Great Gallery that climbs to the Throne Room, a shaft to the Hall of Judgement, a west crypt and an east treasure vault, spike pits, lapis floors and nine stocked chests. Placed after the vanilla Pyramids pass on the sandiest flat desert. |
| **Bosses** | **The Forgotten Pharaoh** (pre-Hardmode, 3,400 life), **Anubis, the Judge** (Hardmode, 9,500), **Apep, the Devourer** (Hardmode, 26,000) and **The Sun Pharaoh** (post-Plantera, 42,000). Each hovers, dashes, fires a fan of bolts and calls minions; below half life they attack faster. Each has a summon, a treasure bag, drops and a boss-bar icon. |
| **Enemies** | Tomb Cobra, Tomb Guardian, Sacred Scarab, **Mummy Priest, Sand Jackal, Tomb Wraith**. |
| **Armour** | **Pharaoh's Regalia** (pre-Hardmode; Sunstone and Gold) and **Duat Regalia** (Hardmode; Duat Shards and Hallowed Bars): striped nemes with a cobra, a wesekh collar, a pleated shendyt. Set bonuses. |
| **Items** | Khopesh, Khopesh of Anubis, Solar Khopesh, **Fang of Apep**; Pharaoh's Staff, Staff of Judgement, Staff of the Sun, **Staff of the Serpent**; Bow of Horus; Scarab Charm, Ankh of Life, Amulet of the Duat, Disc of Ra; Sunwater, Elixir of the Duat, **Water of the Nile**; Sunstone and Duat shards; four summons (Cursed Cartouche, Scales of Judgement, Relic of Ra, **Coil of Apep**) and four bags. |
| **Blocks** | Pharaoh Brick, Golden Sandstone, Hieroglyph Brick, Lapis Inlay, all craftable. |
| **Sound** | 44 synthesised sounds (83 wav files; 29 of them have 2 to 3 numbered variants the game picks from at random, with `Volume` and `MaxInstances` set, as Calamity does; `content/sounds.json`) for every weapon, summon, potion, creature and boss. **Music:** four boss themes (gdada gdmusic scores in `content/music/`): "The Forgotten Pharaoh" (C phrygian), "Judgement of the Duat" (Anubis), "The Barque of Ra" (G lydian, the Sun Pharaoh) and "Coils of Apep" (6/8, F# harmonic minor). All are in the library at https://github.com/SolutionsAsService/terraria-music with an ambient desert track. |

Previews (drawn by the generator, not game screenshots): [items](preview/items.png), [tiles and projectiles](preview/tiles-and-projectiles.png), [enemies](preview/enemies.png), [bosses](preview/bosses.png), [armour](preview/armor.png), `preview/stage.html` (sprites in context).
The static site is in `site/` (`python3 tools/build_site.py`, `python3 tools/check_site.py`); it deploys to https://terraria-khemet.shadw.app/ (not yet deployed).

## How it is made

Content is data: `content/*.json` (mod, items, tiles, projectiles, npcs, structures). The SHADW generator (vendored in `tools/shadwtmod/`) writes the whole tModLoader mod
folder `Khemet/`: C# for every class, every sprite, the language file, the pyramid blueprint and its world-generation code, and the build files.

```sh
python3 tools/shadwtmod/tmod.py . gen       # content/ -> Khemet/
python3 tools/shadwtmod/tmod.py . lint      # references resolve, every boss has a bag and a summon, every pyramid room is reachable
python3 tools/shadwtmod/tmod.py . check     # compile Khemet/ against a stub of the tModLoader API (needs the .NET 8 SDK)
python3 tools/shadwtmod/tmod.py . preview   # preview/*.png
python3 tools/shadwtmod/tmod.py . armor check
TML_DIR=/path/to/tModLoader bash tools/boot-test.sh   # real tModLoader boot test
```

Edit the JSON, not `Khemet/`. (With the SHADW CLI: `shadw-mod content . gen`.)

## Install

1. Install tModLoader (1.4.4) from Steam.
2. Copy the `Khemet/` folder into `Documents/My Games/Terraria/tModLoader/ModSources/`.
3. In tModLoader: Workshop > Develop Mods > Build + Reload.
4. Make a **new world** (the pyramid is added by world generation; an existing world will not have one).

## Status, stated plainly

* **Built and booted on a real tModLoader (2026-12-03).** `tools/boot-test.sh` (or `tmod_test.py` from gdada) packages the mod with tModLoader 2026.10.3.1, starts a dedicated server on a new small world and fails unless the mod loads, the server reaches Listening and `PLACED GrandPyramid ... chests=9/9`-style output shows chests placed. It passed with all content in this version.
* **Measured only:** `armor check` (every equip pixel inside the measured vanilla envelope), `sfx-report.json` (length, loudness, clipping of the 44 sounds), sprite palette and outline checks, the stub compile.
* **Unverified (not seen or heard in the game client; the variants and their volumes are unheard):** how any sprite, armour piece, boss or sound looks and sounds in play; boss balance and attack feel; spawn rates; the pyramid's feel. A dedicated server draws nothing and plays no sound.
* **Music** is rendered (numpy installed on D: only, in `scratch/pylibs`) and the server loads the mod with it, but a dedicated server plays nothing: the track is unheard and the real-game load of the audio file is unverified. Every boss now has its own theme; there is still no biome music (the ambient "Sands of Ra" exists only in the music library).
* **Not built:** buff icon redraw, trophies, custom walls, a second structure. The tomb cobra sprite is the weakest one.
* Sprites: redrawn 2026-12-03 in Terraria's three-band style (see `GDADA-LOG.md`); the owner has not graded them.

See [DESIGN.md](DESIGN.md) for where this goes next.

**Multi-part bosses.** Apep is a worm: a hooded head leading a chain of 14 shootable coil segments (each wounds Apep 2% when destroyed). The Forgotten Pharaoh's bandage streamers are four shootable soul-hands on bandage necks.

## World generation

Khemet widens the desert (`content/mod.json` `desert`): the sandy stretch grows by up to 170 tiles on each side where forest ground allows, the whole desert is filled with sand, hardened sand and sandstone to 100 tiles deep, with dunes, mesas, oases and fossil veins. Built and generated in a real tModLoader server (one seed: 525 to 782 tiles wide on a small world); not walked in a client, and oases and dune shapes are unjudged.

Three more desert passes (`desert.caves`, `desert.palms`, and `buried_vault` structures with `"site": "buried"`): sand caves cut under the dunes, palm groves grown at the oases, and three sealed vaults (BuriedVaultOne to Three, two chests each) buried 26 to 70 tiles under the desert surface. Real tModLoader boot (seed 7, small world): all three vaults placed with 2/2 chests, apart from each other; 344 palm-trunk tiles counted in the saved world (vanilla beaches add some, so this is not proof the groves grew). Caves and palm shapes are unjudged; nothing was played in a client.
