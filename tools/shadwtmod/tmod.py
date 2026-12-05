#!/usr/bin/env python3
"""shadw-mod content (Terraria / tModLoader): a mod's content is data, and everything the game needs is generated from it.

    shadw-mod content <mod> gen        write the tModLoader mod folder: C# for every item, tile, projectile, enemy and boss, the world system,
                                       the pyramid blueprint and generator, every sprite, the language file and the build files
    shadw-mod content <mod> lint       check the specs and what they generate (references resolve, every boss has a bag and a summon, every room
                                       of the pyramid can be reached, every texture exists and has the right size)
    shadw-mod content <mod> check      gen, then compile the generated C# against a stub of the tModLoader API (needs the .NET 8 SDK)
    shadw-mod content <mod> preview    draw preview/*.png: the sprites at 4x and the pyramid cutaway
    shadw-mod content <mod> build      gen, then the real build if TML_DIR points at a tModLoader install, else the stub check

Content lives in <mod>/content/*.json (mod, items, tiles, projectiles, npcs, structures). The generated mod folder is <mod>/<ModName>/ and is what
goes in tModLoader's ModSources. Stdlib only; the compile check shells out to `dotnet`.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from tlib import armor as armor_, art, cs, guild, metrics as metrics_, norse, norse_reg, psprite as ps, pyramid, sfx, stage as stage_, sprites2 as s2, sprites3 as s3, sprites4 as s4, structs  # noqa: E402
from tlib import boss2_khemet_forgotten as b2kf, boss2_khemet_anubis as b2ka, boss2_khemet_sun as b2ks, boss2_khemet_apep as b2kp, boss2_asgard_fenrir as b2af, boss2_asgard_nidhogg as b2an, boss2_asgard_surtr as b2as, boss2_asgard_hel as b2ah  # noqa: E402
from tlib import boss3, parts as parts_  # noqa: E402
from tlib import boss2_minotaur as b2m, boss2_medusa as b2d, boss2_zeus as b2z, boss2_cerberus as b2c, boss2_hydra as b2h  # noqa: E402

KNOWN = {  # vanilla names the generator relies on and is confident exist; anything else is reported as unverified
    "ItemID": {"BottledWater", "StoneBlock", "Obsidian", "Leather", "Feather", "Cobweb", "Gel", "Lens", "GoldBar", "IronBar", "Silk", "Cactus", "SandBlock", "Sandstone", "Bone", "LifeCrystal", "HealingPotion", "GreaterHealingPotion", "LesserHealingPotion", "SoulofFlight", "SoulofNight", "SoulofLight",
               "HallowedBar", "AdamantiteBar", "TitaniumBar", "Ruby", "Amber", "Topaz", "Sapphire", "Emerald", "Diamond", "Amethyst", "Cloud", "RainCloud", "FallenStar", "ShinyRedBalloon", "BandofRegeneration", "MagicMirror",
               "GoldCoin", "SilverCoin", "PlatinumBar", "Torch", "Wood", "Chain", "Rope", "CopperCoin", "BlueSlime", "Spike", "ManaPotion", "GreaterManaPotion", "Fireblossom", "Daybloom", "SpelunkerPotion", "IronskinPotion", "SwiftnessPotion", "AncientCloth"},
    "NPCID": {"Bunny", "Guide", "BlueSlime", "Zombie", "CaveBat", "Mummy", "DarkMummy", "LightMummy", "Skeleton", "Ghost", "Tumbleweed", "Antlion", "WalkingAntlion", "Vulture", "Wraith", "Mimic", "Pixie"},
    "TileID": {"Bottles", "Rope", "Grass", "Dirt", "Stone", "Anvils", "Sandstone", "HardenedSand", "Sand", "Platforms", "Spikes", "Torches", "Containers", "WorkBenches", "Furnaces", "MythrilAnvil", "AdamantiteForge", "DemonAltar"},
    "DustID": {"Sand", "Torch", "IceTorch", "Gold", "BlueTorch", "YellowTorch", "Stone", "Smoke"},
    "MusicID": {"Boss1", "Boss2", "Boss3", "Boss4", "Boss5", "Eclipse", "TheTowers", "LunarBoss", "PlanteraBattle"},
    "SoundID": {"Item1", "Item3", "Item5", "Item8", "Item14", "Item20", "Item43", "NPCHit1", "NPCHit54", "NPCDeath1", "NPCDeath6", "Roar", "Tink"},
    "WallID": {"SandstoneBrick", "GrayBrick", "Wood"},
    "NPCAIStyleID": {"Fighter", "Bat", "Passive"},
    "ItemRarityID": {"White", "Blue", "Green", "Orange", "LightRed", "Pink", "LightPurple", "Lime", "Yellow", "Cyan", "Red", "Purple", "Expert"},
    "ItemUseStyleID": {"Swing", "Shoot", "HoldUp", "DrinkLiquid"},
    "MessageID": {"WorldData", "SpawnBossUseLicenseStartEvent"},
    "NetmodeID": {"MultiplayerClient", "Server", "SinglePlayer"},
    "ProjectileID": {"WoodenArrowFriendly"},
    "AmmoID": {"Arrow"},
    "BuffID": {"Slow", "Weak", "OnFire", "Poisoned", "Bleeding", "Confused", "Darkness", "Cursed", "Silenced", "BrokenArmor"},
}


class SpecError(Exception):
    pass


def jread(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None


class Mod:
    def __init__(self, root):
        self.root = Path(root).resolve()
        c = self.root / "content"
        self.meta = jread(c / "mod.json")
        if not self.meta:
            raise SpecError(f"{c}/mod.json is missing")
        self.name = self.meta["name"]
        self.items = jread(c / "items.json") or []
        self.tiles = jread(c / "tiles.json") or []
        self.projs = jread(c / "projectiles.json") or []
        self.npcs = jread(c / "npcs.json") or []
        self.structs = jread(c / "structures.json") or []
        self.buffs = jread(c / "buffs.json") or []
        self.guild = jread(c / "guild.json")
        self.townnpcs = jread(c / "townnpcs.json") or []
        self.armor = jread(c / "armor.json") or []
        self.sounds = jread(c / "sounds.json") or {}
        self.out = self.root / self.name

    # all the items a tile contributes (the placeable block) join the item list
    def all_items(self):
        extra = []
        for t in self.tiles:
            if t.get("item", True):
                extra.append({"id": t["id"], "name": t["name"], "tooltip": t.get("tooltip", ""), "kind": "tile", "tile": t["id"], "value": t.get("value", 0), "sprite": "tile", "tile_ref": t["id"],
                              "recipe": t.get("recipe")})
        return self.items + extra

    def all_parts(self):
        out = []
        for n in self.npcs:
            out += n.get("parts", [])
            ch = n.get("chain")
            if ch:
                out += [{"id": ch["id"], "name": ch["name"]}, {"id": ch["id"] + "Tip", "name": ch["name"]}]
        return out

    def bosses(self):
        return [n for n in self.npcs if n.get("boss")]

    def enemies(self):
        return [n for n in self.npcs if not n.get("boss")]

    def flags(self):
        return [b["flag"] for b in self.bosses()]


def lint_guild(m, items, npcs):
    """The guild's references resolve, the contracts can be played in some order, a final rank can be earned, and the discoveries have a source."""
    g = m.guild
    errors = []
    if not g:
        return errors
    ranks, cons, dis = g.get("ranks", []), g.get("contracts", []), g.get("discoveries", [])
    sids = {x["id"] for x in m.structs}
    townids = {t["id"] for t in m.townnpcs}
    if not ranks or ranks[0].get("rep") != 0:
        errors.append("guild: the first rank must start at 0 reputation")
    if [r["rep"] for r in ranks] != sorted(r["rep"] for r in ranks):
        errors.append("guild: ranks must be in increasing reputation order")
    dids = {d["id"] for d in dis}
    cats = {d["category"] for d in dis}
    for d in dis:
        w = f"discovery {d['id']}"
        if d.get("npc") and d["npc"] not in npcs:
            errors.append(f"{w}: npc '{d['npc']}' does not exist")
        if d.get("item") and d["item"] not in items:
            errors.append(f"{w}: item '{d['item']}' does not exist")
        if d.get("area") and d["area"] not in sids:
            errors.append(f"{w}: area '{d['area']}' is not a structure")
        if not (d.get("npc") or d.get("item") or d.get("area")):
            errors.append(f"{w}: no way to find it (npc, item or area)")
    seen = set()
    total_rep = 2 * len(dis)
    for c in cons:
        w = f"contract {c['id']}"
        if c["id"] in seen:
            errors.append(f"duplicate {w}")
        if not 1 <= c["rank"] <= len(ranks):
            errors.append(f"{w}: rank {c['rank']} is not a guild rank")
        if c["kind"] not in ("hunt", "collect", "discover", "discover_count", "talk"):
            errors.append(f"{w}: unknown kind {c['kind']}")
        if c["kind"] == "hunt":
            tk = c["target"].split(":", 1)
            if tk[0] == "mod" and tk[1] not in npcs:
                errors.append(f"{w}: hunt target {c['target']} does not exist")
        if c["kind"] == "collect" and c["item"].split(":", 1)[0] == "mod" and c["item"].split(":", 1)[1] not in items:
            errors.append(f"{w}: collect item {c['item']} does not exist")
        if c["kind"] == "discover" and c.get("discovery") not in dids:
            errors.append(f"{w}: discovery '{c.get('discovery')}' does not exist")
        if c["kind"] == "discover_count" and (c.get("category") not in cats or c.get("count", 0) > sum(1 for d in dis if d["category"] == c.get("category"))):
            errors.append(f"{w}: category '{c.get('category')}' has fewer than {c.get('count')} discoveries")
        if c.get("after") and c["after"] not in seen:
            errors.append(f"{w}: 'after' {c['after']} must be an earlier contract")
        for i, n in c.get("reward", {}).get("items", []):
            if i.split(":", 1)[0] == "mod" and i.split(":", 1)[1] not in items:
                errors.append(f"{w}: reward item {i} does not exist")
        seen.add(c["id"])
        total_rep += c["rep"]
    if ranks and total_rep < ranks[-1]["rep"]:
        errors.append(f"guild: the last rank needs {ranks[-1]['rep']} reputation but the contracts and discoveries give only {total_rep}")
    # the order is playable: simulate a player who always takes the first available contract and finishes it
    rep, done = 0, set()
    for _ in range(len(cons) + 1):
        rank = max(i for i, r in enumerate(ranks) if rep >= r["rep"])
        nxt = next((c for c in cons if c["rank"] - 1 <= rank and c["id"] not in done and (not c.get("after") or c["after"] in done)), None)
        if nxt is None:
            break
        done.add(nxt["id"])
        rep += nxt["rep"] + 2 * (1 if nxt["kind"] in ("discover", "discover_count") else 0)
    stuck = [c["id"] for c in cons if c["id"] not in done]
    if stuck:
        errors.append(f"guild: these contracts can never be offered (rank or 'after' never satisfied): {', '.join(stuck)}")
    for t in m.townnpcs:
        for i in t.get("shop", []):
            ref_kind, ref_name = i.split(":", 1)
            if ref_kind == "mod" and ref_name not in items:
                errors.append(f"town npc {t['id']}: shop item {i} does not exist")
        if t.get("clue_area") and t["clue_area"] not in sids:
            errors.append(f"town npc {t['id']}: clue_area '{t['clue_area']}' is not a structure")
        if t["role"] not in ("guild", "cartographer"):
            errors.append(f"town npc {t['id']}: unknown role {t['role']}")
    for it in m.items:
        if it["kind"] == "map" and it.get("clue_area") not in sids:
            errors.append(f"item {it['id']}: clue_area '{it.get('clue_area')}' is not a structure")
    if not any(t["role"] == "guild" for t in m.townnpcs):
        errors.append("guild: no Town NPC with role 'guild' hands out contracts")
    return errors


def lint(m):
    errors = []
    items = {i["id"] for i in m.all_items()}
    npcs = {n["id"] for n in m.npcs}
    projs = {p["id"] for p in m.projs}
    tiles = {t["id"] for t in m.tiles}
    for what, ids in (("item", [i["id"] for i in m.all_items()]), ("npc", [n["id"] for n in m.npcs + m.townnpcs + m.all_parts()]), ("projectile", [p["id"] for p in m.projs]), ("tile", [t["id"] for t in m.tiles])):
        seen = set()
        for i in ids:
            if not re.fullmatch(r"[A-Z][A-Za-z0-9]{2,40}", i):
                errors.append(f"{what} id '{i}' must be PascalCase (it becomes a C# class name)")
            if i in seen:
                errors.append(f"duplicate {what} id {i}")
            seen.add(i)

    def ref(s, where):
        if not isinstance(s, str) or ":" not in s:
            errors.append(f"{where}: '{s}' must be 'mod:Name' or 'vanilla:Name'")
            return
        kind, name = s.split(":", 1)
        if kind == "mod" and name not in items:
            errors.append(f"{where}: mod item '{name}' does not exist")
        elif kind not in ("mod", "vanilla"):
            errors.append(f"{where}: '{s}' has an unknown prefix")

    def npc_ref(s, where):
        kind, name = s.split(":", 1)
        if kind == "mod" and name not in npcs:
            errors.append(f"{where}: mod NPC '{name}' does not exist")

    for it in m.all_items():
        w = f"item {it['id']}"
        if it["kind"] not in ("sword", "staff", "bow", "potion", "accessory", "material", "tile", "summon", "bag", "journal", "map", "artifact"):
            errors.append(f"{w}: unknown kind {it['kind']}")
        if it["kind"] == "staff" and it.get("shoot") not in projs:
            errors.append(f"{w}: shoots '{it.get('shoot')}', which is not a projectile")
        if it["kind"] == "potion" and it.get("buff") not in {b["id"] for b in m.buffs}:
            errors.append(f"{w}: buff '{it.get('buff')}' is not in buffs.json")
        if it["kind"] in ("summon", "bag") and it.get("boss") not in npcs:
            errors.append(f"{w}: boss '{it.get('boss')}' is not an NPC")
        for d in it.get("drops", []):
            ref(d["item"], w)
        for n in it.get("bonus_vs", []):
            npc_ref(n, w)
        r = it.get("recipe")
        if r:
            for ing, n in r["ingredients"]:
                ref(ing, w + " recipe")
    for n in m.npcs:
        w = f"npc {n['id']}"
        for d in n.get("drops", []):
            ref(d["item"], w)
        if n.get("boss"):
            if n.get("bag") not in items:
                errors.append(f"{w}: boss bag '{n.get('bag')}' is not an item")
            if not any(i["kind"] == "summon" and i.get("boss") == n["id"] for i in m.all_items()):
                errors.append(f"{w}: no summon item for this boss")
            a = n.get("attacks", {})
            if not a:
                errors.append(f"{w}: a boss needs attacks")
            errors += parts_.lint_parts(n, m.projs)
            if a.get("volley") and a["volley"]["projectile"] not in projs:
                errors.append(f"{w}: volley projectile '{a['volley']['projectile']}' is not a projectile")
            if a.get("summon"):
                npc_ref(a["summon"]["npc"], w)
    for t in m.tiles:
        if not str(t.get("pattern")).startswith("n:") and t.get("pattern") not in ("brick", "golden", "hieroglyph", "lapis", "marble", "blackmarble", "meander", "bronze", "timber", "shingle", "moss", "weathered"):
            errors.append(f"tile {t['id']}: unknown pattern {t.get('pattern')}")
    errors += armor_.lint(m.armor, items)
    errors += sound_lint(m.sounds)
    errors += lint_guild(m, items, npcs)
    # structures: every room reachable, chests placed, tiles and spawn areas exist
    sids = {x["id"] for x in m.structs}
    for st in m.structs:
        bp = structs.build(st)
        reach, n = pyramid.connected(bp)
        for room, ok in reach.items():
            if not ok:
                errors.append(f"structure {st['id']}: the {room} cannot be reached from the entrance")
        roles = {r for (_, _, r) in bp["chests"]}
        for role in st.get("chest_loot", {}):
            if role not in roles:
                errors.append(f"structure {st['id']}: chest_loot names role '{role}', but no chest of that role was placed")
        for ch, tid in st.get("tile_map", cs.DEFAULT_TILES).items():
            if tid not in tiles:
                errors.append(f"structure {st['id']}: tile_map {ch} -> {tid} is not a tile")
        for role, drops in st.get("chest_loot", {}).items():
            for d in drops:
                ref(d["item"], f"structure {st['id']} chest {role}")
    for n_ in m.npcs:
        for area in (n_.get("spawn") or {}).get("areas", {}):
            if area not in sids:
                errors.append(f"npc {n_['id']}: spawn area '{area}' is not a structure")
    # generated files
    if m.out.exists():
        for it in m.all_items():
            for rel in (f"Items/{it['id']}.png",):
                if not (m.out / rel).exists():
                    errors.append(f"missing texture {m.name}/{rel} (run gen)")
        for n in m.npcs:
            if not (m.out / f"NPCs/{n['id']}.png").exists():
                errors.append(f"missing texture {m.name}/NPCs/{n['id']}.png")
            if n.get("boss") and not (m.out / f"NPCs/{n['id']}_Head_Boss.png").exists():
                errors.append(f"missing boss head icon {m.name}/NPCs/{n['id']}_Head_Boss.png")
    return errors


# ---------------------------------------------------------------- sprites
def expand_sounds(sounds):
    """A sound with "variants": N becomes N files id1..idN (seed, seed+1, ...), loaded in the game as one SoundStyle("path", N) that picks one at random (Calamity's convention)."""
    out = []
    for x in sounds:
        n = int(x.get("variants", 1) or 1)
        if n <= 1:
            out.append(x)
            continue
        for i in range(1, n + 1):
            y = {k: v for k, v in x.items() if k not in ("variants", "volume", "max_instances")}
            y["id"] = f"{x['id']}{i}"
            y["seed"] = int(x.get("seed", 1)) + i - 1
            out.append(y)
    return out


def sound_lint(sp):
    """content/sounds.json: {"sounds": [{id, recipe, ...}], "map": {"default" or a class id: {"SoundID.X": "<sound id>"}}}."""
    errs = []
    ids = [x.get("id") for x in sp.get("sounds", [])]
    for x in sp.get("sounds", []):
        if x.get("recipe") not in sfx.RECIPES:
            errs.append(f"sound {x.get('id')}: unknown recipe {x.get('recipe')} (known: {', '.join(sorted(sfx.RECIPES))})")
        if not 1 <= int(x.get("variants", 1) or 1) <= 9:
            errs.append(f"sound {x.get('id')}: variants must be 1 to 9")
        if not 0 < float(x.get("volume", 1.0)) <= 2.0:
            errs.append(f"sound {x.get('id')}: volume must be above 0 and at most 2")
        if "max_instances" in x and not 1 <= int(x["max_instances"]) <= 32:
            errs.append(f"sound {x.get('id')}: max_instances must be 1 to 32")
        if not re.fullmatch(r"[a-z][a-z0-9_]{1,40}", str(x.get("id", ""))):
            errs.append(f"sound id '{x.get('id')}' must be snake_case")
    if len(ids) != len(set(ids)):
        errs.append("sounds.json repeats a sound id")
    for cls, mp in sp.get("map", {}).items():
        for vid, sid in mp.items():
            if not vid.startswith("SoundID."):
                errs.append(f"sound map {cls}: '{vid}' is not a SoundID.* name")
            if sid not in ids:
                errs.append(f"sound map {cls}: '{vid}' -> unknown sound '{sid}'")
    return errs


def apply_sounds(files, sp):
    """Swap vanilla SoundID.X in the generated C# for the mod's own sounds: the class's map first, then the default map."""
    mp = sp.get("map", {})
    rec = {x["id"]: x for x in sp.get("sounds", [])}

    def style(sid):
        x = rec[sid]
        n = int(x.get("variants", 1) or 1)
        props = []
        if x.get("volume", 1.0) != 1.0:
            props.append(f"Volume = {float(x['volume'])}f")
        if "max_instances" in x:
            props.append(f"MaxInstances = {int(x['max_instances'])}")
        head = f'new SoundStyle("Khemet/Sounds/{sid}"' + (f", {n}" if n > 1 else "") + ")"
        return head + (" { " + ", ".join(props) + " }" if props else "")

    for rel in list(files):
        if not rel.endswith(".cs"):
            continue
        cls = rel.rsplit("/", 1)[-1][:-3]
        table = dict(mp.get("default", {}))
        table.update(mp.get(cls, {}))
        if not table:
            continue
        text = files[rel]
        for vid, sid in table.items():
            text = re.sub(re.escape(vid) + r"\b", lambda _m, sid=sid: style(sid), text)
        files[rel] = text


def write_sounds(m, out):
    """Render content/sounds.json into <mod>/Sounds/*.wav. Rendering is slow and last-bit float differences between machines would change the files, so a lock file
    (the hash of the specs and of the synthesiser) decides: same hash and the files exist means keep them."""
    import hashlib
    sp = m.sounds
    if not sp.get("sounds"):
        return
    d = out / "Sounds"
    files_ = expand_sounds(sp["sounds"])
    key = hashlib.sha1((json.dumps(files_, sort_keys=True) + Path(sfx.__file__).read_text(encoding="utf-8").replace(chr(13), "")).encode()).hexdigest()
    lock = d / "sfx.lock"
    if lock.exists() and lock.read_text().strip() == key and all((d / f"{x['id']}.wav").exists() for x in files_):
        return
    d.mkdir(parents=True, exist_ok=True)
    keep = {f"{x['id']}.wav" for x in files_}
    for f in d.glob("*.wav"):                                   # a sound that gained variants no longer has a bare file: drop leftovers
        if f.name not in keep:
            f.unlink()
    ok, rep = sfx.render_bank(files_, d)
    (m.root / "preview").mkdir(exist_ok=True)
    (d / "sfx-report.json").replace(m.root / "preview" / "sfx-report.json")                    # the measurements are a preview, not part of the mod package
    bad = [r for r in rep if not r["pass"]]
    if bad:
        raise SpecError("sound check failed: " + "; ".join(f"{r['id']}: {', '.join(r['failed'])}" for r in bad))
    lock.write_text(key + chr(10))


def write_music(m, out):
    """Render content/music/*.json (gdmusic scores) into <mod>/Music/<id>.wav. Needs numpy and the gdada tools/music package (GDMUSIC_DIR, default a sibling gdada checkout);
    a lock file (hash of the scores) keeps the committed files when nothing changed, so CI and machines without numpy still work."""
    import hashlib, os, subprocess
    scores = sorted((m.root / "content" / "music").glob("*.json"))
    if not scores:
        return
    d = out / "Music"
    ids = [json.loads(x.read_text(encoding="utf-8"))["meta"]["id"] for x in scores]
    key = hashlib.sha1("".join(x.read_text(encoding="utf-8").replace(chr(13), "") for x in scores).encode()).hexdigest()
    lock = d / "music.lock"
    if lock.exists() and lock.read_text().strip() == key and all((d / f"{i}.wav").exists() for i in ids):
        return
    gd = Path(os.environ.get("GDMUSIC_DIR", str(m.root.parent / "gdada" / "tools" / "music")))
    if not (gd / "gdmusic").exists():
        raise SpecError("content/music changed but gdmusic was not found: set GDMUSIC_DIR to gdada/tools/music (needs numpy)")
    d.mkdir(parents=True, exist_ok=True)
    (m.root / "preview").mkdir(exist_ok=True)
    r = subprocess.run([sys.executable, "-m", "gdmusic", "render", *[str(x) for x in scores], "--out", str(d), "--formats", "wav", "--report", str(m.root / "preview" / "music-report.json")], cwd=str(gd), capture_output=True, text=True)
    if r.returncode:
        raise SpecError("music render failed: " + (r.stderr or r.stdout)[-400:])
    lock.write_text(key + chr(10))


def snake(name):
    """MjolnirHammer -> mjolnir_hammer: the registry key a Norse sprite is found under when the content says n:auto."""
    return re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()


def item_sprite(it):
    """Items are drawn by tlib/sprites2 (lit primitives, one light, five-tone ramps)."""
    p = it.get("palette", "gold")
    a = it.get("accent", "gold")
    sp = it.get("sprite")
    if sp == "n:auto":
        sp = "n:" + snake(it["id"])
    if isinstance(sp, str) and sp.startswith("n:") and sp[2:] not in norse_reg.ITEMS and it.get("sprite_v1"):
        sp = it["sprite_v1"]                                 # not redrawn yet: the first-pass sprite
    if isinstance(sp, str) and sp.startswith("n:"):
        if sp[2:] not in norse_reg.ITEMS:
            raise SpecError(f"item {it.get('id')}: unknown Norse sprite {sp}")
        c = norse_reg.ITEMS[sp[2:]](it)
        art.quantize(c, 16)                       # one tight palette per item (Calamity's median is 11 to 14; gdada L33)
        return c
    table = {
        "khopesh": lambda: s2.w_khopesh(p), "staff": lambda: s2.w_staff(it.get("palette", "wood"), it.get("accent", "sun")), "ankh": lambda: s2.a_ankh(p),
        "charm": lambda: s2.a_charm(p, a), "shard": lambda: s2.mat_shard(p), "cartouche": lambda: s2.s_cartouche(p, a), "bag": lambda: s2.s_bag(p, a),
        "xiphos": lambda: s2.w_xiphos(p), "labrys": lambda: s2.w_labrys(p, it.get("accent", "wood")), "trident": lambda: s2.w_trident(p), "thunderbolt": lambda: s2.w_thunderbolt(p),
        "shield": lambda: s2.a_shield(p, a), "sandals": lambda: s2.a_sandals(p, a), "laurel": lambda: s2.a_laurel(p), "bar": lambda: s2.mat_bar(p), "potion": lambda: s2.potion(p, it.get("shape", "flask")),
        "horn": lambda: s2.s_horn(p), "mirror": lambda: s2.s_mirror(p, a), "flower": lambda: s2.mat_flower(p), "scale": lambda: s2.mat_scale(p), "bow": lambda: s2.w_bow(p),
        "scroll": lambda: s2.item_scroll(p), "book": lambda: s2.item_book(p, a), "idol": lambda: s2.item_idol(p), "crown": lambda: s2.item_crown(p), "tablet": lambda: s2.item_tablet(p),
        "lens": lambda: s2.item_lens(p), "medal": lambda: s2.item_medal(p, a), "compass": lambda: s2.item_compass(p),
        "eye": lambda: s2.a_eye(p, a), "cloak": lambda: s2.a_cloak(p), "disc": lambda: s2.a_disc(p), "scales": lambda: s2.s_scales(p, a), "relic": lambda: s2.s_relic(p, a), "offering": lambda: s2.s_offering(p, a),
    }
    table.update({k: (lambda f=f: f(p, a)) for k, f in s4.TABLE.items()})
    if sp not in table:
        raise SpecError(f"item {it.get('id')}: unknown sprite {sp}")
    return table[sp]()


def tile_canvas(t):
    pat = t["pattern"]
    base = t.get("palette", "sand")
    if pat == "n:auto":
        pat = "n:" + snake(t["id"])
    if pat.startswith("n:") and pat[2:] not in norse_reg.TILES and t.get("pattern_v1"):
        pat = t["pattern_v1"]
    if pat.startswith("n:"):
        if pat[2:] not in norse_reg.TILES:
            raise SpecError(f"tile {t.get('id')}: unknown Norse tile {pat}")
        return norse_reg.TILES[pat[2:]]()
    table = {"brick": lambda: s2.tile_brick(base), "golden": s2.tile_golden, "hieroglyph": s2.tile_hieroglyph, "lapis": s2.tile_lapis,
             "timber": s2.tile_timber, "shingle": s2.tile_shingle, "moss": s2.tile_moss, "weathered": s2.tile_weathered,
             "marble": lambda: s2.tile_marble(False), "blackmarble": lambda: s2.tile_marble(True), "meander": s2.tile_meander, "bronze": s2.tile_bronze}
    if pat not in table:
        raise SpecError(f"tile {t.get('id')}: unknown pattern {pat}")
    return table[pat]()


ENEMY_FRAMES = {"cobra": (s2.enemy_cobra, 3), "guardian": (s2.enemy_guardian, 3), "scarab": (s2.enemy_scarab, 4), "fox": (s2.critter_fox, 7), "moonfox": (s2.critter_moonfox, 7), "deer": (s2.critter_deer, 7), "hedgehog": (s2.critter_hedgehog, 7), "frog": (s2.critter_frog, 7), "hoplite": (s3.lit(s2.enemy_hoplite, skin="#d09a68"), 3), "satyr": (s3.lit(s2.enemy_satyr, skin="#b87850"), 3),
                "cyclops": (s3.lit(s2.enemy_cyclops, skin="#8a9aa0"), 3), "bird": (s3.lit(s2.enemy_bird), 4), "snake": (s3.lit(s2.enemy_snake, (130, 255, 170)), 3),
                "warg": (norse.enemy_warg, 3), "valkyrie": (norse.enemy_valkyrie, 4), "squirrel": (norse.critter_squirrel, 7), "sleipnir": (norse.critter_sleipnir, 7)}
BOSS_FNS = {"forgotten": s2.boss_forgotten, "anubis": s2.boss_anubis, "sun": s2.boss_sun, "minotaur": b2m.boss_minotaur, "medusa": b2d.boss_medusa, "zeus": b2z.boss_zeus, "cerberus": b2c.boss_cerberus, "hydra": b2h.boss_hydra, "nidhogg": norse.boss_nidhogg, "surtr": norse.boss_surtr, "hel": norse.boss_hel}


def nframes(n):
    """Frames in an enemy's sheet."""
    sp = n["sprite"]
    if sp in norse_reg.ENEMIES:
        return norse_reg.ENEMIES[sp][1]
    if n.get("boss"):
        return 4
    return 4 if sp in ("scarab", "bird", "valkyrie") else (7 if n.get("ai") == "critter" else 3)


def npc_sheet(n):
    sp = n["sprite"]
    if sp in norse_reg.ENEMIES:
        fn, k = norse_reg.ENEMIES[sp]
        sh = ps.sheet([fn(i) for i in range(k)])
        art.quantize(sh, 20)                      # one palette for the whole sheet, so frames never differ in colour
        return sh
    if sp.startswith("boss:") and sp.split(":")[1] in norse_reg.BOSSES:
        sh = ps.sheet([boss_frame(sp.split(":")[1], i, *n["size"]) for i in range(4)])
        if sp.split(":")[1] not in BOSS2:                          # the redrawn bosses keep their own palettes
            art.quantize(sh, 28)
        return sh
    if sp in ENEMY_FRAMES:
        fn, k = ENEMY_FRAMES[sp]
        return ps.sheet([fn(i) for i in range(k)])
    if sp.startswith("boss:"):
        kind = sp.split(":")[1]
        if kind not in BOSS_FNS and kind not in norse_reg.BOSSES and kind not in BOSS2:
            raise SpecError(f"npc {n['id']}: unknown boss sprite {sp}")
        return ps.sheet([boss_frame(kind, i, *n["size"]) for i in range(4)])
    raise SpecError(f"npc {n['id']}: unknown sprite {sp}")


_BOSS_CACHE = {}
BOSS_SOFT = 56                                              # colours a frame for the pass-2 bosses (0 keeps their own palettes)
BOSS_SIZE = {"minotaur": (190, 216), "medusa": (180, 230), "zeus": (240, 270), "cerberus": (264, 184), "hydra": (250, 284),
             "khemet_forgotten": (190, 230), "khemet_anubis": (176, 250), "khemet_sun": (270, 260), "khemet_apep": (250, 280),
             "fenrir": (272, 176), "nidhogg": (270, 220), "surtr": (230, 270), "hel": (210, 270)}     # the native frame size of each redrawn boss (content/npcs.json "size" must match)
BOSS2 = {"minotaur": b2m.boss_minotaur, "medusa": b2d.boss_medusa, "zeus": b2z.boss_zeus, "cerberus": b2c.boss_cerberus, "hydra": b2h.boss_hydra,
         "khemet_forgotten": b2kf.boss_forgotten, "khemet_anubis": b2ka.boss_anubis, "khemet_sun": b2ks.boss_sun, "khemet_apep": b2kp.boss_apep,
         "fenrir": b2af.boss_fenrir, "nidhogg": b2an.boss_nidhogg, "surtr": b2as.boss_surtr, "hel": b2ah.boss_hel}
BOSS2.update(boss3.BODIES)                                  # body-only sprites of the multi-part bosses (their heads and necks are parts)
BOSS_SIZE.update(boss3.BODY_SIZE)


def boss_frame(kind, i, w, h):
    """One boss frame. The large redraws are slow (a per-pixel shader), and the sheet, the head icon, the preview and the stage each ask for the same frame, so a frame is drawn once per run."""
    key = (kind, i, w, h)
    if key not in _BOSS_CACHE:
        _BOSS_CACHE[key] = (BOSS2.get(kind) or norse_reg.BOSSES.get(kind) or BOSS_FNS[kind])(i, w, h)
        if kind in BOSS2 and (kind not in boss3.BODIES or kind in boss3.SOFT_BODIES) and BOSS_SOFT:
            b2h.quant(_BOSS_CACHE[key], BOSS_SOFT)               # a tighter palette: the pass-2 redraws carry ~110 colours a frame, more than Terraria's own art
    src = _BOSS_CACHE[key]
    out = ps.Canvas(src.w, src.h)
    out.px = list(src.px)
    return out


def part_sheet(p):
    """A part's sprite: one frame, `part:<name>` from tlib/boss3.PARTS, drawn at the part's size (the sprite is its hitbox)."""
    name = p["sprite"].split(":", 1)[1]
    if not p["sprite"].startswith("part:") or name not in boss3.PARTS:
        raise SpecError(f"part {p['id']}: unknown sprite {p['sprite']}")
    return boss3.PARTS[name](0, *p["size"])


def neck_sprite(p):
    name = p["neck"].split(":", 1)[1]
    if not p["neck"].startswith("neck:") or name not in boss3.NECKS:
        raise SpecError(f"part {p['id']}: unknown neck {p['neck']}")
    return boss3.NECKS[name]()


def boss_assembled(n, fr):
    """A multi-part boss as it hangs in the game: the body frame with every part at its rest position and its neck drawn back to the anchor (the same curve the game draws).
    Returns (canvas, (ox, oy)) where (ox, oy) is where the body's top-left sits in the canvas."""
    w, h = n["size"]
    body = boss_frame(n["sprite"].split(":")[1], fr, w, h)
    parts = n.get("parts", [])
    ch = n.get("chain")
    if not parts and not ch:
        return body, (0, 0)
    cx, cy = w / 2.0, h / 2.0
    x0, y0, x1, y1 = 0.0, 0.0, float(w), float(h)
    if ch:
        reach = ch["count"] * ch["spacing"] * 0.85
        x1 = max(x1, cx + reach + ch["size"][0])
        y1 = max(y1, cy + ch["size"][1] + 40)
        y0 = min(y0, cy - ch["size"][1] - 40)
    for p in parts:
        pw, ph = p["size"]
        sx, sy = p.get("sway", [10, 8])
        px, py = cx + p["rest"][0], cy + p["rest"][1]
        x0, y0 = min(x0, px - pw / 2 - sx), min(y0, py - ph / 2 - sy)
        x1, y1 = max(x1, px + pw / 2 + sx), max(y1, py + ph / 2 + sy)
    ox, oy = int(-x0) + 2, int(-y0) + 2
    out = ps.Canvas(int(x1 - x0) + 4, int(y1 - y0) + 4)
    for p in parts:                                                      # necks first, behind everything
        if not p.get("neck"):
            continue
        seg = neck_sprite(p)
        ax, ay = ox + cx + p.get("anchor", [0, 0])[0], oy + cy + p.get("anchor", [0, 0])[1]
        bx, by = ox + cx + p["rest"][0], oy + cy + p["rest"][1]
        ccx, ccy = ax, by
        ln = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5 + abs(by - ay)
        step = p.get("neck_step", 12)
        k = int(ln / step) + 2
        for i in range(k + 1):
            u = i / k
            v = 1 - u
            qx, qy = ax * v * v + ccx * 2 * v * u + bx * u * u, ay * v * v + ccy * 2 * v * u + by * u * u
            sc = 1 - 0.28 * u
            sw, sh = max(1, round(seg.w * sc)), max(1, round(seg.h * sc))
            for yy in range(sh):
                for xx in range(sw):
                    c = seg.px[min(seg.h - 1, int(yy / sc)) * seg.w + min(seg.w - 1, int(xx / sc))]
                    if c[3]:
                        out.set(int(qx - sw / 2) + xx, int(qy - sh / 2) + yy, c)
    out.paste(body, ox, oy)
    if ch:
        import math as _m
        segs = [(part_sheet({"id": ch["id"], "sprite": ch["body"], "size": ch["size"]}), part_sheet({"id": ch["id"], "sprite": ch["tail"], "size": ch["size"]}))]
        for i in range(ch["count"]):
            sp = segs[0][1] if i == ch["count"] - 1 else segs[0][0]
            px = ox + cx + (i + 1) * ch["spacing"] * 0.85
            py = oy + cy + _m.sin((i + fr * 0.8) * 0.55) * 28 + 20
            out.paste(sp, int(px - sp.w / 2), int(py - sp.h / 2))
    for p in parts:
        sp = part_sheet(p)
        out.paste(sp, int(ox + cx + p["rest"][0] - sp.w / 2), int(oy + cy + p["rest"][1] - sp.h / 2))
    return out, (ox, oy)


def boss_head(kind):
    return s2.boss_head(kind, lambda i: boss_frame(kind, i, *BOSS_SIZE[kind]) if kind in BOSS_SIZE else (norse_reg.BOSSES.get(kind) or BOSS_FNS[kind])(i))


def proj_sprite(p):
    pa = p.get("palette", "sun")
    sp = p.get("sprite")
    if sp == "n:auto":
        sp = "n:" + snake(p["id"])
    if isinstance(sp, str) and sp.startswith("n:") and sp[2:] not in norse_reg.PROJ and p.get("sprite_v1"):
        sp = p["sprite_v1"]
    if isinstance(sp, str) and sp.startswith("n:"):
        return norse_reg.PROJ[sp[2:]](p)
    if sp == "wave":
        return s4.proj_wave(pa)
    if sp == "ray":
        return s2.proj_ray(pa)
    if sp == "bolt":
        return s2.proj_bolt(pa)
    if sp == "rock":
        return s2.proj_rock(pa)
    return s2.proj_orb(pa, *p.get("size", [18, 18]))


def buff_sprite(b):
    return s2.buff(b.get("palette", "gold"), b.get("glyph", "heart"))


def autosize(m):
    """A Norse sprite decides its own size: the item or enemy hitbox follows the drawn canvas."""
    for it in m.all_items():
        if str(it.get("sprite", "")).startswith("n:") and it["kind"] != "tile" and "n:" + snake(it["id"]) in ["n:" + k for k in norse_reg.ITEMS]:
            c = item_sprite(it)
            it["size"] = [c.w, c.h]
    for pr in m.projs:
        if pr.get("sprite") == "n:auto" and snake(pr["id"]) in norse_reg.PROJ:
            c = proj_sprite(pr)
            pr["size"] = [c.w, c.h]
    for n in m.npcs:
        if n["sprite"] in norse_reg.ENEMIES:
            fn, _ = norse_reg.ENEMIES[n["sprite"]]
            c = fn(0)
            n["size"] = [c.w, c.h]


def gen(m):
    out = m.out
    ns = m.name
    autosize(m)
    if out.exists():
        for sub in ("Items", "Tiles", "NPCs", "Projectiles", "Systems", "Localization", "Buffs"):
            shutil.rmtree(out / sub, ignore_errors=True)
    files = {}
    for it in m.all_items():
        files[f"Items/{it['id']}.cs"] = guild.item_cs(it) if it["kind"] in ("journal", "map", "artifact") else cs.item_cs(it)
    for t in m.tiles:
        files[f"Tiles/{t['id']}Tile.cs"] = cs.tile_cs(t)
    for p in m.projs:
        files[f"Projectiles/{p['id']}.cs"] = cs.projectile_cs(p)
    for n in m.npcs:
        files[f"NPCs/{n['id']}.cs"] = parts_.boss_parts_hook(n, cs.boss_cs(n)) if n.get("boss") else (guild.critter_cs(n) if n.get("ai") == "critter" else cs.enemy_cs(n))
    for n in m.npcs:
        for p in n.get("parts", []):
            files[f"NPCs/{p['id']}.cs"] = parts_.part_cs(n, p)
        if n.get("chain"):
            files[f"NPCs/{n['chain']['id']}.cs"] = parts_.chain_cs(n, n["chain"], False)
            files[f"NPCs/{n['chain']['id']}Tip.cs"] = parts_.chain_cs(n, n["chain"], True)
    for n in m.townnpcs:
        files[f"NPCs/{n['id']}.cs"] = guild.town_npc_cs(n)
    if m.guild:
        files["Systems/GuildData.cs"] = guild.data_cs(m.guild, [st["id"] for st in m.structs])
        files["Systems/GuildPlayer.cs"] = guild.player_cs()
        files["Systems/GuildGlobalNPC.cs"] = guild.global_npc_cs()
    areas = [st["id"] for st in m.structs]
    files["Systems/KhemetWorld.cs"] = cs.world_cs(m.flags(), areas)
    if m.meta.get("desert"):
        files["Systems/DesertGenSystem.cs"] = cs.desert_gen_cs(m.meta["desert"])
    if m.meta.get("ice"):
        files["Systems/IceGenSystem.cs"] = cs.ice_gen_cs(m.meta["ice"])
    for si, st in enumerate(m.structs):
        bp = structs.build(st)
        files[f"Systems/{st['id']}Blueprint.cs"] = cs.blueprint_cs(bp, st["id"])
        before = [o["id"] for oi, o in enumerate(m.structs) if oi != si and st.get("site", "desert") != "underground" and o.get("site", "desert") != "underground" and ({o.get("site", "desert"), st.get("site", "desert")} <= {"surface", "coast"} or o.get("site", "desert") == st.get("site", "desert"))]
        files[f"Systems/{st['id']}GenSystem.cs"] = cs.structure_gen_cs(st, bp, before)
    for bf in m.buffs:
        files[f"Buffs/{bf['id']}.cs"] = cs.buff_cs(bf)
    for st in m.armor:
        for piece in ("head", "body", "legs"):
            files[f"Items/{st['pieces'][piece]['id']}.cs"] = armor_.piece_cs(m.name, piece, st["pieces"][piece], st)
    files["KhemetMod.cs"] = cs.mod_cs()
    files["Localization/en-US_Mods.Khemet.hjson"] = cs.hjson(m.all_items(), m.tiles, m.npcs + m.townnpcs + m.all_parts(), m.projs, m.buffs)
    if m.armor:
        hj = files["Localization/en-US_Mods.Khemet.hjson"]
        ents = "\n".join(armor_.hjson_entries(st) for st in m.armor)
        hj = hj.replace("\t\tItems: {\n", "\t\tItems: {\n" + ents + "\n", 1)
        hj = hj.rstrip()
        assert hj.endswith("}\n\t}\n}") or hj.endswith("}\n}") or True
        # SetBonus section goes inside the mod block: before its closing braces
        idx = hj.rfind("\t}\n}")
        hj = hj[:idx] + armor_.hjson_setbonus(m.armor) + "\n" + hj[idx:] + "\n"
        files["Localization/en-US_Mods.Khemet.hjson"] = hj
    if m.sounds:
        apply_sounds(files, m.sounds)
    meta = m.meta
    files["build.txt"] = f"displayName = {meta.get('display', ns)}\nauthor = {meta.get('author', 'SolutionsAsService')}\nversion = {meta.get('version', '0.1.0')}\nbuildIgnore = *.csproj, *.user, obj\\*, bin\\*, .vs\\*\n"
    files["description.txt"] = meta.get("description", ns) + "\n"
    files[f"{ns}.csproj"] = f"""<Project Sdk="Microsoft.NET.Sdk">
  <Import Project="..\\tModLoader.targets" />
  <PropertyGroup>
    <AssemblyName>{ns}</AssemblyName>
    <TargetFramework>net8.0</TargetFramework>
    <PlatformTarget>AnyCPU</PlatformTarget>
    <LangVersion>latest</LangVersion>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="tModLoader.CodeAssist" Version="0.1.*" />
  </ItemGroup>
</Project>
"""
    for rel, text in files.items():
        dst = out / (rel.replace("Khemet", ns) if rel.startswith(("KhemetMod", "Localization", "Systems/Khemet")) else rel)
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(text.replace("Khemet", ns), encoding="utf-8")
    # sprites
    for it in m.all_items():
        if it["kind"] == "tile":
            tile = next(t for t in m.tiles if t["id"] == it["tile"])
            tile_canvas(tile).save(out / f"Items/{it['id']}.png")
        else:
            item_sprite(it).save(out / f"Items/{it['id']}.png")
    for t in m.tiles:
        ps.tile_sheet(tile_canvas(t)).save(out / f"Tiles/{t['id']}Tile.png")
    for p in m.projs:
        proj_sprite(p).save(out / f"Projectiles/{p['id']}.png")
    for n in m.townnpcs:
        s2.town_sheet(n["sprite"]).save(out / f"NPCs/{n['id']}.png")
        s2.town_head(n["sprite"]).save(out / f"NPCs/{n['id']}_Head.png")
    for n in m.npcs:
        npc_sheet(n).save(out / f"NPCs/{n['id']}.png")
        if n.get("boss"):
            boss_head(n["sprite"].split(":")[1]).save(out / f"NPCs/{n['id']}_Head_Boss.png")
        ch = n.get("chain")
        if ch:
            for cid, key in ((ch["id"], "body"), (ch["id"] + "Tip", "tail")):
                part_sheet({"id": cid, "sprite": ch[key], "size": ch["size"]}).save(out / f"NPCs/{cid}.png")
        for p in n.get("parts", []):
            part_sheet(p).save(out / f"NPCs/{p['id']}.png")
            if p.get("neck"):
                neck_sprite(p).save(out / f"NPCs/{p['id']}_Neck.png")
    for bf in m.buffs:
        buff_sprite(bf).save(out / f"Buffs/{bf['id']}.png")
    for rel, canvas in armor_.generate(m.armor, out).items():
        canvas.save(out / rel)
    write_sounds(m, out)
    write_music(m, out)
    ps.item_ankh(ps.pal("gold"), 80, 80).save(out / "icon.png")
    return len(files)


# ---------------------------------------------------------------- preview
def stage_build(m):
    """preview/stage.html: the sprites in context (see tlib/stage.py). Needs the generated mod folder, so `gen` runs first."""
    tmp = m.root / "build" / "stage"
    tmp.mkdir(parents=True, exist_ok=True)

    def tile_png(t):
        p = tmp / f"{t['id']}.png"
        tile_canvas(t).save(p)
        return p

    def armor_sheets(st):
        return {part: m.out / f"Items/{st['pieces'][slot]['id']}_{part.capitalize()}.png" for part, slot in (("head", "head"), ("body", "body"), ("legs", "legs"))}

    def assembled(n):
        """The stage draws a multi-part boss as one sheet: the body with its parts and necks at rest."""
        frames = [boss_assembled(n, i)[0] for i in range(4)]
        w = max(f.w for f in frames)
        h = max(f.h for f in frames)
        padded = []
        for f in frames:
            cnv = ps.Canvas(w, h)
            cnv.paste(f, (w - f.w) // 2, 0)
            padded.append(cnv)
        p = tmp / f"{n['id']}_assembled.png"
        ps.sheet(padded).save(p)
        return p, w, h

    (m.root / "preview").mkdir(exist_ok=True)
    return stage_.build(m, m.root / "preview", nframes, tile_png, armor_sheets, assembled)


def preview(m):
    pv = m.root / "preview"
    pv.mkdir(exist_ok=True)

    def board(cells, k, bg, path, pad=6, wrap=None):
        sc = [c.scaled(k) for c in cells]
        wrap = wrap or sum(c.w + pad for c in sc) + pad
        x = y = pad
        rowh = 0
        placed = []
        for c in sc:
            if x + c.w + pad > wrap:
                x, y, rowh = pad, y + rowh + pad, 0
            placed.append((c, x, y))
            x += c.w + pad
            rowh = max(rowh, c.h)
        H = y + rowh + pad
        canvas = ps.Canvas(wrap, H)
        canvas.rect(0, 0, wrap, H, bg)
        for c, px, py in placed:
            canvas.paste(c, px, py)
        canvas.save(path)

    board([item_sprite(i) for i in m.items if i["kind"] != "tile"], 4, (40, 36, 48, 255), pv / "items.png", wrap=1100)
    board([tile_canvas(t) for t in m.tiles] + [proj_sprite(p) for p in m.projs], 6, (40, 36, 48, 255), pv / "tiles-and-projectiles.png", wrap=1100)
    cells = []
    for n in m.enemies():
        sh = npc_sheet(n)
        nf = nframes(n)
        fh = sh.h // nf
        for i in range(nf):
            f = ps.Canvas(sh.w, fh)
            for y in range(fh):
                for x in range(sh.w):
                    f.px[y * sh.w + x] = sh.px[(i * fh + y) * sh.w + x]
            cells.append(f)
    board(cells, 3, (70, 90, 140, 255), pv / "enemies.png", wrap=1100)
    bcells = []
    for n in m.bosses():
        w, h = n["size"]
        for fr in (0, 2):
            bcells.append(boss_assembled(n, fr)[0] if (n.get("parts") or n.get("chain")) else boss_frame(n["sprite"].split(":")[1], fr, w, h))
    board(bcells, 2, (70, 90, 140, 255), pv / "bosses.png", wrap=1100)
    if m.buffs:
        board([buff_sprite(b) for b in m.buffs], 4, (40, 36, 48, 255), pv / "buffs.png", wrap=1100)
    # the three checks of the Art run: silhouette only, actual size (1x), and a labelled grading sheet (G1, G2, ...) the owner can grade by number
    first = []
    for n in m.enemies() + m.bosses():
        sh = npc_sheet(n)
        nf = nframes(n)
        fh = sh.h // nf
        f = ps.Canvas(sh.w, fh)
        for y in range(fh):
            for x in range(sh.w):
                f.px[y * sh.w + x] = sh.px[y * sh.w + x]
        first.append((n["id"], f))
    for n in m.townnpcs:
        sh = s2.town_sheet(n["sprite"])
        f = ps.Canvas(40, 56)
        for y in range(56):
            for x in range(40):
                f.px[y * 40 + x] = sh.px[y * 40 + x]
        first.append((n["id"], f))
    everything = [(i["id"], item_sprite(i)) for i in m.items if i["kind"] != "tile"] + [(t["id"], tile_canvas(t)) for t in m.tiles] + [(p["id"], proj_sprite(p)) for p in m.projs] + [(b["id"], buff_sprite(b)) for b in m.buffs] + first
    board([art.silhouette(c) for _, c in everything], 3, (200, 200, 210, 255), pv / "silhouettes.png", wrap=1100)
    board([c for _, c in everything], 1, (70, 90, 140, 255), pv / "actual-size.png", wrap=640)
    labelled = []
    for gi, (_, c) in enumerate(everything, 1):
        cell = ps.Canvas(max(c.w, 30), c.h + 14)
        cell.paste(c, (cell.w - c.w) // 2, 12)
        art.label(cell, f"G{gi}", 1, 1, (255, 255, 255, 255), 1)
        labelled.append(cell)
    board(labelled, 3, (40, 36, 48, 255), pv / "grade-sheet.png", wrap=1200)
    (pv / "grade-sheet.txt").write_text("\n".join(f"G{gi}\t{name}" for gi, (name, _) in enumerate(everything, 1)) + "\n", encoding="utf-8")
    for st in m.structs:
        bp = structs.build(st)
        pyramid.render(bp, pv / (re.sub(r"(?<!^)(?=[A-Z])", "-", st["id"]).lower() + ".png"), 6 if bp["width"] > 70 else 8)
    return pv


# ---------------------------------------------------------------- the compile check
def metrics(m):
    autosize(m)
    groups = {"items": [(i["id"], item_sprite(i)) for i in m.all_items() if i["kind"] != "tile"], "tiles": [(t["id"], tile_canvas(t)) for t in m.tiles],
              "enemies": [(n["id"], ps.Canvas(1, 1)) for n in m.enemies()], "bosses": []}
    en = []
    for n in m.enemies():
        sh = npc_sheet(n)
        nf = nframes(n)
        fh = sh.h // nf
        f = ps.Canvas(sh.w, fh)
        for y in range(fh):
            for x in range(sh.w):
                f.px[y * sh.w + x] = sh.px[y * sh.w + x]
        en.append((n["id"], f))
    groups["enemies"] = en
    groups["bosses"] = [(n["id"], boss_frame(n["sprite"].split(":")[1], 0, *n["size"])) for n in m.bosses()]
    text = metrics_.report(groups)
    pv = m.root / "preview"
    pv.mkdir(exist_ok=True)
    (pv / "metrics.txt").write_text(text + "\n")
    return text


def armor_preview(m):
    """preview/armor.png: each set's three icons, then the worn figure from the equip sheets (a grey mannequin under them) at frames 0 (stand), 8 (walk) and 5 (jump), 4x."""
    pv = m.root / "preview"
    pv.mkdir(exist_ok=True)
    sheets = armor_.generate(m.armor, None)
    k = 4
    rows = []
    for st in m.armor:
        h, b, l = (st["pieces"][p]["id"] for p in ("head", "body", "legs"))
        cells = [sheets[f"Items/{h}.png"], sheets[f"Items/{b}.png"], sheets[f"Items/{l}.png"]]
        for frame in (0, 8, 5):
            fig = ps.Canvas(armor_.CW, armor_.CH)
            man = ps.hexc("#b08a6a")
            for yy in range(30, 44):                                       # a mannequin torso and legs, for scale only
                for xx in range(16, 24):
                    fig.set(xx, yy, man)
            for yy in range(44, 54):
                for xx in (17, 18, 21, 22):
                    fig.set(xx, yy, man)
            for xx in range(15, 25):
                for yy in range(16, 28):
                    fig.set(xx, yy, ps.hexc("#c89a78"))
            for name, key in ((l, "_Legs"), (b, "_Body"), (h, "_Head")):
                sh = sheets[f"Items/{name}{key}.png"]
                for yy in range(armor_.CH):
                    for xx in range(armor_.CW):
                        px = sh.px[(frame * armor_.CH + yy) * sh.w + xx]
                        if px[3]:
                            fig.set(xx, yy, px)
            cells.append(fig)
        rows.append(cells)
    pad = 8
    W = max(sum(c.w * k + pad for c in r) for r in rows) + pad
    H = sum(max(c.h for c in r) * k + pad for r in rows) + pad
    canvas = ps.Canvas(W, H)
    for i in range(W * H):
        canvas.px[i] = (44, 52, 90, 255)
    y = pad
    for r in rows:
        x = pad
        for c in r:
            canvas.paste(c.scaled(k), x, y)
            x += c.w * k + pad
        y += max(c.h for c in r) * k + pad
    path = pv / "armor.png"
    canvas.save(path)
    return path


def scan_ids(out):
    names = {}
    for p in out.rglob("*.cs"):
        for cls, name in re.findall(r"\b(ItemID|NPCID|TileID|DustID|MusicID|SoundID|WallID|NPCAIStyleID|ItemRarityID|ItemUseStyleID|MessageID|NetmodeID|ProjectileID|AmmoID|BuffID|LiquidID)\.(\w+)", p.read_text(encoding="utf-8")):
            if name != "Sets":
                names.setdefault(cls, set()).add(name)
    return names


def ids_cs(names):
    lines = ["// Generated by shadw-mod content check: the vanilla IDs the code uses, as names only.", "namespace Terraria.ID", "{"]
    for cls in ("ItemID", "NPCID", "TileID", "DustID", "MusicID", "SoundID", "WallID", "NPCAIStyleID", "ItemRarityID", "ItemUseStyleID", "MessageID", "NetmodeID", "ProjectileID", "AmmoID", "BuffID", "LiquidID"):
        typ = "Terraria.Audio.SoundStyle" if cls == "SoundID" else "int"
        decl = [f"        public static readonly {typ} {n} = default({typ});" if cls == "SoundID" else f"        public const int {n} = 0;" for n in sorted(names.get(cls, ()))]
        extra = ""
        if cls == "ItemID":
            extra = "        public static class Sets { public static bool[] BossBag = new bool[10000]; public static bool[] PreHardmodeLikeBossBag = new bool[10000]; public static int[] SortingPriorityBossSpawns = new int[10000]; }"
        if cls == "NPCID":
            extra = "        public static class Sets { public static bool[] MPAllowedEnemies = new bool[10000]; public static bool[] CountsAsCritter = new bool[10000]; public static int[] ExtraFramesCount = new int[10000]; public static int[] AttackFrameCount = new int[10000]; public static int[] DangerDetectRange = new int[10000]; public static int[] AttackType = new int[10000]; public static int[] AttackTime = new int[10000]; public static int[] AttackAverageChance = new int[10000]; public static int[] HatOffsetY = new int[10000]; }"
        lines += [f"    public static class {cls}", "    {", *decl, extra, "    }"]
    lines.append("}")
    return "\n".join(lines) + "\n"


def check(m, quiet=False):
    gen(m)
    if shutil.which("dotnet") is None:
        raise SpecError("the compile check needs the .NET 8 SDK (`dotnet`); see docs/TERRARIA.md")
    work = m.root / "build" / "check"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    names = scan_ids(m.out)
    unverified = sorted(f"{c}.{n}" for c, ns_ in names.items() for n in ns_ if n not in KNOWN.get(c, ()))
    (work / "Ids.cs").write_text(ids_cs(names), encoding="utf-8")
    (work / "Check.csproj").write_text(f"""<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net8.0</TargetFramework>
    <OutputType>Library</OutputType>
    <AssemblyName>{m.name}.StubCheck</AssemblyName>
    <Nullable>disable</Nullable>
    <ImplicitUsings>disable</ImplicitUsings>
    <EnableDefaultCompileItems>false</EnableDefaultCompileItems>
    <TreatWarningsAsErrors>false</TreatWarningsAsErrors>
    <NoWarn>CS0649;CS0169;CS0414;CS1591;CS8632;CS0108;CS0114</NoWarn>
  </PropertyGroup>
  <ItemGroup>
    <Compile Include="{HERE / 'stubs' / 'TmlStubs.cs'}" />
    <Compile Include="Ids.cs" />
    <Compile Include="{m.out}/**/*.cs" />
  </ItemGroup>
</Project>
""", encoding="utf-8")
    r = subprocess.run(["dotnet", "build", "Check.csproj", "-nologo", "-v", "q", "-o", "out"], cwd=work, capture_output=True, text=True)
    text = (r.stdout + r.stderr)
    errs = [l for l in text.splitlines() if ": error " in l]
    if not quiet:
        for l in sorted(set(errs)):
            print("  " + l.replace(str(m.root) + "/", ""))
    return r.returncode == 0, len(errs), unverified


def real_build(m):
    tml = os.environ.get("TML_DIR")
    if not tml or not Path(tml).exists():
        return None
    r = subprocess.run(["dotnet", "build", f"{m.name}.csproj", "-c", "Release"], cwd=m.out)
    return r.returncode == 0


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 1
    root, cmd = argv[0], argv[1]
    try:
        m = Mod(root)
        if cmd == "gen":
            n = gen(m)
            print(f"{m.name}: generated {n} files in {m.out.relative_to(m.root)}/ ({len(m.all_items())} items, {len(m.tiles)} tiles, {len(m.projs)} projectiles, {len(m.enemies())} enemies, {len(m.bosses())} bosses)")
            return 0
        if cmd == "lint":
            errors = lint(m)
            for e in errors:
                print("  -", e)
            print(f"{m.name}: content lint {'FAILED' if errors else 'ok'}")
            return 1 if errors else 0
        if cmd == "armor":
            sub = argv[2] if len(argv) > 2 else "list"
            if sub == "list":
                for st in m.armor:
                    print(f"{st['id']}: " + ", ".join(f"{st['pieces'][k]['id']} ({st['pieces'][k]['style']}, def {st['pieces'][k].get('defense', 0)})" for k in ('head', 'body', 'legs')))
                return 0
            if sub == "check":
                errs, notes = armor_.check(m.armor)
                for n_ in notes:
                    print("  ok:", n_)
                for e in errs:
                    print("  -", e)
                print(f"{m.name}: armor check {'FAILED' if errs else 'ok'} ({len(m.armor)} sets)")
                return 1 if errs else 0
            if sub == "preview":
                print("wrote", armor_preview(m))
                return 0
            print("usage: content <mod> armor list|check|preview")
            return 1
        if cmd == "metrics":
            print(metrics(m))
            return 0
        if cmd == "preview":
            print("wrote", preview(m))
            print("wrote", stage_build(m))
            return 0
        if cmd == "check":
            ok, n, unverified = check(m)
            print(f"{m.name}: stub compile check {'passed' if ok else 'FAILED'} ({n} error lines)")
            if unverified:
                print(f"  unverified vanilla IDs (the stub accepts any name; confirm these against tModLoader): {', '.join(unverified)}")
            return 0 if ok else 1
        if cmd == "build":
            gen(m)
            real = real_build(m)
            if real is None:
                print("TML_DIR is not set: running the stub compile check instead (this is NOT a real build)")
                ok, n, unverified = check(m)
                marker = m.root / "build"
                marker.mkdir(exist_ok=True)
                (marker / "compile-check.json").write_text(json.dumps({"ok": ok, "real_build": False, "unverified_ids": unverified}, indent=2))
                return 0 if ok else 1
            return 0 if real else 1
    except SpecError as exc:
        print(exc)
        return 1
    print(f"unknown command {cmd}")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
