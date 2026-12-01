#!/bin/sh
# Atomic image download; never replace the previous frame after failure.
set -eu
HERE=$(dirname "$0")
CLIENT="$HERE/../xh"
[ "$#" -eq 1 ] || { echo "Expected a destination PNG path." >&2; exit 1; }
[ -r "$HERE/dashboard.env" ] || { echo "Missing local/dashboard.env." >&2; exit 1; }
. "$HERE/dashboard.env"
: "${IMAGE_URL:?Configure IMAGE_URL}"
DASHBOARD_TOKEN=${DASHBOARD_TOKEN:-}
case "$IMAGE_URL" in
    https://*) ;;
    *) echo "Use an HTTPS image endpoint." >&2; exit 1 ;;
esac
case "$IMAGE_URL" in
    *token=*|*password=*|*'@'*)
        echo "Use header authentication, not credentials in the URL." >&2
        exit 1 ;;
esac
[ -x "$CLIENT" ] || { echo "Missing xh; install the complete runtime package." >&2; exit 1; }
TMP="$1.new"
ERRORS="$TMP.error"
trap 'rm -f "$TMP" "$ERRORS"' EXIT HUP INT TERM
WIFI_CONTROL=false
if command -v lipc-set-prop >/dev/null 2>&1; then
    WIFI_CONTROL=true
    lipc-set-prop -i com.lab126.wifid enable 1 >/dev/null 2>&1 || :
    sleep 5
fi
download() {
    # Never enable shell tracing or log the command: it may carry a token header.
    if [ -n "$DASHBOARD_TOKEN" ]; then
        "$CLIENT" --check-status --timeout=30 -d -q -o "$TMP" get "$IMAGE_URL" \
            "X-Dashboard-Token:$DASHBOARD_TOKEN" 2>"$ERRORS"
    else
        "$CLIENT" --check-status --timeout=30 -d -q -o "$TMP" get "$IMAGE_URL" 2>"$ERRORS"
    fi
}
DOWNLOADED=false
if download; then
    DOWNLOADED=true
elif [ "$WIFI_CONTROL" = true ] &&
    grep -qi 'dns error\|failed to lookup\|error trying to connect\|timed out\|network.*unreachable' "$ERRORS"; then
    echo "Network unavailable; reconnecting saved Wi-Fi and retrying once." >&2
    lipc-set-prop -i com.lab126.wifid enable 0 >/dev/null 2>&1 || :
    sleep 2
    lipc-set-prop -i com.lab126.wifid enable 1 >/dev/null 2>&1 || :
    sleep 5
    if download; then DOWNLOADED=true; fi
fi
if [ "$DOWNLOADED" != true ]; then
    # Downloader error text may contain a URL/header; do not copy it to logs.
    echo "Image download failed; retaining previous frame." >&2
    exit 1
fi
# Stock Kindle 4 BusyBox has no od and dirname does not support GNU --.
FIRST=
SECOND=
if ! { IFS= read -r FIRST && IFS= read -r SECOND; } < "$TMP" ||
    [ "$FIRST" != "$(printf '\211PNG\r')" ] ||
    [ "$SECOND" != "$(printf '\032')" ]; then
    echo "Response was not a PNG; retaining previous frame." >&2
    exit 1
fi
mv -f "$TMP" "$1"
