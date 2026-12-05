namespace Khemet.Systems
{
    /// <summary>The BuriedVaultTwo blueprint, drawn one character per tile and run-length encoded (generated from content/structures.json by shadw-mod; do not edit).
    /// 27 wide, 15 tall, the ground at row 0.</summary>
    public static class BuriedVaultTwoBlueprint
    {
        public const int Width = 27;
        public const int Height = 15;
        public const int GroundRow = 0;

        public static readonly string[] Rows = new string[]
        {
            "B27",
            "B27",
            "B2G23B2",
            "B2.2H1.4H1.4H1.10B2",
            "B2.2H1.4H1.4H1.10B2",
            "B2.1T1H1.4H1.4H1.4H1.3T1.1B2",
            "B2.2H1.4H1.4H1.4H1.5B2",
            "B2.2H1.4H1.4H1.4H1.5B2",
            "B2.2H1.4H1.4H1.4H1.5B2",
            "B2.2H1.4H1.4H1.4H1.5B2",
            "B2.2H1.4H1.4H1.4H1.5B2",
            "B2.2H1.2C1c1H1.4H1.4H1.1C1c1.2B2",
            "B2.2H1.2c2H1.1B1K3B2.2H1.1c2.2B2",
            "B27",
            "B27"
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
