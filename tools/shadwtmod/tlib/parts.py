"""parts: multi-part bosses. A boss spec may carry `"parts": [...]`: each part is its own NPC (a head, a claw, a tendril) that follows the boss, can be shot,
shoots back, and draws a stretched neck back to the body. Killing a part wounds the boss; the boss grows a lost part back after a while.

Part spec keys: id, name, sprite ("part:<name>"), size [w, h] (the sprite is the hitbox), life, damage, defense,
anchor [x, y] (where the neck leaves the body, from the boss centre), rest [x, y] (where the part hangs, from the boss centre), sway [x, y] (px) and speed (rad/tick),
neck ("neck:<name>"; omit for none), neck_step (px between segments, default 12), wound (fraction of the boss's max life a kill takes, default 0.06),
shoot {projectile, speed, damage, interval, offset} (optional).
"""
from . import cs as C

PART_KEYS = {"id", "name", "sprite", "size", "life", "damage", "defense", "anchor", "rest", "sway", "speed", "neck", "neck_step", "wound", "shoot", "phase"}


CHAIN_KEYS = {"id", "name", "body", "tail", "size", "count", "spacing", "life", "damage", "defense", "wound"}


def lint_parts(boss, projs):
    errs = []
    ch = boss.get("chain")
    if ch:
        where = f"npc {boss['id']} chain"
        for k in ("id", "name", "body", "tail", "size", "count", "spacing", "life", "damage"):
            if k not in ch:
                errs.append(f"{where}: missing '{k}'")
        for k in ch:
            if k not in CHAIN_KEYS:
                errs.append(f"{where}: unknown key '{k}'")
        if not 2 <= ch.get("count", 0) <= 40:
            errs.append(f"{where}: count must be 2 to 40")
    ids = {p["id"] for p in projs}
    for p in boss.get("parts", []):
        where = f"npc {boss['id']} part {p.get('id', '?')}"
        for k in ("id", "name", "sprite", "size", "life", "damage", "rest"):
            if k not in p:
                errs.append(f"{where}: missing '{k}'")
        for k in p:
            if k not in PART_KEYS:
                errs.append(f"{where}: unknown key '{k}'")
        sh = p.get("shoot")
        if sh:
            for k in ("projectile", "speed", "damage", "interval"):
                if k not in sh:
                    errs.append(f"{where}: shoot missing '{k}'")
            if sh.get("projectile") and sh["projectile"] not in ids and not str(sh["projectile"]).startswith("vanilla:"):
                errs.append(f"{where}: shoot projectile '{sh['projectile']}' is not a projectile in this mod")
    return errs


def part_cs(boss, p):
    cls, bcls = p["id"], boss["id"]
    w, h = p["size"]
    ax, ay = p.get("anchor", [0, 0])
    rx, ry = p["rest"]
    sx, sy = p.get("sway", [10, 8])
    sp = p.get("speed", 0.04)
    ph = p.get("phase", 0.0)
    wound = p.get("wound", 0.06)
    neck = p.get("neck")
    step = p.get("neck_step", 12)
    sh = p.get("shoot")
    shoot = ""
    if sh:
        shoot = f"""
            if (Main.netMode != NetmodeID.MultiplayerClient && t > 60f && (t + {sh.get('offset', 0)}f) % (enraged ? {int(sh['interval'] * 0.7)}f : {sh['interval']}f) == 0f)
            {{
                Vector2 aim = (target.Center - NPC.Center).SafeNormalize(Vector2.UnitY);
                Projectile.NewProjectile(NPC.GetSource_FromAI(), NPC.Center, aim * {C.f(sh['speed'])}, {C.proj_ref(sh['projectile'])}, {sh['damage']}, 0f, Main.myPlayer);
                SoundEngine.PlaySound(SoundID.Item20, NPC.Center);
            }}"""
    draw = ""
    if neck:
        draw = f"""
        public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor)
        {{
            int pi = (int)NPC.ai[0];
            if (pi < 0 || pi >= Main.maxNPCs || !Main.npc[pi].active)
            {{
                return true;
            }}
            Texture2D tex = ModContent.Request<Texture2D>("Khemet/NPCs/{cls}_Neck").Value;
            Vector2 a = Main.npc[pi].Center + new Vector2({C.f(ax)}, {C.f(ay)});
            Vector2 b = NPC.Center;
            Vector2 c = new Vector2(a.X, b.Y);
            float len = (b - a).Length() + System.Math.Abs(b.Y - a.Y);
            int n = (int)(len / {C.f(step)}) + 2;
            Vector2 half = new Vector2(tex.Width, tex.Height) * 0.5f;
            for (int i = 0; i <= n; i++)
            {{
                float u = i / (float)n;
                float v = 1f - u;
                Vector2 pos = a * (v * v) + c * (2f * v * u) + b * (u * u);
                float scale = 1f - 0.28f * u;
                Main.EntitySpriteDraw(tex, pos - screenPos, null, Lighting.GetColor((int)(pos.X / 16f), (int)(pos.Y / 16f)), 0f, half, scale, SpriteEffects.None, 0f);
            }}
            return true;
        }}
"""
    return f"""{C.HEAD}
using Microsoft.Xna.Framework.Graphics;
namespace Khemet.NPCs
{{
    /// <summary>A part of {bcls}: follows it, can be shot, and wounds it when it dies.</summary>
    public class {cls} : ModNPC
    {{
        public override void SetStaticDefaults()
        {{
            Main.npcFrameCount[Type] = 1;
        }}

        public override void SetDefaults()
        {{
            NPC.width = {w};
            NPC.height = {h};
            NPC.damage = {p['damage']};
            NPC.defense = {p.get('defense', 10)};
            NPC.lifeMax = {p['life']};
            NPC.HitSound = SoundID.NPCHit1;
            NPC.DeathSound = SoundID.NPCDeath1;
            NPC.knockBackResist = 0f;
            NPC.value = 0f;
            NPC.noGravity = true;
            NPC.noTileCollide = true;
            NPC.aiStyle = -1;
        }}

        public override void AI()
        {{
            int pi = (int)NPC.ai[0];
            if (pi < 0 || pi >= Main.maxNPCs || !Main.npc[pi].active || Main.npc[pi].type != ModContent.NPCType<{bcls}>())
            {{
                NPC.active = false;
                return;
            }}
            NPC boss = Main.npc[pi];
            bool enraged = boss.life < boss.lifeMax * 0.5f;
            NPC.TargetClosest(true);
            Player target = Main.player[NPC.target];
            NPC.ai[1] += 1f;
            float t = NPC.ai[1];
            Vector2 goal = boss.Center + new Vector2({C.f(rx)}, {C.f(ry)});
            goal.X += (float)System.Math.Sin(t * {C.f(sp)} + {C.f(ph)}) * {C.f(sx)};
            goal.Y += (float)System.Math.Cos(t * {C.f(sp * 1.4)} + {C.f(ph)}) * {C.f(sy)};
            NPC.Center = Vector2.Lerp(NPC.Center, goal, 0.12f);
            NPC.velocity = Vector2.Zero;
            NPC.spriteDirection = target.Center.X > NPC.Center.X ? 1 : -1;{shoot}
        }}

        public override void OnKill()
        {{
            int pi = (int)NPC.ai[0];
            if (Main.netMode != NetmodeID.MultiplayerClient && pi >= 0 && pi < Main.maxNPCs && Main.npc[pi].active && Main.npc[pi].type == ModContent.NPCType<{bcls}>())
            {{
                NPC boss = Main.npc[pi];
                boss.SimpleStrikeNPC((int)(boss.lifeMax * {C.f(wound)}) + boss.defense, 0);
            }}
        }}
{draw}    }}
}}
"""


def chain_cs(boss, ch, tail):
    """One segment class of a boss's chain (`tail` picks the end piece). Each segment keeps `spacing` px from the one ahead of it (ai[1]); if that one is gone it follows
    the next alive one, so a shot-off segment closes up. A killed segment wounds the boss."""
    cls = ch["id"] + ("Tip" if tail else "")
    bcls = boss["id"]
    w, h = ch["size"]
    wound = ch.get("wound", 0.02)
    return f"""{C.HEAD}
namespace Khemet.NPCs
{{
    /// <summary>A {"tail tip" if tail else "body segment"} of {bcls}'s chain: trails the piece ahead of it, can be shot, and wounds {bcls} when it dies.</summary>
    public class {cls} : ModNPC
    {{
        public override void SetStaticDefaults()
        {{
            Main.npcFrameCount[Type] = 1;
        }}

        public override void SetDefaults()
        {{
            NPC.width = {w};
            NPC.height = {h};
            NPC.damage = {ch['damage']};
            NPC.defense = {ch.get('defense', 10)};
            NPC.lifeMax = {ch['life']};
            NPC.HitSound = SoundID.NPCHit1;
            NPC.DeathSound = SoundID.NPCDeath1;
            NPC.knockBackResist = 0f;
            NPC.value = 0f;
            NPC.noGravity = true;
            NPC.noTileCollide = true;
            NPC.aiStyle = -1;
        }}

        public override void AI()
        {{
            int bi = (int)NPC.ai[0];
            if (bi < 0 || bi >= Main.maxNPCs || !Main.npc[bi].active || Main.npc[bi].type != ModContent.NPCType<{bcls}>())
            {{
                NPC.active = false;
                return;
            }}
            NPC boss = Main.npc[bi];
            int pi = (int)NPC.ai[1];
            NPC prev = (pi >= 0 && pi < Main.maxNPCs && Main.npc[pi].active) ? Main.npc[pi] : boss;
            Vector2 d = prev.Center - NPC.Center;
            float len = d.Length();
            if (len > {C.f(ch['spacing'])} && len > 0.01f)
            {{
                NPC.Center += d * ((len - {C.f(ch['spacing'])}) / len);
            }}
            NPC.rotation = d.ToRotation() + MathHelper.PiOver2;
            NPC.velocity = Vector2.Zero;
        }}

        public override void OnKill()
        {{
            int bi = (int)NPC.ai[0];
            if (Main.netMode != NetmodeID.MultiplayerClient && bi >= 0 && bi < Main.maxNPCs && Main.npc[bi].active && Main.npc[bi].type == ModContent.NPCType<{bcls}>())
            {{
                NPC boss = Main.npc[bi];
                boss.SimpleStrikeNPC((int)(boss.lifeMax * {C.f(wound)}) + boss.defense, 0);
            }}
        }}
    }}
}}
"""


def boss_parts_hook(boss, text):
    """Insert part spawning (and regrowth) into a generated boss class: a method, and a call at the top of its AI."""
    parts = boss.get("parts", [])
    ch = boss.get("chain")
    if not parts and not ch:
        return text
    types = ", ".join(f"ModContent.NPCType<{p['id']}>()" for p in parts)
    chain_spawn = ""
    if ch:
        chain_spawn = f"""            if (partTimer == 2)
            {{
                int prev = NPC.whoAmI;
                for (int i = 0; i < {ch['count']}; i++)
                {{
                    int ct = i == {ch['count'] - 1} ? ModContent.NPCType<{ch['id']}Tip>() : ModContent.NPCType<{ch['id']}>();
                    prev = NPC.NewNPC(NPC.GetSource_FromAI(), (int)NPC.Center.X + (i + 1) * {ch['spacing']}, (int)NPC.Center.Y, ct, 0, NPC.whoAmI, prev);
                }}
            }}
"""
    method = f"""        private int partTimer;

        /// <summary>Spawn the boss's parts on the first ticks, and grow back any that were killed, every 15 seconds.</summary>
        private void PartsTick()
        {{
            if (Main.netMode == NetmodeID.MultiplayerClient)
            {{
                return;
            }}
            partTimer++;
            if (partTimer != 2 && partTimer % 900 != 0)
            {{
                return;
            }}
{chain_spawn}            int[] types = new int[] {{ {types} }};
            foreach (int pt in types)
            {{
                bool found = false;
                for (int i = 0; i < Main.maxNPCs; i++)
                {{
                    NPC n = Main.npc[i];
                    if (n.active && n.type == pt && (int)n.ai[0] == NPC.whoAmI)
                    {{
                        found = True();
                    }}
                }}
                if (!found)
                {{
                    NPC.NewNPC(NPC.GetSource_FromAI(), (int)NPC.Center.X, (int)NPC.Center.Y, pt, 0, NPC.whoAmI);
                }}
            }}
        }}

""".replace("True()", "true")
    marker = "        public override void AI()\n        {\n"
    if marker not in text:
        marker = "        public override void AI()\r\n        {\r\n"
    assert marker in text, f"boss {boss['id']}: cannot find AI() to hook parts into"
    return text.replace(marker, method + marker + "            PartsTick();\n", 1)
