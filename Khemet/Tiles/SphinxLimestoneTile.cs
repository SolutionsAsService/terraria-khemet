using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.ModLoader;

namespace Khemet.Tiles
{
    public class SphinxLimestoneTile : ModTile
    {
        public override void SetStaticDefaults()
        {
            Main.tileSolid[Type] = true;
            Main.tileMergeDirt[Type] = true;
            Main.tileBlockLight[Type] = true;
            AddMapEntry(new Color(226, 214, 176));
            DustType = DustID.Sand;
            HitSound = new SoundStyle("Khemet/Sounds/chisel_tink", 3) { Volume = 0.8f, MaxInstances = 5 };
            MineResist = 2.0f;
            MinPick = 0;
        }
    }
}
