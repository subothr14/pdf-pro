# pdf-pro

An agent skill that turns Markdown (or invoice JSON) into professional, print-ready PDFs
with one command and very few tokens. The agent writes content only; the script handles layout.

Templates: report (cover, contents, page-per-section), proposal, letter, invoice.

## Requirements
- Python 3.11 or newer
- One command installs everything: `python scripts/setup.py` (WeasyPrint and Markdown, pinned versions from `requirements.txt`, nothing else). Agents run it automatically if WeasyPrint is missing.
- Check only: `python scripts/setup.py --check`
- System libraries: Windows needs the GTK3 runtime, macOS `brew install pango`, Linux `sudo apt install libpango-1.0-0 libpangoft2-1.0-0`. `setup.py` prints the right line if they are missing.

## Install the skill
Copy the `pdf-pro` folder into your agent's global skills folder so the result is `<skills folder>/pdf-pro/SKILL.md`.

| Agent | Global skills folder |
|---|---|
| Claude Code | `~/.claude/skills/` |
| Codex | `~/.agents/skills/` |
| Cursor | `~/.cursor/skills/` |
| Gemini CLI | `~/.gemini/skills/` |
| GitHub Copilot | `~/.copilot/skills/` |
| Antigravity | `~/.gemini/antigravity/skills/` |

Windows PowerShell example (Cursor):
```
mkdir $HOME\.cursor\skills -Force
Copy-Item .\pdf-pro $HOME\.cursor\skills\pdf-pro -Recurse
```
macOS / Linux example (Claude Code):
```
mkdir -p ~/.claude/skills && cp -r pdf-pro ~/.claude/skills/
```
Restart the agent afterwards. For one project only, use that project's skills folder instead (for example `.claude/skills/`).

Or, once the repo is public on GitHub, with the skills CLI:
```
npx skills add <github-user>/<repo> -a claude-code
```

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
- `WeasyPrint is not available`: run `pip install -r requirements.txt`. On Windows, install the GTK runtime too.
- `blocked: ...` or a missing image: use a local image path, in the same folder as your Markdown file.
- The agent can't find the script: it should run `<skill folder>/scripts/make_pdf.py`. Check that the folder is named `pdf-pro` and holds `SKILL.md` directly.
- Fonts look different: the CSS uses Inter if installed, otherwise Segoe UI, Helvetica Neue or Arial.

## Security
Offline by default: no network requests, no external programs, no data collected.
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
