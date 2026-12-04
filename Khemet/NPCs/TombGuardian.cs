using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.ModLoader;

namespace Khemet.NPCs
{
    public class TombGuardian : ModNPC
    {
        public override void SetStaticDefaults()
        {
            Main.npcFrameCount[Type] = 3;
        }

        public override void SetDefaults()
        {
            NPC.width = 40;
            NPC.height = 56;
            NPC.damage = 38;
            NPC.defense = 14;
            NPC.lifeMax = 240;
            NPC.HitSound = new SoundStyle("Khemet/Sounds/guardian_hit", 3) { Volume = 0.8f, MaxInstances = 5 };
            NPC.DeathSound = new SoundStyle("Khemet/Sounds/guardian_death");
            NPC.knockBackResist = 0.2f;
            NPC.value = 600.0f;
            NPC.aiStyle = NPCAIStyleID.Fighter;
            AIType = NPCID.Zombie;
            AnimationType = NPCID.Zombie;
        }

        public override float SpawnChance(NPCSpawnInfo spawnInfo)
        {
            if (Systems.KhemetWorld.InArea(spawnInfo.Player, Systems.KhemetWorld.GrandPyramidArea))
            {
                return 0.5f;
            }
            return spawnInfo.Player.ZoneDesert ? 0.02f : 0f;
        }

        public override void ModifyNPCLoot(NPCLoot npcLoot)
        {
            npcLoot.Add(ItemDropRule.Common(ModContent.ItemType<Items.SunstoneShard>(), 2, 1, 3));
            npcLoot.Add(ItemDropRule.Common(ItemID.GoldCoin, 3, 1, 2));
        }
    }
}
