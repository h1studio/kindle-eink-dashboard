# Wi-Fi recovery

The fetch script enables the saved Wi-Fi connection after waking and waits
five seconds. For DNS, connection or timeout failures it toggles Wi-Fi once,
waits, and retries the download once. It never changes network credentials.

Downloads go to a temporary file and replace the current PNG only after its
signature is checked. If either attempt fails, the last good frame remains.
A screen timestamp that has not advanced is not proof that the wake timer
has stopped.

Troubleshooting:

1. Check power/charging and Wi-Fi availability.
2. Verify the configured URL in a modern browser; a protected endpoint must
   also receive its authentication header.
3. Check the renderer's data update time separately from download success.
4. Restart to restore normal USB access before editing local files.
5. Inspect local logs privately. The wrapper deliberately omits raw downloader
   errors because URLs and headers can contain private information.

Recovery is bounded to one reconnect attempt per scheduled fetch. Long-term
network reliability and battery life depend on hardware and access point;
the synthetic client tests cannot verify radio behavior on a real Kindle.
