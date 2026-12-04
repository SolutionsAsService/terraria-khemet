"""stage: a self-contained HTML scene (preview/stage.html) that puts a mod's sprites where they are used.

Not a game: a canvas that draws the generated PNGs on a Terraria-like surface, cave, night and desert backdrop at 1x to 6x (nearest-neighbour, so pixels stay crisp), so a sprite is judged in context
and at actual size instead of on a dark sheet. It shows: a mannequin wearing each armour set (head and legs sheets animated through the walk cycle; the body sheet's standing torso cell, held still: its arm cells are not drawn),
every enemy and boss (animated through its frames, patrolling), the dropped items on the ground, the placeable tiles as a tiled floor, projectiles in flight, and the buff icons in a bar.
The PNGs are embedded as base64, so the one file works offline. Controls: backdrop, zoom, pause, and click a sprite's name to centre it.
"""
import base64
import json
from pathlib import Path

HTML = r"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>__TITLE__ sprite stage</title>
<meta name="viewport" content="width=device-width,initial-scale=1"><link rel="icon" href="data:,">
<style>
body{margin:0;background:#101018;color:#e8e4d8;font:14px system-ui,sans-serif}
header{display:flex;flex-wrap:wrap;gap:10px;align-items:center;padding:8px 12px;background:#1a1a26;position:sticky;top:0;z-index:2}
header h1{font-size:15px;margin:0 12px 0 0}
button,select{background:#2a2a3c;color:#e8e4d8;border:1px solid #4a4a64;border-radius:4px;padding:6px 10px;font:inherit;min-height:34px}
button[aria-pressed=true]{background:#5a4a1c;border-color:#e2b24a}
#wrap{overflow:auto;padding:12px}canvas{image-rendering:pixelated;display:block;border:1px solid #333}
#names{padding:0 12px 12px;display:flex;flex-wrap:wrap;gap:6px}#names button{font-size:12px;padding:3px 8px;min-height:26px}
p.note{margin:0 12px 10px;color:#a8a49a;font-size:12px}
</style></head><body>
<header><h1>__TITLE__ sprite stage</h1>
<label>Backdrop <select id="bd"><option value="day">Surface, day</option><option value="night">Surface, night</option><option value="cave">Cave</option><option value="desert">Desert</option></select></label>
<label>Zoom <select id="zm"><option>1</option><option>2</option><option selected>3</option><option>4</option><option>6</option></select>x</label>
<button id="pp" aria-pressed="false">Pause</button></header>
<p class="note">Sprites are drawn from the generated PNGs, unscaled apart from the zoom. A mannequin stands in for the player; the arm sheet is not drawn. This is a context check, not the game.</p>
<div id="names"></div><div id="wrap"><canvas id="c"></canvas></div>
<script>
const D=__DATA__;
const imgs={};let pending=0;
function load(k,u){pending++;const i=new Image();i.onload=()=>{imgs[k]=i;if(!--pending)start();};i.src=u;}
for(const k in D.img)load(k,D.img[k]);
const cv=document.getElementById('c'),vis=cv.getContext('2d');
const SW=1200,SH=240,GROUND=150;
const off=document.createElement('canvas');off.width=SW;off.height=SH;const cx=off.getContext('2d');cx.imageSmoothingEnabled=false;
let Z=3,paused=false,t=0,bd='day',focus=0;
const sets=D.armor,enemies=D.npcs,items=D.items,tiles=D.tiles,projs=D.projs,buffs=D.buffs;
function sky(){const g=cx.createLinearGradient(0,0,0,SH);
 if(bd=='day'){g.addColorStop(0,'#3a78d8');g.addColorStop(1,'#8ec4f0');}else if(bd=='night'){g.addColorStop(0,'#0a0a24');g.addColorStop(1,'#1c2250');}
 else if(bd=='cave'){g.addColorStop(0,'#1c1812');g.addColorStop(1,'#2a2218');}else{g.addColorStop(0,'#4a90d8');g.addColorStop(1,'#f0d890');}
 cx.fillStyle=g;cx.fillRect(0,0,SW,SH);
 if(bd=='night'){cx.fillStyle='#fff';for(let i=0;i<60;i++)cx.fillRect((i*97)%SW,(i*53)%110,1,1);}
 if(bd=='day'||bd=='desert'){cx.fillStyle='#fff8d0';cx.fillRect(1100,24,20,20);}
 const top=bd=='desert'?'#d8b868':(bd=='cave'?'#4a4038':'#3a8a2c'),dirt=bd=='desert'?'#b89448':(bd=='cave'?'#3a322a':'#6a4a2a');
 cx.fillStyle=dirt;cx.fillRect(0,GROUND,SW,SH-GROUND);cx.fillStyle=top;cx.fillRect(0,GROUND,SW,4);
 if(tiles.length){const im=imgs['tile:'+tiles[focus%tiles.length].id];if(im)for(let x=0;x<SW;x+=16)for(let y=GROUND+8;y<SH;y+=16)if(((x+y)>>4)%5==0)cx.drawImage(im,x,y);}}
function frame(im,fw,fh,f,x,y,flip){if(!im)return;cx.save();if(flip){cx.translate(x+fw,0);cx.scale(-1,1);x=0;}cx.drawImage(im,0,f*fh,fw,fh,x,y,fw,fh);cx.restore();}
function label(s,x,y){cx.fillStyle='rgba(0,0,0,.55)';cx.fillRect(x-1,y-9,cx.measureText(s).width+2,11);cx.fillStyle='#e8e4d8';cx.fillText(s,x,y);}
function draw(){sky();cx.font='9px sans-serif';
 const walk=Math.floor(t/6)%14+6;let x=24;
 for(const s of sets){
  cx.fillStyle='#8a8a98';cx.fillRect(x+14,GROUND-34,12,22);cx.fillRect(x+14,GROUND-12,5,12);cx.fillRect(x+21,GROUND-12,5,12);cx.beginPath();cx.arc(x+20,GROUND-42,7,0,6.3);cx.fill();
  const bob=[7,8,9,14,15,16].includes(walk)?-2:0;for(const p of ['legs','body','head']){const im=imgs['eq:'+s.id+':'+p];if(!im)continue;if(p=='body')cx.drawImage(im,0,0,40,56,x,GROUND-56+bob,40,56);else frame(im,40,56,walk,x,GROUND-56,false);}
  label(s.name,x-4,GROUND+16);x+=80;}
 x+=10;
 for(const n of enemies){const im=imgs['npc:'+n.id];const sp=n.boss?0.4:0.8,span=n.boss?90:120,ph=(t*sp)%(span*2),px=x+(ph<span?ph:span*2-ph),fl=ph>=span;
  frame(im,n.w,n.h,Math.floor(t/8)%n.frames,px,GROUND-n.h+(n.boss?-10:2),fl);
  label(n.id,x,GROUND+16+(n.boss?0:10));x+=Math.max(n.w,50)+span+20;if(x>SW-60)break;}
 let ix=24;for(const it of items){const im=imgs['it:'+it.id];if(!im)continue;cx.drawImage(im,ix,GROUND+22+Math.round(Math.sin(t/20+ix)*1.5));ix+=im.width+6;if(ix>SW-40)break;}
 let pxx=24;for(const p of projs){const im=imgs['pr:'+p.id];if(!im)continue;cx.drawImage(im,(pxx+t*2)%(SW-40),20+(pxx%5)*18);pxx+=60;}
 let bx=SW-24;for(const b of buffs){const im=imgs['bf:'+b.id];if(!im)continue;bx-=36;cx.drawImage(im,0,0,im.width,im.height,bx,6,32,32);}}
function tick(){if(!paused)t++;draw();cv.width=SW*Z;cv.height=SH*Z;vis.imageSmoothingEnabled=false;vis.drawImage(off,0,0,SW*Z,SH*Z);requestAnimationFrame(tick);}
function start(){const ns=document.getElementById('names');
 for(const [i,tl] of tiles.entries()){const b=document.createElement('button');b.textContent='floor: '+tl.id;b.onclick=()=>focus=i;ns.appendChild(b);}
 document.getElementById('bd').onchange=e=>bd=e.target.value;document.getElementById('zm').onchange=e=>Z=+e.target.value;
 const pp=document.getElementById('pp');pp.onclick=()=>{paused=!paused;pp.setAttribute('aria-pressed',paused);pp.textContent=paused?'Play':'Pause';};tick();}
</script></body></html>"""


def _b64(path):
    return "data:image/png;base64," + base64.b64encode(Path(path).read_bytes()).decode()


def build(m, out_dir, nframes, tile_png, armor_sheets):
    """Write <out_dir>/stage.html. `nframes(npc)` gives an enemy's frame count; `tile_png(tile)` and `armor_sheets(set)` return PNG file paths for a tile and for a set's head, body and legs sheets."""
    root = m.out
    img, data = {}, {"armor": [], "npcs": [], "items": [], "tiles": [], "projs": [], "buffs": []}
    for st in m.armor:
        sh = armor_sheets(st)
        for part, path in sh.items():
            img[f"eq:{st['id']}:{part}"] = _b64(path)
        data["armor"].append({"id": st["id"], "name": st["name"]})
    for n in m.npcs:
        f = root / "NPCs" / f"{n['id']}.png"
        if f.exists():
            img[f"npc:{n['id']}"] = _b64(f)
            w, h = n["size"]
            data["npcs"].append({"id": n["id"], "w": w, "h": h, "frames": nframes(n), "boss": bool(n.get("boss"))})
    for it in m.all_items():
        f = root / "Items" / f"{it['id']}.png"
        if f.exists() and it["kind"] != "tile":
            img[f"it:{it['id']}"] = _b64(f)
            data["items"].append({"id": it["id"]})
    for t in m.tiles:
        p = tile_png(t)
        if p:
            img[f"tile:{t['id']}"] = _b64(p)
            data["tiles"].append({"id": t["id"]})
    for pr in m.projs:
        f = root / "Projectiles" / f"{pr['id']}.png"
        if f.exists():
            img[f"pr:{pr['id']}"] = _b64(f)
            data["projs"].append({"id": pr["id"]})
    for b in m.buffs:
        f = root / "Buffs" / f"{b['id']}.png"
        if f.exists():
            img[f"bf:{b['id']}"] = _b64(f)
            data["buffs"].append({"id": b["id"]})
    data["img"] = img
    html = HTML.replace("__TITLE__", m.meta.get("display", m.name)).replace("__DATA__", json.dumps(data))
    path = Path(out_dir) / "stage.html"
    path.write_text(html, encoding="utf-8")
    return path
