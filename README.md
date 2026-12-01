# Kindle e-ink dashboard

Turn a jailbroken Kindle into a low-power, glance-only dashboard. A KUAL
launcher fetches a server-rendered grayscale PNG, displays it with
[pascalw/kindle-dash](https://github.com/pascalw/kindle-dash), and sleeps
between refreshes. No browser, JavaScript framework, external data service,
or subscription is required.

The small PHP renderer accepts a local JSON file containing a title, large
metrics, labels, a small table and an update time. It does not collect data:
your own process writes the JSON. All examples and screenshots here are
fictional household sensor data.

## Sample screenshot

![Fictional household sensor dashboard, Kindle 4](docs/sample-k4.png)

[Paperwhite 2 sample](docs/sample-pw2.png) ·
[Paperwhite 3 sample](docs/sample-pw3.png)

## Devices and output

| Parameter | Target size | Status |
|---|---|---|
| `k4` | 600 × 800 | Kindle 4 non-touch client lineage tested on firmware 4.1.4 |
| `pw2` | 758 × 1024 | Renderer size tested automatically; device installation not verified |
| `pw3` | 1072 × 1448 | Renderer size tested automatically; device installation not verified |

This generic release is software-tested, not newly hardware-certified.
The setup package is for **Kindle 4 only**. Do not install Kindle 4 jailbreak
or launcher packages on a different model. The renderer can serve other
clients using the listed sizes.

PNG output is native **8-bit grayscale**, without transparency. Light and
dark themes are supported. An optional `bottom_blank_px` JSON field reserves
a white band on a damaged screen (default zero).

## Quick start: renderer

Requirements: PHP 8.1+ with GD (PNG support), Python 3.10+ for packaging/tests,
and an HTTPS-capable web host for device use. No Composer packages or fonts
need to be downloaded; the renderer uses GD's built-in bitmap fonts.
Its text repertoire is printable ASCII, deliberately validated.

```sh
php -S 127.0.0.1:8080 -t server/public
# Open http://127.0.0.1:8080/demo.php?device=k4
python3 scripts/render_samples.py
python3 -m unittest discover -s tests -v
```

In production set the web document root to **`server/public` only**. Keep
`src`, `sample.json`, and your own data files outside the public directory.
Use your web server's PHP configuration to set:

| Environment variable | Purpose |
|---|---|
| `DASHBOARD_DATA_FILE` | Absolute path to your private JSON; defaults to bundled sample |
| `DASHBOARD_TOKEN` | Optional shared token; if unset or empty, `image.php` is public |

The application does not load `.env` files. Set variables through your
hosting configuration, never in committed PHP. For sensitive data, use
HTTPS **and** a strong token.

Routes:
- `demo.php?device=k4&theme=light` — always public, always fake bundled data.
- `image.php?device=k4&theme=dark` — your configured data, optionally protected.

With protection enabled, send `X-Dashboard-Token` as an HTTP header. The Kindle
client supports this header; do not put tokens in URL query strings.
Only GET and HEAD are accepted. Invalid device/theme or malformed data returns
an error, never an invented reading. Requests cannot choose a file path or URL.

## JSON schema

See [`server/sample.json`](server/sample.json). Maximum: four metrics,
three table columns, six table rows. Text is length-limited to fit all sizes.
Unknown keys are rejected. Values are display strings, not calculations.
Write data atomically (temporary file followed by rename).

```json
{
  "title": "HOME SENSORS",
  "updated_at": "14:32 UTC",
  "metrics": [
    {"label": "TEMPERATURE", "value": "21.4 C", "detail": "Living room"}
  ],
  "table": {
    "headers": ["ROOM", "TEMP", "STATE"],
    "rows": [["Kitchen", "20.8 C", "OK"]]
  },
  "footer": "Illustrative readings"
}
```

## Kindle setup

1. Follow [SETUP](client/SETUP.md) for model-specific prerequisites.
2. Run `python3 scripts/build_client.py`. It verifies the pinned upstream
   archive checksum before packaging. Network access is required only here.
3. Extract `build/Kindle-Eink-Dashboard.zip` and copy the documented folders
   to the Kindle. Do not overwrite a previous installation without backing up
   its local configuration.
4. Copy `dashboard/local/dashboard.env.example` to `dashboard.env` on the
   device. Replace the example URL with your renderer's HTTPS URL.
5. Eject USB, connect Wi-Fi, then open KUAL → E-ink dashboard → Start dashboard.

Refresh defaults to **every two minutes** with a full clearing refresh.
The device sleeps between scheduled downloads; leaving Wi-Fi available and
using frequent refreshes still consumes battery. This is not boot autostart.
After restart launch it again. See [powered refresh](client/POWERED-REFRESH.md)
and [Wi-Fi recovery](client/WIFI-RECOVERY.md).

## Tests, packaging and privacy

```sh
python3 -m unittest discover -s tests -v
python3 scripts/scan_export.py
gitleaks dir . --redact --no-banner
python3 scripts/build_client.py
```

The bundled scan rejects credential patterns and high-entropy credential
assignments, checks text and Git history for private-source fingerprints,
and enforces an explicit export file allowlist. It does not replace an
independent secret scanner or guarantee that future edits contain no secrets.
Only sample screenshots belong in `docs/`. Real `.env` files, tokens, local
data, build output, logs and caches are ignored.

## Credits and license

Original generic renderer, client adaptations and documentation:
**H1Studio Pte. Ltd.**, MIT; see [LICENSE](LICENSE).

Device display, sleep/wake loop, modern HTTPS downloader and related runtime:
**[pascalw/kindle-dash](https://github.com/pascalw/kindle-dash)** and its
contributors. The packaging script pins `v1.0.0-beta.4`, verifies its SHA-256,
and preserves the upstream LICENSE and third-party notices found in the
archive. The upstream runtime is downloaded at build time, not committed here.
Bundled upstream components retain their own licenses; our MIT license does
not relicense those components. Jailbreak, KUAL and firmware packages are
not bundled.
