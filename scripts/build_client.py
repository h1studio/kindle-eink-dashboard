#!/usr/bin/env python3
"""Package only the generic client and a checksum-verified upstream runtime."""
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import tarfile
import urllib.request
import zipfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
URL = "https://github.com/pascalw/kindle-dash/releases/download/v1.0.0-beta.4/kindle-dash-v1.0.0-beta.4.tgz"
SHA256 = "3bdf2626dd94bc9636e54ae159f193379aea257a4c39f4b3a91d5f395fa76889"
LICENSE_SHA256 = "835b4d40cea14ed732ae55e2636d4b4de33d3e54f472e9c106a24e0b5c016c5e"
CLIENT_FILES = (
    "KUAL/config.xml", "KUAL/menu.json", "start-dashboard.sh", "stop-dashboard.sh",
    "local/env.sh", "local/fetch-dashboard.sh", "local/dashboard.env.example",
    "SETUP.md", "POWERED-REFRESH.md", "WIFI-RECOVERY.md",
)


def build(data, destination):
    if len(data) > 10_000_000 or hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError("Upstream runtime checksum mismatch.")
    # Pin the license to the same tag; keep any bundled notices as well.
    license_url = "https://raw.githubusercontent.com/pascalw/kindle-dash/v1.0.0-beta.4/LICENSE"
    with urllib.request.urlopen(license_url, timeout=30) as response:
        license_data = response.read(65536)
    if hashlib.sha256(license_data).hexdigest() != LICENSE_SHA256:
        raise ValueError("Unexpected upstream license; review before packaging.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as z:
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
            for member in archive.getmembers():
                raw = member.name
                name = str(PurePosixPath(raw))
                if raw.startswith("/") or ".." in PurePosixPath(raw).parts or "\\" in raw:
                    raise ValueError("Unsafe upstream archive member.")
                if not member.isfile() or name in {"local/env.sh", "local/fetch-dashboard.sh"}:
                    continue
                if member.size > 20_000_000:
                    raise ValueError("Oversized upstream archive member.")
                entry = zipfile.ZipInfo("dashboard/" + name)
                entry.external_attr = (0o100755 if member.mode & 0o111 else 0o100644) << 16
                z.writestr(entry, archive.extractfile(member).read())
        for relative in CLIENT_FILES:
            source = ROOT / "client" / relative
            if source.is_symlink():
                raise ValueError("Client source must not be a symlink.")
            target = ("extensions/einkdashboard/" + relative[5:]
                      if relative.startswith("KUAL/") else "dashboard/" + relative)
            entry = zipfile.ZipInfo(target)
            entry.external_attr = (0o100755 if relative.endswith(".sh") else 0o100644) << 16
            z.writestr(entry, source.read_bytes())
        z.writestr("KINDLE-DASH-LICENSE.txt", license_data)
        z.writestr("LICENSE.txt", (ROOT / "LICENSE").read_bytes())
    with zipfile.ZipFile(destination) as z:
        manifest = ET.fromstring(z.read("extensions/einkdashboard/config.xml"))
        assert manifest.find("./menus/menu").text.strip() == "menu.json"
        menu = json.loads(z.read("extensions/einkdashboard/menu.json"))
        assert len(menu["items"]) == 2
        assert "dashboard/start.sh" in z.namelist()
        assert "dashboard/stop.sh" in z.namelist()
        assert not any(n.endswith(".env") for n in z.namelist())
    return destination


if __name__ == "__main__":
    with urllib.request.urlopen(URL, timeout=60) as response:
        content = response.read(10_000_001)
    result = build(content, ROOT / "build" / "Kindle-Eink-Dashboard.zip")
    print("Built", result.relative_to(ROOT), "- pinned runtime, no private configuration.")
