using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.ModLoader;

namespace Khemet.NPCs
{
    public class TombWraith : ModNPC
    {
        public override void SetStaticDefaults()
        {
            Main.npcFrameCount[Type] = 4;
        }

        public override void SetDefaults()
        {
            NPC.width = 32;
            NPC.height = 44;
            NPC.damage = 44;
            NPC.defense = 10;
            NPC.lifeMax = 170;
            NPC.HitSound = new SoundStyle("Khemet/Sounds/wraith_hit", 2) { Volume = 0.8f, MaxInstances = 4 };
            NPC.DeathSound = new SoundStyle("Khemet/Sounds/wraith_death", 2) { Volume = 0.8f, MaxInstances = 4 };
            NPC.knockBackResist = 0.3f;
            NPC.value = 500.0f;
            NPC.aiStyle = NPCAIStyleID.Bat;
            AIType = NPCID.CaveBat;
            AnimationType = NPCID.CaveBat;
            NPC.noGravity = true;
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
            npcLoot.Add(ItemDropRule.Common(ModContent.ItemType<Items.DuatShard>(), 3, 1, 2));
        }
    }
}
