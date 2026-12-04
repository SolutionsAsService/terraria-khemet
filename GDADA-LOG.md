# GDADA-LOG

Mode: Authored (a mythic mood piece; art judged as expression). Run type: Extend plus Polish (sprites, armour, sounds, content). Single-voice panel (no subagents): this is **not** an independent panel.
Round cap: 3 WHOLE rounds. Used: 2 (findings began to repeat).

## 1. Traversal Plan
Player: someone who sees sprites at actual size in Terraria (bosses 90 to 140 px) and zoomed in a preview. Criterion (Authored): each figure says who it is by silhouette and props alone, in Terraria's own style.
Seed anchors: Silhouette (read at 25% size); Vanilla look (one hard dark outline, three flat bands, one accent); Props that name the figure (crook and flail, jackal head, sun disc, hooded cobra); Restraint (tight palettes); Sound identity (each boss and weapon its own cue).
Hard limits: stay code-generated; hitboxes and frame counts of existing enemies unchanged.

### Frontier
| Candidate | Reached via | Status |
|---|---|---|
| Boss redraw (Forgotten Pharaoh, Anubis, Sun Pharaoh) | Silhouette, Props | TAKEN (K1) |
| Every item, tile, projectile redrawn in the three-band style | Vanilla look | TAKEN (K2) |
| Enemy redraw (cobra, guardian, scarab) | Silhouette | TAKEN (K3), cobra still reads as a hooded blob (open) |
| New content: Apep boss, Mummy Priest, Sand Jackal, Tomb Wraith, Fang and Staff of Apep, Coil, Water of the Nile | Extend | TAKEN (K4) |
| Armour: nemes, wesekh, shendyt styles; Pharaoh's and Duat Regalia | Vanilla look | TAKEN (K5) |
| 44 synthesised sounds mapped to every item and creature | Sound identity | TAKEN (K6), not listened to |
| Buff icons | Vanilla look | OPEN (unchanged) |
| Music | Sound identity | TAKEN (K7): one boss theme rendered with gdmusic (numpy installed on D: with the owner's approval); not listened to; no biome or other-boss music (open) |
| Second structure | Extend | OPEN: the generator has no Egyptian second structure kind |
| Walls, trophies | Extend | OPEN |

## 2. Decision Records
- **K1 Bosses.** Hypothesis: the old bosses read as floating heads on boxes. Options: (a) shade the old shapes; (b) rebuild each as shaped cell sets with props that name it. Chose (b): Forgotten Pharaoh (wrapped body, usekh collar, funerary mask, striped nemes, double crown, crook and flail crossed), Anubis (jackal head in profile with tall ears, black torso, gold collar, was-staff and scales), Sun Pharaoh (gold king inside a rotating 16-ray disc with tiered wings). Measured: side-by-side contact sheets before and after; no semi-transparent pixels. Result: KEEP, with ADAPTs (hem tatters read as legs, replaced by tapered points; crown, ears and rays were clipped at the canvas top, moved).
- **K2 Items, tiles, projectiles.** Twelve shared item drawings parametrised by palette (blade metal, staff head, bow, scarab, ankh, winged sun, cartouche, scales, relic, sack, flask, shard), four seamless tiles, two projectiles. Result: KEEP; ADAPT for the ankh (stem pointed up, fixed).
- **K4 Apep and the new roster.** Apep is a hardmode hovering serpent (26,000 life) with a summon (Coil of Apep), bag and two drops; three new enemies fill the surface, the pyramid and the air. Loads in a real server.
- **K5 Armour.** Three new styles added to the shared armour tool (`nemes`, `wesekh`, `shendyt`). Two sets of three pieces. `armor check` passes (every drawn pixel inside the measured vanilla box).
- **K6 Sounds.** 44 recipes from the gdada sfx tool replace vanilla SoundID reuse for every weapon, summon, potion, creature and boss. Machine-checked, not listened to.

## 3. Panel Reports
Single-voice: not an independent panel. Round 1, WHOLE, on the contact sheets.
| Critic | Observed | Verdict | Change |
|---|---|---|---|
| Silhouette | Forgotten Pharaoh hem looked like pegs; Sun Pharaoh rays, Anubis ears and the crown clipped at the top | OBJECT | resolved: tapered tatters, art moved down |
| Props | each boss now carries a naming prop; ankh stem missing | OBJECT | resolved |
| Restraint | palettes of 25 to 45 colours per boss | PASS | none |
| Variety | tomb cobra is a green hooded lump | OBJECT | DEFERRED, open item |
Round 2 after the fixes: Silhouette PASS, Props PASS. Stopped there.

## 4. Anchor Ledger
Used: Silhouette, Vanilla look, Props, Restraint, Sound identity. Not used: Animation timing (frame counts frozen), Music.

## 5. Compliance Check
- [x] VISION.md read first; Must-haves traced (1 met by boot test, 2 met in code but unseen in client, 3 partly: no music, no second structure; 4 met; 5 stated in README)
- [x] Sprites rendered and looked at before judging (contact sheets, previews)
- [x] Mode, run type, player, criterion stated
- [ ] Panel: single-voice, not a real panel (marked)
- Claim audit: measured (colour counts, envelope check, 44 sound reports), assumption (that the sprites read as vanilla-quality: the owner grades), unverified (how any sprite, armour piece or sound looks and sounds in the game client; boss balance).

Open items: tomb cobra silhouette; buff icons; music; second structure; client check of sprites, armour and sounds; owner grade.

## Update 2026-12-03 (music)
- **K7 Boss theme.** `content/music/khemet_judgement.json`: D phrygian, 104 bpm, wooden flute lead over bowed strings, harp arpeggio, bass, kick and shaker; 36.9 s loop, -16 LUFS, peak -4.5 dBFS, loop seam ratio 0.15 (measured, `preview/music-report.json`). New generator support: `content/music/*.json` rendered to `Khemet/Music/<id>.wav` (lock file, GDMUSIC_DIR) and an NPC key `music_track`. Not listened to.

## Update 2026-12-04 (music, all bosses)
- **K8 Three more boss themes** so every boss has its own: `khemet_tomb` (Forgotten Pharaoh, C phrygian, 66 bpm), `khemet_sunrise` (Sun Pharaoh, G lydian, 104 bpm, celesta and ocarina) and `khemet_apep` (Apep, 6/8 F# harmonic minor, 108 bpm, pizzicato coil). Anubis keeps `khemet_judgement`. The ambient "Sands of Ra" is not wired (no biome-music hook) and lives in the terraria-music library only.
- Measured (gdmusic): all loops peak below -1 dBFS, seam ratios 0.04 to 0.94 (limit 1.5). Not heard by anyone.
- Real-game test re-run after the change: package, load and `PLACED GrandPyramid ... chests=9/9` passed. A server plays no audio, so the real-client playback is unverified.
- Open: biome music, a second structure, owner grade.
