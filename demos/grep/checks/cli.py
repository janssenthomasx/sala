#!/usr/bin/env python3
"""Isolated small CLI checks. Not the full sala verification or any benchmark."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

TEXT = b"zero\nneedle was here\nNeEdLe\nneedle twice needle\n"
CASES = {
    # argv, stdin, expected exit code for the GNU reference
    "plain": (["needle", "text"], b"", 0),
    "literal": (["-F", "a.b", "literal"], b"", 0),
    "barrier": (["-F", "--", "needle", "text"], b"", 0),
    "leading_dash": (["--", "-leading", "literal"], b"", 0),
    "dash_path": (["needle", "-"], TEXT, 0),
    "stdin": (["-n", "needle"], TEXT, 0),
    "count": (["-c", "needle", "text"], b"", 0),
    "case_fold": (["-ni", "needle", "text"], b"", 0),
    "list": (["-l", "needle", "text"], b"", 0),
    "list_count": (["-lc", "needle", "text"], b"", 0),
    "no_match": (["missing", "text"], b"", 1),
    "empty_file": (["needle", "empty"], b"", 1),
    "empty_pattern": (["", "text"], b"", 0),
}
ARGV = {
    "missing_pattern": ([], b"", 2),
    "empty_after_barrier": (["-F", "--", "", "text"], b"", 0),
    "miss_after_barrier": (["-F", "--", "not-here", "text"], b"", 1),
    "unknown_option": (["-q", "needle", "text"], b"", 0),
    "dash_filename": (["--", "needle", "-file"], b"", 0),
    "barrier_filename": (["--", "needle", "--"], b"", 0),
    "dash_literal": (["--", "-", "literal"], b"", 0),
    "count_list": (["-cl", "needle", "text"], b"", 0),
    "list_then_count": (["-l", "-c", "needle", "text"], b"", 0),
    "count_then_list": (["-c", "-l", "needle", "text"], b"", 0),
    "list_miss": (["-lc", "absent", "text"], b"", 1),
    "list_stdin": (["-l", "needle"], TEXT, 0),
    "dash_mixed": (["needle", "text", "-"], TEXT, 0),
}
POLICY = {"empty_pattern": b"empty pattern", "empty_after_barrier": b"empty pattern",
          "unknown_option": b"unsupported option", "missing_pattern": b"usage:"}

def sha(data):
    return hashlib.sha256(data).hexdigest()

def identity(proc):
    return {"rc": proc.returncode, "stdout_bytes": len(proc.stdout),
            "stdout_sha256": sha(proc.stdout), "stderr_bytes": len(proc.stderr),
            "stderr_sha256": sha(proc.stderr)}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--role", choices=["source-oracle", "sa-native"], required=True)
    parser.add_argument("--group", choices=["base", "argv"], default="base")
    parser.add_argument("--raw", type=Path, help="non-existing directory for raw synthetic outputs")
    args = parser.parse_args()
    binary = args.binary.resolve(strict=True)
    grep = shutil.which("grep")
    if not grep or not binary.is_file() or sha(binary.read_bytes()) != args.sha256:
        parser.error("GNU grep or pinned candidate missing, or candidate SHA-256 differs")
    ghash = sha(Path(grep).read_bytes())
    if ghash == args.sha256:
        parser.error("GNU grep is an oracle, not a candidate")
    if args.raw:
        args.raw.mkdir(exist_ok=False)
    report = {"group": args.group, "role": args.role, "binary_sha256": args.sha256, "gnu_sha256": ghash,
              "scope": "small CLI check only", "cases": {}, "failed": []}
    with tempfile.TemporaryDirectory(prefix="cli-") as directory:
        root = Path(directory)
        env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": directory, "TMPDIR": directory}
        def invoke(argv, data):
            return subprocess.run(argv, cwd=root, env=env, input=data,
                                  capture_output=True, timeout=8)
        version = invoke([grep, "--version"], b"")
        if version.returncode or version.stderr or not version.stdout.startswith(b"grep (GNU grep) "):
            parser.error("GNU grep required")
        report["gnu"] = version.stdout.decode().splitlines()[0]
        fixtures = {"text": TEXT, "literal": b"axb\na.b\n-leading\n", "empty": b""}
        if args.group == "argv":
            fixtures.update({"-file": b"needle dash-file\n", "--": b"needle double-dash\n"})
        report["files"] = {k: sha(v) for k, v in fixtures.items()}
        for name, data in fixtures.items():
            (root / name).write_bytes(data)
        for key, (argv, data, expected_rc) in (CASES if args.group == "base" else ARGV).items():
            ref = invoke([grep, "-F", *argv], data)
            if (ref.returncode != expected_rc or bool(ref.stderr) != (key == "missing_pattern")
                or (expected_rc == 0 and key != "unknown_option") != bool(ref.stdout)):
                raise ValueError(f"unexpected GNU reference for {key}")
            actual = invoke([binary, *argv], data)
            if key in POLICY:
                # sala rejects the empty pattern; GNU matches every line. Silent
                # no-match or generic usage/unknown-option errors are not valid.
                ok = actual.returncode == 2 and not actual.stdout and POLICY[key] in actual.stderr
            else:
                ok = (actual.returncode, actual.stdout, actual.stderr) == (ref.returncode, ref.stdout, ref.stderr)
            if not ok:
                report["failed"].append(key)
            report["cases"][key] = {"argv": argv, "stdin_sha256": sha(data), "oracle": identity(ref),
                                    "actual": identity(actual), "passed": ok}
            if args.raw:
                for name, result in [("oracle", ref), ("actual", actual)]:
                    d = args.raw / key / name
                    d.mkdir(parents=True)
                    (d / "stdout").write_bytes(result.stdout)
                    (d / "stderr").write_bytes(result.stderr)
                    (d / "rc").write_text(f"{result.returncode}\n", encoding="ascii")
    print(json.dumps(report, indent=2, sort_keys=True))
    return int(bool(report["failed"]))

if __name__ == "__main__":
    raise SystemExit(main())
