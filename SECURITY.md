# Security policy

## Design
- Offline: `make_pdf.py` makes no network requests and runs no external programs. Only `scripts/setup.py` touches the network, via pip, and only for the pinned packages in `requirements.txt`.
- Images, fonts and stylesheets load only from the input file's folder (by file type), or from `data:` URIs. All remote and other local files are refused.
- Raw HTML is disabled in the Markdown parser (shown as plain text), and script, style, iframe, object, embed, link, meta, base, form, svg and math tags are also stripped. Links other than http(s), mailto and in-page anchors are removed.
- Titles and metadata are escaped for HTML and CSS. The accent colour is validated as a hex colour. Invoice JSON is type-checked (numbers finite, at most 1000 items). Input must be UTF-8 .md or .json and at most 2 MB.
- Output must end in `.pdf`; a file that is not a PDF is never overwritten, and `--keep-html` never overwrites an existing file.
- Dependencies are pinned in `requirements.txt` and checked weekly by Dependabot.
- No credentials, telemetry or data collection.

## Reporting a vulnerability
Email suboth@setabyte.com with steps to reproduce. Please do not open a public issue for security problems.
Expect a reply within 7 days.
