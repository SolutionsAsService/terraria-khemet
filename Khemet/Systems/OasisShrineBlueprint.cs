namespace Khemet.Systems
{
    /// <summary>The OasisShrine blueprint, drawn one character per tile and run-length encoded (generated from content/structures.json by shadw-mod; do not edit).
    /// 31 wide, 24 tall, the ground at row 10.</summary>
    public static class OasisShrineBlueprint
    {
        public const int Width = 31;
        public const int Height = 24;
        public const int GroundRow = 10;

        public static readonly string[] Rows = new string[]
        {
            " 31",
            " 31",
            " 1B2.4H2.21 1",
            " 1B2.4H2.10H2.9 1",
            " 1B2.4H2.2T1.7T1H1.9 1",
            " 1B2.4H2.10H2.7B2 1",
            " 1.6H2.2H2.1G3.2H2.7B2 1",
            " 1.6H2.2H2G5.1H2.2H2.3B2 1",
            " 1.2B1.3H2.2H2G5.1H2.2H2.3B2 1",
            " 2G17.3G7 2",
            "B19.3B9",
            "B19.3B9",
            "B19.3B9",
            " 4B15p3B5 4",
            " 4B15.3B5 4",
            " 4B15.3B5 4",
            " 4B15.3B5 4",
            " 4B2.19B2 4",
            " 4B2.1T1.17B2 4",
            " 4B2.19B2 4",
            " 4B2.19B2 4",
            " 4B2.1T1C1c1.3C1c1.3C1c1.5B2 4",
            " 4B2.2c2.3c2.3c2.5B2 4",
            " 4B23 4"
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
