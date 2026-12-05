namespace Khemet.Systems
{
    /// <summary>The ScarabWatchtower blueprint, drawn one character per tile and run-length encoded (generated from content/structures.json by shadw-mod; do not edit).
    /// 21 wide, 52 tall, the ground at row 48.</summary>
    public static class ScarabWatchtowerBlueprint
    {
        public const int Width = 21;
        public const int Height = 52;
        public const int GroundRow = 48;

        public static readonly string[] Rows = new string[]
        {
            " 21",
            " 21",
            " 21",
            " 10L1 10",
            " 9L3 9",
            " 7L7 7",
            " 5L11 5",
            " 3L15 3",
            " 4B1.2R1.8B1 4",
            " 4B1.1T1R1.6T1.1B1 4",
            " 4B1.2R1.8B1 4",
            " 2B3.2R1.2C1c1.4B3 2",
            " 2B3.2R1.2c2.4B3 2",
            " 2B5R1B11 2",
            " 4B3R1B9 4",
            " 4B2.1R1.7B2 4",
            " 4B2.1R1.1p6B2 4",
            " 4B2.1R1.7B2 4",
            " 4B2.1R1.7B2 4",
            " 4B2.1R1.7B2 4",
            " 4B2.1R1.1T1.5B2 4",
            " 4B2.1R1.7B2 4",
            " 4B2.1R1.7B2 4",
            " 4B2.1R1.7B2 4",
            " 4H2.1R1.1p6H2 4",
            " 4B2.1R1.7B2 4",
            " 4B2.1R1.7B2 4",
            " 4B2.1R1.7B2 4",
            " 4B2.1R1.7B2 4",
            " 4B2.1R1.7B2 4",
            " 4B2.1R1.7B2 4",
            " 4B2.1R1.7B2 4",
            " 4B2.1R1.1T1p5B2 4",
            " 4B2.1R1.7B2 4",
            " 4B2.1R1.7B2 4",
            " 4B2.1R1.7B2 4",
            " 4H2.1R1.7H2 4",
            " 4B2.1R1.7B2 4",
            " 4B2.1R1.7B2 4",
            " 4B2.1R1.7B2 4",
            " 4B2.1R1.1p6B2 4",
            " 4B2.1R1.7B2 4",
            " 4B2.1R1.7B2 4",
            " 4B2.1R1.7B2 4",
            " 4B2.1R1.1T1.5B2 4",
            " 4.3R1.7B2 4",
            " 4.3R1.3C1c1.2B2 4",
            " 4.3R1.3c2.2B2 4",
            "B21",
            "B21",
            " 21",
            " 21"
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
