"""Check the real Pages deployment independently from the local build."""

import re
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

from check_site import BASE, LIMITS, NS, check_robots


def fetch(url, mime):
    request = Request(url, headers={"User-Agent": "LAS-AGH-publication-monitor/1.0"})
    with urlopen(request, timeout=20) as response:
        if response.status != 200 or response.url != url or response.headers.get_content_type() != mime:
            raise ValueError(f"{url}: unexpected HTTP status, redirect or MIME type")
        return response.read().decode("utf-8"), response.headers.get_all("X-Robots-Tag", [])


class PublicPage(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.canonicals = []
        self.directives = []
        self.links = []
        self.has_main = False
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "main":
            self.has_main = True
        if tag == "link" and values.get("rel") == "canonical":
            self.canonicals.append(values.get("href"))
        if tag == "a" and values.get("href"):
            self.links.append(values["href"])
        if tag == "meta" and values.get("name", "").lower() in {"robots", "googlebot", "bingbot"}:
            self.directives.append(values.get("content", ""))


def probe(url, sitemap_urls):
    html, header_policy = fetch(url, "text/html")
    page = PublicPage(html)
    directives = {word for line in page.directives + header_policy
                  for word in re.sub(r":\s+", ":", line.lower()).replace(",", " ").split()}
    if not page.has_main or page.canonicals != [url] or directives & LIMITS:
        raise ValueError(f"{url}: missing static main, mismatch in canonical, or restrictive indexing directive")
    if url in {BASE + path + "/" for path in ("projekty", "en/projects", "aktualnosci", "en/news")}:
        pages = set()
        for href in page.links:
            target = urlsplit(urljoin(url, href))._replace(query="", fragment="").geturl().removesuffix("index.html")
            if target != url and urljoin(target, "../") == url:
                pages.add(target)
        if not pages or not pages <= sitemap_urls:
            raise ValueError(f"{url}: missing static archive links or missing sitemap entries for {pages - sitemap_urls}")
    return url


def main():
    def require(condition, message):
        if not condition:
            raise ValueError(message)

    robots, _ = fetch(BASE + "robots.txt", "text/plain")
    body, _ = fetch(BASE + "sitemap.xml", "application/xml")
    sitemap = ET.fromstring(body)
    urls = [entry.findtext(NS + "loc") for entry in sitemap]
    require(sitemap.tag == NS + "urlset" and len(set(urls)) == len(urls)
            and all(url and url.startswith(BASE) for url in urls), "Malformed public sitemap")
    require({BASE, BASE + "en/", BASE + "projekty/", BASE + "en/projects/"} <= set(urls),
            "Public sitemap is missing home or project archives")
    check_robots(robots, require, urls)
    directory, _ = fetch(BASE + "llms.txt", "text/plain")
    for url in urls:
        require(f"]({url})" in directory, f"{url}: missing public llms.txt entry")
    with ThreadPoolExecutor(max_workers=4) as executor:
        for url in executor.map(lambda url: probe(url, set(urls)), urls):
            print(f"OK {url}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, ET.ParseError) as error:
        raise SystemExit(f"ERROR: {error}") from None
