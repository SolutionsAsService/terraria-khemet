using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.ModLoader;

namespace Khemet.NPCs
{
    [AutoloadBossHead]
    public class Apep : ModNPC
    {
        private int hoverTimer;

        public override void SetStaticDefaults()
        {
            Main.npcFrameCount[Type] = 4;
            NPCID.Sets.MPAllowedEnemies[Type] = true;
        }

        public override void SetDefaults()
        {
            NPC.width = 150;
            NPC.height = 140;
            NPC.damage = 84;
            NPC.defense = 26;
            NPC.lifeMax = 26000;
            NPC.HitSound = new SoundStyle("Khemet/Sounds/apep_hit", 2) { Volume = 0.9f, MaxInstances = 4 };
            NPC.DeathSound = new SoundStyle("Khemet/Sounds/apep_death");
            NPC.knockBackResist = 0f;
            NPC.value = Item.buyPrice(gold: 20);
            NPC.aiStyle = -1;
            NPC.noGravity = true;
            NPC.noTileCollide = true;
            NPC.boss = true;
            NPC.npcSlots = 10f;
            NPC.lavaImmune = true;
            Music = MusicLoader.GetMusicSlot(Mod, "Music/khemet_apep");
        }

        public override void ApplyDifficultyAndPlayerScaling(int numPlayers, float balance, float bossAdjustment)
        {
            NPC.lifeMax = (int)(NPC.lifeMax * 0.75f * bossAdjustment);
            NPC.damage = (int)(NPC.damage * 0.75f);
        }

        private void ToHover()
        {
            NPC.ai[0] = 0f;
            NPC.ai[1] = 0f;
            NPC.ai[2] = 0f;
            hoverTimer = 0;
        }

        private int partTimer;

        /// <summary>Spawn the boss's parts on the first ticks, and grow back any that were killed, every 15 seconds.</summary>
        private void PartsTick()
        {
            if (Main.netMode == NetmodeID.MultiplayerClient)
            {
                return;
            }
            partTimer++;
            if (partTimer != 2 && partTimer % 900 != 0)
            {
                return;
            }
            if (partTimer == 2)
            {
                int prev = NPC.whoAmI;
                for (int i = 0; i < 14; i++)
                {
                    int ct = i == 13 ? ModContent.NPCType<ApepCoilTip>() : ModContent.NPCType<ApepCoil>();
                    prev = NPC.NewNPC(NPC.GetSource_FromAI(), (int)NPC.Center.X + (i + 1) * 30, (int)NPC.Center.Y, ct, 0, NPC.whoAmI, prev);
                }
            }
            int[] types = new int[] {  };
            foreach (int pt in types)
            {
                bool found = false;
                for (int i = 0; i < Main.maxNPCs; i++)
                {
                    NPC n = Main.npc[i];
                    if (n.active && n.type == pt && (int)n.ai[0] == NPC.whoAmI)
                    {
                        found = true;
                    }
                }
                if (!found)
                {
                    NPC.NewNPC(NPC.GetSource_FromAI(), (int)NPC.Center.X, (int)NPC.Center.Y, pt, 0, NPC.whoAmI);
                }
            }
        }

        public override void AI()
        {
            PartsTick();
            NPC.TargetClosest(true);
            Player target = Main.player[NPC.target];
            if (!target.active || target.dead)
            {
                NPC.velocity.Y -= 0.4f;
                NPC.EncourageDespawn(60);
                return;
            }
            bool enraged = NPC.life < NPC.lifeMax * 0.5f;
            ref float state = ref NPC.ai[0];
            ref float timer = ref NPC.ai[1];
            ref float count = ref NPC.ai[2];
            timer++;
            NPC.spriteDirection = target.Center.X > NPC.Center.X ? 1 : -1;
            NPC.rotation = NPC.velocity.X * 0.02f;
            switch ((int)state)
            {
                default:
                case 0: // hover above the player, then choose an attack
                {
                    hoverTimer++;
                    float side = (float)System.Math.Sin(hoverTimer * 0.02f) * 320f;
                    Vector2 home = target.Center + new Vector2(side, -250f);
                    Vector2 desired = (home - NPC.Center).SafeNormalize(Vector2.Zero) * 12.0f * (enraged ? 1.3f : 1f);
                    NPC.velocity = Vector2.Lerp(NPC.velocity, desired, 0.06f);
                    if (timer > (enraged ? 70f : 110f))
                    {
                        timer = 0f;
                        count = 0f;
                        switch (Main.rand.Next(3))
                        {
                            case 0: state = 1f; break; case 1: state = 2f; break; case 2: state = 3f; break;
                        }
                    }
                    break;
                }
                case 1: // a dash: three passes at the player, each telegraphed
                {
                    if (timer < 30f)
                    {
                        NPC.velocity *= 0.9f;
                    }
                    else if (timer == 30f)
                    {
                        NPC.velocity = (target.Center - NPC.Center).SafeNormalize(Vector2.UnitY) * 20.0f * (enraged ? 1.25f : 1f);
                        SoundEngine.PlaySound(new SoundStyle("Khemet/Sounds/apep_roar"), NPC.Center);
                    }
                    else if (timer > 56f)
                    {
                        count++;
                        timer = 0f;
                        if (count >= 5f)
                        {
                            ToHover();
                        }
                    }
                    break;
                }
                case 2: // a volley: a fan of bolts from the front, three times
                {
                    NPC.velocity *= 0.92f;
                    if (timer % 15f == 0f && Main.netMode != NetmodeID.MultiplayerClient)
                    {
                        Vector2 aim = (target.Center - NPC.Center).SafeNormalize(Vector2.UnitY);
                        int shots = 7 + (enraged ? 2 : 0);
                        for (int i = 0; i < shots; i++)
                        {
                            float spread = ((i - (shots - 1) / 2f) * 0.2f);
                            Vector2 vel = aim.RotatedBy(spread) * 12.0f;
                            Projectile.NewProjectile(NPC.GetSource_FromAI(), NPC.Center, vel, ModContent.ProjectileType<Projectiles.DuatFlame>(), 58, 0f, Main.myPlayer);
                        }
                        SoundEngine.PlaySound(new SoundStyle("Khemet/Sounds/fire_burst", 2) { MaxInstances = 3 }, NPC.Center);
                    }
                    if (timer > 55f)
                    {
                        ToHover();
                    }
                    break;
                }
                case 3: // a summons: minions from the tomb
                {
                    NPC.velocity *= 0.92f;
                    if (timer == 30f && Main.netMode != NetmodeID.MultiplayerClient)
                    {
                        int minions = 3 + (enraged ? 1 : 0);
                        for (int i = 0; i < minions; i++)
                        {
                            NPC.NewNPC(NPC.GetSource_FromAI(), (int)NPC.Center.X + (i - minions / 2) * 40, (int)NPC.Center.Y, ModContent.NPCType<NPCs.TombWraith>());
                        }
                        SoundEngine.PlaySound(new SoundStyle("Khemet/Sounds/stomp", 3) { Volume = 0.8f, MaxInstances = 5 }, NPC.Center);
                    }
                    if (timer > 70f)
                    {
                        ToHover();
                    }
                    break;
                }
            }
        }

        public override void FindFrame(int frameHeight)
        {
            NPC.frameCounter++;
            if (NPC.frameCounter > 7)
            {
                NPC.frameCounter = 0;
                NPC.frame.Y = (NPC.frame.Y + frameHeight) % (frameHeight * Main.npcFrameCount[Type]);
            }
        }

        public override void ModifyNPCLoot(NPCLoot npcLoot)
        {
            npcLoot.Add(ItemDropRule.BossBag(ModContent.ItemType<Items.ApepBag>()));
            LeadingConditionRule notExpert = new LeadingConditionRule(new Conditions.NotExpert());
                        notExpert.OnSuccess(ItemDropRule.Common(ModContent.ItemType<Items.ApepFang>(), 3, 1, 1));
            notExpert.OnSuccess(ItemDropRule.Common(ModContent.ItemType<Items.ApepStaff>(), 3, 1, 1));
            notExpert.OnSuccess(ItemDropRule.Common(ModContent.ItemType<Items.DuatShard>(), 1, 16, 26));
            notExpert.OnSuccess(ItemDropRule.Common(ItemID.HallowedBar, 1, 10, 16));
            npcLoot.Add(notExpert);
        }

        public override void OnKill()
        {
            Systems.KhemetWorld.downedApep = true;
            if (Main.netMode == NetmodeID.Server)
            {
                NetMessage.SendData(MessageID.WorldData);
            }
        }
    }
}
