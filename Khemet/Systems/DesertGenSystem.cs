using System;
using System.Collections.Generic;
using Terraria;
using Terraria.GameContent.Generation;
using Terraria.ID;
using Terraria.IO;
using Terraria.ModLoader;
using Terraria.WorldBuilding;

namespace Khemet.Systems
{
    /// <summary>Widens the desert after the vanilla "Full Desert" pass: finds the widest sandy stretch inland (or picks a spot if the world has none), pushes it outwards on both
    /// sides over forest ground only, turns the ground of the whole desert into sand, hardened sand and sandstone down to a deep floor, rolls dunes over the new sand, raises mesas, digs oases
    /// and sets desert fossils in the rock. Runs before the Pyramids pass, so every structure of the mod is placed on the finished desert.</summary>
    public class DesertGenSystem : ModSystem
    {
        private const int Extra = 170;
        private const int Depth = 100;
        private const int Mesas = 5;
        private const int Oases = 3;
        private const int Fossils = 60;
        private const int Caves = 14;
        private const int Palms = 16;
        public static int NewL;
        public static int NewR;
        private const int Margin = 380;

        public override void ModifyWorldGenTasks(List<GenPass> tasks, ref double totalWeight)
        {
            int index = tasks.FindIndex(pass => pass.Name.Equals("Full Desert"));
            if (index == -1)
            {
                index = tasks.FindIndex(pass => pass.Name.Equals("Pyramids")) - 1;
            }
            if (index < 0)
            {
                index = tasks.Count - 2;
            }
            tasks.Insert(index + 1, new PassLegacy("KhemetDesert", GenerateDesert));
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

        private static bool IsSandy(int t)
        {
            return t == TileID.Sand || t == TileID.HardenedSand || t == TileID.Sandstone;
        }

        private static bool Native(int t)
        {
            return t == TileID.Grass || t == TileID.Dirt || t == TileID.Stone || t == TileID.ClayBlock || IsSandy(t);
        }

        private static bool Convertible(int t)
        {
            return t == TileID.Grass || t == TileID.Dirt || t == TileID.Stone || t == TileID.ClayBlock;
        }

        private static void GenerateDesert(GenerationProgress progress, GameConfiguration configuration)
        {
            progress.Message = "Widening the desert of Khemet";
            int lo = Margin;
            int hi = Main.maxTilesX - Margin;
            int bestL = -1;
            int bestR = -1;
            int runL = -1;
            int runR = -1;
            int gap = 0;
            for (int x = lo; x <= hi; x++)
            {
                int sy = SurfaceY(x);
                bool sandy = sy > 0 && IsSandy(Main.tile[x, sy].TileType);
                if (sandy)
                {
                    if (runL < 0)
                    {
                        runL = x;
                    }
                    runR = x;
                    gap = 0;
                }
                else if (runL >= 0)
                {
                    gap++;
                    if (gap > 12)
                    {
                        if (runR - runL > bestR - bestL)
                        {
                            bestL = runL;
                            bestR = runR;
                        }
                        runL = -1;
                    }
                }
            }
            if (runL >= 0 && runR - runL > bestR - bestL)
            {
                bestL = runL;
                bestR = runR;
            }
            if (bestR - bestL < 60)
            {
                int c = WorldGen.genRand.Next(Main.maxTilesX / 4, Main.maxTilesX * 3 / 4);
                bestL = c;
                bestR = c;
            }
            int newL = bestL;
            for (int x = bestL - 1; x >= bestL - Extra && x > lo; x--)
            {
                int sy = SurfaceY(x);
                if (sy < 0 || !Native(Main.tile[x, sy].TileType))
                {
                    break;
                }
                newL = x;
            }
            int newR = bestR;
            for (int x = bestR + 1; x <= bestR + Extra && x < hi; x++)
            {
                int sy = SurfaceY(x);
                if (sy < 0 || !Native(Main.tile[x, sy].TileType))
                {
                    break;
                }
                newR = x;
            }
            int converted = 0;
            for (int x = newL; x <= newR; x++)
            {
                int sy = SurfaceY(x);
                if (sy < 0)
                {
                    continue;
                }
                double amp = Math.Min(1.0, Math.Min(x - newL, newR - x) / 28.0);
                if (x >= bestL && x <= bestR)
                {
                    amp *= 0.6;
                }
                ConvertColumn(x, sy, amp);
                converted++;
            }
            for (int i = 0; i < Mesas; i++)
            {
                RaiseMesa(WorldGen.genRand.Next(newL + 14, newR - 14));
            }
            for (int i = 0; i < Oases; i++)
            {
                DigOasis(WorldGen.genRand.Next(newL + 20, newR - 20));
            }
            for (int i = 0; i < Fossils; i++)
            {
                int fx = WorldGen.genRand.Next(newL, newR);
                int fsy = SurfaceY(fx);
                if (fsy > 0)
                {
                    WorldGen.TileRunner(fx, fsy + WorldGen.genRand.Next(22, Depth - 10), WorldGen.genRand.Next(3, 6), WorldGen.genRand.Next(8, 15), TileID.DesertFossil);
                }
            }
            for (int i = 0; i < Caves; i++)
            {
                int cx = WorldGen.genRand.Next(newL, newR);
                int csy = SurfaceY(cx);
                if (csy > 0)
                {
                    WorldGen.TileRunner(cx, csy + WorldGen.genRand.Next(28, Depth - 12), WorldGen.genRand.Next(7, 13), WorldGen.genRand.Next(40, 90), -1, false, WorldGen.genRand.Next(-3, 4), WorldGen.genRand.Next(-1, 2));
                }
            }
            NewL = newL;
            NewR = newR;
            ModContent.GetInstance<KhemetMod>().Logger.Info("DESERT old=" + bestL + ".." + bestR + " new=" + newL + ".." + newR + " columns=" + converted);
        }

        private static void ConvertColumn(int x, int sy, double amp)
        {
            for (int y = Math.Max(10, sy - 45); y < sy; y++)
            {
                Tile above = Main.tile[x, y];
                if (above.HasTile && !Main.tileSolid[above.TileType])
                {
                    above.ClearEverything();
                }
            }
            int depth = Depth + (int)(8.0 * Math.Sin(x * 0.07));
            for (int y = sy; y < sy + depth && y < Main.maxTilesY - 250; y++)
            {
                Tile t = Main.tile[x, y];
                if (!t.HasTile || !Convertible(t.TileType))
                {
                    continue;
                }
                int k = y - sy;
                t.TileType = (ushort)(k < 14 ? TileID.Sand : (k < 34 ? TileID.HardenedSand : TileID.Sandstone));
                if (k >= 10 && t.WallType == WallID.Dirt)
                {
                    t.WallType = (ushort)(k < 34 ? WallID.HardenedSand : WallID.Sandstone);
                }
            }
            int dune = (int)(amp * (3.0 + 3.5 * Math.Sin(x * 0.05) + 2.0 * Math.Sin(x * 0.13 + 1.1)));
            for (int y = sy - dune; y < sy; y++)
            {
                if (!Main.tile[x, y].HasTile)
                {
                    WorldGen.PlaceTile(x, y, TileID.Sand, true, true);
                }
            }
            for (int y = sy - dune - 1; y < sy + 40; y++)
            {
                WorldGen.SquareTileFrame(x, y, true);
            }
        }

        private static void RaiseMesa(int cx)
        {
            int w = WorldGen.genRand.Next(18, 31);
            int h = WorldGen.genRand.Next(10, 21);
            for (int dx = -w / 2; dx <= w / 2; dx++)
            {
                int x = cx + dx;
                int sy = SurfaceY(x);
                if (sy < 0)
                {
                    continue;
                }
                int edge = w / 2 - Math.Abs(dx);
                int top = Math.Min(h, 3 + edge * 2);
                for (int k = 1; k <= top; k++)
                {
                    int y = sy - k;
                    if (!Main.tile[x, y].HasTile)
                    {
                        int type = k > top - 2 ? TileID.Sand : (k * 10 > h * 6 ? TileID.HardenedSand : TileID.Sandstone);
                        WorldGen.PlaceTile(x, y, type, true, true);
                    }
                }
            }
        }

        private static void DigOasis(int cx)
        {
            int w = 22;
            int baseY = SurfaceY(cx);
            if (baseY < 0)
            {
                return;
            }
            for (int dx = -w / 2; dx <= w / 2; dx++)
            {
                int x = cx + dx;
                double u = (double)dx / (w / 2.0);
                int d = (int)(4.0 * (1.0 - u * u));
                for (int y = baseY - 6; y <= baseY + d; y++)
                {
                    Tile t = Main.tile[x, y];
                    if (y >= baseY && y <= baseY + d)
                    {
                        if (t.HasTile)
                        {
                            t.ClearEverything();
                        }
                        if (y > baseY)
                        {
                            t.LiquidAmount = 255;
                            t.LiquidType = LiquidID.Water;
                        }
                    }
                    else if (t.HasTile && !Main.tileSolid[t.TileType])
                    {
                        t.ClearEverything();
                    }
                }
                if (d >= 0 && !Main.tile[x, baseY + d + 1].HasTile)
                {
                    WorldGen.PlaceTile(x, baseY + d + 1, TileID.Sand, true, true);
                }
            }
            for (int k = 0; k < Palms; k++)
            {
                int px = cx + (k % 2 == 0 ? -1 : 1) * (w / 2 + 2 + (k / 2) * 3);
                int psy = SurfaceY(px);
                if (psy > 0)
                {
                    WorldGen.GrowPalmTree(px, psy - 1);
                }
            }
        }
    }
}
