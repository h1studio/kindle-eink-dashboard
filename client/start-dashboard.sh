#!/bin/sh
# KUAL starts extensions in its own directory, not the dashboard directory.
set -eu
DIR=$(dirname "$0")
if ps | grep '[d]ash.sh' >/dev/null 2>&1; then
    echo "Dashboard is already running."
    exit 0
fi
mkdir -p "$DIR/logs"
CHECK="$DIR/startup-check.png"
if ! "$DIR/local/fetch-dashboard.sh" "$CHECK" >>"$DIR/logs/startup.log" 2>&1; then
    echo "Startup cancelled; normal Kindle interface kept active." >>"$DIR/logs/startup.log"
    if [ -x /usr/sbin/eips ]; then
        /usr/sbin/eips 0 2 "Dashboard: image check failed" || :
    fi
    exit 1
fi
rm -f "$CHECK"
exec "$DIR/start.sh"
