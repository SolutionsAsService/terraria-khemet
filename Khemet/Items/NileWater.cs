using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.ModLoader;

namespace Khemet.Items
{
    public class NileWater : ModItem
    {
        public override void SetStaticDefaults()
        {
            Item.ResearchUnlockCount = 20;
        }

        public override void SetDefaults()
        {
            Item.width = 22;
            Item.height = 30;
            Item.rare = ItemRarityID.Green;
            Item.value = 2000;
            Item.maxStack = 30;
            Item.useAnimation = 17;
            Item.useTime = 17;
            Item.useStyle = ItemUseStyleID.DrinkLiquid;
            Item.UseSound = new SoundStyle("Khemet/Sounds/gulp_nile", 2) { MaxInstances = 3 };
            Item.consumable = true;
            Item.buffType = ModContent.BuffType<Buffs.SolarBlessing>();
            Item.buffTime = 18000;
        }

        public override void AddRecipes()
        {
            CreateRecipe().AddIngredient(ItemID.BottledWater, 1).AddIngredient(ModContent.ItemType<Items.SunstoneShard>(), 1).AddTile(TileID.Bottles).Register();
        }
    }
}
