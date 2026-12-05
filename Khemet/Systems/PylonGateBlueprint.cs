namespace Khemet.Systems
{
    /// <summary>The PylonGate blueprint, drawn one character per tile and run-length encoded (generated from content/structures.json by shadw-mod; do not edit).
    /// 45 wide, 30 tall, the ground at row 26.</summary>
    public static class PylonGateBlueprint
    {
        public const int Width = 45;
        public const int Height = 30;
        public const int GroundRow = 26;

        public static readonly string[] Rows = new string[]
        {
            " 45",
            " 22G1 22",
            " 21G3 21",
            " 21G3 21",
            " 4B9 1B17 1B9 4",
            " 4B9 1B1H15B1 1B9 4",
            " 4B9 1B17 1B9 4",
            " 4B9 1B17 1B9 4",
            " 4B9 2.15 2B9 4",
            " 4B1.7B1 2.15 2B1.7B1 4",
            " 3B2.4R1.2B2 1.15 1B2.2R1.4B2 3",
            " 3B2.4R1.2B2 1.15 1B2.2R1.4B2 3",
            " 3B2.4R1.2B2 1.15 1B2.2R1.4B2 3",
            " 3B2.4R1.2B2 1.15 1B2.2R1.4B2 3",
            " 3B2.1T1.2R1T1.1B2 1.2T1.9T1.2 1B2.1T1R1.2T1.1B2 3",
            " 3B2.4R1.2B2 1.15 1B2.2R1.4B2 3",
            " 3B2.4R1.2B2 1.15 1B2.2R1.4B2 3",
            " 3B2.4R1.2B2 1.15 1B2.2R1.4B2 3",
            " 2B3.4R1.2B3.15B3.2R1.4B3 2",
            " 2B3.4R1.2B3.15B3.2R1.4B3 2",
            " 2B3.4R1.2B3.15B3.2R1.4B3 2",
            " 2B3.4R1.2B3.15B3.2R1.4B3 2",
            " 2B3.4R1.25R1.4B3 2",
            " 2B3.1C1c1.1R1.25R1.1C1c1.1B3 2",
            " 2B3.1c2.1R1.25R1.1c2.1B3 2",
            " 2B13.15B13 2",
            "B45",
            "B45",
            " 45",
            " 45"
        };

        /// <summary>Row r as one character per tile.</summary>
        public static string Decode(int r)
        {
            string s = Rows[r];
            var sb = new System.Text.StringBuilder();
            int i = 0;
            while (i < s.Length)
            {
                char c = s[i++];
                int n = 0;
                while (i < s.Length && char.IsDigit(s[i]))
                {
                    n = n * 10 + (s[i++] - '0');
                }
                sb.Append(c, n);
            }
            return sb.ToString();
        }
    }
}
