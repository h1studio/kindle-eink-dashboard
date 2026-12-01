#!/usr/bin/env python3
"""Fail-closed export allowlist and credential scan; reports paths, never values."""
import argparse
import math
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
ALLOWED = {
    ".gitignore", "LICENSE", "README.md", "SECURITY.md",
    "client/KUAL/config.xml", "client/KUAL/menu.json",
    "client/start-dashboard.sh", "client/stop-dashboard.sh",
    "client/local/env.sh", "client/local/dashboard.env.example",
    "client/local/fetch-dashboard.sh",
    "client/SETUP.md", "client/POWERED-REFRESH.md", "client/WIFI-RECOVERY.md",
    "server/sample.json", "server/src/Renderer.php", "server/src/Endpoint.php",
    "server/public/demo.php", "server/public/image.php",
    "scripts/build_client.py", "scripts/render_samples.py", "scripts/scan_export.py",
    "tests/test_renderer.py", "tests/test_client.py",
    "docs/sample-k4.png", "docs/sample-pw2.png", "docs/sample-pw3.png",
}


def entropy(value):
    return -sum((value.count(c) / len(value)) * math.log2(value.count(c) / len(value))
                for c in set(value))


def issues(name, content, deny):
    if name not in ALLOWED:
        return ["unexpected export path"]
    if name.endswith(".png"):
        if not content.startswith(b"\x89PNG\r\n\x1a\n"):
            return ["invalid sample image"]
        return []
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        return ["unexpected binary file"]
    result = []
    credential_patterns = [
        r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
        r"\bAKIA[0-9A-Z]{16}\b",
        r"\bgh[pousr]_[A-Za-z0-9]{30,}\b",
        r"\bgithub_pat_[A-Za-z0-9_]{30,}\b",
        r"\bsk-[A-Za-z0-9]{24,}\b",
        r"(?i)https?://[^/\s:@]+:[^/\s@]+@",
        r"(?i)[?&]token=[A-Za-z0-9_-]{12,}",
    ]
    if any(re.search(p, text) for p in credential_patterns):
        result.append("credential pattern")
    for match in re.finditer(
        r"""(?im)(?:token|password|secret|api_key)\s*[:=]\s*['"]([^'"\n]{12,})['"]""", text
    ):
        if entropy(match.group(1)) > 3.3:
            result.append("high-entropy credential assignment")
    if any(re.search(pattern, text, re.IGNORECASE) for pattern in deny):
        result.append("private-source fingerprint")
    return result


def scan(deny):
    # Explicitly stage only reviewed files. Ignored local output is never scanned
    # as publishable source, but must not be tracked or included in an archive.
    git = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--show-toplevel"],
                         capture_output=True, text=True)
    own_git = git.returncode == 0 and Path(git.stdout.strip()).resolve() == ROOT
    if own_git:
        paths = subprocess.check_output(
            ["git", "-C", str(ROOT), "ls-files", "-z"], text=True).split("\0")
        paths = [p for p in paths if p]
    else:
        paths = sorted(str(p.relative_to(ROOT)) for p in ROOT.rglob("*")
                       if p.is_file() and not any(part in {".git", "build", "__pycache__"} for part in p.relative_to(ROOT).parts))
    found = []
    if set(paths) != ALLOWED:
        found.append(("manifest", "missing or unexpected source files"))
    for name in paths:
        path = ROOT / name
        if path.is_symlink():
            found.append((name, "symlink not allowed"))
            continue
        for issue in issues(name, path.read_bytes(), deny):
            found.append((name, issue))
    if own_git:
        # Inspect every historical file version, not just the current checkout.
        objects = subprocess.check_output(
            ["git", "-C", str(ROOT), "rev-list", "--objects", "--all"], text=True)
        for line in objects.splitlines():
            parts = line.split(" ", 1)
            if len(parts) != 2:
                continue
            sha, name = parts
            kind = subprocess.check_output(
                ["git", "-C", str(ROOT), "cat-file", "-t", sha], text=True).strip()
            if kind != "blob":
                continue
            content = subprocess.check_output(["git", "-C", str(ROOT), "cat-file", "blob", sha])
            for issue in issues(name, content, deny):
                found.append((name, "history: " + issue))
    return sorted(set(found)), len(paths)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--deny-file", type=Path,
                        help="Optional private, external file of regex fingerprints; never copied to export")
    args = parser.parse_args()
    deny = []
    if args.deny_file:
        if args.deny_file.resolve().is_relative_to(ROOT):
            parser.error("Keep private fingerprint lists outside the export.")
        deny = [line.strip() for line in args.deny_file.read_text().splitlines()
                if line.strip() and not line.startswith("#")]
    findings, count = scan(deny)
    for path, reason in findings:
        print(path + ": " + reason)
    print(f"Export scan: {count} source files; {len(findings)} findings.")
    sys.exit(1 if findings else 0)
