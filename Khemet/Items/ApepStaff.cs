using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.ModLoader;

namespace Khemet.Items
{
    public class ApepStaff : ModItem
    {
        public override void SetDefaults()
        {
            Item.width = 40;
            Item.height = 40;
            Item.rare = ItemRarityID.Yellow;
            Item.value = 300000;
            Item.damage = 120;
            Item.DamageType = DamageClass.Magic;
            Item.mana = 16;
            Item.noMelee = true;
            Item.useTime = 20;
            Item.useAnimation = 20;
            Item.useStyle = ItemUseStyleID.Shoot;
            Item.knockBack = 4.0f;
            Item.UseSound = new SoundStyle("Khemet/Sounds/staff_apep", 2) { MaxInstances = 3 };
            Item.autoReuse = true;
            Item.shoot = ModContent.ProjectileType<Projectiles.JudgementBolt>();
            Item.shootSpeed = 16.0f;
        }
    }
}
