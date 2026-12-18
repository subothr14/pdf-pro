#!/usr/bin/env python3
"""make_pdf.py - Markdown/JSON -> professional PDF. Prints a single status line.

Usage: make_pdf.py INPUT.(md|json) [-o OUT.pdf] [--template report|proposal|letter]
                   [--accent "#hex"] [--keep-html]
"""
import argparse
import datetime
import html
import json
import os
import re
import subprocess
import sys
import urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parent


def venv_dir():
    """pdf-pro's private Python environment, created by setup.py."""
    if os.environ.get("PDF_PRO_VENV"):
        return Path(os.environ["PDF_PRO_VENV"])
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    return base / "pdf-pro" / "venv"


def venv_python():
    py = venv_dir() / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    return py if py.is_file() else None


def prepare_libraries():
    """Let WeasyPrint find Pango where setup.py puts it, without PATH changes."""
    if os.name == "nt" and not os.environ.get("WEASYPRINT_DLL_DIRECTORIES"):
        roots = [os.environ.get("PDF_PRO_MSYS2"), r"C:\msys64"]
        dirs = [str(Path(r) / sub / "bin") for r in roots if r for sub in ("ucrt64", "mingw64")]
        dirs.append(r"C:\Program Files\GTK3-Runtime Win64\bin")
        os.environ["WEASYPRINT_DLL_DIRECTORIES"] = ";".join(d for d in dirs if os.path.isdir(d))
    elif sys.platform == "darwin":
        current = os.environ.get("DYLD_FALLBACK_LIBRARY_PATH")
        parts = current.split(":") if current else [str(Path.home() / "lib"), "/usr/local/lib", "/lib", "/usr/lib"]
        extra = [d for d in ("/opt/homebrew/lib", "/opt/local/lib") if os.path.isdir(d) and d not in parts]
        os.environ["DYLD_FALLBACK_LIBRARY_PATH"] = ":".join(extra + parts)


def run_in_private_env():
    """Re-run this script with pdf-pro's private Python when it exists and this is not it."""
    py = venv_python()
    if py is None or os.environ.get("PDF_PRO_CHILD") == "1":
        return
    try:
        if Path(sys.prefix).resolve() == py.parent.parent.resolve():
            return
        code = subprocess.call([str(py), str(Path(__file__).resolve()), *sys.argv[1:]],
                               env=dict(os.environ, PDF_PRO_CHILD="1"))
    except OSError:
        return
    sys.exit(code)
CSS_FILE = HERE.parent / "assets" / "base.css"
DEFAULT_ACCENT = "#1f3a5f"
PAGES = {"a4": "A4", "letter": "Letter"}
MAX_INPUT_BYTES = 2 * 1024 * 1024
HEX_COLOR = re.compile(r"^#[0-9a-fA-F]{3,8}$")
BLOCKED_TAGS = re.compile(
    r"<\s*/?\s*(script|iframe|object|embed|link|meta|style|base|form|svg|math)\b[^>]*>", re.I
)


def safe_accent(value):
    """Accent colour goes into CSS, so accept a hex colour only."""
    return value if value and HEX_COLOR.match(value) else DEFAULT_ACCENT


BLOCKED_BLOCKS = re.compile(r"<\s*(script|style)\b.*?<\s*/\s*\1\s*>", re.I | re.S)


def sanitize_markdown(text):
    """Defence in depth: drop script/style blocks and active HTML tags before parsing.
    Raw HTML is also disabled in the Markdown parser itself (see build_markdown)."""
    return BLOCKED_TAGS.sub("", BLOCKED_BLOCKS.sub("", text))


SAFE_LINK = re.compile(r"^(https?:|mailto:|#)", re.I)
ALLOWED_RESOURCE_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ttf", ".otf", ".woff", ".woff2", ".css"}
MAX_ITEMS = 1000


def _safe_markdown_extension():
    from markdown.extensions import Extension
    from markdown.treeprocessors import Treeprocessor

    class StripUnsafeLinks(Treeprocessor):
        def run(self, root):
            for el in root.iter():
                if el.tag == "a":
                    href = (el.get("href") or "").strip()
                    if href and not SAFE_LINK.match(href):
                        del el.attrib["href"]
                elif el.tag == "img":
                    for k in list(el.attrib):
                        if k not in ("src", "alt", "title"):
                            del el.attrib[k]

    class NoRawHtml(Extension):
        def extendMarkdown(self, md):
            md.preprocessors.deregister("html_block")
            md.inlinePatterns.deregister("html")
            md.treeprocessors.register(StripUnsafeLinks(md), "strip_unsafe_links", 5)

    return NoRawHtml()



def esc(s):
    return html.escape(str(s), quote=True)


def multiline(s):
    return "<br>".join(esc(p) for p in str(s).replace("\\n", "\n").splitlines())


def css_str(s):
    s = " ".join(str(s).split())
    s = s.replace("\\", "\\\\").replace('"', '\\"').replace("<", "\\3c ").replace("&", "\\26 ")
    return '"' + s + '"'


def today():
    return datetime.date.today().strftime("%d %B %Y").lstrip("0")


def split_front(text):
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
    meta = {}
    if m:
        for line in m.group(1).splitlines():
            if ":" in line and not line.lstrip().startswith("#"):
                k, v = line.split(":", 1)
                v = re.sub(r"\s+#.*$", "", v).strip().strip("\"'")
                meta[k.strip().lower()] = v
        text = text[m.end():]
    return meta, text


def truthy(v, default=False):
    if v is None or v == "":
        return default
    return str(v).strip().lower() in ("1", "true", "yes", "y", "on")


def page_css(meta, title, size, template=""):
    if template == "letter":
        return f"@page {{ size: {size}; @top-left {{ content: none; border: 0; }} @bottom-left {{ content: none; }} }}"
    org = meta.get("org", "")
    date = meta.get("date", today())
    left = org or meta.get("author", "")
    return f"""
@page {{ size: {size};
  @top-left {{ content: {css_str(title)}; }}
  @bottom-left {{ content: {css_str((left + '  |  ' + date) if left else date)}; }}
  @bottom-right {{ content: "Page " counter(page) " of " counter(pages); }}
}}
@page cover {{ margin: 0;
  @top-left {{ content: none; }} @bottom-left {{ content: none; }}
  @bottom-right {{ content: none; }}
}}
"""


def build_markdown(meta, body_md, template):
    import markdown

    md = markdown.Markdown(
        extensions=["tables", "fenced_code", "sane_lists", "toc", "footnotes", _safe_markdown_extension()],
        extension_configs={"toc": {"toc_depth": "1-2"}},
    )
    body = md.convert(body_md)
    title = meta.get("title") or _first_heading(body_md) or "Document"
    parts = []

    if template == "letter":
        parts.append('<header class="letterhead">')
        parts.append(f'<div class="lh-org">{esc(meta.get("org") or meta.get("author", ""))}</div>')
        if meta.get("address"):
            parts.append(f'<div class="lh-addr">{multiline(meta["address"].replace("|", chr(10)))}</div>')
        parts.append("</header>")
        parts.append(f'<p class="l-date">{esc(meta.get("date", today()))}</p>')
        if meta.get("to"):
            parts.append(f'<p class="l-to">{multiline(meta["to"].replace("|", chr(10)))}</p>')
        if meta.get("subject"):
            parts.append(f'<p class="l-subject">Re: {esc(meta["subject"])}</p>')
        parts.append(body)
        if meta.get("sign"):
            parts.append(f'<p class="l-sign">{multiline(meta["sign"].replace("|", chr(10)))}</p>')
    else:
        if truthy(meta.get("cover"), True):
            parts.append('<section class="cover"><div class="band"></div><div class="inner">')
            if meta.get("org"):
                parts.append(f'<p class="org">{esc(meta["org"])}</p>')
            parts.append(f'<h1 class="title">{esc(title)}</h1>')
            if meta.get("subtitle"):
                parts.append(f'<p class="subtitle">{esc(meta["subtitle"])}</p>')
            bits = [b for b in (meta.get("author"), meta.get("date", today())) if b]
            parts.append(f'<p class="cmeta">{esc("  |  ".join(bits))}</p>')
            parts.append("</div></section>")
        if truthy(meta.get("toc")) and md.toc.strip():
            parts.append(f'<nav class="toc"><h2 class="toc-title">Contents</h2>{md.toc}</nav>')
        parts.append(body)
    return title, "\n".join(parts)


def _first_heading(md_text):
    m = re.search(r"^#\s+(.+)$", md_text, re.M)
    return m.group(1).strip() if m else None


def _num(v, name):
    try:
        n = float(v)
    except (TypeError, ValueError):
        sys.exit(f"ERROR: invoice field '{name}' must be a number")
    if n != n or n in (float("inf"), float("-inf")):
        sys.exit(f"ERROR: invoice field '{name}' must be a finite number")
    return n


def _obj(v, name):
    if v is None:
        return {}
    if not isinstance(v, dict):
        sys.exit(f"ERROR: invoice field '{name}' must be an object")
    return v


def build_invoice(data):
    if not isinstance(data, dict):
        sys.exit("ERROR: invoice JSON must be an object")
    cur = str(data.get("currency", ""))

    def money(v):
        return esc(f"{cur} {v:,.2f}".strip())

    items = data.get("items", [])
    if not isinstance(items, list) or len(items) > MAX_ITEMS:
        sys.exit(f"ERROR: 'items' must be a list of at most {MAX_ITEMS} entries")
    rows, sub = [], 0.0
    for i, it in enumerate(items, 1):
        it = _obj(it, f"items[{i}]")
        q = _num(it.get("qty", 1), f"items[{i}].qty")
        p = _num(it.get("price", 0), f"items[{i}].price")
        amt = q * p
        sub += amt
        rows.append(
            f"<tr><td>{i}</td><td>{esc(it.get('desc', ''))}</td><td class='r'>{q:g}</td>"
            f"<td class='r'>{money(p)}</td><td class='r'>{money(amt)}</td></tr>"
        )
    disc = _num(data.get("discount", 0), "discount")
    taxable = sub - disc
    rate = _num(data.get("tax_percent", 0), "tax_percent")
    tax = taxable * rate / 100
    total = taxable + tax

    tot = [f"<tr><td>Subtotal</td><td class='r'>{money(sub)}</td></tr>"]
    if disc:
        tot.append(f"<tr><td>Discount</td><td class='r'>-{money(disc)}</td></tr>")
    if rate:
        tot.append(f"<tr><td>Tax ({rate:g}%)</td><td class='r'>{money(tax)}</td></tr>")
    tot.append(f"<tr class='grand'><td>Total due</td><td class='r'>{money(total)}</td></tr>")

    frm, to = _obj(data.get("from"), "from"), _obj(data.get("to"), "to")
    meta_rows = [("Invoice no.", data.get("number", "")), ("Issued", data.get("date", today()))]
    if data.get("due"):
        meta_rows.append(("Due", data["due"]))
    meta_html = "".join(f"<tr><td>{esc(k)}</td><td>{esc(v)}</td></tr>" for k, v in meta_rows)

    out = [
        '<header class="inv-head"><div>',
        f'<div class="inv-from-name">{esc(frm.get("name", ""))}</div>',
        f'<div class="inv-addr">{multiline(frm.get("address", ""))}</div></div>',
        f'<div class="inv-title">INVOICE<table class="inv-meta">{meta_html}</table></div></header>',
        '<section class="inv-to"><div class="label">Bill to</div>',
        f'<div class="inv-to-name">{esc(to.get("name", ""))}</div>',
        f'<div class="inv-addr">{multiline(to.get("address", ""))}</div></section>',
        '<table class="inv-items"><thead><tr><th>#</th><th>Description</th>'
        '<th class="r">Qty</th><th class="r">Unit price</th><th class="r">Amount</th></tr></thead>',
        f'<tbody>{"".join(rows)}</tbody></table>',
        f'<table class="inv-totals">{"".join(tot)}</table>',
    ]
    if data.get("payment"):
        out.append(f'<section class="inv-note"><div class="label">Payment details</div>{multiline(data["payment"])}</section>')
    if data.get("notes"):
        out.append(f'<section class="inv-note"><div class="label">Notes</div>{multiline(data["notes"])}</section>')
    title = f"Invoice {data.get('number', '')}".strip()
    return title, "\n".join(out)


def assemble(title, body, css_extra, template, accent, meta):
    css = CSS_FILE.read_text(encoding="utf-8")
    author = meta.get("author") or meta.get("org") or ""
    return (
        f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f"<title>{esc(title)}</title>"
        f'<meta name="author" content="{esc(author)}">'
        f"<style>:root{{--accent:{accent};}}\n{css}\n{css_extra}</style></head>"
        f'<body class="t-{template}">{body}</body></html>'
    )


def url_to_path(url):
    parsed = urllib.parse.urlparse(url)
    if parsed.netloc not in ("", "localhost"):
        raise ValueError("blocked: network path")
    path = urllib.parse.unquote(parsed.path)
    if re.match(r"^/[A-Za-z]:", path):  # Windows drive letter
        path = path[1:]
    return Path(path).resolve()


def make_fetcher(base_dir):
    """Offline loader: only data: URIs and files inside the input folder or this skill.
    Every remote URL (http, https, ftp, ...) and every other file is refused."""
    import weasyprint

    roots = [Path(base_dir).resolve(), HERE.parent.resolve()]

    def check(url):
        if url.startswith("data:"):
            return
        if url.startswith("file:"):
            path = url_to_path(url)
            if path.suffix.lower() not in ALLOWED_RESOURCE_EXT:
                raise ValueError("blocked: only image, font and stylesheet files are allowed")
            if any(r in path.parents for r in roots):
                return
            raise ValueError("blocked: file outside the input folder")
        raise ValueError("blocked: remote resources are not allowed")

    if hasattr(weasyprint, "URLFetcher"):  # WeasyPrint 68+

        class SafeFetcher(weasyprint.URLFetcher):
            def fetch(self, url, headers=None):
                check(url)
                return super().fetch(url, headers)

        return SafeFetcher(allowed_protocols=("file", "data"))

    from weasyprint import default_url_fetcher  # older WeasyPrint

    def fetch(url, *args, **kwargs):
        check(url)
        return default_url_fetcher(url, *args, **kwargs)

    return fetch


def render(html_text, out, base_dir):
    try:
        from weasyprint import HTML
    except (ImportError, OSError):
        sys.exit("ERROR: WeasyPrint is not available. Run: python " + str(HERE / "setup.py") +
                 "  (sets up pdf-pro's private environment with the pinned requirements.txt), then rerun.")
    doc = HTML(string=html_text, base_url=str(base_dir), url_fetcher=make_fetcher(base_dir)).render()
    try:
        doc.write_pdf(str(out), optimize_images=True, jpeg_quality=85)
    except TypeError:
        doc.write_pdf(str(out))
    return len(doc.pages)


def main():
    run_in_private_env()
    prepare_libraries()
    try:
        sys.stdout.reconfigure(errors="replace")
    except (AttributeError, ValueError):
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("-o", "--out")
    ap.add_argument("--template")
    ap.add_argument("--accent")
    ap.add_argument("--keep-html", action="store_true")
    a = ap.parse_args()

    src = Path(a.input)
    if not src.is_file():
        sys.exit(f"ERROR: {src} not found")
    if src.suffix.lower() not in (".md", ".json"):
        sys.exit("ERROR: input must be .md or .json")
    if src.stat().st_size > MAX_INPUT_BYTES:
        sys.exit("ERROR: input larger than 2 MB")
    out = Path(a.out) if a.out else src.with_suffix(".pdf")
    if out.suffix.lower() != ".pdf":
        sys.exit("ERROR: output must end with .pdf")
    if out.exists() and out.read_bytes()[:4] != b"%PDF":
        sys.exit("ERROR: refusing to overwrite a file that is not a PDF")
    try:
        text = src.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        sys.exit("ERROR: input must be UTF-8 text")

    if src.suffix.lower() == ".json":
        try:
            data = json.loads(text)
        except (json.JSONDecodeError, RecursionError) as e:
            sys.exit(f"ERROR: invalid JSON: {e}")
        if not isinstance(data, dict):
            sys.exit("ERROR: invoice JSON must be an object")
        meta, template = {"author": str(_obj(data.get("from"), "from").get("name", ""))}, "invoice"
        accent = safe_accent(a.accent or data.get("accent"))
        title, body = build_invoice(data)
        size = PAGES.get(str(data.get("page", "a4")).lower(), "A4")
    else:
        meta, md_text = split_front(text)
        template = (a.template or meta.get("template") or "report").lower()
        if template not in ("report", "proposal", "letter"):
            sys.exit(f"ERROR: unknown template '{template}' (report|proposal|letter)")
        accent = safe_accent(a.accent or meta.get("accent"))
        title, body = build_markdown(meta, sanitize_markdown(md_text), template)
        size = PAGES.get(meta.get("page", "a4").lower(), "A4")

    css_extra = page_css(meta, title, size, template) if template != "invoice" else f"@page {{ size: {size}; }}"
    html_text = assemble(title, body, css_extra, template, accent, meta)
    if a.keep_html:
        html_out = out.with_suffix(".html")
        if html_out.exists():
            sys.exit(f"ERROR: refusing to overwrite existing {html_out}")
        html_out.write_text(html_text, encoding="utf-8")

    out.parent.mkdir(parents=True, exist_ok=True)
    pages = render(html_text, out, src.resolve().parent)
    kb = out.stat().st_size // 1024
    print(f"OK {out} pages={pages} size={kb}KB")


if __name__ == "__main__":
    main()
