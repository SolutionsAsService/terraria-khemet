namespace Khemet.Systems
{
    /// <summary>The ObeliskCourt blueprint, drawn one character per tile and run-length encoded (generated from content/structures.json by shadw-mod; do not edit).
    /// 47 wide, 51 tall, the ground at row 36.</summary>
    public static class ObeliskCourtBlueprint
    {
        public const int Width = 47;
        public const int Height = 51;
        public const int GroundRow = 36;

        public static readonly string[] Rows = new string[]
        {
            " 47",
            " 47",
            " 47",
            " 23G1 23",
            " 22G3 22",
            " 22G3 22",
            " 22G3 22",
            " 21B5 21",
            " 21B5 21",
            " 21B5 21",
            " 21B5 21",
            " 21H5 21",
            " 20B7 20",
            " 20B7 20",
            " 20B7 20",
            " 20B7 20",
            " 20H7 20",
            " 20B7 20",
            " 20B7 20",
            " 20B7 20",
            " 4G2 2G2 10B7 11G2 2G2 3",
            " 4B2 2B2 9H9 10B2 2B2 3",
            " 4B2 2B2 9B9 10B2 2B2 3",
            " 4B2 2B2 9B9 10B2 2B2 3",
            " 4B2 2B2 9B9 10B2 2B2 3",
            " 4B2 2B2 9B9 10B2 2B2 3",
            " 4B2 2B2 9H9 10B2 2B2 3",
            " 4H2 2H2 9B9 10H2 2H2 3",
            " 4B2 2B2 9B9 10B2 2B2 3",
            " 4B2 2B2 9B9 10B2 2B2 3",
            " 4B2 2B2 8B11 9B2 2B2 3",
            " 4B2 2B2 8H11 9B2 2B2 3",
            " 4B2 2B2 6T1 1B11 1T1 7B2 2B2 3",
            " 8L10B9p3L9 8",
            " 5B22.3B12 5",
            " 2B25.3B15 2",
            "B27.3B17",
            "B27.3B17",
            "B27.3B17",
            " 9B18p3B8 9",
            " 9B18.3B8 9",
            " 9B18.3B8 9",
            " 9B18.3B8 9",
            " 9B2.25B2 9",
            " 9B2.25B2 9",
            " 9B2.2T1.9T1.9T1.2B2 9",
            " 9B2.25B2 9",
            " 9B2.2C1c1.6C1c1.7C1c1.4B2 9",
            " 9B2.2c2.6c2.7c2.4B2 9",
            " 9B29 9",
            " 9B29 9"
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
