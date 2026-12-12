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
        self.anchors = []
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
        elif tag == "a" and attributes.get("href"):
            line, column = self.getpos()
            self.anchors.append(
                (self.line_offsets[line - 1] + column, self.get_starttag_text(), attributes["href"])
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


def normalize_links(page, pages):
    html = page.html
    for offset, tag, href in reversed(page.anchors):
        parts = urlsplit(href)
        path = directory_url(parts.path)
        if parts.path == "index.html":
            path = "./"
        if path == parts.path:
            continue
        target = urlsplit(urljoin(page.canonical, href))
        canonical = directory_url(target._replace(query="", fragment="").geturl())
        if canonical not in pages:
            continue
        updated = escape(urlunsplit(parts._replace(path=path)), quote=True)
        new_tag = re.sub(r'(\shref=")[^"]*', lambda match: match[1] + updated, tag, count=1)
        html = html[:offset] + new_tag + html[offset + len(tag):]
    return html


def finalize_page(page, pages, translation):
    html = normalize_links(page, pages)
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
        finalize_page(page, pages, pairs.get(canonical))
    ET.register_namespace("", SITEMAP_NS)
    ET.indent(tree, space="  ")
    path.write_bytes(ET.tostring(tree.getroot(), encoding="UTF-8", xml_declaration=True) + b"\n")


if __name__ == "__main__":
    main()
