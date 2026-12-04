using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Khemet.Items
{
    [AutoloadEquip(EquipType.Head)]
    public class PharaohNemes : ModItem
    {
        public override void SetDefaults()
        {
            Item.width = 28;
            Item.height = 28;
            Item.value = 30000;
            Item.rare = ItemRarityID.Orange;
            Item.defense = 6;
        }

        public override void UpdateEquip(Player player)
        {
            player.GetDamage(DamageClass.Generic) += 0.07f;
        }

        public override bool IsArmorSet(Item head, Item body, Item legs)
        {
            return head.type == ModContent.ItemType<PharaohNemes>() && body.type == ModContent.ItemType<PharaohWesekh>() && legs.type == ModContent.ItemType<PharaohShendyt>();
        }

        public override void UpdateArmorSet(Player player)
        {
            player.setBonus = Language.GetTextValue("Mods.Khemet.SetBonus.PharaohRegalia");
            player.statDefense += 5;
            player.GetDamage(DamageClass.Generic) += 0.1f;
        }

        public override void AddRecipes()
        {
            CreateRecipe().AddIngredient(ModContent.ItemType<Items.SunstoneShard>(), 8).AddIngredient(ItemID.GoldBar, 6).AddTile(TileID.Anvils).Register();
        }
    }
}
