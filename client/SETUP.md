# Kindle 4 setup

These client instructions target a **Kindle 4 non-touch, firmware 4.1.4**.
Other Kindle models need their own compatible jailbreak, launcher and runtime.
Do not install Kindle 4 firmware or jailbreak packages on a Paperwhite.

## Prerequisites

1. Charge the device and back up its USB drive. Do not use a swollen or
   overheating battery. Do not factory-reset or downgrade for this project.
2. Consult the current model-specific instructions at
   [MobileRead Kindle 4 hacking](https://wiki.mobileread.com/wiki/Kindle4NTHacking).
3. Install the appropriate jailbreak, MKK and KUAL from their original sources.
   These packages are not included here. Jailbreaking can damage a device or
   cause data loss. A KUAL certificate error may require the appropriate
   developer-keystore update and a correct device date, not a new jailbreak.
4. Confirm that KUAL opens before installing this dashboard.

## Build and copy

1. On your computer, run `python3 scripts/build_client.py`.
2. Extract `build/Kindle-Eink-Dashboard.zip` once. Do not extract the upstream
   runtime's internal files separately.
3. Restart the Kindle to restore its normal interface, then connect USB.
4. At the top level of the Kindle drive (beside `documents`), copy:
   - `dashboard/` → `/mnt/us/dashboard/`
   - `extensions/einkdashboard/` → `/mnt/us/extensions/einkdashboard/`
5. Ensure both `config.xml` **and** `menu.json` are in that extension folder.
   Avoid an extra nested `einkdashboard/einkdashboard` directory.
6. Copy `dashboard/local/dashboard.env.example` to
   `dashboard/local/dashboard.env`. Set your own HTTPS PNG URL.
   If your endpoint uses `DASHBOARD_TOKEN`, set the same value privately here.
   The client sends it in the `X-Dashboard-Token` header.
7. Edit with a plain-text editor using straight quotes and Unix line endings.
   On a Mac, Finder folder replacement can delete omitted files. Back up an
   existing installation and copy complete folders into a new empty location;
   do not erase its private configuration or logs.
8. Eject the drive, unplug USB, enable Wi-Fi, then open KUAL → E-ink dashboard
   → Start dashboard.

The first image is checked **before** stopping the normal interface. The
screen then updates every two minutes. This uses the native display runtime,
not the old browser or a screensaver-only patch. The bundled modern `xh`
client supports HTTPS; do not disable your web host's HTTPS protection.

## Stop and recover

Use the stop script over an existing USB SSH setup if available. When the
normal interface is stopped, KUAL and USB drive mode may be unavailable;
hold the power button to restart, then reconnect USB. Start again manually
from KUAL after every reboot. This package does not install boot autostart.

Check `dashboard/logs/startup.log` and `dashboard/logs/dash.log` locally.
Do not publish logs or private configuration. A frozen image can mean a
network problem rather than a failed timer: the last good frame is retained.

For other devices, reuse the PHP renderer with a model-compatible client.
Only the three image geometries are automatically tested here.
