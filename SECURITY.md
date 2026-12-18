# Security policy

## Design
- Offline: `make_pdf.py` makes no network requests. The only program it starts is pdf-pro's own private Python (made by setup.py), to run itself.
- Network use is limited to install time: `install.sh` / `install.ps1` download this repository from GitHub; `scripts/setup.py` runs pip for the pinned packages in `requirements.txt` into a private virtual environment. Only with `--system` does it install Pango (Homebrew, your Linux package manager with sudo, or the official MSYS2 base archive from github.com/msys2 into `C:\msys64`).
- The installers only write to the agents' skills folders (`~/.agents/skills`, `~/.claude/skills`, `~/.gemini/config/skills`, and folders that already hold pdf-pro), never replace a folder that is not pdf-pro, and ask before installing system libraries.
- Images, fonts and stylesheets load only from the input file's folder (by file type), or from `data:` URIs. All remote and other local files are refused.
- Raw HTML is disabled in the Markdown parser (shown as plain text), and script, style, iframe, object, embed, link, meta, base, form, svg and math tags are also stripped. Links other than http(s), mailto and in-page anchors are removed.
- Titles and metadata are escaped for HTML and CSS. The accent colour is validated as a hex colour. Invoice JSON is type-checked (numbers finite, at most 1000 items). Input must be UTF-8 .md or .json and at most 2 MB.
- Output must end in `.pdf`; a file that is not a PDF is never overwritten, and `--keep-html` never overwrites an existing file.
- Dependencies are pinned in `requirements.txt` and checked weekly by Dependabot.
- No credentials, telemetry or data collection.

## Reporting a vulnerability
Email suboth@setabyte.com with steps to reproduce. Please do not open a public issue for security problems.
Expect a reply within 7 days.
