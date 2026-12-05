namespace Khemet.Systems
{
    /// <summary>The StepPyramid blueprint, drawn one character per tile and run-length encoded (generated from content/structures.json by shadw-mod; do not edit).
    /// 61 wide, 46 tall, the ground at row 42.</summary>
    public static class StepPyramidBlueprint
    {
        public const int Width = 61;
        public const int Height = 46;
        public const int GroundRow = 42;

        public static readonly string[] Rows = new string[]
        {
            " 61",
            " 61",
            " 28G5 28",
            " 26G9 26",
            " 24G13 24",
            " 25B11 25",
            " 25B2.3R1.3B2 25",
            " 25B2.3R1.3B2 25",
            " 25B2.1T1.1R1.1T1.1B2 25",
            " 25B2C1c1.1R1.3B2 25",
            " 25B2c2.1R1.3B2 25",
            " 25B4.1R1.1B4 25",
            " 24H5.1R1.1H5 24",
            " 24B5.1R1.1B5 24",
            " 24B5.1R1.1B5 24",
            " 24B5.1R1.1B5 24",
            " 24B5.1R1.1B5 24",
            " 24B5.1R1.1B5 24",
            " 18H11.1R1.1H11 18",
            " 18B11.1R1.1B11 18",
            " 18B11.1R1.1B11 18",
            " 18B11.1R1.1B11 18",
            " 18B11.1R1.1B11 18",
            " 18B11.1R1.1B11 18",
            " 12H17.1R1.1H17 12",
            " 12B17.1R1.1B17 12",
            " 12B17.1R1.1B17 12",
            " 12B17.1R1.1B17 12",
            " 12B17.1R1.1B17 12",
            " 12B17.1R1.1B17 12",
            " 6H23.1R1.1H23 6",
            " 6B23.1R1.1B23 6",
            " 6B23.1R1.1B23 6",
            " 6B23.1R1.1B23 6",
            " 6B9.31B9 6",
            " 6B9.31B9 6",
            "H15.3T1.5T1.11T1.5T1.3H15",
            "B15.31B15",
            ".46B15",
            ".46B15",
            ".17C1c1.22C1c1.3B15",
            ".17c2.22c2.3B15",
            "B61",
            "B61",
            " 61",
            " 61"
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
