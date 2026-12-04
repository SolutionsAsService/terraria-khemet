using System.IO;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;

namespace Khemet.Systems
{
    /// <summary>World state: which bosses have fallen, and where each generated structure stands (tile coordinates).</summary>
    public class KhemetWorld : ModSystem
    {
        public static bool downedForgottenPharaoh;
        public static bool downedAnubis;
        public static bool downedSunPharaoh;
        public static bool downedApep;
        public static Rectangle GrandPyramidArea;
        public static Rectangle GreatSphinxArea;
        public static Rectangle ObeliskCourtArea;
        public static Rectangle SandMazeArea;

        public static bool InArea(Player player, Rectangle area)
        {
            return area.Width > 0 && area.Contains(player.Center.ToTileCoordinates());
        }

        public override void ClearWorld()
        {
            downedForgottenPharaoh = false;
            downedAnubis = false;
            downedSunPharaoh = false;
            downedApep = false;
            GrandPyramidArea = Rectangle.Empty;
            GreatSphinxArea = Rectangle.Empty;
            ObeliskCourtArea = Rectangle.Empty;
            SandMazeArea = Rectangle.Empty;
        }

        public override void SaveWorldData(TagCompound tag)
        {
            if (downedForgottenPharaoh) { tag["downedForgottenPharaoh"] = true; }
            if (downedAnubis) { tag["downedAnubis"] = true; }
            if (downedSunPharaoh) { tag["downedSunPharaoh"] = true; }
            if (downedApep) { tag["downedApep"] = true; }
            tag["GrandPyramidX"] = GrandPyramidArea.X;
            tag["GrandPyramidY"] = GrandPyramidArea.Y;
            tag["GrandPyramidW"] = GrandPyramidArea.Width;
            tag["GrandPyramidH"] = GrandPyramidArea.Height;
            tag["GreatSphinxX"] = GreatSphinxArea.X;
            tag["GreatSphinxY"] = GreatSphinxArea.Y;
            tag["GreatSphinxW"] = GreatSphinxArea.Width;
            tag["GreatSphinxH"] = GreatSphinxArea.Height;
            tag["ObeliskCourtX"] = ObeliskCourtArea.X;
            tag["ObeliskCourtY"] = ObeliskCourtArea.Y;
            tag["ObeliskCourtW"] = ObeliskCourtArea.Width;
            tag["ObeliskCourtH"] = ObeliskCourtArea.Height;
            tag["SandMazeX"] = SandMazeArea.X;
            tag["SandMazeY"] = SandMazeArea.Y;
            tag["SandMazeW"] = SandMazeArea.Width;
            tag["SandMazeH"] = SandMazeArea.Height;
        }

        public override void LoadWorldData(TagCompound tag)
        {
            downedForgottenPharaoh = tag.ContainsKey("downedForgottenPharaoh");
            downedAnubis = tag.ContainsKey("downedAnubis");
            downedSunPharaoh = tag.ContainsKey("downedSunPharaoh");
            downedApep = tag.ContainsKey("downedApep");
            GrandPyramidArea = new Rectangle(tag.GetInt("GrandPyramidX"), tag.GetInt("GrandPyramidY"), tag.GetInt("GrandPyramidW"), tag.GetInt("GrandPyramidH"));
            GreatSphinxArea = new Rectangle(tag.GetInt("GreatSphinxX"), tag.GetInt("GreatSphinxY"), tag.GetInt("GreatSphinxW"), tag.GetInt("GreatSphinxH"));
            ObeliskCourtArea = new Rectangle(tag.GetInt("ObeliskCourtX"), tag.GetInt("ObeliskCourtY"), tag.GetInt("ObeliskCourtW"), tag.GetInt("ObeliskCourtH"));
            SandMazeArea = new Rectangle(tag.GetInt("SandMazeX"), tag.GetInt("SandMazeY"), tag.GetInt("SandMazeW"), tag.GetInt("SandMazeH"));
        }

        public override void NetSend(BinaryWriter writer)
        {
            writer.Write(downedForgottenPharaoh);
            writer.Write(downedAnubis);
            writer.Write(downedSunPharaoh);
            writer.Write(downedApep);
            writer.Write(GrandPyramidArea.X);
            writer.Write(GrandPyramidArea.Y);
            writer.Write(GrandPyramidArea.Width);
            writer.Write(GrandPyramidArea.Height);
            writer.Write(GreatSphinxArea.X);
            writer.Write(GreatSphinxArea.Y);
            writer.Write(GreatSphinxArea.Width);
            writer.Write(GreatSphinxArea.Height);
            writer.Write(ObeliskCourtArea.X);
            writer.Write(ObeliskCourtArea.Y);
            writer.Write(ObeliskCourtArea.Width);
            writer.Write(ObeliskCourtArea.Height);
            writer.Write(SandMazeArea.X);
            writer.Write(SandMazeArea.Y);
            writer.Write(SandMazeArea.Width);
            writer.Write(SandMazeArea.Height);
        }

        public override void NetReceive(BinaryReader reader)
        {
            downedForgottenPharaoh = reader.ReadBoolean();
            downedAnubis = reader.ReadBoolean();
            downedSunPharaoh = reader.ReadBoolean();
            downedApep = reader.ReadBoolean();
            GrandPyramidArea = new Rectangle(reader.ReadInt32(), reader.ReadInt32(), reader.ReadInt32(), reader.ReadInt32());
            GreatSphinxArea = new Rectangle(reader.ReadInt32(), reader.ReadInt32(), reader.ReadInt32(), reader.ReadInt32());
            ObeliskCourtArea = new Rectangle(reader.ReadInt32(), reader.ReadInt32(), reader.ReadInt32(), reader.ReadInt32());
            SandMazeArea = new Rectangle(reader.ReadInt32(), reader.ReadInt32(), reader.ReadInt32(), reader.ReadInt32());
        }
    }
}
