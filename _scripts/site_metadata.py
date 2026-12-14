"""Generate Schema.org entities and the text directory from the published HTML."""

import json
from pathlib import Path
from urllib.parse import urljoin, urlsplit

ENTITIES = Path(__file__).resolve().parents[1] / "_includes/site-entities.json"


def reference(url):
    return {"@id": url}


def collection(url, pages):
    return {
        "@type": "ItemList",
        "@id": url,
        "itemListElement": [
            {"@type": "ListItem", "position": i, "item": reference(page.canonical + "#webpage")}
            for i, page in enumerate(pages, start=1)
        ],
    }


def graph_for(page, translation, home, archive, items):
    graph = json.loads(ENTITIES.read_text(encoding="utf-8"))
    website, lab = graph[:2]
    base = website["url"]
    webpage = {
        "@type": "AboutPage" if page == home else "CollectionPage" if page.archive else "WebPage",
        "@id": page.canonical + "#webpage",
        "url": page.canonical,
        "name": page.heading,
        "description": page.description,
        "inLanguage": page.lang,
        "isPartOf": reference(website["@id"]),
        "publisher": reference(lab["@id"]),
    }
    graph.append(webpage)
    if page.updated:
        webpage["dateModified"] = page.updated
    if page == home:
        webpage["mainEntity"] = reference(lab["@id"])
        for profile in page.profiles.values():
            if not profile.get("name"):
                continue
            url = page.canonical + "#" + profile["slug"]
            person = {
                "@type": "Person",
                "@id": base + "#" + profile["slug"],
                "name": profile["name"],
                "url": url,
                "memberOf": reference(lab["@id"]),
            }
            if profile["links"]:
                person["sameAs"] = profile["links"]
            graph.append(person)
        lab["member"] = [reference(node["@id"]) for node in graph if node["@type"] == "Person"]
    if page.archive and items:
        item_list = collection(page.canonical + "#items", items)
        graph.append(item_list)
        webpage["mainEntity"] = reference(item_list["@id"])
    if page.publication:
        entity = {
            "name": page.heading,
            "description": page.description,
            "url": page.canonical,
        }
        if page.project_id:
            entity.update({
                "@type": "ResearchProject",
                "@id": base + "#project-" + page.project_id,
            })
            if page.date and not page.agreement_signed:
                entity["foundingDate"] = page.date
            if translation:
                entity["alternateName"] = translation.heading
            for field, role in (("member", "project-partner"), ("funder", "project-funder"),
                                ("subjectOf", "project-output")):
                if page.project_entities.get(role):
                    entity[field] = page.project_entities[role]
        else:
            entity.update({
                "@type": "NewsArticle",
                "@id": page.canonical + "#article",
                "headline": page.heading,
                "inLanguage": page.lang,
                "publisher": reference(lab["@id"]),
                "mainEntityOfPage": reference(webpage["@id"]),
                "image": page.open_graph.get("og:image"),
            })
            if page.date:
                entity["datePublished"] = page.date
            if page.updated:
                entity["dateModified"] = page.updated
            if page.authors:
                profiles = {profile.get("name"): profile["slug"] for profile in home.profiles.values()}
                entity["author"] = [
                    {"@type": "Person", "name": name, "@id": base + "#" + profiles[name]}
                    if name in profiles else {"@type": "Person", "name": name}
                    for name in page.authors
                ]
        webpage["mainEntity"] = reference(entity["@id"])
        graph.append(entity)

    if page != home:
        trail = [home]
        if archive and archive != page:
            trail.append(archive)
        trail.append(page)
        breadcrumb = {
            "@type": "BreadcrumbList",
            "@id": page.canonical + "#breadcrumbs",
            "itemListElement": [
                {"@type": "ListItem", "position": i, "name": item.heading, "item": item.canonical}
                for i, item in enumerate(trail, start=1)
            ],
        }
        graph.append(breadcrumb)
        webpage["breadcrumb"] = reference(breadcrumb["@id"])
    return json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("<", "\\u003c")


def write_llms(output, pages):
    root = pages[next(url for url in pages if urlsplit(url).path == "/")]
    lines = [
        "# Laboratorium Analityki Społecznej AGH / Social Analytics Lab",
        "",
        "> Grupa badawcza Wydziału Humanistycznego AGH w Krakowie. "
        "Research group at the Faculty of Humanities, AGH University of Krakow.",
    ]
    for language, title in (("pl", "Po polsku"), ("en", "In English")):
        lines.extend(("", f"## {title}", ""))
        for page in sorted(pages.values(), key=lambda page: page.canonical):
            if page.lang == language:
                label = page.heading.replace("[", "\\[").replace("]", "\\]")
                description = " ".join(page.description.split())
                lines.append(f"- [{label}]({page.canonical}): {description}")
        home = "/" if language == "pl" else "/en/"
        for fragment, label in (("team", "Zespół" if language == "pl" else "Team"),
                                ("contact", "Kontakt" if language == "pl" else "Contact")):
            lines.append(f"- [{label}]({urljoin(root.canonical, home)}#{fragment})")
    (output / "llms.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
