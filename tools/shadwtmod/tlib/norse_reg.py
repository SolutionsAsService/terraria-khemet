"""norse_reg: the registry the generator reads for the Norse sprite modules. Each module exports plain dicts; missing ones are empty.

norse_creatures.ENEMIES  {key: (fn(frame) -> Canvas, frame_count)}     content "sprite": "<key>"          (3 frames walkers, 4 flyers, 7 critters)
norse_bosses.BOSSES      {key: fn(frame, w, h) -> Canvas}              content "sprite": "boss:<key>"     (4 frames; a head icon is cut from frame 0)
norse_items.ITEMS        {key: fn(item_spec) -> Canvas}                content "sprite": "n:<key>"        (any size; the item's width and height follow the canvas)
norse_world.ITEMS        same, for materials, potions, bags, summons
norse_tiles.TILES        {key: fn() -> Canvas 16x16, seamless}         content "pattern": "n:<key>"
norse_tiles.PROJ         {key: fn(projectile_spec) -> Canvas}          content "sprite": "n:<key>"
"""
from . import norse_creatures, norse_bosses, norse_items, norse_world, norse_tiles, egypt_items, egypt_creatures, tiles_blocks

ENEMIES = dict(getattr(norse_creatures, "ENEMIES", {}))
BOSSES = dict(getattr(norse_bosses, "BOSSES", {}))
ITEMS = {**getattr(norse_world, "ITEMS", {}), **getattr(norse_items, "ITEMS", {})}
TILES = dict(getattr(norse_tiles, "TILES", {}))
PROJ = dict(getattr(norse_tiles, "PROJ", {}))

ENEMIES.update(egypt_creatures.ENEMIES)
BOSSES.update(egypt_creatures.BOSSES)
ITEMS.update(egypt_items.ITEMS)
TILES.update(egypt_items.TILES)
TILES.update(tiles_blocks.TILES)
PROJ.update(egypt_items.PROJ)
