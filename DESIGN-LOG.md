# DESIGN-LOG: the Khemet site

Brief: a front end for the Khemet Terraria mod, multi-page, static, deploy-ready for Shadw and Vercel.
Mode: Adaptive. Run type: Landing plus Extend, bounded at 2 critic rounds. Single-voice panel (no subagents): **not** an independent panel. The Olympia site was the structural reference (same components); the identity is new.
Concept: **a tomb wall at night.** Lapis-black ground, gold and turquoise, a water-zigzag band, sprites shown crisp like painted figures.
Pages: Home, Bosses (4, with stats), World (the pyramid, 4 blocks), Gear (32 items, two armour sets), Play (install and what is verified). Every number is computed at build time from `content/*.json` (`site/figures.json`, re-derived by `tools/check_site.py`).
Hero: one frieze, four tiles (bosses, world, gear, play), each with a computed number and a verb.

## Decision Records
- **S1 Landing frieze.** One composed figure summarising all four topics, built from the mod's own sprites and blueprint (the Olympia layout, re-skinned and re-written).
- **S2 Honest status.** Play carries a verified / not-verified table (real-game boot: verified; client look and sound, balance: not).
- **S3 No lazy images.** Hero images were lazy-loaded and arrived late in a small viewport; removed (the PNGs are small).

## Panel (single-voice)
R1 at the desktop pane size: hero tiles complete, no sideways scroll, all four bosses and the pyramid visible. R2: findings repeated; stopped.
Not measured: the 375 px mobile layout (emulation did not apply to the tab); it reuses the Olympia stylesheet, which was measured there.

Open items: in-game screenshots; mobile re-measure; owner grade. The site has not been deployed (the owner ships).
