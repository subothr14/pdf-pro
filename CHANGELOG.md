# Changelog

## 1.1.0 (December 2026)
- One-command install: `curl -fsSL https://pdf-pro.setabyte.com/install.sh | bash` (macOS, Linux) or
  `irm https://pdf-pro.setabyte.com/install.ps1 | iex` (Windows). Installs into every agent it finds.
- Private Python environment: no more `externally-managed-environment` pip errors, and your other packages stay untouched.
- `setup.py --system` installs Pango for you: Homebrew (macOS), apt/dnf/pacman (Linux), MSYS2 (Windows, no admin rights).
- `make_pdf.py` uses the private environment automatically, so `python`, `python3` or `py` all work.
- Claude Code plugin: `/plugin marketplace add subothr14/pdf-pro`.
- Markdown 3.11.4.

## 1.0.0
- First release: report, proposal, letter and invoice templates.
