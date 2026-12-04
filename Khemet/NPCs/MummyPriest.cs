using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.ModLoader;

namespace Khemet.NPCs
{
    public class MummyPriest : ModNPC
    {
        public override void SetStaticDefaults()
        {
            Main.npcFrameCount[Type] = 3;
        }

        public override void SetDefaults()
        {
            NPC.width = 36;
            NPC.height = 52;
            NPC.damage = 30;
            NPC.defense = 8;
            NPC.lifeMax = 140;
            NPC.HitSound = new SoundStyle("Khemet/Sounds/mummy_hit", 3) { Volume = 0.8f, MaxInstances = 5 };
            NPC.DeathSound = new SoundStyle("Khemet/Sounds/mummy_death", 2) { Volume = 0.9f, MaxInstances = 4 };
            NPC.knockBackResist = 0.4f;
            NPC.value = 300.0f;
            NPC.aiStyle = NPCAIStyleID.Fighter;
            AIType = NPCID.Zombie;
            AnimationType = NPCID.Zombie;
        }

        public override float SpawnChance(NPCSpawnInfo spawnInfo)
        {
            if (Systems.KhemetWorld.InArea(spawnInfo.Player, Systems.KhemetWorld.GrandPyramidArea))
            {
                return 0.7f;
            }
            return spawnInfo.Player.ZoneDesert ? 0.05f : 0f;
        }

        public override void ModifyNPCLoot(NPCLoot npcLoot)
        {
            npcLoot.Add(ItemDropRule.Common(ModContent.ItemType<Items.SunstoneShard>(), 3, 1, 2));
            npcLoot.Add(ItemDropRule.Common(ItemID.Silk, 2, 2, 4));
        }
    }
}
