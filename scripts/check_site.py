#!/usr/bin/env python3
"""Static checks for the portfolio site (stdlib only, no dependencies).

What it verifies:
  1. Every HTML file parses with balanced, properly nested tags.
  2. Every internal link (href/src/srcset) resolves to a real file in this repo.
  3. Every internal anchor (#id) points to an id that exists on the target page.
  4. No absolute paths ("/assets/...") or site-absolute URLs are used for
     internal resources — the site is served from /Portfolio/, so every
     internal path must be relative.
  5. With --external: outbound https links are requested too (best effort,
     failures are reported as warnings and do not fail the build).

Usage:  python scripts/check_site.py [--external]
Exit 0 = all internal checks pass.
"""
import sys
import pathlib
import html.parser
import urllib.request
import urllib.error
from urllib.parse import urljoin, urlparse, unquote

VOID_ELEMENTS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
}

REF_ATTRS = {"href", "src", "srcset"}
SKIP_SCHEMES = ("mailto:", "tel:")

ROOT = pathlib.Path(__file__).resolve().parent.parent
EXTERNAL = "--external" in sys.argv

errors: list[str] = []
warnings: list[str] = []


class Page(html.parser.HTMLParser):
    """Collects ids, resource refs and tag-balance problems for one file."""

    def __init__(self, rel_path: str):
        super().__init__(convert_charrefs=True)
        self.rel_path = rel_path
        self.ids: set[str] = set()
        self.refs: list[tuple[str, str]] = []   # (tag, url)
        self.stack: list[str] = []
        self.problems: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag not in VOID_ELEMENTS:
            self.stack.append(tag)
        for name, value in attrs:
            if value is None:
                continue
            if name == "id":
                if value in self.ids:
                    self.problems.append(f'duplicate id "{value}"')
                self.ids.add(value)
            elif name in REF_ATTRS and value.strip():
                for candidate in self._split_srcset(value, name):
                    self.refs.append((tag, candidate))

    def handle_endtag(self, tag):
        if tag in VOID_ELEMENTS:
            return
        if not self.stack:
            self.problems.append(f"closing </{tag}> with empty stack")
            return
        if self.stack[-1] == tag:
            self.stack.pop()
        elif tag in self.stack:
            self.problems.append(
                f"bad nesting: </{tag}> but open stack is {self.stack[-4:]}")
            while self.stack and self.stack[-1] != tag:
                self.stack.pop()
            if self.stack:
                self.stack.pop()
        else:
            self.problems.append(f'stray closing </{tag}>')

    @staticmethod
    def _split_srcset(value: str, attr: str):
        if attr != "srcset":
            return [value.strip()]
        out = []
        for candidate in value.split(","):
            url = candidate.strip().split()[0] if candidate.strip() else ""
            if url:
                out.append(url)
        return out


def rel_html_files() -> list[pathlib.Path]:
    skip_dirs = {".git", ".github", "scripts", "node_modules"}
    return sorted(p for p in ROOT.rglob("*.html")
                  if not (set(p.parts) & skip_dirs))


def load_page(path: pathlib.Path, cache: dict) -> Page:
    rel = path.relative_to(ROOT).as_posix()
    if rel not in cache:
        page = Page(rel)
        page.feed(path.read_text(encoding="utf-8"))
        for leftover in page.stack:
            page.problems.append(f"unclosed <{leftover}>")
        cache[rel] = page
    return cache[rel]


def check_internal_link(page_rel: str, url: str, cache: dict,
                        target_html: dict) -> str | None:
    """Return an error message, or None if the link is fine."""
    if url.startswith(SKIP_SCHEMES) or url.startswith("data:"):
        return None
    if url.startswith("//"):
        return f'protocol-relative URL "{url}" — make the scheme explicit'
    if url.startswith("/"):
        return (f'absolute internal path "{url}" breaks under /Portfolio/ '
                f"— use a relative path")
    if url.lower().startswith("http://") or url.lower().startswith("https://"):
        parsed = urlparse(url)
        if parsed.hostname == "femboygamertechguy.github.io":
            return f'hard-coded site URL "{url}" — use a relative path'
        return None  # external, handled separately

    parsed = urlparse(url)
    fragment = parsed.fragment
    if not parsed.path:
        # fragment-only link, stays on this page
        if fragment and fragment not in load_page(ROOT / page_rel, cache).ids:
            return f'#{fragment} does not exist on {page_rel}'
        return None

    path = unquote(parsed.path)
    target = (ROOT / page_rel).parent / path
    target = target.resolve()
    try:
        target.relative_to(ROOT)
    except ValueError:
        return f'"{url}" escapes the site root'

    if not target.exists():
        return f'"{url}" on {page_rel} -> missing file "{path}"'

    if fragment and target.suffix == ".html":
        target_rel = target.relative_to(ROOT).as_posix()
        target_html.setdefault(target_rel, 0)
        if fragment not in load_page(target, cache).ids:
            return f'"{url}" on {page_rel} -> no id "{fragment}" in {target_rel}'
    return None


def fetch_external(url: str) -> int | None:
    req = urllib.request.Request(url, method="HEAD", headers={
        "User-Agent": "Mozilla/5.0 (portfolio link check)"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status
    except urllib.error.HTTPError as e:
        if e.code in (405, 501):  # HEAD refused -> try GET
            try:
                req2 = urllib.request.Request(url, headers={
                    "User-Agent": "Mozilla/5.0 (portfolio link check)"})
                with urllib.request.urlopen(req2, timeout=15) as r2:
                    return r2.status
            except urllib.error.HTTPError as e2:
                return e2.code
            except Exception:
                return None
        return e.code
    except Exception:
        return None


def main() -> int:
    pages = rel_html_files()
    if not pages:
        print("ERROR: no HTML files found under", ROOT)
        return 1
    cache: dict[str, Page] = {}
    external_urls: set[str] = set()

    for path in pages:
        page = load_page(path, cache)
        for problem in page.problems:
            errors.append(f"{page.rel_path}: {problem}")
        for tag, url in page.refs:
            problem = check_internal_link(page.rel_path, url, cache, {})
            if problem:
                errors.append(f"{page.rel_path} <{tag}>: {problem}")
            elif url.lower().startswith(("http://", "https://")):
                external_urls.add(url)

    print(f"checked {len(pages)} HTML pages "
          f"({', '.join(p.relative_to(ROOT).as_posix() for p in pages)})")
    for e in errors:
        print("ERROR:", e)
    for w in warnings:
        print("WARN:", w)

    if EXTERNAL and external_urls:
        print(f"\nchecking {len(external_urls)} external link(s) (best effort)...")
        for url in sorted(external_urls):
            status = fetch_external(url)
            if status is None:
                warnings.append(f"external link unreachable: {url}")
                print("WARN unreachable:", url)
            elif status >= 400:
                warnings.append(f"external link HTTP {status}: {url}")
                print(f"WARN HTTP {status}:", url)
            else:
                print(f"ok {status}:", url)

    print(f"\nresult: {len(errors)} error(s), {len(warnings)} warning(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
