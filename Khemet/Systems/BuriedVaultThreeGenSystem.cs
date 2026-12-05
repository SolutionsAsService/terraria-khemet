using System;
using System.Collections.Generic;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.GameContent.Generation;
using Terraria.ID;
using Terraria.IO;
using Terraria.ModLoader;
using Terraria.WorldBuilding;

namespace Khemet.Systems
{
    /// <summary>Adds BuriedVaultThree to world generation (site: buried) and stocks its chests by role. The layout is BuriedVaultThreeBlueprint.</summary>
    public class BuriedVaultThreeGenSystem : ModSystem
    {
        private static readonly int[][] ChestCells = new int[][]
        {
            new int[] { 21, 11 },
            new int[] { 7, 11 },
        };

        private static readonly string[] ChestRoles = new string[] { "vault", "vault" };

        public override void ModifyWorldGenTasks(List<GenPass> tasks, ref double totalWeight)
        {
            int index = tasks.FindIndex(pass => pass.Name.Equals("Pyramids"));
            if (index == -1)
            {
                index = tasks.Count - 1;
            }
            tasks.Insert(index + 1, new PassLegacy("BuriedVaultThree", GenerateBuriedVaultThree));
        }

        /// <summary>True for a solid tile that belongs to a floating island: below its solid run there is open sky for 30 tiles.</summary>
        private static bool Floating(int x, int y)
        {
            int yy = y;
            while (yy < Main.maxTilesY - 1 && Main.tile[x, yy].HasTile && Main.tileSolid[Main.tile[x, yy].TileType])
            {
                yy++;
            }
            for (int k = 0; k < 30 && yy + k < Main.maxTilesY - 1; k++)
            {
                if (Main.tile[x, yy + k].HasTile && Main.tileSolid[Main.tile[x, yy + k].TileType])
                {
                    return false;
                }
            }
            return true;
        }

        private static int SurfaceY(int x)
        {
            for (int y = 60; y < (int)Main.worldSurface; y++)
            {
                Tile tile = Main.tile[x, y];
                if (tile.HasTile && Main.tileSolid[tile.TileType] && !Floating(x, y))
                {
                    return y;
                }
            }
            return -1;
        }

        private static bool IsSand(int type)
        {
            return type == TileID.Sand || type == TileID.HardenedSand || type == TileID.Sandstone;
        }

        private static bool IsSnow(int type)
        {
            return type == TileID.SnowBlock || type == TileID.IceBlock || type == TileID.Slush;
        }

        private static void Put(Chest chest, ref int slot, int type, int stack)
        {
            if (slot < 40)
            {
                chest.item[slot].SetDefaults(type);
                chest.item[slot].stack = stack;
                slot++;
            }
        }

        private static void GenerateBuriedVaultThree(GenerationProgress progress, GameConfiguration configuration)
        {
            progress.Message = "Building BuriedVaultThree";
            int W = BuriedVaultThreeBlueprint.Width;
            int H = BuriedVaultThreeBlueprint.Height;
            int groundRow = BuriedVaultThreeBlueprint.GroundRow;
            int rl = DesertGenSystem.NewL;
            int rr = DesertGenSystem.NewR;
            if (rr - rl < W + 20)
            {
                rl = Main.maxTilesX / 6;
                rr = Main.maxTilesX * 5 / 6;
            }
            int x0 = WorldGen.genRand.Next(rl, rr - W);
            for (int tries = 0; tries < 40; tries++)
            {
                bool clash = false;
                Rectangle mine = new Rectangle(x0 - 14, 0, W + 28, Main.maxTilesY);
                if (Systems.KhemetWorld.BuriedVaultOneArea.Width > 0 && mine.Intersects(Systems.KhemetWorld.BuriedVaultOneArea))
                {
                    clash = true;
                }
                if (Systems.KhemetWorld.BuriedVaultTwoArea.Width > 0 && mine.Intersects(Systems.KhemetWorld.BuriedVaultTwoArea))
                {
                    clash = true;
                }
                if (!clash)
                {
                    break;
                }
                x0 = WorldGen.genRand.Next(rl, rr - W);
            }
            int sy0 = SurfaceY(x0 + W / 2);
            if (sy0 < 0)
            {
                sy0 = (int)Main.worldSurface;
            }
            int y0 = sy0 + 26 + WorldGen.genRand.Next(0, 44);
            int bestX = x0;
            int top = y0;
            for (int y = top - 1; y < top + H + 1; y++)
            {
                for (int x = bestX - 1; x < bestX + W + 1; x++)
                {
                    Main.tile[x, y].ClearEverything();
                }
            }
            Dictionary<char, int> tiles = new Dictionary<char, int>();
            tiles['B'] = ModContent.TileType<Tiles.SphinxLimestoneTile>();
            tiles['G'] = ModContent.TileType<Tiles.GoldenSandstoneTile>();
            tiles['H'] = ModContent.TileType<Tiles.HieroglyphBrickTile>();
            tiles['L'] = ModContent.TileType<Tiles.LapisInlayTile>();
            for (int r = 0; r < H; r++)
            {
                progress.Set(r / (float)H);
                string row = BuriedVaultThreeBlueprint.Decode(r);
                for (int c = 0; c < W; c++)
                {
                    char ch = row[c];
                    int x = bestX + c;
                    int y = top + r;
                    if (ch == ' ')
                    {
                        continue;
                    }
                    Tile tile = Main.tile[x, y];
                    tile.ClearEverything();
                    if (ch == '.' || ch == 'c' || ch == 'C' || ch == 'T' || ch == 'p' || ch == 'K' || ch == 'R')
                    {
                        tile.WallType = WallID.SandstoneBrick;
                    }
                    else if (ch == 'w')
                    {
                        tile.WallType = WallID.SandstoneBrick;
                    }
                    else
                    {
                        WorldGen.PlaceTile(x, y, tiles[ch], true, true);
                    }
                }
            }
            for (int r = 0; r < H; r++)
            {
                string row = BuriedVaultThreeBlueprint.Decode(r);
                for (int c = 0; c < W; c++)
                {
                    int x = bestX + c;
                    int y = top + r;
                    switch (row[c])
                    {
                        case 'p':
                            WorldGen.PlaceTile(x, y, TileID.Platforms, true, true, -1, 0);
                            break;
                        case 'K':
                            WorldGen.PlaceTile(x, y, TileID.Spikes, true, true);
                            break;
                        case 'T':
                            WorldGen.PlaceTile(x, y, TileID.Torches, true, false, -1, 0);
                            break;
                    }
                }
            }
            int chestsPlaced = 0;
            for (int i = 0; i < ChestCells.Length; i++)
            {
                int cx = bestX + ChestCells[i][0];
                int cy = top + ChestCells[i][1] + 1;   // ChestCells holds the chest's top-left; WorldGen.PlaceChest wants its bottom-left (the tile object's origin), so every chest was rejected (the PLACED log showed chests=0/N)
                int index = WorldGen.PlaceChest(cx, cy, (ushort)TileID.Containers, false, 1);
                if (index < 0)
                {
                    continue;
                }
                chestsPlaced++;
                Chest chest = Main.chest[index];
                int slot = 0;
                switch (ChestRoles[i])
                {
                case "vault":
                    if (WorldGen.genRand.Next(1) == 0) { Put(chest, ref slot, ItemID.GoldCoin, WorldGen.genRand.Next(5, 13)); }
                    if (WorldGen.genRand.Next(1) == 0) { Put(chest, ref slot, ItemID.GoldBar, WorldGen.genRand.Next(8, 17)); }
                    if (WorldGen.genRand.Next(2) == 0) { Put(chest, ref slot, ModContent.ItemType<Items.CursedCartouche>(), WorldGen.genRand.Next(1, 2)); }
                    if (WorldGen.genRand.Next(4) == 0) { Put(chest, ref slot, ModContent.ItemType<Items.Khopesh>(), WorldGen.genRand.Next(1, 2)); }
                    break;
                }
            }
            ModContent.GetInstance<KhemetMod>().Logger.Info("PLACED BuriedVaultThree x=" + bestX + " y=" + top + " w=" + W + " h=" + H + " chests=" + chestsPlaced + "/" + ChestCells.Length);
            Systems.KhemetWorld.BuriedVaultThreeArea = new Rectangle(bestX, top, W, H);
        }
    }
}
