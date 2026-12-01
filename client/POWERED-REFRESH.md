# Powered display and clearing refresh

The supplied `local/env.sh` uses:

```sh
export REFRESH_SCHEDULE="*/2 * * * *"
export TIMEZONE="UTC"
export FULL_DISPLAY_REFRESH_RATE=1
```

This requests an image every two minutes, all week, and a full clearing flash
on every scheduled refresh to reduce ghosting. Sleep/wake is handled by the
upstream runtime. The data producer can update at a different interval.

For a slower schedule, change the cron expression, for example `*/10 * * * *`.
Keep sensible battery protection; do not make the device always awake just
to refresh more often. Frequent Wi-Fi wake-ups use energy even on a static
e-ink display.

To update the client: restart to restore the normal interface, connect USB,
back up local configuration, copy the changed files, eject, then launch KUAL
again. Website publication cannot install scripts on the physical device.

USB attachment alone does not prove charging. Check the device's charge
indicator, cable and power source. Never bypass low-battery safeguards to
work around an unexplained frozen screen.
