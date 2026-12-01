#!/usr/bin/env python3
"""Render committed screenshots from bundled fictional sample data only."""
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    (ROOT / "docs").mkdir(exist_ok=True)
    for device in ("k4", "pw2", "pw3"):
        source = (
            "require $argv[1]; "
            "$data=\\KindleEink\\Renderer::load($argv[2]); "
            "echo \\KindleEink\\Renderer::render($data,$argv[3]);"
        )
        result = subprocess.run(
            ["php", "-r", source, str(ROOT / "server/src/Renderer.php"),
             str(ROOT / "server/sample.json"), device],
            check=True, capture_output=True,
        )
        (ROOT / "docs" / ("sample-" + device + ".png")).write_bytes(result.stdout)
        print("Rendered sample:", device)
