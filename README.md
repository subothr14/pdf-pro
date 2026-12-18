# pdf-pro

An agent skill that turns Markdown (or invoice JSON) into professional, print-ready PDFs
with one command and very few tokens. The agent writes content only; the script handles layout.

Templates: report (cover, contents, page-per-section), proposal, letter, invoice.

## Install (one command)

macOS / Linux:
```
curl -fsSL https://pdf-pro.setabyte.com/install.sh | bash
```
Windows (PowerShell):
```
irm https://pdf-pro.setabyte.com/install.ps1 | iex
```
That is all. The installer:
1. Copies pdf-pro into every agent it finds: `~/.agents/skills` (Codex, Cursor, Gemini CLI, GitHub Copilot, OpenCode, Windsurf and 40+ more), `~/.claude/skills` (Claude Code), `~/.gemini/config/skills` (Antigravity), and updates older copies.
2. Runs `scripts/setup.py`: a private Python environment with the pinned `requirements.txt` (your other packages are not touched).
3. If WeasyPrint's text engine (Pango) is missing, asks once and installs it: Homebrew on macOS, apt/dnf/pacman on Linux, MSYS2 on Windows (no admin rights).
4. Builds a test PDF. Restart your agent and ask: "Use pdf-pro to make a report."

Run the same command again to update. Needs Python 3.11+. Without the network-piped command: clone the repo and run `bash install.sh` or `.\install.ps1`. GitHub fallback URLs: `https://raw.githubusercontent.com/subothr14/pdf-pro/main/install.sh` and `.../install.ps1`.

Other ways:
- Skills CLI (any agent): `npx skills add subothr14/pdf-pro -g` then, once, `python <skill folder>/scripts/setup.py`.
- Claude Code plugin: `/plugin marketplace add subothr14/pdf-pro` then `/plugin install pdf-pro@pdf-pro`.
- Manual: copy this folder to `<skills folder>/pdf-pro` and run `python scripts/setup.py`.

Check: `python scripts/setup.py --check`. Uninstall: delete the `pdf-pro` skill folders above and the private environment (`%LOCALAPPDATA%\pdf-pro` on Windows, `~/.local/share/pdf-pro` elsewhere); `C:\msys64` too if pdf-pro installed it (it holds a `.pdf-pro-installed` file).

## Use it with an agent
Ask in plain language and name the skill if the agent does not pick it up:
- "Use pdf-pro to make a report on Q4 results with a contents page."
- "Make a proposal PDF for a 3-page website project."
- "Create an invoice PDF from this JSON."
- "Write a formal letter as a PDF."

The agent writes a Markdown (or JSON) file, runs the script, and returns the PDF.

## Use it from the command line
```
python scripts/make_pdf.py INPUT.md -o OUTPUT.pdf
python scripts/make_pdf.py examples/report.md -o report.pdf
python scripts/make_pdf.py examples/letter.md -o letter.pdf
python scripts/make_pdf.py examples/invoice.json -o invoice.pdf
```
Prints one line, for example `OK report.pdf pages=4 size=54KB`.

Options: `--template report|proposal|letter` (overrides the file), `--accent "#1f3a5f"`, `--keep-html` (also save the HTML, for debugging).

## Markdown format
Optional front matter, then normal Markdown (headings, lists, tables, quotes, local images).
```
---
template: report        # report | proposal | letter
title: Q4 Performance Report
subtitle: October - December 2026
author: Alex Morgan
org: Example Co
date: 15 December 2026  # default: today
toc: true               # contents page (report, proposal)
cover: true             # false = no cover page
accent: "#1f3a5f"       # hex colour only
page: A4                # A4 | Letter
---
# First section
```
- **report:** cover, optional contents, each `#` heading starts a new page.
- **proposal:** cover, sections flow continuously.
- **letter:** letterhead, no cover. Extra keys: `address`, `to`, `subject`, `sign` (use `|` for line breaks).
- **invoice:** a `.json` file. Totals and tax are calculated by the script. Schema: `references/invoice.md`.
- Images must sit next to the Markdown file (or below it). Remote images are blocked.

## Troubleshooting
- `WeasyPrint is not available` or Pango missing: run `python scripts/setup.py --system`.
- `blocked: ...` or a missing image: use a local image path, in the same folder as your Markdown file.
- The agent can't find the script: it should run `<skill folder>/scripts/make_pdf.py`. Check that the folder is named `pdf-pro` and holds `SKILL.md` directly.
- Fonts look different: the CSS uses Inter if installed, otherwise Segoe UI, Helvetica Neue or Arial.

## Security
Making PDFs is offline: no network requests, no data collected. Only installing touches the network (see SECURITY.md).
Images and fonts load only from the input file's folder or `data:` URIs; remote URLs and other files are blocked.
Active HTML tags are stripped, inputs and outputs are validated, and dependencies are pinned.
Details and how to report a problem: [SECURITY.md](SECURITY.md). Treat Markdown from untrusted sources as untrusted input.

## Third-party software and trademarks
Not bundled, installed separately by the user: WeasyPrint (BSD-3-Clause) and Python-Markdown (BSD-3-Clause).
Fonts are referenced by name only and none are distributed. Product names (Claude Code, Cursor, Codex)
belong to their owners; this project is independent and not affiliated with or endorsed by them.
No data is collected or sent anywhere.

## License

MIT, see [LICENSE](LICENSE).

## Authors

Open-source project by Suboth Ragunathan and SetaByte.
Contact: suboth@setabyte.com
