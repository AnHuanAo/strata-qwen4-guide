import csv
from pathlib import Path
import re
import unittest
from unittest.mock import patch
import guide

ROOT = Path(__file__).resolve().parents[1]


def read_csv(name):
    with (ROOT / "results" / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


class GuideTests(unittest.TestCase):
    def test_plans(self):
        for key, size in (("basic", "32k"), ("daily", "64k"), ("agent", "128k")):
            with self.subTest(key=key):
                args = guide.command(key)
                for flag, value in [("--context", size), ("--access", "local"),
                                    ("--port", "8080"), ("--kv", "int8"), ("--parallel", "1")]:
                    self.assertEqual(args.count(flag), 1)
                    self.assertEqual(args[args.index(flag)+1], value)
                self.assertIn("--plan", args)
                self.assertNotIn("--yes", args)
                self.assertNotIn("--restart", args)
                changes = dict(args[i+1].split("=", 1) for i, v in enumerate(args) if v == "--set")
                self.assertEqual(args.count("--set"), len(changes))
                if key != "basic":
                    self.assertEqual(changes["conversation-spill-mib"], "0")
                    self.assertEqual(changes["prompt-cache"], "2")

    def test_optional_flags(self):
        args = guide.command("agent", start=True, port=8090, vision="cpu")
        self.assertNotIn("--plan", args)
        self.assertIn("--yes", args)
        self.assertIn("--no-tui", args)
        self.assertIn("conversation-cache-swap-block-mib=8", args)
        self.assertEqual(args[args.index("--port")+1], "8090")
        self.assertEqual(args[args.index("--vision")+1], "cpu")

    def test_fail_closed(self):
        for opts in [{"port": 0}, {"port": 65536}, {"vision": "cpu --restart"}]:
            with self.assertRaises(ValueError):
                guide.command(**opts)
        for k, v in [("access", "lan"), ("prompt-cache", True), ("conversation-spill-mib", 1)]:
            bad = guide.load()
            bad["agent"]["engine"][k] = v
            with patch("guide.json.loads", return_value=bad), self.assertRaises(ValueError):
                guide.command("agent")

    def test_published_commands(self):
        for name in ("README.md", "QUICKSTART.en.md"):
            doc = (ROOT / name).read_text(encoding="utf-8")
            for start in (False, True):
                self.assertIn(" ".join(guide.command(start=start)), doc.splitlines())

    def test_links(self):
        for md in ROOT.rglob("*.md"):
            if ".git" in md.parts:
                continue
            for link in re.findall(r"\]\(([^)]+)\)", md.read_text(encoding="utf-8")):
                if link.startswith(("https://", "http://", "#")):
                    continue
                path = (md.parent / link.split("#")[0]).resolve()
                self.assertTrue(path.is_relative_to(ROOT) and path.exists(), (md, link))

    def test_compaction(self):
        data = read_csv("compaction.csv")
        rows = {(r["role"], r["variant"], r["phase"]): r for r in data}
        self.assertEqual(len(rows), len(data))
        for r in data:
            self.assertTrue(0 <= int(r["reused"]) <= int(r["input"]))
            self.assertGreaterEqual(float(r["prompt_ms"]), 0)
        for role in ("main", "child"):
            for variant in ("off", "v3", "v3-warm", "v4"):
                self.assertEqual(rows[role,variant,"threshold"]["input"], "98304")
            self.assertEqual(rows[role,"v4","summary"]["reused"], "65536" if role=="main" else "49152")
            self.assertEqual(rows[role,"off","direct"]["reused"], rows[role,"v4","direct"]["reused"])
            total = sum(float(rows[role,"v3-warm",stage]["prompt_ms"]) for stage in ("prewarm","warmed"))
            self.assertGreater(total, float(rows[role,"v3","direct"]["prompt_ms"]))

    def test_switch(self):
        rows = {r["run"]: r for r in read_csv("switch.csv")}
        self.assertEqual(set(rows), {"b4","b5","c6","c8","c10"})
        for k in ("c6","c10"):
            self.assertEqual(rows[k]["n"], "13")
            self.assertEqual(rows[k]["zero"], "0")
            self.assertEqual(rows[k]["hits_pct"], "99.06")


if __name__ == "__main__":
    unittest.main()
