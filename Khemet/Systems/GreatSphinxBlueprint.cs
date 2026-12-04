namespace Khemet.Systems
{
    /// <summary>The GreatSphinx blueprint, drawn one character per tile and run-length encoded (generated from content/structures.json by shadw-mod; do not edit).
    /// 70 wide, 45 tall, the ground at row 34.</summary>
    public static class GreatSphinxBlueprint
    {
        public const int Width = 70;
        public const int Height = 45;
        public const int GroundRow = 34;

        public static readonly string[] Rows = new string[]
        {
            " 70",
            " 47L13 10",
            " 46G15 9",
            " 46B15 9",
            " 46B15 9",
            " 42L5B14 9",
            " 42L5B14 9",
            " 42L5B15 8",
            " 42L5B8H3B4 8",
            " 42L5B15 8",
            " 42L5B13H1B1 8",
            " 42L5B13H1B1 8",
            " 40B2L5B15 8",
            " 40B2L5B15 8",
            " 40B2L5B15 8",
            " 40B2L5B11H4 8",
            " 40B2L5B14 9",
            " 40B2L5B14 9",
            " 40B2L5B14 9",
            " 40B2L4H11 4G2 7",
            " 40B2L5B6 8G2 7",
            " 14B23 3B2L5B6 8G2 7",
            " 10B32L5B6 8G2 7",
            " 10B43 8G2 7",
            " 10B43 8G2 7",
            " 6B39 25",
            " 6B6.30B3 25",
            " 6B6.2T1.5T1.5T1.5T1.5T1.3B3 25",
            " 6B6.30B23 5",
            " 4B8.4p6.20B8H1B5H1B5H1B2 5",
            " 4B8.30B8H1B5H1B5H1B2 5",
            " 4B8.53 5",
            " 4B8.2C1c1.49 5",
            " 4B8.2c2.17K4.28 5",
            "B24.3B43",
            "B24.3B43",
            "B24.3B43",
            " 12B12p3B14 29",
            " 12B2.25B2 29",
            " 12B2.2T1.3T1.18B2 29",
            " 12B2.14C1c1.4C1c1.3B2 29",
            " 12B2.14c2.4c2.3B2 29",
            " 12B29 29",
            " 12B29 29",
            " 70"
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
