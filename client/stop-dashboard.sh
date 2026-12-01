#!/bin/sh
# Restart with the power button if a sleeping display cannot be stopped remotely.
set -eu
DIR=$(dirname "$0")
"$DIR/stop.sh"
lipc-set-prop com.lab126.powerd preventScreenSaver 0
/etc/init.d/framework start
