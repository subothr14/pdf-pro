# Security policy

## Design
- Offline: the script makes no network requests and runs no external programs.
- Images and fonts load only from the input file's folder, or from `data:` URIs.
- Script, style, iframe, object, embed, link, meta, base, form, svg and math tags are removed from Markdown input.
- The accent colour is validated as a hex colour. Input must be .md or .json and at most 2 MB.
- Output must end in `.pdf`, and a file that is not a PDF is never overwritten.
- Dependencies are pinned in `requirements.txt` and checked weekly by Dependabot.
- No credentials, telemetry or data collection.

## Reporting a vulnerability
Email suboth@setabyte.com with steps to reproduce. Please do not open a public issue for security problems.
Expect a reply within 7 days.
