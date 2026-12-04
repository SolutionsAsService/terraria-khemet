using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Khemet.Items
{
    [AutoloadEquip(EquipType.Body)]
    public class DuatWesekh : ModItem
    {
        public override void SetDefaults()
        {
            Item.width = 28;
            Item.height = 28;
            Item.value = 140000;
            Item.rare = ItemRarityID.Lime;
            Item.defense = 16;
        }

        public override void UpdateEquip(Player player)
        {
            player.GetDamage(DamageClass.Generic) += 0.08f;
        }

        public override void AddRecipes()
        {
            CreateRecipe().AddIngredient(ModContent.ItemType<Items.DuatShard>(), 16).AddIngredient(ItemID.HallowedBar, 12).AddTile(TileID.MythrilAnvil).Register();
        }
    }
}
