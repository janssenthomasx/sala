"""Network-free checks for intake evidence and the CLI's fail-closed paths."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

BASE = Path(__file__).resolve().parent
DRIVER = BASE / "preflight.py"
module = runpy.run_path(str(DRIVER))
read = lambda name: json.loads((BASE / name).read_text(encoding="utf-8"))

class Check(unittest.TestCase):
    def test_recursive_preserves_bytes_and_duplicates(self):
        canon = module["normalized"]
        self.assertEqual(canon("files", b"./y\nx\n./x\n"), b"x\nx\ny\n")
        self.assertEqual(canon("files", b"x\r\n\n"), b"\nx\r\n")
        self.assertEqual(canon("literal", b"y\n./x"), b"y\n./x")
        with self.assertRaises(ValueError):
            canon("list", b"x")

    def test_receipts_are_separate_and_unscored(self):
        blood = read("blood.json")
        self.assertEqual(len(blood["releases"]), 2)
        checks = []
        pins = {}
        with tempfile.TemporaryDirectory() as tmp:
            inputs = module["fixtures"](Path(tmp))
        for release in blood["releases"]:
            receipt = read(release["smoke"])
            version = release["version_output"].split()[1]
            pins[version] = release["binary_sha256"]
            self.assertEqual(receipt["versions"]["bgrep"], release["version_output"])
            self.assertEqual(receipt["sha256"]["bgrep"], pins[version])
            self.assertEqual(receipt["fixtures"], inputs)
            self.assertEqual(set(receipt["checks"]), set(module["CASES"]))
            self.assertFalse(receipt["benchmark"] or receipt["candidate_executed"])
            self.assertEqual(receipt["failures"], [])
            self.assertTrue(all(not r["discrepancies"] for r in receipt["checks"].values()))
            for key, check in receipt["checks"].items():
                expected = {"rg", "bgrep"} if key == "files" else {"grep", "rg", "bgrep"}
                self.assertEqual(set(check["actual"]), expected)
                for tag, run in check["actual"].items():
                    self.assertEqual(run["argv"], module["command"](tag, key))
                    self.assertEqual(run["stderr_bytes"], 0)
                    self.assertEqual(run["rc"], check["expected_rc"])
                    if tag != "grep":
                        self.assertEqual(run["canonical_sha256"], check["expected_sha256"])
            checks.append({k: r["expected_sha256"] for k, r in receipt["checks"].items()})
        self.assertEqual(pins, module["PINS"])
        self.assertEqual(checks[0], checks[1])

    def test_unknown_binary_is_not_executed(self):
        with tempfile.TemporaryDirectory() as temp:
            f = Path(temp) / "not-a-release"
            f.write_bytes(b"not executable")
            p = subprocess.run([sys.executable, "-I", "-B", str(DRIVER),
                                "--bgrep", str(f), "--version", "0.1.7"],
                               capture_output=True, timeout=5)
            self.assertEqual(p.returncode, 2)
            self.assertIn(b"SHA-256", p.stderr)

    def test_snapshot_is_not_six_sources(self):
        rows = read("refs.json")
        self.assertEqual(len({r["repo"] for r in rows}), 12)
        self.assertEqual(sum(r["heads"] for r in rows), 461)
        self.assertEqual({r["lane"] for r in rows}, {"asm", "tsa", "psa", "esa", "rsa", "gsa"})
        self.assertTrue(all(not r["paths_matched"] and not r["source_mentions_main"] for r in rows))

if __name__ == "__main__":
    unittest.main()
