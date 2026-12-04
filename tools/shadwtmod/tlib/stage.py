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
const SW=1200;let SH=240;
const off=document.createElement('canvas');off.width=SW;off.height=SH;const cx=off.getContext('2d');cx.imageSmoothingEnabled=false;
let Z=3,paused=false,t=0,bd='day',focus=0;
const sets=D.armor,enemies=D.npcs,items=D.items,tiles=D.tiles,projs=D.projs,buffs=D.buffs;
const PAL={day:['#3a78d8','#8ec4f0','#3a8a2c','#6a4a2a'],night:['#0a0a24','#1c2250','#3a8a2c','#6a4a2a'],cave:['#1c1812','#2a2218','#4a4038','#3a322a'],desert:['#4a90d8','#f0d890','#d8b868','#b89448']};
function frame(im,fw,fh,f,x,y,flip){if(!im)return;cx.save();if(flip){cx.translate(x+fw,0);cx.scale(-1,1);x=0;}cx.drawImage(im,0,f*fh,fw,fh,x,y,fw,fh);cx.restore();}
function label(s,x,y,c){cx.fillStyle='rgba(0,0,0,.6)';const w=cx.measureText(s).width;cx.fillRect(x-1,y-9,w+2,11);cx.fillStyle=c||'#e8e4d8';cx.fillText(s,x,y);}
function pretty(id){return id.replace(/([a-z])([A-Z])/g,'$1 $2');}
/* bands, each {h, draw(y0)} stacked top to bottom; heights are fixed once the images are loaded */
let bands=[];
function head(txt){return {h:16,draw:y=>{cx.fillStyle='rgba(0,0,0,.55)';cx.fillRect(0,y,SW,16);cx.fillStyle='#f0e8c8';cx.font='bold 10px sans-serif';cx.fillText(txt,8,y+12);cx.font='9px sans-serif';}};}
function scene(h,fn){return {h:h,draw:y=>{const P=PAL[bd],g=cx.createLinearGradient(0,y,0,y+h);g.addColorStop(0,P[0]);g.addColorStop(1,P[1]);cx.fillStyle=g;cx.fillRect(0,y,SW,h);
  if(bd=='night'){cx.fillStyle='#fff';for(let i=0;i<40;i++)cx.fillRect((i*97)%SW,y+(i*53)%(h-40),1,1);}
  const gy=y+h-26;cx.fillStyle=P[3];cx.fillRect(0,gy,SW,26);cx.fillStyle=P[2];cx.fillRect(0,gy,SW,4);fn(gy);}};}
function build(){bands=[];
 const walkers=[],big=[];
 /* armour sets on mannequins, then the small enemies, in one scene */
 const small=enemies.filter(n=>!n.boss),bosses=enemies.filter(n=>n.boss);
 const hs=Math.max(70,...small.map(n=>n.h+14));
 bands.push(head('Armour and enemies'));
 bands.push(scene(hs+26,gy=>{const walk=Math.floor(t/6)%14+6;let x=16;
  for(const st of sets){cx.fillStyle='#8a8a98';cx.fillRect(x+14,gy-34,12,22);cx.fillRect(x+14,gy-12,5,12);cx.fillRect(x+21,gy-12,5,12);cx.beginPath();cx.arc(x+20,gy-42,7,0,6.3);cx.fill();
   const bob=[7,8,9,14,15,16].includes(walk)?-2:0;for(const p of ['legs','body','head']){const im=imgs['eq:'+st.id+':'+p];if(!im)continue;if(p=='body')cx.drawImage(im,0,0,40,56,x,gy-56+bob,40,56);else frame(im,40,56,walk,x,gy-56,false);}
   label(st.name,x-4,gy+14);x+=90;}
  x+=10;for(const n of small){const im=imgs['npc:'+n.id],span=70,ph=(t*0.7)%(span*2),px=x+(ph<span?ph:span*2-ph),fl=ph>=span;frame(im,n.w,n.h,Math.floor(t/8)%n.frames,px,gy-n.h+2,fl);label(pretty(n.id),x,gy+14);x+=Math.max(n.w,50)+span+16;}}));
 /* bosses, two or three to a row */
 if(bosses.length){bands.push(head('Bosses'));let i=0;while(i<bosses.length){let row=[],w=16;while(i<bosses.length&&w+bosses[i].w+60<=SW){row.push(bosses[i]);w+=bosses[i].w+60;i++;}if(!row.length){row.push(bosses[i]);i++;}
  const h=Math.max(...row.map(n=>n.h))+40;bands.push(scene(h,gy=>{let x=16;for(const n of row){const im=imgs['npc:'+n.id],span=30,ph=(t*0.3)%(span*2),px=x+(ph<span?ph:span*2-ph);frame(im,n.w,n.h,Math.floor(t/8)%n.frames,px,gy-n.h+4,false);label(pretty(n.id),x,gy+14);x+=n.w+60;}}));}}
 /* grids: items, tiles, projectiles, buffs */
 function grid(title,list,pre,sc){const ims=list.map(o=>imgs[pre+o.id]).filter(Boolean);if(!ims.length)return;
  const cw=Math.max(74,...ims.map(im=>Math.min(im.width,sc*64)+10)),per=Math.floor(SW/cw),rows=Math.ceil(list.length/per),rh=Math.max(...ims.map(im=>Math.min(im.height,64)))+24;
  bands.push(head(title));bands.push({h:rows*rh+8,draw:y=>{cx.fillStyle='#14121c';cx.fillRect(0,y,SW,rows*rh+8);list.forEach((o,k)=>{const im=imgs[pre+o.id];if(!im)return;const cxn=(k%per)*cw+cw/2,cyn=y+4+Math.floor(k/per)*rh;
   const w=pre=='bf:'?32:im.width*sc,h=pre=='bf:'?32:im.height*sc;cx.drawImage(im,0,0,im.width,im.height,Math.round(cxn-w/2),cyn+Math.round((rh-24-h)/2),w,h);
   const nm=pretty(o.id).slice(0,17);cx.font='8px sans-serif';label(nm,Math.round(cxn-cx.measureText(nm).width/2),cyn+rh-6);cx.font='9px sans-serif';});}});}
 grid('Items',items,'it:',1);
 if(tiles.length)grid('Tiles',tiles,'tile:',1);
 grid('Projectiles',projs,'pr:',1);
 grid('Buffs',buffs,'bf:',1);
 SH=bands.reduce((a,b)=>a+b.h,0);off.height=SH;cx.imageSmoothingEnabled=false;}
function draw(){let y=0;cx.font='9px sans-serif';for(const b of bands){b.draw(y);y+=b.h;}}
function tick(){if(!paused)t++;draw();cv.width=SW*Z;cv.height=SH*Z;vis.imageSmoothingEnabled=false;vis.drawImage(off,0,0,SW*Z,SH*Z);requestAnimationFrame(tick);}
function start(){const ns=document.getElementById('names');
 document.getElementById('bd').onchange=e=>bd=e.target.value;document.getElementById('zm').onchange=e=>Z=+e.target.value;
 const pp=document.getElementById('pp');pp.onclick=()=>{paused=!paused;pp.setAttribute('aria-pressed',paused);pp.textContent=paused?'Play':'Pause';};build();tick();}
</script></body></html>"""


def _b64(path):
    return "data:image/png;base64," + base64.b64encode(Path(path).read_bytes()).decode()


def build(m, out_dir, nframes, tile_png, armor_sheets, assembled=None):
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
            w, h = n["size"]
            if (n.get("parts") or n.get("chain")) and assembled:
                f, w, h = assembled(n)
            img[f"npc:{n['id']}"] = _b64(f)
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
