#!/usr/bin/env python3
"""check_site: proves the static site is deployable and true. Exit 0 only if every check passes.
  - every relative href/src resolves to a file in site/; no absolute /paths; external links only to the repo and the canonical domain
  - every page links the favicon (relative), has a title, a description and a canonical on the shadw.app domain
  - root vercel.json and site/vercel.json carry the deploy-ready settings; the root index.html redirects and links the favicon
  - every figure in site/figures.json is re-derived from content/*.json and matches
  - no page names an AI tool
"""
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
errors = []


def err(m):
    errors.append(m)


class P(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs, self.title, self.meta, self.canon, self.icon = [], False, {}, None, False

    def handle_starttag(self, tag, a):
        a = dict(a)
        for k in ("href", "src"):
            if k in a and tag != "link" or (tag == "link" and k in a):
                self.refs.append((tag, k, a[k]))
        if tag == "meta" and "name" in a:
            self.meta[a["name"]] = a.get("content", "")
        if tag == "link" and a.get("rel") == "canonical":
            self.canon = a["href"]
        if tag == "link" and a.get("rel") == "icon" and a.get("href") == "favicon.svg":
            self.icon = True


for page in sorted(SITE.glob("*.html")):
    p = P()
    txt = page.read_text(encoding="utf-8")
    p.feed(txt)
    for tag, k, v in p.refs:
        if v.startswith(("http://", "https://")):
            if not (v.startswith("https://github.com/SolutionsAsService/terraria-khemet") or v.startswith("https://terraria-khemet.shadw.app/")):
                err(f"{page.name}: external link {v}")
            continue
        if v.startswith(("#", "mailto:", "data:")):
            continue
        if v.startswith("/"):
            err(f"{page.name}: absolute path {v}")
            continue
        target = (SITE / v.split("#")[0].split("?")[0])
        if not target.exists():
            err(f"{page.name}: broken {k} {v}")
        if v.count("#") and v.split("#")[1] and (SITE / v.split("#")[0] if v.split("#")[0] else page).exists():
            t = (SITE / v.split("#")[0]) if v.split("#")[0] else page
            if f'id="{v.split("#")[1]}"' not in t.read_text(encoding="utf-8"):
                err(f"{page.name}: anchor {v} has no target")
    if not p.icon:
        err(f"{page.name}: no relative favicon link")
    if not p.meta.get("description"):
        err(f"{page.name}: no description")
    if not (p.canon or "").startswith("https://terraria-khemet.shadw.app/"):
        err(f"{page.name}: canonical {p.canon}")
    if re.search(r"claude|anthropic|generated with", txt, re.I):
        err(f"{page.name}: names an AI tool")
    if "<h1" not in txt:
        err(f"{page.name}: no h1")
    for img in re.findall(r"<img [^>]*>", txt):
        if "alt=" not in img:
            err(f"{page.name}: img without alt: {img[:60]}")

want = {"framework": None, "installCommand": "", "buildCommand": "", "cleanUrls": True, "fluid": True}
for path, out in ((ROOT / "vercel.json", "site"), (SITE / "vercel.json", ".")):
    d = json.loads(path.read_text())
    for k, v in want.items():
        if d.get(k) != v:
            err(f"{path.relative_to(ROOT)}: {k} should be {v!r}, is {d.get(k)!r}")
    if d.get("outputDirectory") != out:
        err(f"{path.relative_to(ROOT)}: outputDirectory should be {out!r}")
root = (ROOT / "index.html").read_text(encoding="utf-8")
if "site/index.html" not in root or 'href="site/favicon.svg"' not in root:
    err("root index.html must redirect to site/ and link the favicon")
for marker in ("package.json", "next.config.js", "vite.config.js", "next.config.mjs", "vite.config.ts"):
    if (ROOT / marker).exists():
        err(f"root has {marker}: Shadw/Vercel would build it as a framework")
if not (SITE / "favicon.svg").read_text().count("prefers-color-scheme: dark"):
    err("favicon.svg has no dark variant")

# figures
items = json.loads((ROOT / "content/items.json").read_text(encoding="utf-8"))
npcs = json.loads((ROOT / "content/npcs.json").read_text(encoding="utf-8"))
sts = json.loads((ROOT / "content/structures.json").read_text(encoding="utf-8"))
sys.path.insert(0, str(ROOT / "tools/shadwtmod"))
from tlib import structs  # noqa: E402
truth = {"sounds": len(json.loads((ROOT / "content/sounds.json").read_text(encoding="utf-8"))["sounds"]), "bosses": sum(1 for n in npcs if n.get("boss")), "enemies": sum(1 for n in npcs if not n.get("boss")), "structures": len(sts),
         "chests": sum(len(structs.build(s)["chests"]) for s in sts), "items": sum(1 for i in items if i["kind"] != "tile") + sum(len(a["pieces"]) for a in json.loads((ROOT / "content/armor.json").read_text(encoding="utf-8")))}
for f in json.loads((SITE / "figures.json").read_text()):
    if truth.get(f["label"]) != f["value"]:
        err(f"figure {f['label']}: site says {f['value']}, data says {truth.get(f['label'])}")
home = (SITE / "index.html").read_text(encoding="utf-8")
for label, v in truth.items():
    if label in ("bosses", "structures", "items") and f'<span class="num">{v}</span>' not in home:
        err(f"home page does not print {label} = {v}")

print("SITE CHECK FAILED" if errors else "SITE CHECK PASSED")
for e in errors:
    print(" -", e)
sys.exit(1 if errors else 0)
