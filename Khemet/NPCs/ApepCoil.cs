using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.ModLoader;

namespace Khemet.NPCs
{
    /// <summary>A body segment of Apep's chain: trails the piece ahead of it, can be shot, and wounds Apep when it dies.</summary>
    public class ApepCoil : ModNPC
    {
        public override void SetStaticDefaults()
        {
            Main.npcFrameCount[Type] = 1;
        }

        public override void SetDefaults()
        {
            NPC.width = 44;
            NPC.height = 44;
            NPC.damage = 40;
            NPC.defense = 10;
            NPC.lifeMax = 600;
            NPC.HitSound = new SoundStyle("Khemet/Sounds/hit_flesh", 3) { Volume = 0.8f, MaxInstances = 5 };
            NPC.DeathSound = new SoundStyle("Khemet/Sounds/death_grunt", 2) { Volume = 0.9f, MaxInstances = 4 };
            NPC.knockBackResist = 0f;
            NPC.value = 0f;
            NPC.noGravity = true;
            NPC.noTileCollide = true;
            NPC.aiStyle = -1;
        }

        public override void AI()
        {
            int bi = (int)NPC.ai[0];
            if (bi < 0 || bi >= Main.maxNPCs || !Main.npc[bi].active || Main.npc[bi].type != ModContent.NPCType<Apep>())
            {
                NPC.active = false;
                return;
            }
            NPC boss = Main.npc[bi];
            int pi = (int)NPC.ai[1];
            NPC prev = (pi >= 0 && pi < Main.maxNPCs && Main.npc[pi].active) ? Main.npc[pi] : boss;
            Vector2 d = prev.Center - NPC.Center;
            float len = d.Length();
            if (len > 30.0f && len > 0.01f)
            {
                NPC.Center += d * ((len - 30.0f) / len);
            }
            NPC.rotation = d.ToRotation() + MathHelper.PiOver2;
            NPC.velocity = Vector2.Zero;
        }

        public override void OnKill()
        {
            int bi = (int)NPC.ai[0];
            if (Main.netMode != NetmodeID.MultiplayerClient && bi >= 0 && bi < Main.maxNPCs && Main.npc[bi].active && Main.npc[bi].type == ModContent.NPCType<Apep>())
            {
                NPC boss = Main.npc[bi];
                boss.SimpleStrikeNPC((int)(boss.lifeMax * 0.02f) + boss.defense, 0);
            }
        }
    }
}
