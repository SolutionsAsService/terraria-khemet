using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Khemet.Items
{
    [AutoloadEquip(EquipType.Body)]
    public class PharaohWesekh : ModItem
    {
        public override void SetDefaults()
        {
            Item.width = 28;
            Item.height = 28;
            Item.value = 40000;
            Item.rare = ItemRarityID.Orange;
            Item.defense = 7;
        }

        public override void UpdateEquip(Player player)
        {
            player.statLifeMax2 += 30;
        }

        public override void AddRecipes()
        {
            CreateRecipe().AddIngredient(ModContent.ItemType<Items.SunstoneShard>(), 12).AddIngredient(ItemID.GoldBar, 10).AddTile(TileID.Anvils).Register();
        }
    }
}
