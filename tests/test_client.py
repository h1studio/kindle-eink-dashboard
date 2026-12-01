import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


class ClientTests(unittest.TestCase):
    def test_shell_syntax_and_kual_manifest(self):
        for path in (ROOT / "client").rglob("*.sh"):
            subprocess.run(["sh", "-n", str(path)], check=True)
        xml = ET.parse(ROOT / "client/KUAL/config.xml")
        self.assertEqual(xml.find("./menus/menu").text.strip(), "menu.json")
        menu = json.loads((ROOT / "client/KUAL/menu.json").read_text())
        self.assertEqual({item["action"] for item in menu["items"]},
                         {"/mnt/us/dashboard/start-dashboard.sh", "/mnt/us/dashboard/stop-dashboard.sh"})

    def test_failed_download_preserves_previous_frame(self):
        self.run_fetch("failure", False)

    def test_html_is_rejected(self):
        self.run_fetch("html", False)

    def test_png_replaces_previous_frame_without_optional_utilities(self):
        self.run_fetch("png", True)

    def run_fetch(self, mode, success):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            local = work / "dashboard/local"
            local.mkdir(parents=True)
            script = local / "fetch-dashboard.sh"
            shutil.copyfile(ROOT / "client/local/fetch-dashboard.sh", script)
            (local / "dashboard.env").write_text(
                "IMAGE_URL='https://example.org/demo.php?device=k4'\nDASHBOARD_TOKEN=''\n")
            stub = work / "dashboard/xh"
            stub.write_text(
                "#!/bin/sh\nwhile [ \"$#\" -gt 0 ]; do\n"
                "if [ \"$1\" = '-o' ]; then shift; dest=$1; fi\nshift\ndone\n"
                + {"failure": "exit 1\n",
                   "html": "printf '<html>not an image</html>' > \"$dest\"\n",
                   "png": "printf '\\211PNG\\r\\n\\032\\nfictional' > \"$dest\"\n"}[mode])
            stub.chmod(0o755)
            binpath = work / "bin"
            binpath.mkdir()
            # Do not let optional utilities installed on the developer machine
            # hide incompatibility with the legacy device's small command set.
            for name in ("sh", "rm", "mv", "grep"):
                (binpath / name).symlink_to(shutil.which(name))
            dirname = binpath / "dirname"
            dirname.write_text("#!/bin/sh\n[ \"$#\" = 1 ] || exit 9\ncase \"$1\" in\n"
                               "--) exit 9;;\nesac\np=${1%/*}; printf '%s\\n' \"$p\"\n")
            dirname.chmod(0o755)
            destination = work / "frame.png"
            destination.write_bytes(b"previous")
            process = subprocess.run(
                ["/bin/sh", str(script), str(destination)], cwd=work,
                env={"PATH": str(binpath)}, capture_output=True,
            )
            self.assertEqual(process.returncode == 0, success, process.stderr)
            self.assertEqual(destination.read_bytes().startswith(b"\x89PNG"), success)
            if not success:
                self.assertEqual(destination.read_bytes(), b"previous")
            self.assertFalse((work / "frame.png.new").exists())

    def test_packager_rejects_unpinned_bytes(self):
        spec = importlib.util.spec_from_file_location("builder", ROOT / "scripts/build_client.py")
        builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(builder)
        with self.assertRaises(ValueError):
            builder.build(b"fictional archive", ROOT / "build/never.zip")


if __name__ == "__main__":
    unittest.main()
