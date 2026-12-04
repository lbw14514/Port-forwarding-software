using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;

namespace PortForwarder
{
    public static class ResourceManager
    {
        public static readonly string TempDir = Path.Combine(Path.GetTempPath(), "PortForwardTool");

        // 内嵌内核解压到临时目录 内容一致就不覆盖 否则发布新内核后还在用旧副本
        public static List<string> ExtractAll()
        {
            Directory.CreateDirectory(TempDir);
            string[] resources = {
                "node.exe",
                "middle.js",
                "forward_kernel.exe",
                "python_forward.exe",
                "go_forward.exe",
                "rust_forward.exe",
                "java_forward.exe"
            };

            var missing = new List<string>();
            foreach (var res in resources)
            {
                string dest = Path.Combine(TempDir, res);
                using (var stream = Assembly.GetExecutingAssembly()
                    .GetManifestResourceStream("PortForwarder.Resources." + res))
                {
                    if (stream == null)
                    {
                        missing.Add(res);
                        continue;
                    }
                    if (File.Exists(dest) && SameContent(stream, dest))
                        continue;
                    using (var fs = new FileStream(dest, FileMode.Create))
                        stream.CopyTo(fs);
                }
            }
            return missing;
        }

        private static bool SameContent(Stream embedded, string dest)
        {
            using (var existing = File.OpenRead(dest))
            {
                if (existing.Length != embedded.Length)
                    return false;
                byte[] expected = SHA256.HashData(embedded);
                byte[] actual = SHA256.HashData(existing);
                bool same = expected.SequenceEqual(actual);
                // 上面把内嵌流读到底了 位置绕回去 否则调用方复制到的是空文件
                if (embedded.CanSeek)
                    embedded.Position = 0;
                return same;
            }
        }
    }
}
