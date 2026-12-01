# Security and publication

- Serve only `server/public` as the web root.
- Use HTTPS. The optional shared token is sent in `X-Dashboard-Token`,
  not a query string. Keep the real token in hosting environment variables
  and the private device configuration, never in source control.
- An unset/empty server token intentionally makes the image endpoint public.
  The demo is always public and always uses fictional bundled sample data.
- Do not supply untrusted filesystem paths through environment configuration.
  HTTP requests cannot select a data file or trigger a network fetch.
- The renderer accepts a small validated text-only JSON schema. It does not
  evaluate expressions, execute shell commands or load remote images/fonts.
- Private files, runtime logs, caches and local data are not package inputs.
  The builder uses an explicit client file list, not a recursive folder copy.
- The device wrapper does not print raw downloader errors, URLs or headers.
  The underlying runtime and your hosting access logs need their own review
  before sharing. Do not run the client with shell tracing.
- Only model-compatible jailbreak tools should be used. This project does
  not ship firmware modifications or promise battery/network reliability.
- Run the export checker and an independent secret scanner before each push.
  Check all Git history and compare committed screenshots against regenerated
  samples. Never publish a working directory by blindly adding every file.

Report suspected sensitive-data exposure privately to the repository owner,
not in a public issue containing the data. For ordinary bugs, use an issue
with the fictional sample and no private configuration.
