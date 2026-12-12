"""Use the published canonical URLs in navigation and in Quarto's sitemap."""

import os
import re
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit, urlunsplit
from xml.etree import ElementTree as ET


SITEMAP_NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
LANGUAGE_NAMES = {"pl": "Polski", "en": "English"}
TRANSLATION_START = "<!-- translation-link:start -->"
TRANSLATION_END = "<!-- translation-link:end -->"
QUARTO_DEFERRED_SCRIPTS = {
    "quarto-nav/quarto-nav.js",
    "quarto-listing/list.min.js",
    "quarto-listing/quarto-listing.js",
    "quarto-html/popper.min.js",
    "bootstrap/bootstrap.min.js",
}


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.html = path.read_text(encoding="utf-8")
        self.lang = ""
        self.canonical = ""
        self.publication = False
        self.translation = ""
        self.draft = False
        self.open_graph = set()
        self.tags = []
        self.line_offsets = [0] + [match.end() for match in re.finditer("\n", self.html)]
        self.feed(self.html)

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "html":
            self.lang = attributes.get("lang", "")
        elif tag == "link" and attributes.get("rel") == "canonical":
            self.canonical = attributes["href"]
        elif tag == "meta" and attributes.get("property", "").startswith("og:"):
            self.open_graph.add(attributes["property"])
        elif tag == "header" and "data-publication" in attributes:
            self.publication = True
            self.translation = attributes.get("data-translation-url", "")
        if tag in {"a", "link", "script"}:
            line, column = self.getpos()
            self.tags.append(
                (self.line_offsets[line - 1] + column, self.get_starttag_text(), tag, attributes)
            )
        if attributes.get("id") == "quarto-draft-alert":
            self.draft = True


def directory_url(url):
    if url.endswith("/index.html"):
        return url.removesuffix("index.html")
    return url


def read_sitemap(output):
    path = output / "sitemap.xml"
    tree = ET.parse(path)
    root = tree.getroot()
    pages = {}
    for entry in list(root):
        loc = entry.find(f"{{{SITEMAP_NS}}}loc")
        canonical = directory_url(loc.text)
        relative = unquote(urlsplit(canonical).path).lstrip("/")
        if canonical.endswith("/"):
            relative += "index.html"
        file = output / relative
        if canonical in pages or not file.is_file():
            root.remove(entry)
            continue
        page = Page(file)
        if page.draft or not page.canonical:
            root.remove(entry)
            continue
        if canonical != page.canonical:
            raise ValueError(f"{file}: canonical {page.canonical} does not match {canonical}")
        pages[canonical] = page
        loc.text = canonical
        for lastmod in entry.findall(f"{{{SITEMAP_NS}}}lastmod"):
            entry.remove(lastmod)
    return path, tree, pages


def find_translations(pages):
    pairs = {}
    for page in pages.values():
        if not page.translation:
            continue
        target_url = directory_url(urljoin(page.canonical, page.translation))
        target = pages.get(target_url)
        if target is None:
            continue  # The other language may still be a draft.
        if not target.publication or {target.lang, page.lang} != {"pl", "en"}:
            raise ValueError(f"{page.path}: invalid translation-url {page.translation!r}")
        for source, other in [(page, target), (target, page)]:
            if pairs.setdefault(source.canonical, other) != other:
                raise ValueError(f"{source.path}: conflicting translation-url values")
    return pairs


def normalize_anchor(tag, href, canonical, pages):
    parts = urlsplit(href)
    path = "./" if parts.path == "index.html" else directory_url(parts.path)
    if path == parts.path:
        return tag
    target = urlsplit(urljoin(canonical, href))
    if directory_url(target._replace(query="", fragment="").geturl()) not in pages:
        return tag
    updated = escape(urlunsplit(parts._replace(path=path)), quote=True)
    return re.sub(r'(\shref=")[^"]*', lambda match: match[1] + updated, tag, count=1)


def optimize_tag(tag, kind, attributes):
    if kind == "link" and attributes.get("id") == "quarto-bootstrap":
        # Quarto has already added the hash to the stylesheet filename.
        return re.sub(r'\sappend-hash="true"', "", tag, count=1)
    if kind != "script":
        return tag
    script_type = attributes.get("type")
    if script_type not in {None, "application/javascript", "text/javascript"}:
        return tag
    if script_type in {"application/javascript", "text/javascript"}:
        tag = re.sub(r'\stype="(?:application|text)/javascript"', "", tag, count=1)
    src = attributes.get("src", "")
    library = src.partition("site_libs/")[2]
    if library in QUARTO_DEFERRED_SCRIPTS and not {"defer", "async"} & attributes.keys():
        return tag[:-1] + " defer>"
    return tag


def normalize_markup(page, pages, output):
    html = page.html
    for offset, tag, kind, attributes in reversed(page.tags):
        if kind == "a" and attributes.get("href"):
            updated = normalize_anchor(tag, attributes["href"], page.canonical, pages)
        else:
            updated = optimize_tag(tag, kind, attributes)
        if updated != tag:
            html = html[:offset] + updated + html[offset + len(tag):]

    # List.js cannot infer an item template from an empty Quarto listing.
    html = re.sub(
        r"(const listingTargetEl = window\.document\.querySelector\([^;\n]+\);\n\s*)"
        r"if \(!listingTargetEl\) \{",
        r"\1if (!listingTargetEl?.firstElementChild) {",
        html,
    )

    font = output / "assets/fonts/Quicksand.woff2"
    if font.is_file():
        href = escape(Path(os.path.relpath(font, page.path.parent)).as_posix(), quote=True)
        preload = f'<link rel="preload" href="{href}" as="font" type="font/woff2" crossorigin>'
        if preload not in html:
            html = html.replace("</title>", f"</title>\n{preload}", 1)
    return html


def finalize_page(page, pages, translation, output):
    html = normalize_markup(page, pages, output)
    head = []
    if "og:url" not in page.open_graph:
        head.append(f'<meta property="og:url" content="{escape(page.canonical, quote=True)}">')
    if "og:type" not in page.open_graph:
        head.append(f'<meta property="og:type" content="{"article" if page.publication else "website"}">')

    if page.publication:
        html = re.sub(r'\n<link .* data-publication-alternate>', "", html)
        link = ""
        if translation:
            for alternate in sorted((page, translation), key=lambda entry: entry.lang):
                url = escape(alternate.canonical, quote=True)
                head.append(
                    f'<link rel="alternate" hreflang="{alternate.lang}" href="{url}" data-publication-alternate>'
                )
            path = escape(urlsplit(translation.canonical).path, quote=True)
            lang = translation.lang
            link = f'<a href="{path}" lang="{lang}" hreflang="{lang}">{LANGUAGE_NAMES[lang]}</a>'
        start = html.index(TRANSLATION_START) + len(TRANSLATION_START)
        end = html.index(TRANSLATION_END, start)
        html = html[:start] + link + html[end:]

    if head:
        html = html.replace("</head>", "\n".join(head) + "\n</head>", 1)
    if html != page.html:
        page.path.write_text(html, encoding="utf-8")


def main():
    output = Path(os.environ["QUARTO_PROJECT_OUTPUT_DIR"])
    path, tree, pages = read_sitemap(output)
    if os.getenv("QUARTO_PROJECT_RENDER_ALL") != "1":
        # A partial sitemap may omit a translation rendered in an earlier run.
        indexed_paths = {page.path for page in pages.values()}
        for file in output.rglob("*.html"):
            if file not in indexed_paths:
                page = Page(file)
                if page.canonical and not page.draft:
                    pages.setdefault(page.canonical, page)
    pairs = find_translations(pages)
    for canonical, page in pages.items():
        finalize_page(page, pages, pairs.get(canonical), output)
    ET.register_namespace("", SITEMAP_NS)
    ET.indent(tree, space="  ")
    path.write_bytes(ET.tostring(tree.getroot(), encoding="UTF-8", xml_declaration=True) + b"\n")


if __name__ == "__main__":
    main()
