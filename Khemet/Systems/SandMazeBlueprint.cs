namespace Khemet.Systems
{
    /// <summary>The SandMaze blueprint, drawn one character per tile and run-length encoded (generated from content/structures.json by shadw-mod; do not edit).
    /// 56 wide, 26 tall, the ground at row 0.</summary>
    public static class SandMazeBlueprint
    {
        public const int Width = 56;
        public const int Height = 26;
        public const int GroundRow = 0;

        public static readonly string[] Rows = new string[]
        {
            "L2.2L52",
            "L1.2T1.6L1.9L1.7T1.24T1.1L1",
            "L1.9L1.9L1.34L1",
            "L1.9L1.9L1.1C1c1.31L1",
            "L1.9L1.9L1.1c2.13K2.16L1",
            "L6p4L1p4L1p4L21p4L6p4L1",
            "L1.4L1.9L1.22T1.1L1.9L1.4L1",
            "L1.4L1.9L1.24L1.9L1.4L1",
            "L1.1C1c1.1L1.9L1.24L1.9L1.4L1",
            "L1.1c2.1L1.6K2.1L1.24L1.9L1.1K2.1L1",
            "L1p4L16.14L1p4L6p4L1p4L1",
            "L1.14L1.2T1.16L1.2T1.1L1.7T1.1L1.4L1",
            "L1.14L1.19L1.4L1.9L1.4L1",
            "L1.11C1c1.1L1.19L1.4L1.9L1.4L1",
            "L1.1K2.8c2.1L1.19L1.4L1.9L1.4L1",
            "L1p4L11p4L1.14L1p4L1p4L6p4L1",
            "L1.2T1.1L1.2T1.9T1.1L1.2L1.4L1.11L1.2T1.1L1.9L1",
            "L1.4L1.14L1.2L1.4L1.11L1.4L1.9L1",
            "L1.4L1.14L1.2L1.4L1.11L1.4L1.9L1",
            "L1.4L1.14L1.2L1.4L1.11L1.4L1.1K2.6L1",
            "L1p4L1p4L31p4L1p4L6",
            "L1.32T1.9T1.1L1.2T1.6L1",
            "L1.44L1.9L1",
            "L1.44L1.6C1c1.1L1",
            "L1.1K2.18K2.13K2.6L1.6c2.1L1",
            "H56"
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
