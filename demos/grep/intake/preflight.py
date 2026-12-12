#!/usr/bin/env python3
"""Offline CLI smoke, not a benchmark. It never downloads or builds a program."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

PINS = {
    "0.1.5": "6f4379f3238f487cb20c01f5bc1b5eee7b3c60d0a0564e5b427642eaeb4928f3",
    "0.1.7": "e1aa45f3da3e555dc3f527d966c91f3a3d182172fea065641beec6cd7240e8a7",
}
SEARCH = ["-F", "--no-config", "--no-unicode", "--color=never", "--no-heading"]
DIR_CASES = {"recursive", "small", "list", "files"}
# Fixture shape follows layola13/sala demos/grep/verify.py at fb058a32.
# Short generated samples only: none of them is the scored performance corpus.
CASES = {
    "low": ("flat", [], "needle-xyz", ["low"], b"", 0),
    "high": ("flat", [], "needle-xyz", ["high"], b"", 0),
    "count": ("flat", ["-c"], "needle-xyz", ["high"], b"", 0),
    "insensitive": ("flat", ["-i"], "NEEDLE-XYZ", ["high"], b"", 0),
    "recursive": ("src", [], "allocator", ["."], b"", 0),
    "small": ("small", [], "allocator", ["."], b"", 0),
    "list": ("src", ["-l"], "allocator", ["."], b"", 0),
    "files": ("src", [], None, ["."], b"", 0),
    "stdin": ("flat", ["-n"], "needle", [], b"X\nneedle\nneedle needle\n", 0),
    "literal": ("flat", ["-n"], "a.b", ["literal"], b"", 0),
    "option_barrier": ("flat", [], "-leading", ["literal"], b"", 0),
    "no_match": ("flat", [], "not-here", ["literal"], b"", 1),
    "empty_file": ("flat", [], "needle", ["empty"], b"", 1),
}
def sha(data):
    return hashlib.sha256(data).hexdigest()

def fixtures(root):
    hit = b"1 needle-xyz 2 needle-xyz\n"
    miss = b"012345 abcde\n"
    data = {"flat/low": miss * 1200 + hit + miss * 5,
            "flat/high": (miss + hit) * 450, "flat/literal": b"axb\na.b\n-leading\n",
            "flat/empty": b"", "src/one": b"allocator\nother\nallocator\n",
            "src/.dot": b"allocator\n", "src/dir/two": b"no-match\n",
            "src/dir/three": b"unit allocator\n"}
    for n in range(20):
        data[f"small/d{n % 4}/f{n:02}"] = (b"allocator\n" if n % 5 == 0 else miss) + miss * n
    digest = hashlib.sha256()
    for name, content in sorted(data.items()):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        digest.update(f"{sha(content)}  {name}\n".encode())
    return {"file_count": len(data), "manifest_sha256": digest.hexdigest()}

def command(tag, key):
    _, options, pattern, paths, _, _ = CASES[key]
    multi = tag in ("rg", "bgrep")
    if key == "files":
        if tag == "grep":
            raise ValueError("--files has a fixture path-list oracle, not GNU grep")
        return ["--files"] + (["--hidden", "--no-ignore", "-j1"] if multi else []) + ["--", "."]
    args = (SEARCH if multi else ["-F"]) + options
    if key in DIR_CASES:
        args += ["--hidden", "--no-ignore", "--with-filename", "-j1"] if multi else ["-r"]
    return [*args, "--", pattern, *paths]

def normalized(key, raw):
    if key not in DIR_CASES:
        return raw
    # Only directory outputs: allow order and one leading "./". Do not hide
    # duplicates, extra blank lines, carriage returns or a missing final LF.
    if raw and not raw.endswith(b"\n"):
        raise ValueError(f"{key}: missing final LF")
    return b"".join(sorted(line.removeprefix(b"./") + b"\n" for line in raw.split(b"\n")[:-1]))

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bgrep", type=Path, required=True)
    p.add_argument("--version", choices=PINS, required=True)
    p.add_argument("--raw", type=Path, help="new directory for raw synthetic outputs")
    p.add_argument("--sagrep", type=Path)
    p.add_argument("--sagrep-sha256")
    a = p.parse_args()
    if bool(a.sagrep) != bool(a.sagrep_sha256):
        p.error("--sagrep requires its separately verified --sagrep-sha256")
    paths = {"grep": Path(shutil.which("grep") or "missing-gnu-grep").resolve(strict=True),
             "rg": Path(shutil.which("rg") or "missing-rg").resolve(strict=True),
             "bgrep": a.bgrep.resolve(strict=True)}
    if a.sagrep:
        paths["sagrep"] = a.sagrep.resolve(strict=True)
    pins = {tag: sha(path.read_bytes()) for tag, path in paths.items()}
    if pins["bgrep"] != PINS[a.version]:
        p.error("bgrep SHA-256 does not match requested release; no executable started")
    if a.sagrep and (pins["sagrep"] != a.sagrep_sha256 or pins["sagrep"] in
                     {pins["grep"], pins["rg"], *PINS.values()}):
        p.error("invalid or aliased candidate; no executable started")
    report = {"schema": 1, "mode": "synthetic-smoke-only", "candidate_executed": bool(a.sagrep),
              "benchmark": False, "rg_bgrep_recursive_jobs": 1, "sha256": pins, "versions": {},
              "checks": {}, "failures": []}
    if a.raw:
        a.raw.mkdir(exist_ok=False)
    with tempfile.TemporaryDirectory(prefix="sagrep-intake-") as d:
        root = Path(d)
        env = {"PATH": "/usr/bin:/bin", "HOME": d, "TMPDIR": d, "LC_ALL": "C", "SAGREP_THREADS": "1"}
        def call(tag, args, cwd=root, data=b"", trace=None):
            proc = subprocess.run([paths[tag], *args], cwd=cwd, env=env, input=data,
                                  capture_output=True, timeout=10)
            if trace is not None:
                trace[tag] = {"argv": args, "rc": proc.returncode, "stdout_bytes": len(proc.stdout),
                              "stdout_sha256": sha(proc.stdout), "stderr_bytes": len(proc.stderr),
                              "stderr_sha256": sha(proc.stderr)}
                if a.raw:
                    directory = a.raw / key / tag
                    directory.mkdir(parents=True)
                    (directory / "stdout").write_bytes(proc.stdout)
                    (directory / "stderr").write_bytes(proc.stderr)
                    (directory / "rc").write_text(f"{proc.returncode}\n", encoding="ascii")
            return proc.returncode, proc.stdout, proc.stderr
        for tag, prefix in [("grep", "grep (GNU grep) "), ("rg", "ripgrep "), ("bgrep", "bgrep " + a.version)]:
            rc, out, err = call(tag, ["--version"])
            line = out.decode().splitlines()[0] if out else ""
            if rc or err or not line.startswith(prefix) or (tag == "bgrep" and line.split()[:2] != ["bgrep", a.version]):
                p.error(tag + " version check failed")
            report["versions"][tag] = line
        report["fixtures"] = fixtures(root)
        for key, (folder, _, _, _, data, rc) in CASES.items():
            cwd = root / folder
            trace = {}
            if key == "files":
                out = b"".join(sorted(f.relative_to(cwd).as_posix().encode()+b"\n" for f in cwd.rglob("*") if f.is_file()))
                reference = (0, out, b"")
            else:
                reference = call("grep", command("grep", key), cwd, data, trace)
            if reference[0] != rc or reference[2] or (rc == 0) != bool(reference[1]):
                raise ValueError(f"bad oracle for {key}")
            expected = normalized(key, reference[1])
            runs = {}
            for tag in paths:
                if tag == "grep":
                    continue
                status, raw, err = call(tag, command(tag, key), cwd, data, trace)
                try:
                    content = normalized(key, raw)
                except ValueError:
                    content = None
                trace[tag]["canonical_sha256"] = sha(content) if content is not None else None
                if (status, content, err) != (rc, expected, b""):
                    report["failures"].append(f"{tag}/{key}")
                    runs[tag] = {"rc": status, "raw_stdout_sha256": sha(raw), "stderr_sha256": sha(err)}
            report["checks"][key] = {"cwd": folder, "stdin_sha256": sha(data), "stdin_bytes": len(data),
                                     "oracle": "path-list" if key == "files" else "grep",
                                     "actual": trace, "expected_rc": rc, "expected_bytes": len(expected),
                                     "expected_sha256": sha(expected), "discrepancies": runs}
    print(json.dumps(report, indent=2, sort_keys=True))
    return int(bool(report["failures"]))

if __name__ == "__main__":
    raise SystemExit(main())
