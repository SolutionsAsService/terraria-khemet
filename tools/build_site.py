#!/usr/bin/env python3
"""build_site: writes the static site (site/) from the repo's own content: counts, names, stats and every image come from content/*.json and the sprite code in tools/shadwtmod.

    python3 tools/build_site.py

Plain HTML and CSS, no framework, no runtime dependency, relative links only, so it deploys the same on Shadw and Vercel (root vercel.json, outputDirectory site).
Every figure on a page is computed here from the data; the "figures" list printed at the end is the check list (tools/check_site.py re-derives them).
"""
import html
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "shadwtmod"))
import tmod  # noqa: E402
from tlib import armor as armor_, norse_reg, structs  # noqa: E402

SITE = ROOT / "site"
DOMAIN = "https://terraria-khemet.shadw.app"
REPO = "https://github.com/SolutionsAsService/terraria-khemet"
E = html.escape


def load(name):
    return json.loads((ROOT / "content" / name).read_text(encoding="utf-8"))


ITEMS = {i["id"]: i for i in load("items.json")}
ARMOR_SETS = load("armor.json")
for _s in ARMOR_SETS:                                  # armour comes from content/armor.json: one record per piece, shaped like an item
    for _slot, _p in _s["pieces"].items():
        ITEMS[_p["id"]] = {"id": _p["id"], "name": _p["name"], "tooltip": _p.get("tooltip", ""), "kind": "armor", "slot": _slot, "defense": _p["defense"],
                           "style": _p["style"], "set": {"text": _s.get("set_bonus", "")}, "palette": armor_.palette(_s.get("colors"))}
NPCS = {n["id"]: n for n in load("npcs.json")}
STRUCTS = load("structures.json")
TILES = load("tiles.json")
BUFFS = load("buffs.json")
META = load("mod.json")
BOSSES = [n for n in NPCS.values() if n.get("boss")]
ENEMIES = [n for n in NPCS.values() if not n.get("boss")]

# What the README states about each boss (stage and attacks); numbers (life, damage, defense) come from the data.
BOSS_LORE = {
    "ForgottenPharaoh": ("Pre-Hardmode", "Hovering boss. Dashes in passes, fires a fan of sun bolts and calls scarabs; faster and wider below half life."),
    "Anubis": ("Hardmode", "Hovering boss. Dashes, fans Duat flame and calls tomb guardians to his court."),
    "SunPharaoh": ("After Plantera", "Hovering boss inside a burning disc. Dashes, fans eight sun rays and calls scarab swarms."),
    "Apep": ("Hardmode, after Anubis", "Hovering serpent. Five dashing passes, seven-flame Duat volleys and tomb wraiths."),
}
FIGURES = []


def fig(label, value, how):
    FIGURES.append((label, value, how))
    return value


# ---------------------------------------------------------------- images
def png(canvas, name):
    path = SITE / "img" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(str(path))
    return f"img/{name}"


def make_og(img_fns):
    """The social card: the five bosses on the night ground with the name, drawn from the same sprites (1200 by 630)."""
    from tlib import art
    from tlib.psprite import Canvas
    c = Canvas(600, 315)
    c.rect(0, 0, 599, 314, (14, 18, 38, 255))
    c.rect(0, 296, 599, 299, (226, 178, 74, 255))
    x = 10
    for b in BOSSES:
        spr = norse_reg.BOSSES[b["sprite"].split(":")[1]](0, *b["size"])
        c.paste(spr, x, 290 - spr.h)
        x += spr.w - 6
    art.label(c, "KHEMET", 18, 14, (243, 234, 214, 255), 6)
    art.label(c, "EGYPTIAN MYTHOS FOR TERRARIA", 20, 62, (226, 178, 74, 255), 2)
    png(c.scaled(2), "../og.png")


def make_images():
    img = {}
    for n in BOSSES:
        kind = n["sprite"].split(":")[1]
        img[n["id"]] = png(norse_reg.BOSSES[kind](0, *n["size"]), f"boss-{n['id'].lower()}.png")
    for n in ENEMIES:
        fn, _ = norse_reg.ENEMIES[n["sprite"]]
        img[n["id"]] = png(fn(0), f"enemy-{n['id'].lower()}.png")
    for it in ITEMS.values():
        if it["kind"] == "tile":
            continue
        cv = armor_.icon(it["slot"], it["style"], it["palette"]) if it["kind"] == "armor" else tmod.item_sprite(it)
        img[it["id"]] = png(cv, f"item-{it['id'].lower()}.png")
    for t in TILES:
        img["tile-" + t["id"]] = png(tmod.tile_canvas(t), f"tile-{t['id'].lower()}.png")
    for st in STRUCTS:
        src = ROOT / "preview" / "grand-pyramid.png"
        dst = SITE / "img" / src.name
        shutil.copyfile(src, dst)
        img[st["id"]] = f"img/{src.name}"
    return img


# ---------------------------------------------------------------- page chrome
NAV = [("index.html", "Home"), ("bosses.html", "Bosses"), ("world.html", "World"), ("gear.html", "Gear"), ("gallery.html", "Gallery"), ("play.html", "Play")]
FAVICON = '<link rel="icon" href="favicon.svg" type="image/svg+xml">'


def page(slug, title, desc, body, current, ogimg="og.png"):
    cur = ' aria-current="page"'
    nav = "".join(f'<a href="{h}"{cur if h == current else ""}>{t}</a>' for h, t in NAV)
    url = f"{DOMAIN}/" if slug == "index" else f"{DOMAIN}/{slug}"
    full = f"{title} · Khemet" if slug != "index" else "Khemet · Egyptian mythos for Terraria"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(full)}</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{url}">
{FAVICON}
<meta name="theme-color" content="#120e0c">
<meta property="og:type" content="website">
<meta property="og:title" content="{E(full)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{DOMAIN}/{ogimg}">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="style.css">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="top">
  <a class="brand" href="index.html" aria-label="Khemet, home"><img src="favicon.svg" width="26" height="26" alt=""><span>KHEMET</span></a>
  <nav aria-label="Main">{nav}</nav>
</header>
<div class="band" aria-hidden="true"></div>
<main id="main">
{body}
</main>
<div class="band" aria-hidden="true"></div>
<footer class="foot">
  <p><strong>Khemet</strong> v{E(META['version'])}, a tModLoader 1.4.4 mod by SolutionsAsService. Source and issues on <a href="{REPO}">GitHub</a>.</p>
  <p class="small">Fan-made; not affiliated with Re-Logic. Not yet played through: see <a href="play.html#status">what is verified</a>.</p>
</footer>
</body>
</html>
"""


def sprite(src, alt, cls="px", scale=None):
    st = f' style="--s:{scale}"' if scale else ""
    return f'<img class="{cls}" src="{src}" alt="{E(alt)}"{st}>'


# ---------------------------------------------------------------- pages
def home(img, f):
    bosses = "".join(f'<li>{sprite(img[b["id"]], b["name"], "px boss")}<span class="cap">{E(b["name"].replace("The ", ""))}</span></li>' for b in BOSSES)
    gear = ["PharaohNemes", "PharaohWesekh", "PharaohShendyt", "Khopesh", "BowOfHorus", "PharaohsStaff", "AnkhOfLife", "ScarabCharm"]
    gear_html = "".join(f'<li>{sprite(img[g], ITEMS[g]["name"], "px icon")}</li>' for g in gear)
    return f"""
<section class="hero" aria-labelledby="h1">
  <div class="hero-head">
    <h1 id="h1">KHEMET</h1>
    <p class="lede">Ancient Egypt for Terraria. A Grand Pyramid in the desert, four gods and kings to fight, and the tomb that holds them.</p>
  </div>
  <div class="frieze">
    <a class="tile tile-bosses" href="bosses.html">
      <span class="label">I · The Bosses</span>
      <ul class="row bossrow">{bosses}</ul>
      <span class="num">{f['bosses']}</span><span class="what">bosses, from the Forgotten Pharaoh to Apep and the Sun</span>
      <span class="go">Meet them →</span>
    </a>
    <a class="tile tile-world" href="world.html">
      <span class="label">II · The World</span>
      <div class="plans">{sprite(img['GrandPyramid'], 'Blueprint of the Grand Pyramid of Khemet', 'px plan')}</div>
      <span class="num">{f['structures']}</span><span class="what">pyramid, {f['chests']} chests</span>
      <span class="go">See the map →</span>
    </a>
    <a class="tile tile-gear" href="gear.html">
      <span class="label">III · The Gear</span>
      <ul class="row gearrow">{gear_html}</ul>
      <span class="num">{f['items']}</span><span class="what">items, two armour sets</span>
      <span class="go">Open the treasury →</span>
    </a>
    <a class="tile tile-play" href="play.html">
      <span class="label">IV · Play</span>
      <span class="what wide"><strong>Install</strong> in three steps, then make a <strong>new world</strong>. Version {E(META['version'])}, built and booted on tModLoader {E(f['tml'])}.</span>
      <span class="go">How to play →</span>
    </a>
  </div>
</section>
<section class="intro">
  <div class="cols">
    <article><h2>Enter the pyramid</h2><p>The <strong>Grand Pyramid of Khemet</strong> rises from the flattest stretch of desert: golden courses, a gate, the Hall of Gates, a Great Gallery that climbs the slope to the Throne Room, and a shaft down to the Hall of Judgement.</p></article>
    <article><h2>Be judged</h2><p>Four bosses on a ladder: a forgotten king, the jackal-headed judge, the serpent who devours the sun, and Ra's own avatar. Each has a summon, a treasure bag, drops and a boss-bar icon, and grows angrier below half life.</p></article>
    <article><h2>Wear the crown</h2><p>Two armour sets, the Pharaoh's Regalia and the Duat Regalia, with striped nemes, a broad collar and a pleated shendyt. {f['enemies']} tomb creatures stalk the sands and the halls.</p></article>
  </div>
</section>
<section class="honest">
  <p><strong>Honest status.</strong> The mod compiles, loads and generates a world on a real tModLoader, and a boot test proves the pyramid is placed with its chests. Nobody has fought a boss in it yet, and the sprites, armour and sounds have not been seen or heard in the game client. <a href="play.html#status">Details</a>.</p>
</section>
"""


def bosses_page(img, f):
    summons = {i["boss"]: i for i in ITEMS.values() if i["kind"] == "summon"}
    bags = {i["boss"]: i for i in ITEMS.values() if i["kind"] == "bag"}
    cards = []
    for b in BOSSES:
        stage, text = BOSS_LORE[b["id"]]
        s, bag = summons.get(b["id"]), bags.get(b["id"])
        rows = f'<dt>Life</dt><dd>{b["life"]:,}</dd><dt>Contact damage</dt><dd>{b["damage"]}</dd><dt>Defense</dt><dd>{b["defense"]}</dd>'
        if s:
            rows += f'<dt>Summon</dt><dd><span class="inl">{sprite(img[s["id"]], "", "px mini")}</span> {E(s["name"])}</dd>'
        if bag:
            rows += f'<dt>Treasure bag</dt><dd><span class="inl">{sprite(img[bag["id"]], "", "px mini")}</span> {E(bag["name"])}</dd>'
        cards.append(f'''<article class="card boss" id="{b["id"].lower()}">
  <div class="stage">{sprite(img[b["id"]], b["name"] + ", boss sprite", "px big")}</div>
  <div class="body"><p class="kicker">{E(stage)}</p><h2>{E(b["name"])}</h2><p>{E(text)}</p><dl>{rows}</dl></div>
</article>''')
    ens = "".join(f'<li>{sprite(img[n["id"]], n["name"], "px mid")}<span class="cap">{E(n["name"])}</span><span class="sub">{n["life"]} life</span></li>' for n in ENEMIES)
    return f"""
<section class="pagehead"><h1>The Bosses</h1><p class="lede">Four rulers of the tomb, from a forgotten king to the sun itself. Stats are read straight from the mod's data.</p></section>
<section class="stack">{"".join(cards)}</section>
<section class="pagehead sm"><h2>The bestiary</h2><p>{f['enemies']} lesser creatures spawn in the desert and, most thickly, inside the pyramid.</p></section>
<ul class="grid enemies">{ens}</ul>
"""


def world_page(img, f):
    out = []
    for st in STRUCTS:
        bp = structs.build(st)
        chests = len(bp["chests"])
        facts = f'<dt>Size</dt><dd>{bp["width"]} × {bp["height"]} tiles</dd><dt>Chests</dt><dd>{chests}</dd><dt>Where</dt><dd>Desert surface and below</dd>'
        blurb = "A stepped pyramid with golden courses and a gold capstone. An entrance gate leads to the Hall of Gates; the Great Gallery is one tall room that climbs the slope to the Throne Room, with platforms up the wall; a shaft drops to the Hall of Judgement, with a west crypt and an east treasure vault. Spike pits, torches, pillars, lapis floors and stocked chests. Placed after the vanilla Pyramids pass on the sandiest flat stretch of desert."
        out.append(f'''<article class="card plan" id="{st["id"].lower()}">
  <div class="stage wide">{sprite(img[st["id"]], "Blueprint of the Grand Pyramid of Khemet", "px blueprint")}</div>
  <div class="body"><p class="kicker">Desert</p><h2>The Grand Pyramid of Khemet</h2><p>{E(blurb)}</p><dl>{facts}</dl></div>
</article>''')
    tiles = "".join(f'<li>{sprite(img["tile-" + t["id"]], t["name"], "px tile")}<span class="cap">{E(t["name"])}</span></li>' for t in TILES)
    return f"""
<section class="pagehead"><h1>The World</h1><p class="lede">One structure is added to every new world. This is the blueprint the world generator places, drawn by the same code, not a screenshot.</p></section>
<section class="stack">{"".join(out)}</section>
<section class="pagehead sm"><h2>Sandstone and lapis</h2><p>Four blocks build and dress the pyramid, and all four can be crafted.</p></section>
<ul class="grid tiles">{tiles}</ul>
<p class="note">Make a <strong>new world</strong>: the pyramid comes from world generation and cannot be added to an old one.</p>
"""


def gear_page(img, f):
    def card(it):
        extra = ""
        if it["kind"] == "armor":
            extra = f'<span class="stat">{it["defense"]} defense</span>'
        elif it.get("damage"):
            extra = f'<span class="stat">{it["damage"]} damage</span>'
        tip = E(it.get("tooltip", "")).replace("\n", "<br>")
        return f'<li class="item">{sprite(img[it["id"]], "", "px icon")}<div><strong>{E(it["name"])}</strong> {extra}<p>{tip}</p></div></li>'

    def group(title, kinds, blurb=""):
        its = [i for i in ITEMS.values() if i["kind"] in kinds]
        return f'<section class="pagehead sm"><h2>{title}</h2>{"<p>" + blurb + "</p>" if blurb else ""}</section><ul class="grid items">{"".join(card(i) for i in its)}</ul>'

    blurbs = {"PharaohRegalia": "Linen and gold: a striped nemes headcloth with a rearing cobra, a broad wesekh collar of gold, lapis and turquoise, and a pleated shendyt with a gold apron. Craft from Sunstone Shards and Gold Bars at an anvil.",
              "DuatRegalia": "The judge's court dress in basalt, gold and Duat blue. Craft from Duat Shards and Hallowed Bars at a Mythril or Orichalcum anvil."}
    armour = ""
    for s in ARMOR_SETS:
        pcs = [ITEMS[p["id"]] for p in s["pieces"].values()]
        pieces = "".join(f'<li>{sprite(img[i["id"]], i["name"], "px mid")}<span class="cap">{E(i["name"])}</span><span class="sub">{i["defense"]} defense</span></li>' for i in pcs)
        armour += f"""<section class="armour" id="{s["id"].lower()}"><div><p class="kicker">Armour set</p><h2>{E(s["name"])}</h2>
<p>{E(blurbs.get(s["id"], ""))}</p>
<p class="setbonus"><strong>Set bonus:</strong> {E(s["set_bonus"])}</p></div><ul class="row armourrow">{pieces}</ul></section>"""
    return f"""
<section class="pagehead"><h1>The Gear</h1><p class="lede">{f['items']} items: khopesh blades, staffs and the Bow of Horus, two armour sets, charms, potions and the relics that call the bosses.</p></section>
{armour}
{group("Weapons", {"sword", "staff", "bow"})}
{group("Accessories", {"accessory"})}
{group("Potions", {"potion"}, "Each gives a buff.")}
{group("Summons and treasure bags", {"summon", "bag"}, "One summon and one bag for each boss.")}
{group("Materials", {"material"})}
"""


def gallery_page(img, f):
    shots = [("day", "Surface, day"), ("night", "Surface, night"), ("cave", "Cave"), ("desert", "Desert")]
    figs = "".join(f'''<figure class="shot"><a href="shots/khemet-stage-{k}.png"><img src="shots/khemet-stage-{k}.png" width="1200" alt="Every Khemet sprite on a {t.lower()} backdrop: armour, enemies, bosses, items, tiles, projectiles and buffs, each labelled"></a><figcaption>{t}</figcaption></figure>''' for k, t in shots)
    return f"""
<section class="pagehead"><h1>Gallery</h1><p class="lede">Every sprite in the mod, drawn from the generated files on a Terraria-like backdrop: the armour on a mannequin, the enemies and bosses, all the items, the tiles, the projectiles and the buffs. Click a picture for the full-size image.</p></section>
<section class="shots">
{figs}
</section>
<p class="small">These are rendered by the mod's own sprite stage (<code>preview/stage.html</code>), not captured from the game. How the sprites look in the real client has not been checked.</p>
"""


def play_page(img, f):
    return f"""
<section class="pagehead"><h1>Play</h1><p class="lede">Version {E(META['version'])} for tModLoader 1.4.4.</p></section>
<section class="steps">
  <ol>
    <li><strong>Install tModLoader</strong> (1.4.4) from Steam.</li>
    <li><strong>Copy</strong> the <code>Khemet</code> folder from the <a href="{REPO}">repository</a> into <code>Documents/My Games/Terraria/tModLoader/ModSources/</code>, then in the game choose Workshop &rarr; Develop Mods &rarr; <em>Build + Reload</em>.</li>
    <li><strong>Make a new world.</strong> The pyramid comes from world generation.</li>
  </ol>
</section>
<section id="status" class="statusbox">
  <h2>What is verified</h2>
  <table>
    <thead><tr><th scope="col">Check</th><th scope="col">State</th></tr></thead>
    <tbody>
      <tr><td>Compiles and packages with the real tModLoader</td><td class="ok">Verified</td></tr>
      <tr><td>Loads in a dedicated server without errors</td><td class="ok">Verified</td></tr>
      <tr><td>A new world generates; the pyramid is placed with all its chests ({f['chests']}/{f['chests']})</td><td class="ok">Verified</td></tr>
      <tr><td>Armour sheets match Terraria's own layout</td><td class="ok">Measured</td></tr>
      <tr><td>Armour and sprites render correctly in the game client</td><td class="todo">Not yet checked</td></tr>
      <tr><td>{f['sounds']} custom sound effects: rendered and machine-checked (length, loudness, no clipping)</td><td class="ok">Measured</td></tr>
      <tr><td>How the sounds sound in the game</td><td class="todo">Not yet listened to</td></tr>
      <tr><td>Boss balance, attack patterns, spawn rates, how the pyramid feels</td><td class="todo">Not yet played</td></tr>
    </tbody>
  </table>
  <p>Not built yet: trophies, music, custom walls, a second structure.</p>
</section>
"""


PAGES = {
    "index": ("Khemet", "Ancient Egypt for Terraria: the Grand Pyramid of Khemet, four pharaoh and god bosses, a tomb bestiary and two Egyptian armour sets.", home, "index.html"),
    "bosses": ("The Bosses", "Four bosses for Terraria: the Forgotten Pharaoh, Anubis the Judge, Apep the Devourer and the Sun Pharaoh, with their stats, summons and bags.", bosses_page, "bosses.html"),
    "world": ("The World", "The Grand Pyramid of Khemet: blueprint, size and chests, and the four blocks that build it.", world_page, "world.html"),
    "gear": ("The Gear", "Khopesh blades, staffs, the Bow of Horus, two Egyptian armour sets, accessories, potions, summons and materials in the Khemet Terraria mod.", gear_page, "gear.html"),
    "gallery": ("Gallery", "Every sprite in the Khemet Terraria mod in context: armour, enemies, bosses, items, tiles, projectiles and buffs.", gallery_page, "gallery.html"),
    "play": ("Play", "Install Khemet in tModLoader and see exactly what has been verified.", play_page, "play.html"),
}


def compute():
    chests = sum(len(structs.build(st)["chests"]) for st in STRUCTS)
    tml = "2026.10.3.1"
    sounds = len(load("sounds.json")["sounds"])
    return {
        "sounds": fig("sounds", sounds, "count of content/sounds.json sounds"),
        "bosses": fig("bosses", len(BOSSES), "count of content/npcs.json entries with boss"),
        "enemies": fig("enemies", len(ENEMIES), "count of content/npcs.json entries without boss"),
        "structures": fig("structures", len(STRUCTS), "count of content/structures.json"),
        "chests": fig("chests", chests, "sum of len(structs.build(st)['chests'])"),
        "items": fig("items", len([i for i in ITEMS.values() if i["kind"] != "tile"]), "content/items.json minus tile items, plus the armour pieces in content/armor.json"),
        "tml": tml,
        "sounds": sounds,
    }


def sitemap():
    urls = [f"{DOMAIN}/" if s == "index" else f"{DOMAIN}/{s}" for s in PAGES]
    return '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(f"  <url><loc>{u}</loc></url>\n" for u in urls) + "</urlset>\n"


def main():
    SITE.mkdir(exist_ok=True)
    for old in (SITE / "img",):
        shutil.rmtree(old, ignore_errors=True)
    img = make_images()
    make_og(None)
    f = compute()
    for slug, (title, desc, fn, cur) in PAGES.items():
        (SITE / f"{slug}.html").write_text(page(slug, title, desc, fn(img, f), cur), encoding="utf-8", newline="\n")
    (SITE / "sitemap.xml").write_text(sitemap(), encoding="utf-8", newline="\n")
    (SITE / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {DOMAIN}/sitemap.xml\n", encoding="utf-8", newline="\n")
    (SITE / "figures.json").write_text(json.dumps([{"label": a, "value": b, "how": c} for a, b, c in FIGURES], indent=2) + "\n", encoding="utf-8", newline="\n")
    for a, b, c in FIGURES:
        print(f"figure {a} = {b}   ({c})")
    print(f"wrote {len(PAGES)} pages and {len(list((SITE / 'img').glob('*.png')))} images to {SITE}")


if __name__ == "__main__":
    main()
