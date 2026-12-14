"""Validate the static site without network access (Python 3.10+)."""

import json
import re
import sys
from collections import Counter
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit
from xml.etree import ElementTree as ET

BASE = "https://las-agh.github.io/"
NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
ARCHIVES = {"projekty": "pl", "en/projects": "en", "aktualnosci": "pl", "en/news": "en"}
NEWS = {"aktualnosci", "en/news"}
LIMITS = {"noindex", "none", "nofollow", "nosnippet", "max-snippet:0", "noarchive", "noai", "nocache"}


class Document(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.tags = []
        self.text = {"title": "", "main": ""}
        self.active = set()
        self.graphs = []
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))
        if tag in self.text or tag in {"script", "style"}:
            self.active.add(tag)
        if tag == "script" and dict(attrs).get("type") == "application/ld+json":
            self.graphs.append("")

    def handle_endtag(self, tag):
        self.active.discard(tag)

    def handle_data(self, data):
        if "script" in self.active and self.tags[-1][1].get("type") == "application/ld+json":
            self.graphs[-1] += data
        elif not {"script", "style"} & self.active:
            for tag in self.active:
                self.text[tag] += data

    def values(self, tag, attribute, **filters):
        return [
            attrs.get(attribute, "") for kind, attrs in self.tags
            if kind == tag and all(attrs.get(key) == value for key, value in filters.items())
        ]


def page_url(path):
    return urljoin(BASE, path.removesuffix("index.html"))


def local_file(output, page, reference):
    target = urlsplit(urljoin(page, reference))
    if target.netloc.lower() != urlsplit(BASE).netloc or target.scheme not in {"http", "https"}:
        return None, ""
    relative = unquote(target.path).lstrip("/")
    if not relative or relative.endswith("/") or (output / relative).is_dir():
        relative = relative.rstrip("/") + "/index.html" if relative else "index.html"
    return relative, unquote(target.fragment)


def check_robots(robots, check, urls=()):
    agents = (
        "Googlebot", "Googlebot-Image", "bingbot", "OAI-SearchBot", "ChatGPT-User",
        "Claude-SearchBot", "Claude-User", "PerplexityBot", "Perplexity-User",
        "Applebot", "DuckDuckBot", "Bravebot",
    )
    groups = []
    sitemaps = []
    names, rules = [], []
    for line in robots.splitlines():
        content = line.partition("#")[0].strip()
        if not content:
            continue
        key, separator, value = content.partition(":")
        key, value = key.strip().lower(), value.strip()
        check(separator and bool(key), f"robots.txt contains a malformed directive: {content}")
        if key == "sitemap":
            sitemaps.append(value)
        elif key == "user-agent":
            if rules:
                groups.append((names, rules))
                names, rules = [], []
            names.append(value.lower())
            check(bool(re.fullmatch(r"[a-z0-9_-]+|\*", value.lower())), f"Invalid user-agent: {value}")
        elif key in {"allow", "disallow"}:
            check(bool(names) and (not value or value.startswith("/")), f"Misplaced robots rule: {content}")
            rules.append((key, value))
    if names:
        groups.append((names, rules))
    check(any("*" in names for names, _ in groups), "robots.txt is missing a wildcard group")
    check(sitemaps == [BASE + "sitemap.xml"], "robots.txt must declare the canonical sitemap")
    paths = {urlsplit(url).path or "/" for url in urls} | {"/", "/llms.txt", "/sitemap.xml", "/robots.txt"}
    for bot in (*agents, "*"):
        candidates = [
            (len(name) if name != "*" else 0, rule)
            for names, rules in groups for name in names
            if name == "*" or bot.lower().startswith(name)
            for rule in (rules or [("allow", "")])
        ]
        if not candidates:
            continue
        best_group = max(weight for weight, _ in candidates)
        for path in paths:
            matches = [
                (len(pattern), kind == "allow") for weight, (kind, pattern) in candidates
                if weight == best_group and pattern and re.match(
                    re.escape(pattern.removesuffix("$")).replace(r"\*", ".*") + ("$" if pattern.endswith("$") else ""), path)
            ]
            check(not matches or max(matches)[1], f"robots.txt blocks {path} for {bot}")


def main():
    source = Path(__file__).resolve().parents[1]
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else source / "docs"
    errors = []

    def check(condition, message):
        if not condition:
            errors.append(message)

    expected = {"index.html", "en/index.html"}
    archive_items = {archive: set() for archive in ARCHIVES}
    for archive in ARCHIVES:
        expected.add(archive + "/index.html")
        for path in (source / archive).rglob("*.qmd"):
            if path.name.startswith("_") or path.parent.name.startswith((".", "_")):
                continue
            if path == source / archive / "index.qmd":
                continue
            metadata = path.read_text(encoding="utf-8").split("---", 2)[1]
            if not re.search(r"^draft:\s*true(?:\s|$)", metadata, re.M | re.I):
                relative = path.relative_to(source).with_suffix(".html").as_posix()
                expected.add(relative)
                archive_items[archive].add(relative)
    empty_news = {archive + "/index.html" for archive in NEWS if not archive_items[archive]}
    indexable = expected - empty_news
    actual = {p.relative_to(output).as_posix() for p in output.rglob("*.html")}
    verification = {p.name for pattern in ("google*.html", "BingSiteAuth.xml") for p in source.glob(pattern)}
    check(actual - verification - {"404.html"} == expected,
          f"Unexpected/missing output HTML: {sorted((actual - verification - {'404.html'}) ^ expected)}")
    documents = {p: Document(output / p) for p in expected & actual}
    check((output / ".nojekyll").is_file(), ".nojekyll missing")
    check((output / "robots.txt").read_bytes() == (source / "robots.txt").read_bytes(), "robots.txt changed during render")
    for name in verification:
        check((output / name).is_file() and (output / name).read_bytes() == (source / name).read_bytes(),
              f"{name}: verification file missing or changed")

    sitemap = ET.parse(output / "sitemap.xml").getroot()
    locs = [node.findtext(NS + "loc", default="") for node in sitemap]
    resources = [urljoin(BASE, p.relative_to(output).as_posix()) for folder in ("assets", "site_libs")
                 for p in (output / folder).rglob("*") if p.is_file()]
    check_robots((output / "robots.txt").read_text(encoding="utf-8"), check, [*locs, *resources])
    check(sitemap.tag == NS + "urlset" and all(node.tag == NS + "url" for node in sitemap), "Invalid sitemap namespace or elements")
    check(len(locs) == len(set(locs)) and set(locs) == {page_url(p) for p in indexable},
          f"Sitemap and public pages differ: {sorted(set(locs) ^ {page_url(p) for p in indexable})}")
    for node in sitemap:
        lastmod = node.findtext(NS + "lastmod")
        if lastmod:
            path, _ = local_file(output, BASE, node.findtext(NS + "loc"))
            check(date.fromisoformat(lastmod).isoformat() == lastmod and
                  lastmod in documents[path].values("time", "datetime", **{"class": "publication-updated"}),
                  f"{path}: lastmod lacks a matching visible update")

    descriptions, titles = {}, {}
    links = {}
    seen_project_ids = {}
    expected_alternates = {}
    home_sections = {"about", "projects", "team", "contact"}
    for path, doc in sorted(documents.items()):
        url = page_url(path)
        lang = "en" if path.startswith("en/") else "pl"
        canonical = doc.values("link", "href", rel="canonical")
        check(canonical == [url], f"{path}: canonical {canonical} should be {url}")
        check(doc.values("html", "lang") == [lang], f"{path}: invalid lang")
        icons = [(attrs.get("href", ""), attrs.get("type")) for tag, attrs in doc.tags
                 if tag == "link" and "icon" in attrs.get("rel", "").lower().split()]
        if lang == "en":
            check(icons == [("/assets/images/logo/favicon-en.png", "image/png")],
                  f"{path}: expected one English PNG favicon, found {icons}")
        else:
            resolved_icons = [(urljoin(url, href), mime) for href, mime in icons]
            check(resolved_icons == [(urljoin(BASE, "assets/images/logo/favicon.svg"), "image/svg+xml")],
                  f"{path}: expected one Polish SVG favicon, found {icons}")
        check(doc.values("meta", "charset").count("utf-8") == 1, f"{path}: expected UTF-8")
        check(len(doc.values("h1", "id")) == len(doc.values("main", "id")) == 1, f"{path}: expected one h1 and main")
        ids = Counter(attrs["id"] for _, attrs in doc.tags if attrs.get("id"))
        check(all(n == 1 for n in ids.values()), f"{path}: duplicate HTML ids")
        check(doc.text["main"].strip(), f"{path}: main lacks static content")
        for field, raw, seen in (
            ("title", [doc.text["title"]], titles),
            ("description", doc.values("meta", "content", name="description"), descriptions),
        ):
            value = " ".join(raw[0].split()) if len(raw) == 1 else ""
            check(value and value not in seen, f"{path}: missing or duplicate {field}")
            seen[value] = path

        policy = {part for value in doc.values("meta", "content", name="robots")
                  for part in re.sub(r":\s+", ":", value.lower()).replace(",", " ").split()}
        if path in empty_news:
            check(policy == {"noindex", "follow"}, f"{path}: expected noindex for empty news archive")
        else:
            check(not policy.intersection(LIMITS), f"{path}: restrictive robots metadata {policy}")
            for tag, attrs in doc.tags:
                if tag == "meta" and attrs.get("name", "").lower() not in {"robots", "description"}:
                    value = re.sub(r":\s+", ":", attrs.get("content", "").lower())
                    if attrs.get("name", "").lower() in {"googlebot", "googlebot-news", "bingbot", "slurp"}:
                        check(not LIMITS.intersection(value.replace(",", " ").split()), f"{path}: restrictive crawler metadata")
                check("data-nosnippet" not in attrs, f"{path}: data-nosnippet hides public content")
        for prop in ("og:title", "og:description", "og:image", "og:image:alt", "og:type", "og:site_name", "og:locale"):
            values = doc.values("meta", "content", property=prop)
            check(len(values) == 1 and values[0].strip(), f"{path}: invalid {prop}")
        check(doc.values("meta", "content", property="og:url") == [url], f"{path}: invalid og:url")
        for key in ("title", "description", "card", "image", "image:alt"):
            values = doc.values("meta", "content", name="twitter:" + key)
            check(len(values) == 1 and values[0].strip(), f"{path}: missing social card field {key}")

        alternates = [(attrs["hreflang"], attrs.get("href")) for tag, attrs in doc.tags
                      if tag == "link" and attrs.get("rel") == "alternate" and "hreflang" in attrs]
        expected_alternates[path] = dict(alternates)
        check(len(alternates) == len(dict(alternates)), f"{path}: duplicate hreflang")
        if alternates:
            check(dict(alternates).get(lang) == url and set(dict(alternates)) <= {"pl", "en", "x-default"},
                  f"{path}: invalid self hreflang or language code")
            check("x-default" not in dict(alternates) or
                  (path in {"index.html", "en/index.html"} and dict(alternates)["x-default"] == BASE),
                  f"{path}: incorrect x-default")

        if path in indexable:
            check(len(doc.graphs) == 1, f"{path}: expected one JSON-LD script")
            for raw in doc.graphs:
                graph = json.loads(raw)
                nodes = graph.get("@graph", [])
                node_ids = {node.get("@id") for node in nodes}
                check(graph.get("@context") == "https://schema.org" and len(node_ids) == len(nodes),
                      f"{path}: invalid Schema.org graph or duplicate entity IDs")
                typed = {node.get("@type"): node for node in nodes}
                check(any(n.get("@id") == url + "#webpage" and n.get("url") == url and n.get("inLanguage") == lang for n in nodes),
                      f"{path}: graph lacks matching localized WebPage")
                if path in {"index.html", "en/index.html"}:
                    check("Person" in typed and bool(typed.get("ResearchOrganization", {}).get("member")), f"{path}: no lab team in graph")
                for archive, items in archive_items.items():
                    if path not in items:
                        continue
                    kind = "NewsArticle" if archive in NEWS else "ResearchProject"
                    entity = typed.get(kind, {})
                    dates = doc.values("time", "datetime", **{"class": "publication-start"})
                    field = "datePublished" if archive in NEWS else "foundingDate"
                    agreement_signed = kind == "ResearchProject" and any(
                        tag == "time" and "data-agreement-signed" in attrs for tag, attrs in doc.tags
                    )
                    check(len(dates) == 1 and date.fromisoformat(dates[0]).isoformat() == dates[0],
                          f"{path}: missing or invalid visible ISO date")
                    expected_date = None if agreement_signed else dates[0]
                    check(entity.get(field) == expected_date, f"{path}: mismatched {field}")
                    check(entity.get("url") == url and bool(entity.get("description")), f"{path}: missing {kind} entity")
                    if kind == "ResearchProject":
                        project_id = entity.get("@id", "")
                        check(bool(re.fullmatch(re.escape(BASE) + r"#project-[a-z0-9][a-z0-9-]*", project_id)),
                              f"{path}: invalid project-id")
                        check((lang, project_id) not in seen_project_ids, f"{path}: duplicate project-id in {lang}")
                        seen_project_ids[(lang, project_id)] = path
            check((output / path.replace(".html", ".llms.md")).is_file(), f"{path}: missing Quarto Markdown")
        if path in {"index.html", "en/index.html"}:
            check(home_sections <= ids.keys() and len(doc.text["main"].split()) > 100, f"{path}: static homepage sections incomplete")
        if any(path in items for items in archive_items.values()):
            check(len(doc.text["main"].split()) > 25 and bool(doc.values("h2", "id")), f"{path}: missing static publication body")

        links[path] = set()
        for tag, attrs in doc.tags:
            if tag == "img":
                check("alt" in attrs, f"{path}: img lacks alt")
            if tag == "a" and attrs.get("href"):
                ref = attrs["href"]
                target, fragment = local_file(output, url, ref)
                if target:
                    links[path].add(target)
                    check((output / target).is_file(), f"{path}: broken link {ref}")
                    if target in documents:
                        check("/index.html" not in urlsplit(ref).path and urlsplit(ref).path != "index.html",
                              f"{path}: noncanonical internal link {ref}")
                        check(not fragment or any(fragment == attrs.get("id") for _, attrs in documents[target].tags),
                              f"{path}: broken fragment {ref}")
            if tag in {"img", "link", "script", "source", "video"}:
                for key in ("href", "src", "poster", "content"):
                    if attrs.get(key):
                        target, _ = local_file(output, url, attrs[key])
                        check(not target or (output / target).is_file(), f"{path}: missing referenced resource {attrs[key]}")
    for path, alternates in expected_alternates.items():
        required = path in {"index.html", "en/index.html", "projekty/index.html", "en/projects/index.html"}
        translation = documents[path].values("header", "data-translation-url", id="top")
        if translation and translation[0]:
            target, _ = local_file(output, page_url(path), translation[0])
            required |= path in indexable and target in indexable
        check(not required or {"pl", "en"} <= alternates.keys(), f"{path}: missing translation alternates")
        for code, href in alternates.items():
            target, _ = local_file(output, BASE, href)
            check(target in indexable and href == page_url(target), f"{path}: bad hreflang destination {href}")
            check(expected_alternates.get(target) == alternates, f"{path}: hreflang is not reciprocal for {code}")

    for archive, items in archive_items.items():
        path = archive + "/index.html"
        check(items <= links.get(path, set()), f"{path}: missing archive links {sorted(items - links.get(path, set()))}")
        if archive not in NEWS:
            cards = {local_file(output, page_url(path), attrs["href"])[0] for tag, attrs in documents[path].tags
                     if tag == "a" and "project-link" in attrs.get("class", "").split()}
            check(cards == items, f"{path}: project cards and published projects differ")
    visited, queue = set(), ["index.html"]
    while queue:
        path = queue.pop()
        if path not in visited:
            visited.add(path)
            queue.extend(links.get(path, ()))
    check(indexable <= visited, f"Orphan pages: {sorted(indexable - visited)}")

    llms = (output / "llms.txt").read_text(encoding="utf-8")
    machine_urls = re.findall(r"^[-] \[.*?\]\((https://[^)]+)\)", llms, re.M)
    check(llms.startswith("# ") and "\n> " in llms and
          {u for u in machine_urls if not urlsplit(u).fragment} == set(locs), "llms.txt and sitemap disagree")
    for href in machine_urls:
        target, fragment = local_file(output, BASE, href)
        check(target in documents and (not fragment or any(
            attrs.get("id") == fragment for _, attrs in documents[target].tags)), f"llms.txt: broken link {href}")
    if errors:
        sys.exit("\n".join(f"ERROR: {message}" for message in errors))
    print(f"OK: {len(indexable)} indexable pages, {len(empty_news)} empty archives, "
          f"{sum(map(len, links.values()))} internal link destinations, {len(verification)} verification files.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, ET.ParseError) as error:
        sys.exit(f"ERROR: {error}")
