"""Finalize metadata and navigation for Quarto’s published HTML."""

import os
import re
from datetime import date
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit, urlunsplit
from xml.etree import ElementTree as ET

from site_metadata import graph_for, write_llms
from site_security import SECURITY_END, SECURITY_START, add_security_metadata


SITEMAP_NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
NEWS_PATHS = {"pl": "/aktualnosci/", "en": "/en/news/"}
NEWS_LABELS = {"pl": "Aktualności", "en": "News"}
HOME_PATHS = {"pl": "/", "en": "/en/"}
SEO_START = "<!-- site-metadata:start -->"
SEO_END = "<!-- site-metadata:end -->"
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
BOOTSTRAP_COMPONENTS = {
    "accordion", "carousel", "dropdown", "modal", "nav-tabs", "offcanvas", "popover", "toast", "tooltip",
}
QUARTO_NAV_IDS = {
    "quarto-header", "quarto-sidebar", "quarto-announcement", "quarto-back-to-top", "quarto-dashboard-header",
}


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.original = path.read_text(encoding="utf-8")
        self.html = self.original
        for start, end in ((SEO_START, SEO_END), (SECURITY_START, SECURITY_END)):
            self.html = re.sub(rf"{start}.*?{end}\n?", "", self.html, flags=re.DOTALL)
        self.lang = ""
        self.canonical = ""
        self.publication = False
        self.translation = ""
        self.draft = False
        self.archive = False
        self.project_id = ""
        self.date = ""
        self.agreement_signed = False
        self.updated = ""
        self.heading = ""
        self.description = ""
        self.authors = []
        self.open_graph = {}
        self.profiles = {}
        self.profile = None
        self.project_entities = {}
        self.capture = None
        self.tags = []
        self.classes = set()
        self.ids = set()
        self.bootstrap_controls = False
        self.project_links = False
        self.line_offsets = [0] + [match.end() for match in re.finditer("\n", self.html)]
        self.feed(self.html)

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "html":
            self.lang = attributes.get("lang", "")
        elif tag == "link" and attributes.get("rel") == "canonical":
            self.canonical = attributes["href"]
        elif tag == "meta":
            if attributes.get("property", "").startswith("og:"):
                self.open_graph[attributes["property"]] = attributes.get("content", "")
            if attributes.get("name") == "description":
                self.description = attributes.get("content", "").strip()
        elif tag == "header" and attributes.get("id") == "top":
            self.publication = "data-publication" in attributes
            self.archive = "data-archive" in attributes
            self.project_id = attributes.get("data-project-id", "")
            self.translation = attributes.get("data-translation-url", "")
        classes = attributes.get("class", "").split()
        self.classes.update(classes)
        if attributes.get("id"):
            self.ids.add(attributes["id"])
        self.bootstrap_controls |= any(name.startswith("data-bs-") for name in attributes)
        self.project_links |= "data-project-from" in attributes or "project-back" in classes
        if "profile" in classes and "id" in attributes:
            self.profile = {"slug": attributes["id"], "links": []}
            self.profiles[attributes["id"]] = self.profile
        if tag == "section" and attributes.get("id") == "contact":
            self.profile = None
        if tag == "a" and self.profile:
            href = attributes.get("href", "")
            if urlsplit(href).hostname in {"wh.agh.edu.pl", "badap.agh.edu.pl", "orcid.org"}:
                self.profile["links"].append(href)
        if "publication-start" in classes:
            self.date = attributes.get("datetime", "")
            self.agreement_signed = "data-agreement-signed" in attributes
        if "publication-updated" in classes:
            self.updated = attributes.get("datetime", "")
        roles = {"person-name", "project-partner", "project-funder", "project-output",
                 "publication-author"} & set(classes)
        if tag == "h1" or roles:
            self.capture = (tag, next(iter(roles), "heading"), attributes, [])
        if tag in {"a", "link", "script"}:
            line, column = self.getpos()
            self.tags.append(
                (self.line_offsets[line - 1] + column, self.get_starttag_text(), tag, attributes)
            )
        if attributes.get("id") == "quarto-draft-alert":
            self.draft = True

    def handle_data(self, data):
        if self.capture:
            self.capture[3].append(data)

    def handle_endtag(self, tag):
        if self.capture and self.capture[0] == tag:
            _, role, attributes, text = self.capture
            name = attributes.get("data-name") or " ".join("".join(text).split())
            if role == "heading":
                self.heading = name
            elif role == "person-name":
                if self.profile:
                    self.profile["name"] = name
            elif role == "publication-author":
                self.authors.append(name)
            else:
                entity = {"@type": "WebPage" if role == "project-output" else "Organization", "name": name}
                if attributes.get("href"):
                    entity["url"] = urljoin(self.canonical, attributes["href"])
                self.project_entities.setdefault(role, []).append(entity)
            self.capture = None


def directory_url(url):
    if url.endswith("/index.html"):
        return url.removesuffix("index.html")
    return url


def remove_draft_placeholders(output, source):
    for path in output.rglob("*.html"):
        relative = path.relative_to(output).with_suffix(".qmd")
        # Quarto's production draft-mode "gone" writes an empty HTML shell.
        if (source / relative).is_file() and re.fullmatch(
            r"<!DOCTYPE html>\s*<html\b[^>]*></html>\s*", path.read_text(encoding="utf-8")
        ):
            path.unlink()
            path.with_suffix(".llms.md").unlink(missing_ok=True)


def is_news_url(url):
    return urlsplit(url).path.startswith(("/aktualnosci/", "/en/news/"))


def read_sitemap(output):
    root = ET.parse(output / "sitemap.xml").getroot()
    pages = {}
    for entry in root:
        loc = entry.find(f"{{{SITEMAP_NS}}}loc")
        canonical = directory_url(loc.text)
        relative = unquote(urlsplit(canonical).path).lstrip("/")
        if canonical.endswith("/"):
            relative += "index.html"
        file = output / relative
        if canonical in pages or not file.is_file():
            continue
        page = Page(file)
        if page.draft or not page.canonical:
            continue
        if canonical != page.canonical:
            raise ValueError(f"{file}: canonical {page.canonical} does not match {canonical}")
        pages[canonical] = page
    return pages


def write_sitemap(output, pages):
    ET.register_namespace("", SITEMAP_NS)
    root = ET.Element(f"{{{SITEMAP_NS}}}urlset")
    for canonical, page in sorted(pages.items()):
        entry = ET.SubElement(root, f"{{{SITEMAP_NS}}}url")
        ET.SubElement(entry, f"{{{SITEMAP_NS}}}loc").text = canonical
        if page.updated:
            ET.SubElement(entry, f"{{{SITEMAP_NS}}}lastmod").text = date.fromisoformat(page.updated).isoformat()
    ET.indent(root, space="  ")
    (output / "sitemap.xml").write_bytes(ET.tostring(root, encoding="UTF-8", xml_declaration=True) + b"\n")


def archive_items(archive, pages):
    items = {}
    for _, _, tag, attributes in archive.tags:
        if tag == "a" and attributes.get("href"):
            target = urlsplit(urljoin(archive.canonical, attributes["href"]))
            canonical = directory_url(target._replace(query="", fragment="").geturl())
            item = pages.get(canonical)
            if item and item.publication and urljoin(item.canonical, "../") == archive.canonical:
                items[canonical] = item
    return list(items.values())


def find_translations(pages, project, full_render):
    pairs = {}
    for page in pages.values():
        if not page.translation:
            continue
        target_url = directory_url(urljoin(page.canonical, page.translation))
        target = pages.get(target_url)
        if target is None:
            # An existing translation source may still be a draft.
            path = unquote(urlsplit(target_url).path).lstrip("/")
            if full_render and not (project / path / "index.qmd").is_file():
                raise ValueError(f"{page.path}: translation-url targets no source: {page.translation!r}")
            continue
        if (page.publication, page.archive, page.project_id) != (target.publication, target.archive, target.project_id):
            raise ValueError(f"{page.path}: translation-url targets a different type of page or project")
        if {target.lang, page.lang} != {"pl", "en"}:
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


def optimize_tag(tag, kind, attributes, page, needs_popper):
    href = attributes.get("href", "")
    if kind == "link" and urlsplit(href).path.endswith("/bootstrap-icons.css"):
        if not any(cls == "bi" or cls.startswith("bi-") for cls in page.classes):
            return ""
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
    if library == "quarto-nav/quarto-nav.js" and not (
        page.ids & QUARTO_NAV_IDS or "footer" in page.classes
    ):
        return ""
    if library == "bootstrap/bootstrap.min.js" and not (
        page.bootstrap_controls or page.classes & BOOTSTRAP_COMPONENTS
    ):
        return ""
    if library == "quarto-html/popper.min.js" and not needs_popper:
        return ""
    if urlsplit(src).path.endswith("/assets/js/project-return.js") and not page.project_links:
        return ""
    if library in QUARTO_DEFERRED_SCRIPTS and not {"defer", "async"} & attributes.keys():
        return tag[:-1] + " defer>"
    return tag


def normalize_markup(page, pages, output):
    html = page.html
    # Bootstrap bundles its own Popper. Quarto's separate copy serves its tooltips.
    needs_popper = any(
        kind == "script" and "tippy" in attributes.get("src", "").partition("site_libs/")[2]
        for _, _, kind, attributes in page.tags
    )
    for offset, tag, kind, attributes in reversed(page.tags):
        if kind == "a" and attributes.get("href"):
            updated = normalize_anchor(tag, attributes["href"], page.canonical, pages)
        elif kind == "link" and "icon" in attributes.get("rel", "").lower().split():
            updated = ""
        else:
            updated = optimize_tag(tag, kind, attributes, page, needs_popper)
        if updated != tag:
            end = offset + len(tag)
            if kind == "script" and not updated:
                # Only discard Quarto's empty external script elements.
                close = re.match(r"\s*</script\s*>", html[end:], flags=re.IGNORECASE)
                if close is None:
                    continue
                end += close.end()
            html = html[:offset] + updated + html[end:]

    # List.js cannot infer an item template from an empty Quarto listing.
    def fix_listing_script(match):
        script = match[0].replace("if (!listingTargetEl) {", "if (!listingTargetEl?.firstElementChild) {")
        return re.sub(r"[ \t]+$", "", script, flags=re.MULTILINE)

    html = re.sub(
        r"(^  window\.document\.addEventListener\(\"DOMContentLoaded\", function \(_event\) \{\n"
        r"    const listingTargetEl = .*?^  \}\);[ \t]*$)(?:\n[ \t]+(?=\n))?",
        fix_listing_script,
        html,
        flags=re.MULTILINE | re.DOTALL,
    )

    # Quarto places include-after-body inside the grid that bounds the sticky sidebar.
    html = re.sub(
        r'(\n<footer class="site-footer">.*?</footer>\n)(.*?</div> <!-- /content -->)',
        r"\2\1",
        html,
        count=1,
        flags=re.DOTALL,
    )

    font = output / "assets/fonts/Quicksand.woff2"
    if font.is_file():
        href = escape(Path(os.path.relpath(font, page.path.parent)).as_posix(), quote=True)
        preload = f'<link rel="preload" href="{href}" as="font" type="font/woff2" crossorigin>'
        if preload not in html:
            html = html.replace("</title>", f"</title>\n{preload}", 1)
    return html


def replace_between(html, start, end, value):
    if start in html:
        first, rest = html.split(start, 1)
        return first + start + value + end + rest.split(end, 1)[1]
    return html


def finalize_page(page, pages, translation, output, excluded, archive_lists, preview):
    html = normalize_markup(page, pages, output)
    html = re.sub(r' data-listing-file-modified-sort="[^"]*"', "", html)
    head = [SEO_START]
    if page.lang == "pl":
        head.extend((
            '<link rel="icon" type="image/x-icon" href="/favicon.ico" sizes="16x16 32x32 48x48">',
            '<link rel="icon" type="image/svg+xml" href="/assets/images/logo/favicon.min.svg" sizes="any">',
        ))
    else:
        head.append('<link rel="icon" type="image/png" href="/assets/images/logo/favicon-en.png" sizes="64x64">')
    head.append(f'<link rel="apple-touch-icon" href="/assets/images/logo/apple-touch-icon-{page.lang}.png" sizes="180x180">')
    home = pages.get(urljoin(page.canonical, HOME_PATHS[page.lang]))
    news_url = urljoin(page.canonical, NEWS_PATHS[page.lang])

    href = NEWS_PATHS[page.lang]
    news_link = f'<li><a href="{href}">{NEWS_LABELS[page.lang]}</a></li>' if archive_lists.get(news_url) else ""
    html = replace_between(html, "<!-- news-link:start -->", "<!-- news-link:end -->", news_link)

    link = ""
    if translation:
        path = escape(urlsplit(translation.canonical).path, quote=True)
        lang = translation.lang
        link = (
            f'<a class="publication-translation" href="{path}" lang="{lang}" hreflang="{lang}">'
            f'{LANGUAGE_NAMES[lang]}</a>'
        )
        if page.canonical not in excluded and translation.canonical not in excluded:
            alternates = {page.lang: page.canonical, lang: translation.canonical}
            if page == home:
                alternates["x-default"] = alternates["pl"]
            for code, url in sorted(alternates.items()):
                head.append(f'<link rel="alternate" hreflang="{code}" href="{escape(url, quote=True)}">')
            locale = escape(translation.open_graph.get("og:locale", ""), quote=True)
            if locale:
                head.append(f'<meta property="og:locale:alternate" content="{locale}">')
    html = replace_between(html, TRANSLATION_START, TRANSLATION_END, link)
    if translation and page.publication:
        for code, alternate in ((page.lang, page), (translation.lang, translation)):
            path = escape(urlsplit(alternate.canonical).path, quote=True)
            html = re.sub(
                rf'(<a href=")[^"]*(" hreflang="{code}" lang="{code}" aria-label="{code.upper()} — )',
                lambda match: match[1] + path + match[2], html,
            )

    is_news_article = page.publication and is_news_url(page.canonical)
    metadata = {
        "og:url": page.canonical,
        "og:type": "article" if is_news_article else "website",
    }
    if is_news_article and page.date:
        metadata["article:published_time"] = page.date
    if is_news_article and page.updated:
        metadata["article:modified_time"] = page.updated
    head.extend(
        f'<meta property="{name}" content="{escape(value, quote=True)}">'
        for name, value in metadata.items()
    )
    if page.canonical in excluded:
        head.append('<meta name="robots" content="noindex, follow">')
    elif home:
        archive = pages.get(urljoin(page.canonical, "../")) if page.publication else None
        data = graph_for(page, translation, home, archive, archive_lists.get(page.canonical, []))
        head.append(f'<script type="application/ld+json">{data}</script>')

    head.append(SEO_END)
    html = html.replace("</head>", "\n".join(head) + "\n</head>", 1)
    html = add_security_metadata(html, preview)
    if html != page.original:
        page.path.write_text(html, encoding="utf-8")


def main():
    # Quarto runs post-render scripts from the project directory.
    source = Path.cwd()
    output = source / os.environ["QUARTO_PROJECT_OUTPUT_DIR"]
    full_render = os.getenv("QUARTO_PROJECT_RENDER_ALL") == "1"
    preview = "preview" in os.getenv("QUARTO_PROFILE", "").split(",")
    if full_render:
        remove_draft_placeholders(output, source)
    pages = read_sitemap(output)
    # Empty news archives remain public after being removed from the sitemap.
    for path in NEWS_PATHS.values():
        file = output / path.lstrip("/") / "index.html"
        if file.is_file():
            page = Page(file)
            if page.canonical and not page.draft:
                pages.setdefault(page.canonical, page)
    if not full_render:
        # Quarto drops prior entries without lastmod during incremental renders.
        indexed_paths = {page.path for page in pages.values()}
        for file in output.rglob("*.html"):
            if file not in indexed_paths:
                page = Page(file)
                if page.canonical and not page.draft:
                    relative = file.relative_to(output).with_suffix(".qmd")
                    if (source / relative).is_file():
                        pages.setdefault(page.canonical, page)
    archive_lists = {
        url: archive_items(page, pages) for url, page in pages.items() if page.archive
    }
    excluded = {url for url, items in archive_lists.items() if is_news_url(url) and not items}
    pairs = find_translations(pages, source, full_render)
    for canonical, page in pages.items():
        finalize_page(page, pages, pairs.get(canonical), output, excluded, archive_lists, preview)
    indexable = {url: page for url, page in pages.items() if url not in excluded}
    write_sitemap(output, indexable)
    if any(urlsplit(url).path == "/" for url in indexable):
        write_llms(output, indexable)
    (output / "robots.txt").write_bytes((source / "robots.txt").read_bytes())


if __name__ == "__main__":
    main()
