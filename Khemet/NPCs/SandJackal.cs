using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.ModLoader;

namespace Khemet.NPCs
{
    public class SandJackal : ModNPC
    {
        public override void SetStaticDefaults()
        {
            Main.npcFrameCount[Type] = 3;
        }

        public override void SetDefaults()
        {
            NPC.width = 50;
            NPC.height = 32;
            NPC.damage = 20;
            NPC.defense = 3;
            NPC.lifeMax = 55;
            NPC.HitSound = new SoundStyle("Khemet/Sounds/jackal_hit", 2) { Volume = 0.9f, MaxInstances = 4 };
            NPC.DeathSound = new SoundStyle("Khemet/Sounds/jackal_death");
            NPC.knockBackResist = 0.5f;
            NPC.value = 90.0f;
            NPC.aiStyle = NPCAIStyleID.Fighter;
            AIType = NPCID.Zombie;
            AnimationType = NPCID.Zombie;
        }

        public override float SpawnChance(NPCSpawnInfo spawnInfo)
        {
            if (Systems.KhemetWorld.InArea(spawnInfo.Player, Systems.KhemetWorld.GrandPyramidArea))
            {
                return 0.2f;
            }
            return spawnInfo.Player.ZoneDesert ? 0.12f : 0f;
        }

        public override void ModifyNPCLoot(NPCLoot npcLoot)
        {
            npcLoot.Add(ItemDropRule.Common(ItemID.GoldCoin, 8, 1, 1));
        }
    }
}
